#!/usr/bin/env python3
"""
Yield Optimizer — Cross-Protocol Stablecoin Yield Scanner & Auto-Rebalancer

Scans USDC/USDT/DAI lending APY across DeFi protocols via onchainOS CLI,
compares with current positions, recommends migrations, and optionally
executes rebalances (withdraw → deposit).

Includes a built-in web dashboard on http://localhost:{DASHBOARD_PORT}.

Usage:
    python3 optimizer.py                  # Continuous monitoring + dashboard
    python3 optimizer.py --scan-once      # Single scan, print results, exit
    python3 optimizer.py --no-dashboard   # Continuous monitoring, no web UI
    python3 optimizer.py -v               # Verbose output

Requirements:
    - onchainos CLI v3.1.2+ installed and authenticated
    - Python 3.8+
"""

import subprocess
import json
import sys
import os
import time
import signal
import threading
import importlib
import argparse
import traceback
from datetime import datetime, timezone, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from typing import Optional, Dict, List, Any
from pathlib import Path
from collections import defaultdict

# ═══════════════════════════════════════════════════════════════
# CHAIN NAME MAPPING
# ═══════════════════════════════════════════════════════════════

CHAIN_NAMES = {
    "1": "Ethereum", "56": "BSC", "137": "Polygon", "250": "Fantom",
    "8453": "Base", "42161": "Arbitrum", "10": "Optimism", "43114": "Avalanche",
    "196": "X Layer", "501": "Solana", "324": "zkSync", "59144": "Linea",
    "534352": "Scroll", "81457": "Blast", "146": "Sonic", "784": "Sui",
    "1088": "Metis", "5000": "Mantle", "130": "Unichain", "1329": "Sei",
    "25": "Cronos", "33139": "ApeChain", "34443": "Mode",
}


def chain_name(chain_id: str) -> str:
    """Convert chain ID to human-readable name."""
    return CHAIN_NAMES.get(str(chain_id), str(chain_id))


# ═══════════════════════════════════════════════════════════════
# CONFIG HOT-RELOAD
# ═══════════════════════════════════════════════════════════════

SCRIPT_DIR = Path(__file__).parent
sys.path.insert(0, str(SCRIPT_DIR))
import config as cfg

def reload_config() -> None:
    """Hot-reload config.py without restarting."""
    global cfg
    try:
        cfg = importlib.reload(cfg)
    except Exception as e:
        log(f"⚠️  Config reload failed: {e}")

# ═══════════════════════════════════════════════════════════════
# LOGGING
# ═══════════════════════════════════════════════════════════════

VERBOSE = False
TZ_UTC8 = timezone(timedelta(hours=8))

def log(msg: str, level: str = "info") -> None:
    """Print a timestamped log message."""
    ts = datetime.now(TZ_UTC8).strftime("%Y-%m-%d %H:%M:%S")
    prefix = {"info": "ℹ️", "warn": "⚠️", "error": "❌", "success": "✅", "scan": "🔍"}.get(level, "")
    print(f"[{ts}] {prefix} {msg}", flush=True)

def vlog(msg: str) -> None:
    """Verbose log — only prints when -v flag is set."""
    if VERBOSE:
        log(msg)

# ═══════════════════════════════════════════════════════════════
# CLI WRAPPER
# ═══════════════════════════════════════════════════════════════

def run_cli(cmd: str, timeout: int = 30) -> Dict[str, Any]:
    """Execute an onchainos CLI command and return parsed JSON."""
    try:
        result = subprocess.run(
            cmd.split(), capture_output=True, text=True, timeout=timeout
        )
        if result.returncode != 0:
            return {"ok": False, "error": result.stderr.strip() or f"exit code {result.returncode}"}
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except json.JSONDecodeError:
        return {"ok": False, "error": f"invalid json: {result.stdout[:200]}"}
    except FileNotFoundError:
        return {"ok": False, "error": "onchainos CLI not found. Install from https://github.com/okx/onchainos-skills/releases"}
    except Exception as e:
        return {"ok": False, "error": str(e)}

