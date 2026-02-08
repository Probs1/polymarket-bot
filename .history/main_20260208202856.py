"""
PROJECT CONTEXT FOR COPILOT:

This project is an automated Polymarket trading bot.
It ONLY trades sports markets.
It ONLY trades OPEN markets before resolution.
It NEVER trades resolved markets.

The strategy is probabilistic, not arbitrage.
It targets near-certain outcomes late in games using
external sports API data (clock, score, rules).

The bot:
- Filters markets strictly
- Uses external sports APIs to verify game state
- Calculates confidence scores
- Enforces strict risk limits
- Places small limit buy orders at high prices (>= 0.995)

Safety rules:
- Never assume certainty
- Never ignore oracle risk
- Never exceed exposure limits
- Prefer skipping trades over risking tail events
"""
# Main execution loop.
# Poll Polymarket periodically.
# Log all skipped and executed trades.
# Never crash on API failure.

from __future__ import annotations

import os
import time
from datetime import datetime
from typing import Any, Dict, List

from dotenv import load_dotenv

from config.settings import POLL_INTERVAL_SECONDS
from polymarket.client import PolymarketClient
from sports.api_client import SportsAPIClient
from strategy.executor import execute_once

load_dotenv()


def _log(event: str, payload: Dict[str, Any]) -> None:
	stamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"
	print(f"[{stamp}] {event}: {payload}")


def _log_results(results: List[Dict[str, Any]]) -> None:
	if not results:
		_log("cycle", {"status": "no_markets_or_no_actions"})
		return

	for result in results:
		status = result.get("status", "unknown")
		_log("decision", {"status": status, **result})


def main() -> None:
	# TODO: configure Polymarket base URL and API key once official endpoints are available.
	polymarket_client = PolymarketClient(base_url=None, api_key=None)
	
	# API-Football configuration
	# SECURITY NOTE: Consider moving this to environment variable (e.g., os.getenv("API_FOOTBALL_KEY"))
	sports_client = SportsAPIClient(
		base_url="https://v3.football.api-sports.io",
		api_key="d9a91b2951137d631024d938d10832ca"
	)

	# Conservative defaults: prefer skipping trades until exposure tracking is wired.
	current_market_exposure: Dict[str, float] = {}
	open_orders_in_market: Dict[str, int] = {}
	total_unresolved_exposure: float = 0.0
	desired_notional: float = 0.0

	while True:
		try:
			results = execute_once(
				polymarket_client=polymarket_client,
				sports_client=sports_client,
				current_market_exposure=current_market_exposure,
				total_unresolved_exposure=total_unresolved_exposure,
				open_orders_in_market=open_orders_in_market,
				desired_notional=desired_notional,
			)
			_log_results(results)
		except Exception as exc:
			_log("error", {"message": str(exc)})

		time.sleep(max(1, POLL_INTERVAL_SECONDS))


if __name__ == "__main__":
	try:
		main()
	except KeyboardInterrupt:
		_log("shutdown", {"reason": "keyboard_interrupt"})
