# Yield Optimizer — Project Context

## What This Is
A cross-protocol stablecoin yield scanner and auto-rebalancer skill for OKX OnchainOS.
Built for the Agentic Trading Contest — Skill Quality Prize.

## Architecture
- `SKILL.md` — Agent instructions (already complete, DO NOT modify)
- `config.py` — All tunable parameters (already complete, DO NOT modify)
- `scripts/apy_scanner.py` — Standalone CLI scanner (already complete, DO NOT modify)
- `optimizer.py` — **NEEDS TO BE CREATED** — Main program with continuous monitoring + web dashboard
- `dashboard.html` — **NEEDS TO BE CREATED** — Web Dashboard UI
- `references/` — Protocol matrix, rebalance rules, risk criteria (already complete)

## Key Design Decisions
1. Only Python stdlib + onchainos CLI. No pip install.
2. All config lives in config.py with hot-reload
3. Web dashboard serves on config.DASHBOARD_PORT (default 3250)
4. optimizer.py is a SINGLE FILE that includes the HTTP server
5. DRY_RUN=True by default (safe)
6. Dashboard is served as a static HTML file (dashboard.html)

## onchainos CLI Commands Used
- `onchainos defi search --token USDC --product-group SINGLE_EARN` — scan yields
- `onchainos defi search --token USDC --product-group LENDING` — scan lending
- `onchainos defi positions --address <addr> --chains <chains>` — current positions
- `onchainos defi position-detail --address <addr> --chain <chain> --platform-id <id>` — position detail
- `onchainos defi detail --investment-id <id>` — product details (isInvestable, isSupportRedeem)
- `onchainos defi rate-chart --investment-id <id> --time-range WEEK` — APY history
- `onchainos defi redeem --id <id> --address <addr> --chain <chain> --ratio 1 --user-input '...'` — withdraw
- `onchainos defi prepare --investment-id <id>` — get deposit params
- `onchainos defi deposit --investment-id <id> --address <addr> --user-input '...'` — deposit
- `onchainos wallet status` — check login
- `onchainos wallet history --chain <chain> --limit 1` — check tx status

## Competitor Skills (for reference)
- wallet-tracker-mcap: 20KB SKILL.md, has wallet_tracker.py + risk_check.py + config.py + dashboard.html + state/ dir
- top-rank-tokens-sniper: 20KB SKILL.md, has ranking_sniper.py + config.py + dashboard.html + state/ dir
- Both have: paper/live modes, session risk controls, web dashboard on localhost, JSON persistence

## Code Standards
- Python 3.8+ compatible
- Type hints on public functions
- Docstrings on all functions
- Error handling with user-friendly messages
- JSON output for dashboard API endpoints
- Atomic file writes for state persistence
