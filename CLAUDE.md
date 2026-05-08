# Yield Optimizer — Project Context

## What This Is
A cross-protocol stablecoin yield scanner and auto-rebalancer skill for OKX OnchainOS.
Built for the Agentic Trading Contest — Skill Quality Prize.

## Architecture
- `SKILL.md` — Agent instructions (13KB, competition-optimized)
- `config.py` — All tunable parameters (hot-reload)
- `optimizer.py` — Main scanner + rebalancer + HTTP server (single file, 900+ lines)
- `dashboard.html` — Web Dashboard UI (dark theme, auto-refresh)
- `references/` — Protocol matrix, rebalance rules, risk criteria, competition tips
- `scripts/apy_scanner.py` — Standalone CLI scanner

## Key Design Decisions
1. Only Python stdlib + onchainos CLI. No pip install.
2. All config lives in config.py with hot-reload
3. Web dashboard serves on config.DASHBOARD_PORT (default 3250)
4. optimizer.py is a SINGLE FILE that includes the HTTP server
5. DRY_RUN=True by default (safe)
6. Chain IDs mapped to human-readable names (Ethereum, Solana, Avalanche, etc.)

## onchainos CLI Commands Used
- `onchainos defi search --token USDC --product-group SINGLE_EARN` — scan yields
- `onchainos defi search --token USDC --product-group LENDING` — scan lending
- `onchainos defi positions --address <addr> --chains <chains>` — current positions
- `onchainos defi detail --investment-id <id>` — product details
- `onchainos defi redeem` — withdraw from DeFi
- `onchainos defi deposit` — deposit to DeFi
- `onchainos wallet status` — check login
- `onchainos wallet balance` — check balances
- `onchainos wallet history` — check tx status (polling, never sleep)

## Code Standards
- Python 3.8+ compatible
- Type hints on public functions
- Docstrings on all functions
- Error handling with user-friendly messages
- JSON output for dashboard API endpoints
- Polling for tx confirmation (never time.sleep)
