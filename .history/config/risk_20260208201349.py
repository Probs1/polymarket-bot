# Implement risk management configuration.
# This should define max position size per market,
# max total unresolved exposure, and sizing logic.

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RiskLimits:
	"""Conservative risk limits in quote currency units."""

	max_position_per_market: float
	max_total_unresolved_exposure: float
	max_order_notional: float
	max_orders_per_market: int
	min_order_notional: float


# Default limits are intentionally small and conservative.
DEFAULT_RISK_LIMITS = RiskLimits(
	max_position_per_market=10.0,
	max_total_unresolved_exposure=50.0,
	max_order_notional=2.0,
	max_orders_per_market=1,
	min_order_notional=0.50,
)


def _clamp(value: float, low: float, high: float) -> float:
	return max(low, min(value, high))


def remaining_market_capacity(current_market_exposure: float, limits: RiskLimits = DEFAULT_RISK_LIMITS) -> float:
	"""Return remaining notional capacity for a specific market."""

	current = max(0.0, current_market_exposure)
	return max(0.0, limits.max_position_per_market - current)


def remaining_total_capacity(total_unresolved_exposure: float, limits: RiskLimits = DEFAULT_RISK_LIMITS) -> float:
	"""Return remaining notional capacity across all unresolved markets."""

	current = max(0.0, total_unresolved_exposure)
	return max(0.0, limits.max_total_unresolved_exposure - current)


def calculate_order_notional(
	desired_notional: float,
	current_market_exposure: float,
	total_unresolved_exposure: float,
	limits: RiskLimits = DEFAULT_RISK_LIMITS,
) -> float:
	"""Conservatively size an order based on limits.

	Returns 0.0 when any limit would be exceeded or inputs are invalid.
	"""

	if desired_notional <= 0:
		return 0.0

	market_cap = remaining_market_capacity(current_market_exposure, limits)
	total_cap = remaining_total_capacity(total_unresolved_exposure, limits)
	hard_cap = min(limits.max_order_notional, market_cap, total_cap)

	if hard_cap <= 0:
		return 0.0

	sized = _clamp(desired_notional, 0.0, hard_cap)

	if sized < limits.min_order_notional:
		return 0.0

	return sized


def can_place_order(
	current_market_exposure: float,
	total_unresolved_exposure: float,
	open_orders_in_market: int,
	limits: RiskLimits = DEFAULT_RISK_LIMITS,
) -> bool:
	"""Check whether any order is allowed given current exposure and open orders."""

	if open_orders_in_market >= limits.max_orders_per_market:
		return False

	if remaining_market_capacity(current_market_exposure, limits) <= 0:
		return False

	if remaining_total_capacity(total_unresolved_exposure, limits) <= 0:
		return False

	return True


def safe_order_notional_placeholder() -> float:
	"""Safe placeholder for when sizing inputs are unavailable."""

	# Prefer skipping trades when we cannot size safely.
	return 0.0
