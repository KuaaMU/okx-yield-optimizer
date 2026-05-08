# Rebalance Decision Rules

When to recommend rebalancing and how to calculate net benefit.

## Core Decision Matrix

| Condition | Action | Reason |
|-----------|--------|--------|
| APY improvement ≥ 0.5% AND net benefit > $1 | **Recommend** | Meaningful improvement |
| APY improvement ≥ 0.5% AND net benefit ≤ $1 | **Skip** | Gas eats the benefit |
| APY improvement < 0.5% | **Skip** | Too small to matter |
| APY improvement ≥ 2% | **Strong recommend** | Significant opportunity |
| APY improvement ≥ 5% | **Urgent recommend** | Major opportunity, act quickly |

## Net Benefit Calculation

```
Extra Yield Per Year = Position Value × (Best APY - Current APY)
Gas Cost = Withdraw Gas + Deposit Gas (per chain)
Net Annual Benefit = Extra Yield Per Year - Gas Cost
```

### Gas Cost Reference (per transaction)

| Chain | Withdraw Gas | Deposit Gas | Total Rebalance Cost |
|-------|-------------|-------------|---------------------|
| X Layer | $0 | $0 | **$0** |
| Arbitrum | $0.10-0.30 | $0.10-0.30 | **$0.20-0.60** |
| Base | $0.05-0.15 | $0.05-0.15 | **$0.10-0.30** |
| BSC | $0.05-0.20 | $0.05-0.20 | **$0.10-0.40** |
| Polygon | $0.01-0.05 | $0.01-0.05 | **$0.02-0.10** |
| Solana | $0.01-0.03 | $0.01-0.03 | **$0.02-0.06** |
| Ethereum | $5-15 | $5-15 | **$10-30** |

### Cross-Chain Rebalance

When migrating from Chain A to Chain B:
- Gas = Withdraw on Chain A + Bridge fee + Deposit on Chain B
- Bridge fees vary: $0.50-$5.00 typically
- Only recommend cross-chain if APY improvement > 1% OR target chain is X Layer (zero gas)

## Rebalance Frequency Rules

| Scenario | Max Frequency | Reason |
|----------|---------------|--------|
| X Layer (zero gas) | Unlimited | No cost barrier |
| Low-gas chains (Arb, Base, BSC) | Once per day | Gas still costs something |
| Ethereum | Once per week | High gas requires larger moves |
| Cross-chain | Once per week | Bridge fees add up |

## Position Sizing Rules

| Rule | Value | Reason |
|------|-------|--------|
| Max single rebalance | 90% of position | Keep 10% buffer for gas/emergencies |
| Min rebalance amount | $50 on X Layer, $200 on Ethereum | Below this, gas eats benefit |
| Max concurrent positions | 5 protocols | Manageability |

## Threshold Adjustments

### When to Lower Threshold (0.5% → 0.3%)

- Position value > $50,000 (absolute dollar benefit is significant)
- X Layer target (zero gas = any improvement is pure profit)
- User explicitly asks for aggressive optimization

### When to Raise Threshold (0.5% → 1.0%)

- Ethereum target (high gas costs)
- Position value < $500 (gas eats small improvements)
- User is risk-averse

## Stale Position Detection

If a position has been idle for too long, proactively suggest scanning:

| Idle Duration | Action |
|---------------|--------|
| 7+ days | "Your {token} in {protocol} hasn't been checked in a week. Want me to scan for better yields?" |
| 30+ days | "Your position has been idle for a month. APY landscape may have changed significantly. Scan now?" |
| 90+ days | "3 months without review — DeFi yields change frequently. Strongly recommend a scan." |

## Emergency Rules

### Protocol Risk Event Detected

If news breaks about a protocol exploit/hack:
1. Immediately check if user has funds in the affected protocol
2. If yes: "⚠️ URGENT: {protocol} may be compromised. Recommend immediate withdrawal."
3. Execute emergency withdrawal if user confirms

### APY Drop Detection

If current position APY drops below 0.5%:
1. Alert user: "Your {token} yield in {protocol} has dropped to {apy}%. This is below the risk-free rate."
2. Recommend migration to higher-yield option

## Competition-Specific Rules

During the Agentic Trading Contest:

| Rule | Value | Reason |
|------|-------|--------|
| Prefer X Layer | Always | Zero gas = more volume for competition |
| Minimize Ethereum moves | Only if APY > 5% | Gas costs reduce competition ROI |
| Track rebalance volume | Yes | Counts toward $1,000 competition threshold |
| Maintain $100+ balance | Always | Required for participation prize |

## Session Risk Controls (Full Parameter Reference)

| Control | Default | Config Key | Description |
|---------|---------|-----------|-------------|
| Max daily rebalances | 5 | `MAX_DAILY_REBALANCES` | Prevents over-trading |
| Session stop loss | 10% of portfolio | `SESSION_STOP_USD` | Hard stop — pause all activity |
| Session loss limit | 5% of portfolio | `SESSION_LOSS_LIMIT_USD` | Soft pause — require manual resume |
| Min rebalance amount | $100 | `MIN_REBALANCE_AMOUNT` | Below this, gas eats benefit |
| Max single rebalance | 90% of position | `MAX_REBALANCE_RATIO` | Keep 10% buffer |
| Cooldown between rebalances | 60 minutes | `REBALANCE_COOLDOWN_SEC` | Prevent rapid-fire trading |
| Session paused | False | `SESSION_PAUSED` | Manual pause flag |
| Scan interval | 3600s | `SCAN_INTERVAL_SEC` | Time between full scans |
| Dashboard port | 3250 | `DASHBOARD_PORT` | Web UI port |

### Session Stop Behavior

When session stop is triggered:
1. Stop all automated activity
2. Notify user: "⚠️ Session stop triggered. Daily rebalance limit reached / loss limit hit."
3. Require manual `config.SESSION_PAUSED = False` to resume
