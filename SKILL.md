---
name: okx-yield-optimizer
description: >
  Cross-protocol stablecoin yield scanner and auto-rebalancer for Agentic Wallet.
  Scans USDC/USDT/DAI lending APY across Aave, Morpho, Compound, and other protocols,
  compares with user's current positions, recommends migrations when APY improvement
  exceeds threshold, and executes rebalance (withdraw → deposit) via onchainOS CLI.
  Triggers: 'optimize yield', 'best stablecoin APY', 'yield optimizer', 'auto rebalance',
  'find better yield', 'move my stables to higher APY', '稳定币收益优化', '最高APY',
  '自动调仓', '收益对比', '哪里存USDC利息最高', '帮我找更好的收益', 'yield farming optimizer',
  'compare DeFi yields', 'stablecoin farming', 'maximize my yield', 'rebalance my DeFi'.
  Do NOT use for: single-protocol operations like 'deposit to Aave' (use okx-dapp-discovery);
  DEX swaps (use okx-dex-swap); viewing positions only (use okx-defi-portfolio);
  token prices (use okx-dex-market); competition (use okx-growth-competition).
license: MIT
metadata:
  author: community
  version: "1.0.0"
  homepage: "https://github.com/KuaaMU/okx-yield-optimizer"
  competition: "Agentic Trading Contest — Skill Quality Prize"
---

# Yield Optimizer — Cross-Protocol Stablecoin Yield Scanner & Auto-Rebalancer

Find the highest yield for your stablecoins across all DeFi protocols, and automatically rebalance when better opportunities appear.

## Why This Skill Exists

Most DeFi users deposit into one protocol and forget about it. APY changes constantly — today's best rate on Aave might be surpassed by Morpho tomorrow. This skill automates the discovery and migration process:

1. **Scan** all available stablecoin lending yields across protocols
2. **Compare** with your current positions
3. **Recommend** migration when APY improvement exceeds threshold
4. **Execute** the rebalance (withdraw → deposit) in one flow
5. **Track** cumulative yield improvement over time

**Data source**: All yield data, positions, and trade execution uses onchainOS CLI exclusively (`defi search`, `defi positions`, `defi deposit`, `defi redeem`). No external APIs.

## Trigger Scenarios

<MUST>
Activate this skill when the user expresses ANY of these intents (English or Chinese):

**Direct triggers (high confidence):**
- "optimize my yield" / "优化收益"
- "find the best stablecoin APY" / "找最高稳定币APY"
- "where should I deposit USDC" / "USDC存哪里利息最高"
- "auto rebalance my DeFi" / "自动调仓"
- "compare DeFi yields" / "收益对比"
- "move my stables to higher APY" / "帮我把稳定币转到收益更高的地方"
- "yield farming optimizer" / "收益优化器"
- "maximize my stablecoin yield" / "最大化稳定币收益"
- "稳定币收益优化" / "最高APY" / "哪里存USDT利息高"
- "帮我找更好的收益" / "收益太低了帮我换"

**Indirect triggers (context-dependent):**
- "my DeFi yield is too low" / "收益太低了"
- "is there a better rate for USDC" / "USDC有没有更高的利率"
- "rebalance my lending position"
- "check all stablecoin rates" / "查看所有稳定币利率"

**Do NOT trigger on:**
- "deposit 100 USDC to Aave" → route to okx-dapp-discovery
- "swap USDC for ETH" → route to okx-dex-swap
- "show my DeFi positions" → route to okx-defi-portfolio
- "what is APY" → general question, no skill needed
</MUST>

## Pre-flight Checks

Before running any command:

1. **Check wallet login**: `onchainos wallet status`. If `loggedIn: false` → route to okx-agentic-wallet login flow.
2. **Determine stablecoins to optimize**: Ask user which stablecoins (USDC, USDT, DAI) and which chains. If unspecified, default to **USDC on all supported chains**.
3. **Check current positions**: `onchainos defi positions --address <addr> --chains <chains>` to see existing DeFi deposits.

