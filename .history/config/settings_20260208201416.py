# Define global settings such as polling intervals,
# minimum price thresholds, and API timeouts.

# Mode controls
PAPER_TRADING: bool = True

# Safety constraints
ONLY_SPORTS_MARKETS: bool = True
SKIP_RESOLVED_MARKETS: bool = True
REQUIRE_LIMIT_BUYS: bool = True

# Pricing constraints
MIN_BUY_PRICE: float = 0.995  # prefer very high certainty
MAX_BUY_PRICE: float = 0.999  # never assume certainty
MIN_LIQUIDITY_USD: float = 5.0

# Timing and network defaults
POLL_INTERVAL_SECONDS: int = 20
API_TIMEOUT_SECONDS: int = 8
MAX_RETRIES: int = 2
RETRY_BACKOFF_SECONDS: float = 1.0

# Logging
LOG_SKIPPED_TRADES: bool = True
LOG_EXECUTED_TRADES: bool = True
