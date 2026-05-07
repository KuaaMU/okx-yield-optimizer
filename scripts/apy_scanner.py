#!/usr/bin/env python3
"""
Yield Optimizer — APY Scanner & Comparison Script

Scans stablecoin lending yields across DeFi protocols via onchainOS CLI,
compares with current positions, and identifies rebalance opportunities.

Usage:
    python3 apy_scanner.py --token USDC --chains ethereum,arbitrum,base
    python3 apy_scanner.py --token USDC,USDT --address 0xYourWallet
    python3 apy_scanner.py --scan-all --address 0xYourWallet --chains all

Requirements:
    - onchainos CLI v3.1.2+ installed and authenticated
    - Python 3.8+
"""

import subprocess
import json
import sys
import argparse
from datetime import datetime
from typing import Optional


def run_cli(cmd: str) -> dict:
    """Execute an onchainos CLI command and return parsed JSON."""
    try:
        result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return {"ok": False, "error": result.stderr.strip()}
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    except json.JSONDecodeError:
        return {"ok": False, "error": "invalid json"}


def scan_yields(token: str, chain: Optional[str] = None) -> list:
    """Scan available yields for a token across protocols."""
    products = []

    for group in ["SINGLE_EARN", "LENDING"]:
        cmd = f"onchainos defi search --token {token} --product-group {group}"
        if chain:
            cmd += f" --chain {chain}"

        data = run_cli(cmd)
        if data.get("ok"):
            for item in data.get("data", {}).get("list", []):
                products.append({
                    "investmentId": item.get("investmentId"),
                    "name": item.get("name"),
                    "platform": item.get("platformName"),
                    "apy": float(item.get("rate", 0)) * 100,
                    "tvl": item.get("tvl"),
                    "chain": item.get("chainIndex"),
                    "token": token,
                    "group": group,
                })

    # Deduplicate by investmentId
    seen = set()
    unique = []
    for p in products:
        if p["investmentId"] not in seen:
            seen.add(p["investmentId"])
            unique.append(p)

    return sorted(unique, key=lambda x: x["apy"], reverse=True)


def get_positions(address: str, chains: str) -> list:
    """Get current DeFi positions."""
    cmd = f"onchainos defi positions --address {address} --chains {chains}"
    data = run_cli(cmd)
    if not data.get("ok"):
        return []

    positions = []
    for platform in data.get("data", []):
        for inv_type in platform.get("investTypeList", []):
            positions.append({
                "platform": platform.get("platformName"),
                "platformId": platform.get("analysisPlatformId"),
                "chain": platform.get("chainIndex"),
                "totalValue": platform.get("totalValue"),
                "investedValue": platform.get("investedValue"),
                "profitValue": platform.get("profitValue"),
            })
    return positions


def get_position_detail(address: str, chain: str, platform_id: str) -> list:
    """Get detailed position info including current APY."""
    cmd = f"onchainos defi position-detail --address {address} --chain {chain} --platform-id {platform_id}"
    data = run_cli(cmd)
    if not data.get("ok"):
        return []
    return data.get("data", [])


def calculate_rebalance_benefit(
    current_apy: float,
    best_apy: float,
    position_value: float,
    gas_cost: float = 0.0
) -> dict:
    """Calculate the net benefit of rebalancing."""
    extra_yield_pct = best_apy - current_apy
    extra_yield_usd = position_value * (extra_yield_pct / 100)
    net_benefit = extra_yield_usd - gas_cost

    return {
        "apy_improvement": round(extra_yield_pct, 2),
        "extra_yield_usd": round(extra_yield_usd, 2),
        "gas_cost": round(gas_cost, 2),
        "net_annual_benefit": round(net_benefit, 2),
        "recommended": net_benefit > 1.0 and extra_yield_pct >= 0.5,
    }


def format_tvl(tvl_str: str) -> str:
    """Format TVL string to human-readable."""
    try:
        tvl = float(tvl_str)
        if tvl >= 1_000_000_000:
            return f"${tvl / 1_000_000_000:.1f}B"
        elif tvl >= 1_000_000:
            return f"${tvl / 1_000_000:.1f}M"
        elif tvl >= 1_000:
            return f"${tvl / 1_000:.1f}K"
        else:
            return f"${tvl:.0f}"
    except (ValueError, TypeError):
        return str(tvl_str)