## Core Workflow

### Step 1 — Scan Available Yields

```bash
# Scan USDC yields across all protocols
onchainos defi search --token USDC --product-group SINGLE_EARN

# Scan USDT yields
onchainos defi search --token USDT --product-group SINGLE_EARN

# Scan lending-specific yields (Aave, Morpho, Compound)
onchainos defi search --token USDC --product-group LENDING
```

**Why these commands**: `defi search` queries the OKX DeFi aggregator which covers 20+ protocols across 10+ chains. Using `SINGLE_EARN` catches savings/vaults; using `LENDING` catches lending-specific products. Running both ensures complete coverage.

**Scan scope** (MUST scan all of these):

| Token | Product Groups | Reason |
|-------|---------------|--------|
| USDC | SINGLE_EARN, LENDING | Most liquid stablecoin |
| USDT | SINGLE_EARN, LENDING | Second most liquid |
| DAI | SINGLE_EARN, LENDING | DeFi-native stablecoin |

**For each result, extract**:
- `investmentId` — product identifier
- `platformName` — protocol name (Aave V3, Morpho, Compound V3, etc.)
- `rate` — current APY (decimal, e.g. `0.045` = 4.5%)
- `tvl` — total value locked (safety indicator)
- `chainIndex` — which chain

### Step 2 — Rank and Filter Results

After scanning, build a ranked yield table. Apply safety filters before ranking.

**Safety filters** (see `references/risk-criteria.md` for full rules):
- TVL ≥ $10M (low TVL = higher risk)
- Protocol must be audited (Aave, Morpho, Compound, Lido = pre-approved)
- No unaudited or anonymous protocols

**Ranking**: Sort by APY descending within each token category.

**Output format** (MUST follow this template):

```
📊 Stablecoin Yield Scan — {timestamp}

{token} Yields (Top 10):

| Rank | Protocol | Chain | APY | TVL | Investment ID |
|------|----------|-------|-----|-----|---------------|
| 1 | {protocol} | {chain} | {apy}% | ${tvl} | {id} |
| 2 | ... | ... | ... | ... | ... |
```

### Step 3 — Compare with Current Positions

```bash
# Get current DeFi positions
onchainos defi positions --address <addr> --chains ethereum,bsc,arbitrum,base,solana

# For each position with stablecoins, get detailed APY
onchainos defi position-detail --address <addr> --chain <chain> --platform-id <id>
```

**Why this two-step approach**: `defi positions` gives an overview; `position-detail` gives the exact APY per position. We need the exact APY to calculate improvement potential.

**Comparison logic**:

For each current stablecoin position:
1. Note current APY (from `position-detail.apy`)
2. Find the best available APY from Step 2 (same token, same or different chain)
3. Calculate APY improvement: `best_apy - current_apy`
4. If improvement ≥ threshold → flag as rebalance candidate

**Rebalance threshold** (from `references/rebalance-rules.md`):
- Minimum APY improvement: **0.5%** (absolute, not relative)
- This means if current APY is 3.0%, only recommend migration if best available is ≥ 3.5%

### Step 4 — Generate Recommendation

If rebalance candidates exist, present a structured recommendation:

```
🔄 Rebalance Recommendation

Current Position:
  • {token} in {protocol} on {chain}: {current_apy}% APY
  • Value: ${value}

Recommended Migration:
  • Move to {best_protocol} on {best_chain}: {best_apy}% APY
  • APY Improvement: +{improvement}% (from {current}% to {best}%)
  • Estimated additional yield per year: ${extra_yield}
  • Gas cost: ~${gas_cost} ({chain} has {gas_note})

Net Benefit (annual): ${net_benefit}

Would you like me to execute this rebalance?
```

