# Orchestrate the full strategy:
# - scan markets
# - fetch sports data
# - calculate confidence
# - apply risk checks
# - place orders

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from config.risk import calculate_order_notional
from config.settings import MAX_BUY_PRICE, MIN_BUY_PRICE
from polymarket.client import PolymarketClient
from polymarket.orders import place_limit_buy
from sports.api_client import SportsAPIClient
from sports.models import SoccerGameState
from strategy.confidence import calculate_confidence
from strategy.filters import (
	passes_game_filters,
	passes_market_filters,
	passes_order_filters,
	passes_risk_filters,
)


def _to_str(value: Any) -> Optional[str]:
	if value is None:
		return None
	try:
		text = str(value).strip()
		return text if text else None
	except Exception:
		return None


def _extract_market_id(market: Dict[str, Any]) -> Optional[str]:
	return _to_str(market.get("id") or market.get("market_id") or market.get("marketId"))


def _extract_game_id(market: Dict[str, Any]) -> Optional[str]:
	# TODO: confirm correct field names once API details are available.
	return _to_str(market.get("game_id") or market.get("event_id") or market.get("eventId"))


def _extract_league_key(market: Dict[str, Any], game: Optional[SoccerGameState]) -> Optional[str]:
	league = _to_str(market.get("league") or market.get("competition"))
	return league or (game.league if game else None)


def _build_game_map(games: Iterable[SoccerGameState]) -> Dict[str, SoccerGameState]:
	game_map: Dict[str, SoccerGameState] = {}
	for game in games:
		if game and game.game_id:
			game_map[str(game.game_id)] = game
	return game_map


def _extract_red_cards(game: SoccerGameState) -> Dict[str, Optional[int]]:
	"""Best-effort extraction of red cards from raw payload."""

	if not game or not game.raw:
		return {"home": None, "away": None}
	red_cards = game.raw.get("red_cards") or game.raw.get("redCards")
	if isinstance(red_cards, dict):
		return {
			"home": red_cards.get("home"),
			"away": red_cards.get("away"),
		}
	return {"home": None, "away": None}


def execute_once(
	polymarket_client: PolymarketClient,
	sports_client: SportsAPIClient,
	current_market_exposure: Optional[Dict[str, float]] = None,
	total_unresolved_exposure: Optional[float] = None,
	open_orders_in_market: Optional[Dict[str, int]] = None,
	desired_notional: float = 1.0,
) -> List[Dict[str, Any]]:
	"""Run a single strategy cycle with conservative defaults.

	This function never raises on API failures and prefers skipping trades.
	"""

	results: List[Dict[str, Any]] = []

	markets = polymarket_client.fetch_open_markets()
	games = sports_client.fetch_live_soccer()
	game_map = _build_game_map(games)

	for market in markets:
		try:
			if not passes_market_filters(market):
				results.append({"market": market, "status": "skipped", "reason": "market_filters"})
				continue

			market_id = _extract_market_id(market)
			if not market_id:
				results.append({"market": market, "status": "skipped", "reason": "missing_market_id"})
				continue

			game_id = _extract_game_id(market)
			if not game_id:
				results.append({"market_id": market_id, "status": "skipped", "reason": "missing_game_id"})
				continue

			game = game_map.get(game_id)
			if not game:
				results.append({"market_id": market_id, "status": "skipped", "reason": "game_not_found"})
				continue

			if not passes_game_filters(game):
				results.append({"market_id": market_id, "status": "skipped", "reason": "game_filters"})
				continue

			league_key = _extract_league_key(market, game)
			red_cards = _extract_red_cards(game)
			confidence = calculate_confidence(
				game,
				league_key=league_key,
				red_cards_home=red_cards.get("home"),
				red_cards_away=red_cards.get("away"),
			)

			price = max(MIN_BUY_PRICE, min(MAX_BUY_PRICE, MIN_BUY_PRICE))
			if not passes_order_filters(price=price, side="buy", order_type="limit"):
				results.append({"market_id": market_id, "status": "skipped", "reason": "order_filters"})
				continue

			if current_market_exposure is None or total_unresolved_exposure is None or open_orders_in_market is None:
				results.append({"market_id": market_id, "status": "skipped", "reason": "missing_risk_state"})
				continue

			market_exposure = float(current_market_exposure.get(market_id, 0.0))
			open_orders = int(open_orders_in_market.get(market_id, 0))

			if not passes_risk_filters(
				desired_notional,
				market_exposure,
				total_unresolved_exposure,
				open_orders,
			):
				results.append({"market_id": market_id, "status": "skipped", "reason": "risk_filters"})
				continue

			order_notional = calculate_order_notional(
				desired_notional,
				market_exposure,
				total_unresolved_exposure,
			)
			if order_notional <= 0:
				results.append({"market_id": market_id, "status": "skipped", "reason": "order_notional"})
				continue

			response = place_limit_buy(
				market_id=market_id,
				price=price,
				size=order_notional,
				metadata={
					"confidence": confidence,
					"game_id": game_id,
					"league": league_key,
				},
			)
			results.append({"market_id": market_id, "status": "ordered", "response": response})
		except Exception:
			results.append({"market": market, "status": "skipped", "reason": "exception"})

	return results