# ═══════════════════════════════════════════════════════════════
# YIELD SCANNER
# ═══════════════════════════════════════════════════════════════

def scan_yields(token: str, chains: Optional[str] = None) -> List[Dict]:
    """Scan available DeFi yields for a token across protocols."""
    products = []
    for group in cfg.PRODUCT_GROUPS:
        cmd = f"onchainos defi search --token {token} --product-group {group}"
        if chains:
            cmd += f" --chain {chains}"
        data = run_cli(cmd)
        if not data.get("ok"):
            vlog(f"  defi search failed ({token}/{group}): {data.get('error','')}")
            continue
        for item in data.get("data", {}).get("list", []):
            products.append({
                "investmentId": item.get("investmentId", ""),
                "name": item.get("name", ""),
                "platform": item.get("platformName", "Unknown"),
                "apy": float(item.get("rate", 0)) * 100,
                "tvl": item.get("tvl", "0"),
                "chain": item.get("chainIndex", ""),
                "token": token,
                "group": group,
            })
    # Dedup by investmentId
    seen: set = set()
    unique: List[Dict] = []
    for p in products:
        if p["investmentId"] and p["investmentId"] not in seen:
            seen.add(p["investmentId"])
            unique.append(p)
    return sorted(unique, key=lambda x: x["apy"], reverse=True)


def filter_safe_yields(products: List[Dict]) -> List[Dict]:
    """Apply safety filters to yield list."""
    safe = []
    for p in products:
        tvl = _parse_tvl(p.get("tvl", "0"))
        if tvl < cfg.MIN_TVL:
            continue
        if p["apy"] > cfg.MAX_APY_SUSPICIOUS:
            vlog(f"  Skipping {p['platform']} — APY {p['apy']:.1f}% suspicious")
            continue
        if p["platform"] in cfg.BLOCKED_PROTOCOLS:
            continue
        safe.append(p)
    return safe


def _parse_tvl(tvl_str: str) -> float:
    """Parse TVL string to float."""
    try:
        return float(tvl_str)
    except (ValueError, TypeError):
        return 0.0


def format_tvl(tvl_str: str) -> str:
    """Format TVL to human-readable."""
    tvl = _parse_tvl(tvl_str)
    if tvl >= 1_000_000_000:
        return f"${tvl / 1_000_000_000:.1f}B"
    elif tvl >= 1_000_000:
        return f"${tvl / 1_000_000:.1f}M"
    elif tvl >= 1_000:
        return f"${tvl / 1_000:.1f}K"
    return f"${tvl:.0f}"

# ═══════════════════════════════════════════════════════════════
# POSITION TRACKER
# ═══════════════════════════════════════════════════════════════

def get_wallet_address() -> Optional[str]:
    """Get the current wallet EVM address."""
    data = run_cli("onchainos wallet status")
    if not data.get("ok"):
        return None
    addr_data = run_cli("onchainos wallet addresses --chain 196")
    if addr_data.get("ok"):
        d = addr_data.get("data", {})
        # Try xlayer first, then evm
        for key in ["xlayer", "evm"]:
            addrs = d.get(key, [])
            if addrs and isinstance(addrs, list):
                return addrs[0].get("address", "")
        # Fallback: try solana
        sol = d.get("solana", [])
        if sol and isinstance(sol, list):
            return sol[0].get("address", "")
    return None


def get_positions(address: str, chains: str) -> List[Dict]:
    """Get current DeFi positions."""
    cmd = f"onchainos defi positions --address {address} --chains {chains}"
    data = run_cli(cmd, timeout=60)
    if not data.get("ok"):
        vlog(f"  defi positions failed: {data.get('error','')}")
        return []
    positions = []
    for platform in data.get("data", []):
        for inv in platform.get("investTypeList", []):
            positions.append({
                "platform": platform.get("platformName", "Unknown"),
                "platformId": platform.get("analysisPlatformId", ""),
                "chain": platform.get("chainIndex", ""),
                "totalValue": float(platform.get("totalValue", 0)),
                "investedValue": float(platform.get("investedValue", 0)),
                "profitValue": float(platform.get("profitValue", 0)),
                "tokenSymbol": inv.get("tokenSymbol", ""),
                "apy": float(inv.get("apy", 0)) * 100 if inv.get("apy") else 0,
                "coinUsdValue": float(inv.get("coinUsdValue", 0)),
                "investmentName": inv.get("investmentName", ""),
            })
    return positions


