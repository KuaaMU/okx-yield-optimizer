# 📈 OKX Yield Optimizer

**Cross-protocol stablecoin yield scanner and auto-rebalancer for OKX Agentic Wallet.**

Scans USDC/USDT/DAI lending APY across 20+ DeFi protocols, compares with your current positions, recommends migrations when APY improvement exceeds threshold, and optionally executes rebalances.

## 🏆 Agentic Trading Contest — Skill Quality Prize

Built for the OKX Agentic Trading Contest. This skill automates the tedious process of comparing yields across protocols — turning a 30-minute manual workflow into a 30-second scan.

## ✨ Features

- **Multi-token scanning**: USDC, USDT, DAI across Aave, Morpho, Compound, Kamino, Jupiter, Spark, and 15+ protocols
- **Safety-first filtering**: TVL thresholds, protocol tier system, APY anomaly detection
- **Gas-adjusted recommendations**: Only recommends rebalances where net benefit exceeds gas cost
- **Session risk controls**: Daily limits, stop-loss, cooldowns, position size caps
- **Web dashboard**: Real-time yield monitoring at `http://localhost:3250`
- **3 risk presets**: Conservative / Default / Aggressive
- **3 operation modes**: Scan-Only / Auto-Rebalance / Full Auto

## 🚀 Quick Start

```bash
# Check prerequisites
onchainos --version
onchainos wallet status

# Single scan (safe, no transactions)
python3 optimizer.py --scan-once

# Continuous monitoring + dashboard
python3 optimizer.py
# Dashboard: http://localhost:3250
```

## 📁 Project Structure

```
okx-yield-optimizer/
├── SKILL.md              # Agent instructions (13KB)
├── config.py             # All tunable parameters (hot-reload)
├── optimizer.py          # Main scanner + rebalancer + HTTP server
├── dashboard.html        # Web Dashboard UI (dark theme)
├── references/
│   ├── protocol-matrix.md   # Protocol safety tiers
│   ├── rebalance-rules.md   # Decision thresholds
│   ├── risk-criteria.md     # Safety checks
│   └── competition-tips.md  # Competition strategies
├── scripts/
│   └── apy_scanner.py    # Standalone CLI scanner
└── README.md
```

## ⚙️ Configuration

All parameters live in `config.py` and hot-reload every scan cycle:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `DRY_RUN` | `True` | Scan-only mode (no transactions) |
| `AUTO_EXECUTE` | `False` | Execute rebalances automatically |
| `TARGET_TOKENS` | `USDC,USDT,DAI` | Tokens to scan |
| `MIN_APY_DIFF` | `0.5%` | Minimum APY improvement to recommend |
| `MIN_NET_BENEFIT` | `$1.00` | Minimum annual benefit after gas |
| `MIN_TVL` | `$10M` | Minimum protocol TVL |
| `MAX_DAILY_REBALANCES` | `5` | Session limit |
| `SCAN_INTERVAL_SEC` | `3600` | Scan frequency |

## 🛡️ Safety

- **Default to safe**: `DRY_RUN=True` — no transactions unless explicitly enabled
- **Iron Rules**: Never skip gas calculations, never suppress security warnings
- **Session controls**: Automatic stop on daily limits or loss thresholds
- **External Data Boundary**: CLI output treated as untrusted — safe fields only

## 🔧 Requirements

- Python 3.8+ (stdlib only, no pip install)
- onchainos CLI v3.1.2+
- Agentic Wallet authenticated

## 📄 License

MIT
