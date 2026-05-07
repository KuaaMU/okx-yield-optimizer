# Risk Criteria for DeFi Yield Recommendations

Safety checks that MUST pass before recommending any protocol or migration.

## Pre-Flight Safety Checklist

Before recommending ANY protocol, verify ALL of the following:

| Check | Pass Condition | How to Verify |
|-------|---------------|---------------|
| TVL | ≥ $10M | `defi search` returns `tvl` field |
| Protocol Tier | Tier 1 or Tier 2 | Check `protocol-matrix.md` |
| Audited | Yes | Pre-approved list or manual check |
| Active | `isInvestable = true` | `defi detail` returns this field |
| Redeemable | `isSupportRedeem = true` | `defi detail` returns this field |
| No recent exploits | Clean record | Check protocol history |

## Token-Specific Risks

### Stablecoin De-peg Risk

| Token | Peg Mechanism | De-peg Risk | Notes |
|-------|--------------|-------------|-------|
| USDC | Fiat-backed, Circle | Low | Regulated, transparent reserves |
| USDT | Fiat-backed, Tether | Low-Med | Less transparent but widely used |
| DAI | Crypto-collateralized | Low-Med | Over-collateralized, MKR governance |
| FRAX | Hybrid (algo + collateral) | Medium | More complex mechanism |
| USDD | Algorithmic | High | Similar to failed UST mechanism |
| crvUSD | Crypto-collateralized | Low-Med | Curve ecosystem |

**Rule**: Only recommend USDC, USDT, and DAI for yield optimization. Others only if user explicitly requests.

### Wrapped/ Bridged Token Risk

Wrapped tokens (e.g., USDC.e, axlUSDC) carry additional bridge risk:
- Native USDC (Circle-issued) is always preferred
- Bridged USDC has smart contract risk from the bridge
- When both exist on a chain, always prefer native

## Protocol Risk Factors

### Smart Contract Risk

| Factor | Safe | Warning | Block |
|--------|------|---------|-------|
| Audit count | ≥ 2 audits | 1 audit | No audit |
| Time since deployment | > 1 year | 6-12 months | < 6 months |
| Bug bounty | Active, > $100K | Active, < $100K | No bounty |
| Upgrade mechanism | Timelock + multisig | Multisig only | EOA control |
| Open source | Fully open | Partially open | Closed source |

### Economic Risk

| Factor | Safe | Warning | Block |
|--------|------|---------|-------|
| TVL trend | Stable/growing | Slightly declining | Rapidly declining |
| Utilization rate | 70-90% | 90-95% | > 95% (funds locked) |
| Insurance available | Yes (Nexus, InsurAce) | Partial | None |
| Oracle dependency | Chainlink | Custom oracle | No oracle |

### Governance Risk

| Factor | Safe | Warning | Block |
|--------|------|---------|-------|
| Governance token | Active, decentralized | Active, centralized | No governance |
| Upgrade control | DAO vote + timelock | Multisig | Single admin |
| Emergency powers | Limited, time-locked | Moderate | Unlimited |

## Yield Anomaly Detection

### Red Flags in APY Data

| Signal | Detection | Action |
|--------|-----------|--------|
| APY > 50% sustained | `rate > 0.5` for > 7 days | Investigate source of yield |
| APY > 200% | `rate > 2.0` | Likely token emissions, warn |
| APY sudden spike | `rate` 3x+ vs 7-day average | Check `rate-chart` for trend |
| APY declining fast | 50%+ drop in 7 days | Warn user about trend |
| TVL declining with APY | TVL drop > 20% in 7 days | Potential bank run, warn |

### Rate Chart Analysis

Use `defi rate-chart --investment-id <id> --time-range WEEK` to check:

1. **Stability**: Consistent APY is better than volatile APY
2. **Trend**: Rising APY with stable TVL = good; rising APY with dropping TVL = risky
3. **Seasonality**: Some protocols have predictable APY cycles

## Rebalance-Specific Risks

### Slippage Risk

| Scenario | Risk | Mitigation |
|----------|------|------------|
| Same token, same chain | Minimal | Standard slippage (1%) |
| Same token, different chain | Bridge slippage | Use official bridges |
| Lending → Lending | No slippage | Direct calldata swap |

### Timing Risk

| Risk | Description | Mitigation |
|------|-------------|------------|
| Price impact | Large withdrawal affects pool price | Split large moves |
| Pending transactions | Withdrawal not confirmed before deposit | Wait for confirmation |
| Block reorg | Transaction reverted | Retry with higher gas |

### Operational Risk

| Risk | Description | Mitigation |
|------|-------------|------------|
| Wrong token address | Depositing to wrong contract | Double-check addresses |
| Insufficient gas | Transaction fails mid-way | Pre-check gas balance |
| Approval needed | Forgetting approve step | Handle approve → deposit flow |

## Emergency Procedures

### Protocol Exploit Detected

1. **STOP** all pending rebalance operations
2. Check if user has funds in affected protocol
3. If yes: immediately recommend withdrawal
4. If uncertain: recommend partial withdrawal (50%)
5. Monitor for official announcements

### User Reports Missing Funds

1. Check `wallet history` for recent transactions
2. Check `defi positions` to see if position still exists
3. Check transaction on block explorer
4. If confirmed lost: document and advise user to contact protocol support

## Compliance Notes

- This skill does NOT provide financial advice
- All recommendations are based on publicly available on-chain data
- Users are responsible for their own due diligence
- Past APY performance does not guarantee future yields
- DeFi protocols carry inherent smart contract risk
