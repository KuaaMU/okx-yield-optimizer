---
name: okx-yield-optimizer
description: >
  Cross-protocol stablecoin yield scanner and auto-rebalancer for Agentic Wallet.
  Scans USDC/USDT/DAI lending APY across Aave, Morpho, Compound, and other protocols,
  compares with user's current positions, recommends migrations when APY improvement
  exceeds threshold, and executes rebalance (withdraw → deposit) via onchainOS CLI.
  Runtime file: optimizer.py (includes Web Dashboard http://localhost:3250)
  Config file: config.py (hot-reload)
  Triggers: 'optimize yield', 'best stablecoin APY', 'yield optimizer', 'auto rebalance',
  'find better yield', 'move my stables to higher APY', '稳定币收益优化', '最高APY',
  '自动调仓', '收益对比', '哪里存USDC利息最高', '帮我找更好的收益', 'yield farming optimizer',
  'compare DeFi yields', 'stablecoin farming', 'maximize my yield', 'rebalance my DeFi'.
  Do NOT use for: single-protocol operations like 'deposit to Aave' (use okx-dapp-discovery);
  DEX swaps (use okx-dex-swap); viewing positions only (use okx-defi-portfolio);
  token prices (use okx-dex-market); competition (use okx-growth-competition).
version: "1.1.0"
updated: 2026-05-07
---

# Yield Optimizer v1.1 — Cross-Protocol Stablecoin Yield Scanner & Auto-Rebalancer

> This is a real DeFi optimization tool. Transactions are irreversible. It is recommended to test in Scan-Only Mode first.

---

## Disclaimer

**This strategy skill, parameter configuration, and all related documentation are provided solely for educational research and technical reference purposes. They do not constitute any form of investment advice, trading guidance, or financial recommendation.**

1. **High Risk Warning**: DeFi protocols carry smart contract risk. Funds may be lost due to exploits, bugs, or economic attacks. You may lose all deposited capital.
2. **APY Is Not Guaranteed**: Yield rates change constantly. Displayed APYs are snapshots and do not guarantee future returns. Rates may drop to zero or become negative.
3. **On-Chain Transactions Are Irreversible**: Once a rebalance transaction is confirmed on-chain, it cannot be undone. Double-check all parameters before execution.
4. **Protocol Risk**: Even audited protocols (Aave, Morpho, Compound) can be exploited. Audits reduce but do not eliminate risk.
5. **No Profit Guarantee**: Past APY performance does not guarantee future yields. Market conditions, protocol changes, and macro factors all affect returns.
6. **Third-Party Dependency**: This skill depends on onchainos CLI and OKX API. Their availability and accuracy are beyond the skill author's control.
7. **Regulatory Risk**: DeFi participation may be restricted in certain jurisdictions. Users must verify local compliance.
8. **Assumption of Responsibility**: All rebalance decisions and their consequences are the sole responsibility of the user.

**Recommendation**: For first-time use, run in Scan-Only Mode (`DRY_RUN = True`). Verify the yield data and recommendations before switching to Execute Mode.

---

## File Structure

```
okx-yield-optimizer/
├── SKILL.md                  ← This file (strategy documentation)
├── config.py                 ← All adjustable parameters (modify only here, hot-reload)
├── optimizer.py              ← Main scanner + rebalancer program
├── dashboard.html            ← Web Dashboard UI (yield monitor)
├── references/
│   ├── protocol-matrix.md    ← Protocol safety tiers & risk assessment
│   ├── rebalance-rules.md    ← Decision thresholds & gas optimization
│   └── risk-criteria.md      ← Safety checks & emergency procedures
├── scripts/
│   └── apy_scanner.py        ← Standalone APY scanner (CLI tool)
└── README.md
```

---

## Prerequisites

### 1. Install onchainos CLI (>= 3.1.2)

```bash
onchainos --version
# If not installed: see README.md for installation instructions
```

### 2. Log in to Agentic Wallet (TEE Signing)

```bash
onchainos wallet login <your-email>
onchainos wallet status
# → loggedIn: true
```

> Agentic Wallet uses TEE secure enclave signing. Private keys never leave the secure enclave.

### 3. No pip install Required

This skill only depends on Python standard library + onchainos CLI. No third-party packages needed.

---

## AI Agent Startup Interaction Protocol

> **When a user requests yield optimization, the AI Agent MUST follow this procedure. Do not skip directly to execution.**

### Phase 1: Present Strategy Overview

Show the user:

```
📈 Yield Optimizer v1.1 — Cross-Protocol Stablecoin Yield Scanner

Scans USDC/USDT/DAI lending APY across Aave, Morpho, Compound, and 20+ protocols.
Compares with your current DeFi positions and recommends rebalancing when APY improvement exceeds threshold.

🧪 Current: Scan-Only Mode — no transactions executed, just analysis

⚠️ Risk Notice: DeFi protocols carry smart contract risk. APYs change constantly. Past performance ≠ future results.

Default parameters (adjustable in config.py):
  Target tokens:    USDC, USDT, DAI
  Scan chains:      All supported (Ethereum, Arbitrum, Base, X Layer, BSC, Polygon, Solana)
  Min APY diff:     0.5% (absolute)
  Min net benefit:  $1.00/year (after gas)
  Max gas budget:   $50 per rebalance
  Scan interval:    60 minutes
  Protocol tier:    Tier 1 only (Aave, Morpho, Compound, Lido)
```

### Phase 2: User Profiling (Mandatory)

Ask these questions **one at a time**, weaving into conversation:

| # | Question | Determines | Default |
|---|----------|-----------|---------|
| Q1 | "Which stablecoins do you want to optimize?" | `TARGET_TOKENS` | USDC |
| Q2 | "Which chains do you prefer?" | `TARGET_CHAINS` | All (with X Layer preference) |
| Q3 | "What's your risk tolerance?" | `MIN_TVL`, `PROTOCOL_TIER` | Conservative |
| Q4 | "How much are you optimizing?" | `MIN_REBALANCE_AMOUNT` | Auto-detect from positions |

**Risk Preference Mapping:**

| Preference | MIN_TVL | PROTOCOL_TIER | MIN_APY_DIFF | MAX_GAS_BUDGET |
|------------|---------|---------------|-------------|----------------|
| 🛡️ Conservative | $100M | Tier 1 only | 1.0% | $20 |
| ⚖️ Default | $10M | Tier 1 + 2 | 0.5% | $50 |
| 🔥 Aggressive | $1M | All audited | 0.3% | $100 |

→ AI Agent writes these values to `config.py` after user confirms.

### Phase 3: Mode Selection

Present options:

```
Choose operating mode:

A. 🔍 Scan-Only Mode (recommended default)
   → Scan yields, compare positions, show recommendations
   → No transactions executed
   → Safe for first-time use

B. 🔄 Auto-Rebalance Mode
   → Scan + recommend + execute with your confirmation
   → Each rebalance requires your explicit approval
   → Uses real funds

C. ⚡ Full Auto Mode
   → Scan + execute automatically when threshold met
   → No per-rebalance confirmation needed
   → Session loss limits still active
```

**Option A** → Proceed to scan.

**Option B** → Confirm with user:
- "Auto-Rebalance will execute real transactions. Each one requires your approval. Continue?"
- If confirmed, set `DRY_RUN = False`, `AUTO_EXECUTE = False` (requires user confirmation per rebalance)

**Option C** → Double-confirm:
- "⚠️ Full Auto Mode will execute rebalances without per-transaction confirmation. Session limits are active, but losses are irreversible. Confirm?"
- Ask for total budget (USDC amount, range $100-$100,000)
- Auto-calculate: `SESSION_STOP_USD = budget × 0.10`, `SESSION_LOSS_LIMIT_USD = budget × 0.05`
- Show calculated config and confirm
- Set `DRY_RUN = False`, `AUTO_EXECUTE = True`

### Phase 4: Launch

1. Write user preferences to `config.py`
2. Check prerequisites: `onchainos --version`, `onchainos wallet status`
3. Run initial scan: `python3 optimizer.py --scan-once`
4. Show results with recommendations
5. If Execute mode: "Would you like me to execute the top recommendation?"

**Special Cases:**
- User says "just run it" / "直接跑" → Launch with defaults (Scan-Only Mode), show Phase 1 overview first
- Returning user → Remind of previous config, ask whether to reuse
- User has no DeFi positions → "You don't have any stablecoin DeFi positions yet. Want me to find the best current yield for deposit?"

---

## Quick Start

```bash
# 1. Confirm onchainos is logged in
onchainos wallet status

# 2. Run single scan (safe, no execution)
python3 optimizer.py --scan-once

# 3. Start continuous monitoring
python3 optimizer.py

# 4. Open Dashboard
open http://localhost:3250

# 5. Stop
pkill -f optimizer.py
```

> First launch defaults to `DRY_RUN = True` (Scan-Only). Change in `config.py` to enable execution.

---

## Core Workflow

### Step 1 — Scan Available Yields

```bash
# Scan USDC yields across all protocols
onchainos defi search --token USDC --product-group SINGLE_EARN
onchainos defi search --token USDC --product-group LENDING

# Repeat for USDT and DAI per config.TARGET_TOKENS
```

**Why both SINGLE_EARN and LENDING**: SINGLE_EARN catches savings/vaults; LENDING catches lending-specific products. Running both ensures complete coverage.

**For each result, extract**: `investmentId`, `platformName`, `rate` (APY), `tvl`, `chainIndex`

**Fallback**: If `defi search` fails, try `onchainos defi list --page-num 1` for top yields without filters.

### Step 2 — Rank and Filter

Apply safety filters (see `references/risk-criteria.md`):
- TVL ≥ `config.MIN_TVL` (default $10M)
- Protocol in approved tier list
- `isInvestable = true` (from `defi detail`)
- No anomaly flags (APY > 200% = suspicious)

Sort by APY descending within each token category.

### Step 3 — Compare with Current Positions

```bash
onchainos defi positions --address <addr> --chains <chains>
onchainos defi position-detail --address <addr> --chain <chain> --platform-id <id>
```

For each current stablecoin position:
1. Note current APY from `position-detail.apy`
2. Find best available APY from Step 2 (same token)
3. Calculate: `apy_improvement = best_apy - current_apy`
4. Calculate: `extra_yield_usd = position_value × (apy_improvement / 100)`
5. Estimate gas cost per chain (see `references/rebalance-rules.md`)
6. Calculate: `net_benefit = extra_yield_usd - gas_cost`

### Step 4 — Generate Recommendation

Only recommend if ALL conditions met:
- `apy_improvement >= config.MIN_APY_DIFF` (default 0.5%)
- `net_benefit >= config.MIN_NET_BENEFIT` (default $1.00)
- Target protocol passes safety checks
- No pending transactions in wallet

### Step 5 — Execute Rebalance (Execute Mode Only)

<NEVER>
NEVER execute without user confirmation (unless Full Auto Mode with explicit user opt-in).
NEVER execute if `DRY_RUN = True`.
NEVER execute if session loss limit is reached.
NEVER execute more than `config.MAX_DAILY_REBALANCES` per day (default 5).
</NEVER>

**Rebalance flow** (2 transactions):

```bash
# 5a. Withdraw from current protocol
onchainos defi redeem --id <current_id> --address <wallet> --chain <chain> --ratio 1 \
  --user-input '[{"tokenAddress":"<addr>","chainIndex":"<id>","coinAmount":"<amount>"}]'

# 5b. Wait for confirmation
onchainos wallet history --chain <chain> --limit 1

# 5c. Get deposit parameters
onchainos defi prepare --investment-id <target_id>

# 5d. Deposit into new protocol
onchainos defi deposit --investment-id <target_id> --address <wallet> \
  --user-input '[{"tokenAddress":"<addr>","chainIndex":"<id>","coinAmount":"<amount>"}]'
```

Execute `dataList` entries strictly in order. If any step fails, STOP.

### Step 6 — Track and Report

Record migration in `optimizer_log.json`:
- Timestamp, old protocol/APY, new protocol/APY, amount, APY improvement
- Transaction hashes for both steps
- Estimated annual yield improvement

---

## Session Risk Control

| Control | Default | Config Key | Description |
|---------|---------|-----------|-------------|
| Max daily rebalances | 5 | `MAX_DAILY_REBALANCES` | Prevents over-trading |
| Session stop loss | 10% of portfolio | `SESSION_STOP_USD` | Hard stop — pause all activity |
| Session loss limit | 5% of portfolio | `SESSION_LOSS_LIMIT_USD` | Soft pause — require manual resume |
| Min rebalance amount | $100 | `MIN_REBALANCE_AMOUNT` | Below this, gas eats benefit |
| Max single rebalance | 90% of position | `MAX_REBALANCE_RATIO` | Keep 10% buffer |
| Cooldown between rebalances | 60 minutes | `REBALANCE_COOLDOWN_SEC` | Prevent rapid-fire trading |

**When session stop is triggered:**
1. Stop all automated activity
2. Notify user: "⚠️ Session stop triggered. Daily rebalance limit reached / loss limit hit."
3. Require manual `config.SESSION_PAUSED = False` to resume

---

## Parameter Tuning

**All adjustable parameters are in `config.py`** — no need to modify `optimizer.py`.

| Need | Modify in `config.py` |
|------|----------------------|
| Pause/Resume | `SESSION_PAUSED = True/False` |
| Scan-Only/Execute mode | `DRY_RUN = True/False` |
| Target stablecoins | `TARGET_TOKENS = ["USDC", "USDT", "DAI"]` |
| Target chains | `TARGET_CHAINS = ["ethereum", "arbitrum", "base", "xlayer"]` |
| Min APY improvement | `MIN_APY_DIFF = 0.5` (percent) |
| Min net benefit | `MIN_NET_BENEFIT = 1.0` (USD/year) |
| Protocol safety tier | `PROTOCOL_TIER = 1` (1=Tier1 only, 2=Tier1+2, 3=All audited) |
| Min TVL threshold | `MIN_TVL = 10_000_000` (USD) |
| Max daily rebalances | `MAX_DAILY_REBALANCES = 5` |
| Scan interval | `SCAN_INTERVAL_SEC = 3600` (1 hour) |
| Dashboard port | `DASHBOARD_PORT = 3250` |
| Auto-execute | `AUTO_EXECUTE = False` (requires Full Auto Mode) |

Changes take effect via hot-reload — no restart needed.

---

## Output Templates

### Yield Scan Report

```
📊 Stablecoin Yield Scan — {date} {time} (UTC+8)
Mode: Scan-Only | Risk: {risk_level}

{token} Yields (Top {n}):
| # | Protocol | Chain | APY | TVL | Safety |
|---|----------|-------|-----|-----|--------|
| 1 | {p} | {c} | {a}% | ${t} | ✅/⚠️ |
| 2 | ... | ... | ... | ... | ... |

Your Current Positions:
| Token | Protocol | Chain | APY | Value |
|-------|----------|-------|-----|-------|
| {t} | {p} | {c} | {a}% | ${v} |

🔄 Rebalance Opportunities:
| From | To | APY Diff | Extra/Year | Gas | Net | Recommended |
|------|----|----------|------------|-----|-----|-------------|
| {old} | {new} | +{d}% | ${e} | ${g} | ${n} | ✅/❌ |
```

### Rebalance Confirmation

```
🔄 Rebalance Ready to Execute

📤 Withdraw: ${amount} {token} from {protocol} ({chain}) — {old_apy}%
📥 Deposit: ${amount} {token} to {protocol} ({chain}) — {new_apy}%
📈 APY Improvement: +{improvement}%
💰 Estimated additional yield: ${extra}/year
⛽ Gas cost: ${gas} ({chain})

Net annual benefit: ${net_benefit}

Confirm rebalance? (yes/no)
```

### Rebalance Result

```
✅ Rebalance Complete!

📤 Withdrew: ${amount} from {old_protocol} ({old_apy}%)
📥 Deposited: ${amount} to {new_protocol} ({new_apy}%)
📈 APY Improvement: +{improvement}%

Tx 1 (Withdraw): {txHash1}
Tx 2 (Deposit): {txHash2}

Estimated additional annual yield: ${extra}/year
Dashboard: http://localhost:3250
```

---

## Error Handling

| Error | Response |
|-------|----------|
| No yields found | "No DeFi products found for {token}. Try a different stablecoin or chain." |
| All yields below threshold | "Current yields are within {threshold}% of your position. No rebalance recommended." |
| Withdrawal fails | "Withdrawal from {protocol} failed: {error}. Your funds are safe." |
| Deposit fails after withdrawal | "Deposit failed. Your {token} is in your wallet. Retry manually." |
| Session stop triggered | "⚠️ Session stopped. Daily limit or loss limit reached. Resume in config.py." |
| Protocol anomaly detected | "⚠️ {protocol} APY anomaly detected ({apy}%). Skipping for safety." |
| User not logged in | Route to okx-agentic-wallet login flow. |

---

## Competition Tips

1. **X Layer = zero gas** → Rebalance as often as needed, no cost
2. **DeFi deposits/withdrawals count** as on-chain activity for competition volume
3. **Maintain $100+ balance** for participation prize eligibility
4. **Frequent rebalancing** on zero-gas chains helps hit $1,000 volume threshold
5. **Only risk level ≤ 2 tokens** count for competition PnL