def get_position_details(address: str, chain: str, platform_id: str) -> List[Dict]:
    """Get detailed position info including current APY."""
    cmd = f"onchainos defi position-detail --address {address} --chain {chain} --platform-id {platform_id}"
    data = run_cli(cmd)
    if not data.get("ok"):
        return []
    return data.get("data", [])

# ═══════════════════════════════════════════════════════════════
# REBALANCE RECOMMENDER
# ═══════════════════════════════════════════════════════════════

def calculate_rebalance_benefit(
    current_apy: float,
    best_apy: float,
    position_value: float,
    gas_cost: float = 0.0,
) -> Dict:
    """Calculate net benefit of rebalancing from current to best yield."""
    apy_improvement = best_apy - current_apy
    extra_yield_usd = position_value * (apy_improvement / 100)
    net_benefit = extra_yield_usd - gas_cost
    return {
        "apy_improvement": round(apy_improvement, 4),
        "extra_yield_usd": round(extra_yield_usd, 2),
        "gas_cost": round(gas_cost, 2),
        "net_annual_benefit": round(net_benefit, 2),
        "recommended": (
            apy_improvement >= cfg.MIN_APY_DIFF
            and net_benefit >= cfg.MIN_NET_BENEFIT
        ),
    }


def find_rebalance_opportunities(
    positions: List[Dict], all_yields: Dict[str, List[Dict]]
) -> List[Dict]:
    """Compare current positions with best available yields."""
    opportunities = []
    for pos in positions:
        token = pos.get("tokenSymbol", "")
        if not token or token not in all_yields:
            continue

        current_apy = pos.get("apy", 0)
        value = pos.get("coinUsdValue", 0)
        if value < cfg.MIN_REBALANCE_AMOUNT:
            continue

        # Find best yield for this token (different from current platform)
        candidates = [
            y for y in all_yields[token]
            if y["platform"] != pos["platform"] and y["apy"] > current_apy
        ]
        if not candidates:
            continue

        best = candidates[0]  # Already sorted by APY desc
        chain = best.get("chain", "")
        gas = cfg.GAS_COST_PER_TX.get(chain, 1.0) * 2  # withdraw + deposit

        benefit = calculate_rebalance_benefit(current_apy, best["apy"], value, gas)
        if benefit["recommended"]:
            opportunities.append({
                "from": {
                    "platform": pos["platform"],
                    "chain": pos["chain"],
                    "apy": round(current_apy, 2),
                    "value": round(value, 2),
                    "token": token,
                    "investmentId": pos.get("platformId", ""),
                },
                "to": {
                    "platform": best["platform"],
                    "chain": best["chain"],
                    "apy": round(best["apy"], 2),
                    "investmentId": best["investmentId"],
                    "tvl": best.get("tvl", "0"),
                },
                "benefit": benefit,
            })

    return sorted(
        opportunities,
        key=lambda x: x["benefit"]["net_annual_benefit"],
        reverse=True,
    )

# ═══════════════════════════════════════════════════════════════
# SESSION RISK CONTROLS
# ═══════════════════════════════════════════════════════════════

