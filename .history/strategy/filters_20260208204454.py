# Implement strict market and game filters.
# Return False if ANY safety condition is violated.

from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

from config.leagues import is_league_tradeable
from config.risk import can_place_order, calculate_order_notional
from config.settings import (
	MAX_BUY_PRICE,
	MIN_BUY_PRICE,
	MIN_LIQUIDITY_USD,
	ONLY_SPORTS_MARKETS,
	REQUIRE_LIMIT_BUYS,
	SKIP_RESOLVED_MARKETS,
)
from sports.models import GameStatus, SoccerGameState


def _to_lower_str(value: Any) -> Optional[str]:
	if value is None:
		return None
	try:
		text = str(value).strip().lower()
		return text if text else None
	except Exception:
		return None


def _as_float(value: Any) -> Optional[float]:
	if value is None:
		return None
	try:
		return float(value)
	except (TypeError, ValueError):
		return None


def _is_sports_market(market: Dict[str, Any]) -> bool:
	if market.get("is_sports") is True:
		return True
	category = _to_lower_str(market.get("category"))
	if category in {"sports", "sport"}:
		return True
	# Tags can be a list of strings or dicts with a name field.
	tags = market.get("tags")
	if isinstance(tags, list):
		for tag in tags:
			if isinstance(tag, str) and _to_lower_str(tag) in {"sports", "sport"}:
				return True
			if isinstance(tag, dict) and _to_lower_str(tag.get("name")) in {"sports", "sport"}:
				return True
	return False


def _is_market_open(market: Dict[str, Any]) -> bool:
	if market.get("is_open") is True or market.get("isOpen") is True:
		return True
	status = _to_lower_str(market.get("status"))
	return status in {"open", "active", "trading"}


def _is_market_resolved(market: Dict[str, Any]) -> bool:
	# Check if any token has a winner field set (Polymarket specific)
	tokens = market.get("tokens")
	if isinstance(tokens, list):
		for token in tokens:
			if isinstance(token, dict) and token.get("winner") is not None:
				# Market has been resolved if any token has winner field
				return True
	
	# Check winning_outcome field
	if market.get("winning_outcome") is not None:
		return True
		
	# Check explicit resolution fields
	for key in ("resolved", "is_resolved", "isResolved", "is_closed", "isClosed"):
		value = market.get(key)
		if isinstance(value, bool) and value:
			return True
	status = _to_lower_str(market.get("status"))
	return status in {"resolved", "settled", "closed"}


def _liquidity_usd(market: Dict[str, Any]) -> Optional[float]:
	for key in ("liquidity_usd", "liquidityUSD", "liquidity", "volume_usd", "volumeUSD"):
		value = _as_float(market.get(key))
		if value is not None:
			return value
	return None


def passes_market_filters(market: Dict[str, Any]) -> bool:
	"""Conservative market-level safety checks."""

	if not isinstance(market, dict):
		return False

	if ONLY_SPORTS_MARKETS and not _is_sports_market(market):
		return False

	if not _is_market_open(market):
		return False

	if SKIP_RESOLVED_MARKETS and _is_market_resolved(market):
		return False

	liquidity = _liquidity_usd(market)
	if liquidity is None or liquidity < MIN_LIQUIDITY_USD:
		return False

	return True


def passes_game_filters(game: SoccerGameState) -> bool:
	"""Conservative game-level safety checks."""

	if game is None:
		return False

	if game.is_finished:
		return False

	if game.status in {GameStatus.CANCELLED, GameStatus.POSTPONED, GameStatus.SUSPENDED}:
		return False

	if not game.is_started:
		return False

	if game.minute is None:
		return False

	if not is_league_tradeable(game.league or ""):
		return False

	return True


def passes_order_filters(
	price: Optional[float],
	side: Optional[str],
	order_type: Optional[str],
) -> bool:
	"""Enforce limit buy orders with strict price bounds."""

	if REQUIRE_LIMIT_BUYS and _to_lower_str(order_type) != "limit":
		return False

	if _to_lower_str(side) != "buy":
		return False

	if price is None:
		return False

	if price < MIN_BUY_PRICE or price > MAX_BUY_PRICE:
		return False

	return True


def passes_risk_filters(
	desired_notional: Optional[float],
	current_market_exposure: Optional[float],
	total_unresolved_exposure: Optional[float],
	open_orders_in_market: Optional[int],
) -> bool:
	"""Conservative risk checks; return False on missing data."""

	if desired_notional is None:
		return False
	if current_market_exposure is None or total_unresolved_exposure is None:
		return False
	if open_orders_in_market is None:
		return False

	if not can_place_order(current_market_exposure, total_unresolved_exposure, open_orders_in_market):
		return False

	allowed = calculate_order_notional(
		desired_notional,
		current_market_exposure,
		total_unresolved_exposure,
	)
	return allowed > 0.0
