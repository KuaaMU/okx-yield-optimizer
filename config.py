"""
Yield Optimizer — Configuration File

All adjustable parameters are here. Modify only this file — no need to touch optimizer.py.
Supports hot-reload: changes take effect on the next scan cycle without restart.

Usage:
    - Edit values below to customize behavior
    - optimizer.py reloads this file every SCAN_INTERVAL_SEC
    - Dashboard reads these values in real-time
"""

# ═══════════════════════════════════════════════════════════════
# MODE SETTINGS
# ═══════════════════════════════════════════════════════════════

# True = Scan-Only Mode (no transactions, just analysis)
# False = Execute Mode (transactions with user confirmation or auto)
DRY_RUN = True

# True = Auto-execute rebalances without per-transaction confirmation
# False = Require user confirmation for each rebalance
# Only effective when DRY_RUN = False
AUTO_EXECUTE = False

# True = Pause all activity (scan still runs, but no recommendations/execution)
SESSION_PAUSED = False

# ═══════════════════════════════════════════════════════════════
# TARGET SETTINGS
# ═══════════════════════════════════════════════════════════════

# Stablecoins to optimize (list of token symbols)
TARGET_TOKENS = ["USDC", "USDT", "DAI"]

# Chains to scan (list of chain names)
# Supported: ethereum, arbitrum, base, xlayer, bsc, polygon, solana, avalanche
TARGET_CHAINS = ["ethereum", "arbitrum", "base", "xlayer", "bsc", "polygon", "solana"]

# Preferred chain for new deposits (zero gas = always preferred)
PREFERRED_CHAIN = "xlayer"

# ═══════════════════════════════════════════════════════════════
# THRESHOLDS
# ═══════════════════════════════════════════════════════════════

# Minimum APY improvement (absolute, not relative) to recommend rebalance
# e.g., 0.5 means only recommend if best APY is at least 0.5% higher than current
MIN_APY_DIFF = 0.5  # percent

# Minimum net annual benefit (USD) after gas costs
# If net benefit < this value, skip the recommendation
MIN_NET_BENEFIT = 1.0  # USD/year

# Minimum position value (USD) to consider rebalancing
# Below this, gas costs eat the benefit
MIN_REBALANCE_AMOUNT = 100.0  # USD

# Maximum gas budget per rebalance (USD)
# If estimated gas > this, skip the rebalance
MAX_GAS_BUDGET = 50.0  # USD

# ═══════════════════════════════════════════════════════════════
# SAFETY SETTINGS
# ═══════════════════════════════════════════════════════════════

# Protocol safety tier filter
# 1 = Tier 1 only (Aave, Morpho, Compound, Lido — battle-tested)
# 2 = Tier 1 + Tier 2 (add Kamino, Spark, Venus — use with caution)
# 3 = All audited protocols (broader, more risk)
PROTOCOL_TIER = 1

# Minimum TVL (USD) for a protocol to be considered
MIN_TVL = 10_000_000  # $10M

# Maximum APY before flagging as suspicious
MAX_APY_SUSPICIOUS = 200.0  # percent

# Blocked protocol names (do not recommend under any circumstances)
BLOCKED_PROTOCOLS = []

# ═══════════════════════════════════════════════════════════════
# SESSION RISK CONTROL
# ═══════════════════════════════════════════════════════════════

# Maximum rebalances per day
MAX_DAILY_REBALANCES = 5

# Session stop loss (USD) — hard stop, pause all activity
# Set based on total portfolio value × 0.10
SESSION_STOP_USD = 1000.0

# Session loss limit (USD) — soft pause, require manual resume
# Set based on total portfolio value × 0.05
SESSION_LOSS_LIMIT_USD = 500.0

# Cooldown between rebalances (seconds)
# Prevents rapid-fire trading
REBALANCE_COOLDOWN_SEC = 3600  # 1 hour

# Maximum ratio of position to rebalance (keep buffer)
MAX_REBALANCE_RATIO = 0.90  # 90%

# ═══════════════════════════════════════════════════════════════
# GAS ESTIMATION (USD per transaction)
# ═══════════════════════════════════════════════════════════════

GAS_COST_PER_TX = {
    "xlayer": 0.0,       # Zero gas — always preferred
    "arbitrum": 0.20,
    "base": 0.10,
    "bsc": 0.15,
    "polygon": 0.03,
    "solana": 0.02,
    "ethereum": 10.0,     # High gas — only for large positions
    "avalanche": 0.10,
}

# ═══════════════════════════════════════════════════════════════
# SCAN SETTINGS
# ═══════════════════════════════════════════════════════════════

# Scan interval (seconds) for continuous monitoring mode
SCAN_INTERVAL_SEC = 3600  # 1 hour

# Number of top yields to show per token
TOP_N_YIELDS = 10

# Product groups to scan
PRODUCT_GROUPS = ["SINGLE_EARN", "LENDING"]

# ═══════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════

DASHBOARD_PORT = 3250
DASHBOARD_ENABLED = True

# ═══════════════════════════════════════════════════════════════
# LOGGING
# ═══════════════════════════════════════════════════════════════

# Log file for rebalance history
LOG_FILE = "optimizer_log.json"

# Verbose output
VERBOSE = True