class SessionRiskManager:
    """Tracks session-level risk controls."""

    def __init__(self):
        self.daily_rebalances = 0
        self.session_loss = 0.0
        self.last_rebalance_time = 0.0
        self.start_time = time.time()
        self._lock = threading.Lock()

    def can_rebalance(self) -> tuple:
        """Check if a rebalance is allowed. Returns (allowed, reason)."""
        with self._lock:
            if cfg.SESSION_PAUSED:
                return False, "Session is paused (config.SESSION_PAUSED = True)"
            if self.daily_rebalances >= cfg.MAX_DAILY_REBALANCES:
                return False, f"Daily rebalance limit reached ({cfg.MAX_DAILY_REBALANCES})"
            if self.session_loss >= cfg.SESSION_STOP_USD:
                return False, f"Session stop loss triggered (${self.session_loss:.2f} >= ${cfg.SESSION_STOP_USD})"
            cooldown = time.time() - self.last_rebalance_time
            if cooldown < cfg.REBALANCE_COOLDOWN_SEC:
                remaining = int(cfg.REBALANCE_COOLDOWN_SEC - cooldown)
                return False, f"Cooldown active ({remaining}s remaining)"
            return True, "OK"

    def record_rebalance(self, pnl: float = 0.0) -> None:
        """Record a rebalance execution."""
        with self._lock:
            self.daily_rebalances += 1
            self.last_rebalance_time = time.time()
            if pnl < 0:
                self.session_loss += abs(pnl)

    def reset_daily(self) -> None:
        """Reset daily counters (call at midnight)."""
        with self._lock:
            self.daily_rebalances = 0

    def status(self) -> Dict:
        """Get current session status."""
        with self._lock:
            uptime = time.time() - self.start_time
            return {
                "daily_rebalances": self.daily_rebalances,
                "max_daily": cfg.MAX_DAILY_REBALANCES,
                "session_loss": round(self.session_loss, 2),
                "stop_loss_limit": cfg.SESSION_STOP_USD,
                "uptime_seconds": int(uptime),
                "paused": cfg.SESSION_PAUSED,
            }


risk_mgr = SessionRiskManager()

# ═══════════════════════════════════════════════════════════════
# REBALANCE EXECUTOR
# ═══════════════════════════════════════════════════════════════

def execute_rebalance(opp: Dict, address: str) -> Dict:
    """Execute a rebalance: withdraw from current → deposit to target."""
    allowed, reason = risk_mgr.can_rebalance()
    if not allowed:
        return {"ok": False, "error": reason}

    if cfg.DRY_RUN:
        log(f"DRY RUN — would rebalance: {opp['from']['platform']} → {opp['to']['platform']}", "warn")
        return {"ok": True, "dry_run": True, "message": "Dry run — no transaction executed"}

    # Step 1: Withdraw from current protocol
    from_info = opp["from"]
    log(f"📤 Withdrawing from {from_info['platform']}...")
    withdraw_cmd = (
        f"onchainos defi redeem"
        f" --id {from_info['investmentId']}"
        f" --address {address}"
        f" --chain {from_info['chain']}"
        f" --ratio 1"
    )
    withdraw_result = run_cli(withdraw_cmd, timeout=60)
    if not withdraw_result.get("ok"):
        return {"ok": False, "error": f"Withdrawal failed: {withdraw_result.get('error','')}"}

    log("📤 Withdrawal submitted, waiting for confirmation...", "success")
    # Poll for confirmation instead of blind sleep
    tx_hash = withdraw_result.get("data", {}).get("txHash", "")
    for attempt in range(12):  # Max 60s (12 × 5s)
        time.sleep(5)
        if tx_hash:
            hist = run_cli(f"onchainos wallet history --tx-hash {tx_hash} --chain-index {from_info['chain']}")
            if hist.get("ok") and hist.get("data", {}).get("status") in ("confirmed", "success", "1"):
                log("📤 Withdrawal confirmed!", "success")
                break
        # Fallback: check if position value decreased
        vlog(f"  Waiting for confirmation... (attempt {attempt+1}/12)")
    else:
        log("⚠️  Withdrawal confirmation timeout — proceeding anyway", "warn")

    # Step 2: Get deposit parameters
    to_info = opp["to"]
    log(f"📥 Preparing deposit to {to_info['platform']}...")
    prepare_cmd = f"onchainos defi prepare --investment-id {to_info['investmentId']}"
    prepare_result = run_cli(prepare_cmd, timeout=30)
    if not prepare_result.get("ok"):
        return {"ok": False, "error": f"Deposit preparation failed: {prepare_result.get('error','')}"}

    # Step 3: Deposit to new protocol
    log(f"📥 Depositing to {to_info['platform']}...")
    deposit_cmd = (
        f"onchainos defi deposit"
        f" --investment-id {to_info['investmentId']}"
        f" --address {address}"
    )
    deposit_result = run_cli(deposit_cmd, timeout=60)
    if not deposit_result.get("ok"):
        return {"ok": False, "error": f"Deposit failed: {deposit_result.get('error','')}"}

    # Record success
    risk_mgr.record_rebalance()
    log_entry = log_rebalance(opp, address, withdraw_result, deposit_result)
    log(f"✅ Rebalance complete: {from_info['platform']} → {to_info['platform']}", "success")
    return {"ok": True, "log_entry": log_entry}