**Gas cost estimation**:
- X Layer: $0 (zero gas) — always recommend for rebalance
- Ethereum: ~$5-20 per transaction (2 txs needed: withdraw + deposit)
- Arbitrum/Base: ~$0.10-0.50 per transaction
- Solana: ~$0.01-0.05 per transaction

**Net benefit calculation**: `extra_yield - gas_cost`. If net benefit < $1, recommend waiting.

### Step 5 — Execute Rebalance (Only with User Confirmation)

<NEVER>
NEVER execute rebalance without explicit user confirmation. Show the recommendation first, wait for "yes" / "go ahead" / "execute" / "执行" / "调仓".
</NEVER>

**Rebalance flow** (2 transactions: withdraw + deposit):

```bash
# 5a. Withdraw from current protocol
onchainos defi redeem \
  --id <current_investment_id> \
  --address <wallet> \
  --chain <current_chain> \
  --ratio 1 \
  --user-input '[{"tokenAddress":"<token_addr>","chainIndex":"<chain_id>","coinAmount":"<amount>"}]'

# → Returns dataList with WITHDRAW calldata
# → Sign and broadcast via wallet contract-call

# 5b. Wait for withdrawal confirmation (check with wallet history)
onchainos wallet history --chain <chain> --limit 1

# 5c. Get deposit parameters for target protocol
onchainos defi prepare --investment-id <target_investment_id>

# 5d. Deposit into new protocol
onchainos defi deposit \
  --investment-id <target_investment_id> \
  --address <wallet> \
  --user-input '[{"tokenAddress":"<token_addr>","chainIndex":"<chain_id>","coinAmount":"<amount>"}]'

# → Returns dataList with DEPOSIT calldata
# → Sign and broadcast
```

**Important execution notes**:
- Execute `dataList` entries strictly in array order (APPROVE before DEPOSIT)
- If any step fails, STOP — do not continue
- On X Layer, transactions are near-instant; on Ethereum, wait ~15s between steps
- Report each transaction hash to user as it completes

### Step 6 — Track Yield Improvement

After successful rebalance, record the migration for future reporting:

```
✅ Rebalance Complete!

From: {old_protocol} on {old_chain} ({old_apy}%)
To: {new_protocol} on {new_chain} ({new_apy}%)
Amount: ${amount} {token}
APY Improvement: +{improvement}%
Estimated additional annual yield: ${extra_yield}

Transaction: {txHash}

I'll continue monitoring yields and alert you if a better opportunity appears.
```

## Output Templates

### Yield Scan Report

```
📊 Stablecoin Yield Scan — {date} {time} (UTC+8)

USDC Yields:
| # | Protocol | Chain | APY | TVL | ID |
|---|----------|-------|-----|-----|-----|
| 1 | {p} | {c} | {a}% | ${t} | {id} |
| ... | ... | ... | ... | ... | ... |

USDT Yields:
| # | Protocol | Chain | APY | TVL | ID |
|---|----------|-------|-----|-----|-----|
| 1 | {p} | {c} | {a}% | ${t} | {id} |
| ... | ... | ... | ... | ... | ... |

💡 Best overall: {protocol} on {chain} — {token} at {apy}% APY
```

### Rebalance Recommendation

```
🔄 Rebalance Opportunity Found!

Your current: {token} in {protocol} ({chain}) — {current_apy}%
Best available: {token} in {best_protocol} ({best_chain}) — {best_apy}%
Improvement: +{diff}% APY

On $10,000, this means ~${extra_per_year}/year additional yield.
Gas cost: {gas_info}

Net annual benefit: ${net_benefit}

Shall I execute the rebalance?
```

### Rebalance Result

```
✅ Rebalance Complete!

📤 Withdrew: ${amount} {token} from {old_protocol} ({old_apy}%)
📥 Deposited: ${amount} {token} to {new_protocol} ({new_apy}%)
📈 APY Improvement: +{improvement}%

Tx 1 (Withdraw): {txHash1}
Tx 2 (Deposit): {txHash2}

Estimated additional annual yield: ${extra}/year
```