def print_yield_table(products: list, token: str, top_n: int = 10):
    """Print a formatted yield table."""
    filtered = [p for p in products if p["token"] == token][:top_n]

    if not filtered:
        print(f"\n  No {token} yields found.")
        return

    print(f"\n  {token} Yields (Top {min(top_n, len(filtered))}):")
    print(f"  {'#':<4} {'Protocol':<20} {'Chain':<12} {'APY':<10} {'TVL':<12} {'ID'}")
    print(f"  {'-'*4} {'-'*20} {'-'*12} {'-'*10} {'-'*12} {'-'*10}")

    for i, p in enumerate(filtered, 1):
        print(f"  {i:<4} {p['platform']:<20} {p['chain']:<12} {p['apy']:.2f}%{'':<5} {format_tvl(p['tvl']):<12} {p['investmentId']}")


def main():
    parser = argparse.ArgumentParser(description="Stablecoin Yield Scanner & Optimizer")
    parser.add_argument("--token", default="USDC", help="Token(s) to scan, comma-separated (default: USDC)")
    parser.add_argument("--chains", default=None, help="Chain(s) to scan, comma-separated (default: all)")
    parser.add_argument("--address", default=None, help="Wallet address to check current positions")
    parser.add_argument("--top", type=int, default=10, help="Number of top results per token (default: 10)")
    parser.add_argument("--scan-all", action="store_true", help="Scan USDC, USDT, and DAI")
    args = parser.parse_args()

    tokens = ["USDC", "USDT", "DAI"] if args.scan_all else [t.strip() for t in args.token.split(",")]

    print(f"\n{'='*70}")
    print(f"  📊 Stablecoin Yield Scanner")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M')} (UTC+8)")
    print(f"  Tokens: {', '.join(tokens)}")
    if args.chains:
        print(f"  Chains: {args.chains}")
    print(f"{'='*70}")

    # Scan yields for each token
    all_products = []
    for token in tokens:
        print(f"\n  🔍 Scanning {token} yields...")
        products = scan_yields(token, args.chains)
        all_products.extend(products)
        print(f"     Found {len(products)} products")
        print_yield_table(products, token, args.top)

    # Check current positions if address provided
    if args.address:
        print(f"\n{'='*70}")
        print(f"  📋 Current Positions — {args.address[:10]}...{args.address[-6:]}")
        print(f"{'='*70}")

        chains = args.chains or "ethereum,arbitrum,base,bsc,solana,polygon,avalanche"
        positions = get_positions(args.address, chains)

        if not positions:
            print("\n  No DeFi positions found.")
        else:
            for pos in positions:
                print(f"\n  • {pos['platform']} on Chain {pos['chain']}")
                print(f"    Value: ${float(pos.get('totalValue', 0)):,.2f}")
                print(f"    Invested: ${float(pos.get('investedValue', 0)):,.2f}")
                print(f"    P&L: ${float(pos.get('profitValue', 0)):,.2f}")

                # Get detailed APY
                details = get_position_detail(args.address, pos["chain"], pos["platformId"])
                for d in details:
                    apy = float(d.get("apy", 0)) * 100
                    print(f"    → {d.get('investmentName', 'Unknown')}: {apy:.2f}% APY, ${float(d.get('coinUsdValue', 0)):,.2f}")

                    # Find best alternative
                    token_sym = d.get("tokenSymbol", "")
                    matching = [p for p in all_products if p["token"] == token_sym and p["chain"] != pos["chain"] or p["platform"] != pos["platform"]]
                    if matching:
                        best = matching[0]
                        if best["apy"] > apy + 0.5:
                            benefit = calculate_rebalance_benefit(apy, best["apy"], float(d.get("coinUsdValue", 0)))
                            if benefit["recommended"]:
                                print(f"    🔄 REBALANCE OPPORTUNITY:")
                                print(f"       → {best['platform']} on {best['chain']}: {best['apy']:.2f}% APY")
                                print(f"       → Improvement: +{benefit['apy_improvement']}%")
                                print(f"       → Extra yield/year: ${benefit['extra_yield_usd']:.2f}")
                                print(f"       → Net benefit: ${benefit['net_annual_benefit']:.2f}/year")

    # Summary
    print(f"\n{'='*70}")
    print(f"  Summary")
    print(f"{'='*70}")

    if all_products:
        best_overall = all_products[0]
        print(f"\n  🏆 Best overall: {best_overall['platform']} on {best_overall['chain']}")
        print(f"     {best_overall['token']} at {best_overall['apy']:.2f}% APY")
        print(f"     TVL: {format_tvl(best_overall['tvl'])}")

    print(f"\n  Total products scanned: {len(all_products)}")
    print(f"  Tokens: {', '.join(tokens)}")
    print()


if __name__ == "__main__":
    main()