# ═══════════════════════════════════════════════════════════════
# LOGGING (PERSISTENCE)
# ═══════════════════════════════════════════════════════════════

def log_rebalance(
    opp: Dict, address: str, withdraw_result: Dict, deposit_result: Dict
) -> Dict:
    """Log a rebalance event to optimizer_log.json."""
    entry = {
        "timestamp": datetime.now(TZ_UTC8).isoformat(),
        "from_platform": opp["from"]["platform"],
        "from_chain": opp["from"]["chain"],
        "from_apy": opp["from"]["apy"],
        "to_platform": opp["to"]["platform"],
        "to_chain": opp["to"]["chain"],
        "to_apy": opp["to"]["apy"],
        "amount": opp["from"]["value"],
        "apy_improvement": opp["benefit"]["apy_improvement"],
        "net_annual_benefit": opp["benefit"]["net_annual_benefit"],
        "withdraw_result": str(withdraw_result),
        "deposit_result": str(deposit_result),
    }
    _append_log(entry)
    return entry


def _append_log(entry: Dict) -> None:
    """Append entry to log file atomically."""
    log_path = SCRIPT_DIR / cfg.LOG_FILE
    try:
        existing = []
        if log_path.exists():
            with open(log_path, "r") as f:
                existing = json.load(f)
        existing.append(entry)
        tmp_path = log_path.with_suffix(".tmp")
        with open(tmp_path, "w") as f:
            json.dump(existing, f, indent=2)
        tmp_path.rename(log_path)
    except Exception as e:
        log(f"Failed to write log: {e}", "error")


def read_log() -> List[Dict]:
    """Read rebalance history from log file."""
    log_path = SCRIPT_DIR / cfg.LOG_FILE
    try:
        if log_path.exists():
            with open(log_path, "r") as f:
                return json.load(f)
    except Exception:
        pass
    return []

# ═══════════════════════════════════════════════════════════════
# SCAN STATE (shared between scanner thread and web server)
# ═══════════════════════════════════════════════════════════════

class ScanState:
    """Thread-safe shared state for scan results."""

    def __init__(self):
        self._lock = threading.Lock()
        self.scan_results: Dict[str, List[Dict]] = {}  # token -> yields
        self.positions: List[Dict] = []
        self.recommendations: List[Dict] = []
        self.last_scan_time: Optional[str] = None
        self.scan_count: int = 0
        self.running: bool = False
        self.start_time: float = time.time()

    def update_scan(self, results: Dict[str, List[Dict]]) -> None:
        with self._lock:
            self.scan_results = results
            self.last_scan_time = datetime.now(TZ_UTC8).strftime("%Y-%m-%d %H:%M:%S")
            self.scan_count += 1

    def update_positions(self, positions: List[Dict]) -> None:
        with self._lock:
            self.positions = positions

    def update_recommendations(self, recs: List[Dict]) -> None:
        with self._lock:
            self.recommendations = recs

    def snapshot(self) -> Dict:
        with self._lock:
            return {
                "scan_results": self.scan_results,
                "positions": self.positions,
                "recommendations": self.recommendations,
                "last_scan_time": self.last_scan_time,
                "scan_count": self.scan_count,
                "running": self.running,
                "uptime": int(time.time() - self.start_time),
            }