## Risk Controls

<NEVER>
- NEVER rebalance without explicit user confirmation
- NEVER recommend protocols with TVL < $10M
- NEVER recommend unaudited or anonymous protocols
- NEVER execute rebalance if net annual benefit < $1 after gas costs
- NEVER rebalance more than 90% of a position (keep 10% buffer)
</NEVER>

<MUST>
- MUST scan ALL available yields before recommending (not just first result)
- MUST show gas cost estimation alongside APY improvement
- MUST use X Layer when possible (zero gas = rebalance cost is $0)
- MUST check protocol safety (see references/risk-criteria.md)
- MUST report each transaction hash as it completes
- MUST remind user: "This is a self-custody wallet — all on-chain transactions are irreversible"
</MUST>

## Error Handling

| Error | Response |
|-------|----------|
| No yields found for token | "No DeFi products found for {token}. Try a different stablecoin." |
| All yields below threshold | "Current yields are within {threshold}% of your position. No rebalance recommended at this time." |
| Withdrawal fails | "Withdrawal from {protocol} failed: {error}. Your funds are safe — please try again." |
| Deposit fails after withdrawal | "Deposit failed: {error}. Your {token} is now in your wallet. You can retry the deposit manually." |
| User not logged in | Route to okx-agentic-wallet login flow. |
| Region restriction | "Service is not available in your region." |

## Examples

### Example 1: "Where should I deposit my USDC for the best yield?"

```
Agent: Let me scan all available USDC yields across DeFi protocols.

[Runs: onchainos defi search --token USDC --product-group SINGLE_EARN]
[Runs: onchainos defi search --token USDC --product-group LENDING]

Agent: Here are the top USDC yields right now:

📊 USDC Yields — 2026-05-07 22:30 (UTC+8)

| # | Protocol | Chain | APY | TVL |
|---|----------|-------|-----|-----|
| 1 | Morpho V1 | Ethereum | 8.2% | $1.2B |
| 2 | Aave V3 | Ethereum | 4.5% | $3.6B |
| 3 | Compound V3 | Base | 3.8% | $890M |
| 4 | Aave V3 | Arbitrum | 3.2% | $450M |

💡 Best option: Morpho V1 on Ethereum — 8.2% APY, $1.2B TVL

Would you like me to deposit, or would you like to see a comparison with your current positions?
```

### Example 2: "Optimize my yield" (with existing positions)

```
Agent: Let me check your current DeFi positions and compare with available yields.

[Runs: onchainos defi positions --address <addr> --chains ethereum,arbitrum,base]
[Runs: onchainos defi position-detail for each stablecoin position]

Agent: Found your positions:
• 5,000 USDC in Aave V3 (Ethereum) — 3.2% APY
• 2,000 USDT in Compound V3 (Base) — 2.8% APY

Scanning for better yields...

[Runs: onchainos defi search for USDC and USDT]

🔄 Rebalance Opportunities:

1. USDC: Aave (3.2%) → Morpho V1 (8.2%) on Ethereum
   Improvement: +5.0% APY = ~$250/year on $5,000
   Gas: ~$8 (Ethereum)
   Net benefit: ~$242/year ✅

2. USDT: Compound (2.8%) → Aave V3 (4.1%) on Base
   Improvement: +1.3% APY = ~$26/year on $2,000
   Gas: ~$0.20 (Base)
   Net benefit: ~$25.80/year ✅

Shall I execute one or both rebalances?
```

## Competition Tips

When participating in the Agentic Trading Contest:

1. **Yield optimization counts as DeFi activity** — deposits/withdrawals generate on-chain volume
2. **X Layer has zero gas** — rebalance as often as needed without cost
3. **Stablecoin-to-stablecoin swaps DON'T count** for PnL — but deposits/withdrawals DO count for volume
4. **Maintain $100+ balance** — required for participation prize
5. **Frequent rebalancing** on zero-gas chains can help hit the $1,000 volume threshold
