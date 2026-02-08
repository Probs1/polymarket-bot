# Implement safe order execution logic.
# All orders must be limit buys.
# Never place market orders.

from __future__ import annotations

from typing import Any, Dict, Optional

from config.settings import PAPER_TRADING


def place_limit_buy(
    market_id: str,
    price: float,
    size: float,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Safely place a limit buy order.

    NOTE: Real order placement is intentionally disabled. This returns a
    simulated payload and includes TODOs for integration.
    """

    if not market_id:
        return {"ok": False, "reason": "missing_market_id"}

    if price <= 0 or size <= 0:
        return {"ok": False, "reason": "invalid_price_or_size"}

    if PAPER_TRADING:
        # Log simulated order instead of executing.
        return {
            "ok": True,
            "mode": "paper",
            "market_id": market_id,
            "price": price,
            "size": size,
            "metadata": metadata or {},
        }

    # TODO: Implement real order placement when API details are available.
    # IMPORTANT: Only limit buys are allowed. Never place market orders.
    return {"ok": False, "reason": "real_trading_disabled"}