state = ScanState()

# ═══════════════════════════════════════════════════════════════
# SCAN LOOP
# ═══════════════════════════════════════════════════════════════

def run_full_scan(address: Optional[str] = None) -> Dict:
    """Execute one full scan cycle. Returns results dict."""
    reload_config()
    log("Starting yield scan...", "scan")

    # Scan yields for each target token
    all_yields: Dict[str, List[Dict]] = {}
    for token in cfg.TARGET_TOKENS:
        chains = ",".join(cfg.TARGET_CHAINS) if cfg.TARGET_CHAINS else None
        raw = scan_yields(token, chains)
        safe = filter_safe_yields(raw)
        all_yields[token] = safe[:cfg.TOP_N_YIELDS]
        log(f"  {token}: {len(safe)} safe yields (top {min(cfg.TOP_N_YIELDS, len(safe))} shown)")

    state.update_scan(all_yields)

    # Check current positions if address available
    if address:
        chains = ",".join(cfg.TARGET_CHAINS)
        positions = get_positions(address, chains)
        state.update_positions(positions)

        # Find rebalance opportunities
        if positions:
            recs = find_rebalance_opportunities(positions, all_yields)
            state.update_recommendations(recs)
            if recs:
                log(f"🔄 Found {len(recs)} rebalance opportunity(ies)")
                for r in recs:
                    log(
                        f"  {r['from']['platform']} → {r['to']['platform']}: "
                        f"+{r['benefit']['apy_improvement']}% APY, "
                        f"${r['benefit']['net_annual_benefit']}/yr net"
                    )
            else:
                log("No rebalance opportunities found (all positions optimal or below threshold)")
    else:
        log("No wallet address — skipping position check", "warn")

    return state.snapshot()


def scan_loop(address: Optional[str]) -> None:
    """Background scan loop — runs every SCAN_INTERVAL_SEC."""
    state.running = True
    while state.running:
        try:
            run_full_scan(address)
        except Exception as e:
            log(f"Scan error: {e}", "error")
            traceback.print_exc()

        # Sleep in small increments so we can stop quickly
        for _ in range(cfg.SCAN_INTERVAL_SEC):
            if not state.running:
                break
            time.sleep(1)

# ═══════════════════════════════════════════════════════════════
# WEB DASHBOARD SERVER
# ═══════════════════════════════════════════════════════════════

DASHBOARD_HTML: Optional[str] = None

def _load_dashboard_html() -> Optional[str]:
    """Load dashboard.html from the same directory."""
    global DASHBOARD_HTML
    if DASHBOARD_HTML is not None:
        return DASHBOARD_HTML
    html_path = SCRIPT_DIR / "dashboard.html"
    if html_path.exists():
        DASHBOARD_HTML = html_path.read_text(encoding="utf-8")
        return DASHBOARD_HTML
    return None


