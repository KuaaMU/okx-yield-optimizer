# Protocol Safety Matrix

Pre-approved protocols and risk assessment criteria for yield optimization recommendations.

## Pre-Approved Protocols (Tier 1)

These protocols are considered safe for recommendation without additional due diligence:

| Protocol | Chains | Audited | TVL | Risk Level | Notes |
|----------|--------|---------|-----|------------|-------|
| Aave V3 | Ethereum, Arbitrum, Base, Polygon, BSC, Avalanche | ✅ Multiple | $10B+ | Low | Industry standard, battle-tested |
| Morpho V1 | Ethereum | ✅ | $5B+ | Low | Optimized lending, growing fast |
| Compound V3 | Ethereum, Base, Arbitrum, Polygon | ✅ Multiple | $3B+ | Low | Pioneer lending protocol |
| Lido | Ethereum | ✅ | $15B+ | Low | Liquid staking, largest TVL |
| ether.fi | Ethereum | ✅ | $5B+ | Low-Med | Liquid restaking, EigenLayer |
| Pendle | Ethereum, Arbitrum, BSC | ✅ | $3B+ | Medium | Yield tokenization, more complex |

## Tier 2 Protocols (Use with Caution)

Recommend with explicit risk disclosure:

| Protocol | Risk Factors | When to Recommend |
|----------|-------------|-------------------|
| Kamino | Solana-only, newer | When user specifically wants Solana exposure |
| Spark | MakerDAO ecosystem | When user wants DAI-specific yield |
| Venus | BSC-focused | When user wants BSC exposure |
| Radiant | Cross-chain lending | When APY premium > 2% over Tier 1 |

## Blocked Protocols (Do NOT Recommend)

- Any protocol with TVL < $10M
- Any unaudited protocol
- Any protocol with known exploits in last 6 months
- Any protocol with anonymous team AND TVL < $100M

## Risk Assessment Criteria

### TVL Thresholds

| TVL Range | Risk Level | Action |
|-----------|------------|--------|
| $1B+ | Low | Safe to recommend |
| $100M - $1B | Low-Medium | Safe with note |
| $10M - $100M | Medium | Recommend with warning |
| $1M - $10M | High | Only if user explicitly accepts risk |
| < $1M | Very High | Do not recommend |

### APY Anomaly Detection

If APY seems too good to be true, check for:

| Signal | Threshold | Action |
|--------|-----------|--------|
| APY > 50% | Suspicious | Check for incentive/token emissions |
| APY > 200% | Very suspicious | Likely unsustainable, warn user |
| APY > 1000% | Almost certainly temporary | Do not recommend |
| APY sudden spike (>3x in 24h) | Abnormal | Check rate-chart for trend |

### Chain Risk Factors

| Chain | Gas Cost | Finality | Risk Notes |
|-------|----------|----------|------------|
| X Layer | $0 | ~3s | Zero gas = unlimited rebalancing, OKX ecosystem |
| Ethereum | $5-20 | ~15s | High gas limits rebalance frequency |
| Arbitrum | $0.10-0.50 | ~1s | Good for frequent rebalancing |
| Base | $0.05-0.20 | ~2s | Coinbase L2, growing ecosystem |
| BSC | $0.05-0.30 | ~3s | High volume, some centralization concerns |
| Solana | $0.01-0.05 | ~0.4s | Fast but different tooling |
| Polygon | $0.01-0.05 | ~2s | Low cost, established |

## Protocol Selection Logic

When multiple protocols offer similar APY:

1. **TVL tiebreaker**: Higher TVL = safer (more capital = more scrutiny)
2. **Chain preference**: X Layer > Arbitrum/Base > Ethereum > others (gas cost optimization)
3. **Protocol maturity**: Aave > Compound > Morpho > others (track record)
4. **Audit count**: More audits = better
5. **Insurance**: Check if protocol has insurance coverage (Nexus Mutual, etc.)