class DashboardHandler(BaseHTTPRequestHandler):
    """HTTP handler for the web dashboard."""

    def log_message(self, format, *args):
        """Suppress default HTTP logging."""
        pass

    def _json_response(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/" or path == "/index.html":
            html = _load_dashboard_html()
            if html:
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(404, "dashboard.html not found")
            return

        if path == "/api/scan":
            snap = state.snapshot()
            self._json_response(snap["scan_results"])
            return

        if path == "/api/positions":
            snap = state.snapshot()
            self._json_response(snap["positions"])
            return

        if path == "/api/recommendations":
            snap = state.snapshot()
            self._json_response(snap["recommendations"])
            return

        if path == "/api/config":
            cfg_data = {
                "DRY_RUN": cfg.DRY_RUN,
                "AUTO_EXECUTE": cfg.AUTO_EXECUTE,
                "SESSION_PAUSED": cfg.SESSION_PAUSED,
                "TARGET_TOKENS": cfg.TARGET_TOKENS,
                "TARGET_CHAINS": cfg.TARGET_CHAINS,
                "PREFERRED_CHAIN": cfg.PREFERRED_CHAIN,
                "MIN_APY_DIFF": cfg.MIN_APY_DIFF,
                "MIN_NET_BENEFIT": cfg.MIN_NET_BENEFIT,
                "MIN_REBALANCE_AMOUNT": cfg.MIN_REBALANCE_AMOUNT,
                "MAX_GAS_BUDGET": cfg.MAX_GAS_BUDGET,
                "PROTOCOL_TIER": cfg.PROTOCOL_TIER,
                "MIN_TVL": cfg.MIN_TVL,
                "MAX_DAILY_REBALANCES": cfg.MAX_DAILY_REBALANCES,
                "SCAN_INTERVAL_SEC": cfg.SCAN_INTERVAL_SEC,
            }
            self._json_response(cfg_data)
            return

        if path == "/api/history":
            self._json_response(read_log())
            return

        if path == "/api/status":
            snap = state.snapshot()
            mode = "Scan-Only"
            if not cfg.DRY_RUN and cfg.AUTO_EXECUTE:
                mode = "Full Auto"
            elif not cfg.DRY_RUN:
                mode = "Auto-Rebalance"
            status = {
                "mode": mode,
                "running": snap["running"],
                "paused": cfg.SESSION_PAUSED,
                "last_scan": snap["last_scan_time"],
                "scan_count": snap["scan_count"],
                "uptime": snap["uptime"],
                "risk": risk_mgr.status(),
            }
            self._json_response(status)
            return

        self.send_error(404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path

        if path == "/api/rebalance":
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len) if content_len else b"{}"
            try:
                req = json.loads(body)
            except json.JSONDecodeError:
                self._json_response({"ok": False, "error": "invalid json"}, 400)
                return

            from_id = req.get("from_id")
            to_id = req.get("to_id")
            amount = req.get("amount")

            if not from_id or not to_id:
                self._json_response({"ok": False, "error": "from_id and to_id required"}, 400)
                return

            # Find the matching recommendation
            snap = state.snapshot()
            matched = None
            for rec in snap["recommendations"]:
                if (
                    rec["from"].get("investmentId") == from_id
                    and rec["to"].get("investmentId") == to_id
                ):
                    matched = rec
                    break

            if not matched:
                self._json_response({"ok": False, "error": "No matching recommendation found"}, 404)
                return

            address = get_wallet_address()
            if not address:
                self._json_response({"ok": False, "error": "Wallet not logged in"}, 401)
                return

            result = execute_rebalance(matched, address)
            self._json_response(result)
            return

        self.send_error(404)


def start_dashboard(port: int) -> Optional[HTTPServer]:
    """Start the web dashboard server in a background thread."""
    try:
        server = HTTPServer(("0.0.0.0", port), DashboardHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        log(f"🌐 Dashboard: http://localhost:{port}", "success")
        return server
    except OSError as e:
        log(f"Dashboard failed to start on port {port}: {e}", "error")
        return None

# ═══════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ═══════════════════════════════════════════════════════════════

def main() -> None:
    global VERBOSE

    parser = argparse.ArgumentParser(
        description="Yield Optimizer — Cross-Protocol Stablecoin Scanner & Rebalancer"
    )
    parser.add_argument("--scan-once", action="store_true", help="Single scan, print results, exit")
    parser.add_argument("--no-dashboard", action="store_true", help="Disable web dashboard")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args()

    VERBOSE = args.verbose

    # Check CLI availability (onchainos --version returns plain text, not JSON)
    try:
        ver_result = subprocess.run(["onchainos", "--version"], capture_output=True, text=True, timeout=10)
        if ver_result.returncode != 0:
            raise FileNotFoundError
        log(f"onchainos CLI: {ver_result.stdout.strip()}")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        log("onchainos CLI not found. Install from:", "error")
        log("  https://github.com/okx/onchainos-skills/releases", "error")
        sys.exit(1)

    # Check wallet
    address = get_wallet_address()
    if address:
        log(f"Wallet: {address[:10]}...{address[-6:]}")
    else:
        log("Wallet not logged in — position tracking disabled", "warn")

    # Mode display
    mode = "Scan-Only"
    if not cfg.DRY_RUN and cfg.AUTO_EXECUTE:
        mode = "Full Auto"
    elif not cfg.DRY_RUN:
        mode = "Auto-Rebalance"
    log(f"Mode: {mode} | Tokens: {','.join(cfg.TARGET_TOKENS)} | Chains: {','.join(cfg.TARGET_CHAINS)}")

    if args.scan_once:
        # Single scan mode
        results = run_full_scan(address)
        _print_scan_report(results)
        return

    # Continuous mode
    # Graceful shutdown
    def shutdown_handler(signum, frame):
        log("Shutting down...")
        state.running = False
        if dashboard_server:
            dashboard_server.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)

    # Start dashboard
    dashboard_server = None
    if not args.no_dashboard:
        dashboard_server = start_dashboard(cfg.DASHBOARD_PORT)

    # Start scan loop in background
    scanner = threading.Thread(target=scan_loop, args=(address,), daemon=True)
    scanner.start()

    log(f"Scan interval: {cfg.SCAN_INTERVAL_SEC}s | Press Ctrl+C to stop")
    try:
        while state.running:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown_handler(None, None)


def _print_scan_report(results: Dict) -> None:
    """Print scan results in a human-readable table."""
    print(f"\n{'='*70}")
    print(f"  📊 Stablecoin Yield Scan — {results.get('last_scan_time', 'N/A')} (UTC+8)")
    print(f"  Mode: {'Scan-Only' if cfg.DRY_RUN else 'Execute'}")
    print(f"{'='*70}")

    for token, yields in results.get("scan_results", {}).items():
        if not yields:
            print(f"\n  No {token} yields found.")
            continue
        print(f"\n  {token} Yields (Top {min(10, len(yields))}):")
        print(f"  {'#':<4} {'Protocol':<20} {'Chain':<12} {'APY':<10} {'TVL':<12}")
        print(f"  {'-'*4} {'-'*20} {'-'*12} {'-'*10} {'-'*12}")
        for i, y in enumerate(yields[:10], 1):
            print(
                f"  {i:<4} {y['platform']:<20} {chain_name(y['chain']):<12} "
                f"{y['apy']:.2f}%{'':<5} {format_tvl(y.get('tvl', '0')):<12}"
            )

    positions = results.get("positions", [])
    if positions:
        print(f"\n  Your Current Positions:")
        print(f"  {'Platform':<20} {'Chain':<12} {'Token':<10} {'APY':<10} {'Value':<12}")
        print(f"  {'-'*20} {'-'*12} {'-'*10} {'-'*10} {'-'*12}")
        for p in positions:
            print(
                f"  {p['platform']:<20} {chain_name(p['chain']):<12} {p['tokenSymbol']:<10} "
                f"{p['apy']:.2f}%{'':<5} ${p['coinUsdValue']:,.2f}"
            )

    recs = results.get("recommendations", [])
    if recs:
        print(f"\n  🔄 Rebalance Opportunities:")
        print(f"  {'From':<20} {'To':<20} {'APY Diff':<10} {'Extra/Yr':<12} {'Net':<12}")
        print(f"  {'-'*20} {'-'*20} {'-'*10} {'-'*12} {'-'*12}")
        for r in recs:
            print(
                f"  {r['from']['platform']:<20} {r['to']['platform']:<20} "
                f"+{r['benefit']['apy_improvement']:.2f}%{'':<4} "
                f"${r['benefit']['extra_yield_usd']:<10,.2f} "
                f"${r['benefit']['net_annual_benefit']:<10,.2f}"
            )
    else:
        print(f"\n  No rebalance opportunities found.")

    print(f"\n{'='*70}\n")


if __name__ == "__main__":
    main()
