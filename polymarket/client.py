# Implement Polymarket API client.
# This should fetch open markets and place limit orders.
# Do NOT include resolved markets.

from __future__ import annotations

from typing import Any, Dict, List, Optional

import requests

from config.settings import API_TIMEOUT_SECONDS
from polymarket.markets import filter_open_sports_markets


class PolymarketClient:
	"""Safe Polymarket API client with TODO placeholders.

	This client only fetches open sports markets and never returns resolved markets.
	"""

	def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None) -> None:
		self.base_url = base_url
		self.api_key = api_key

	def _headers(self) -> Dict[str, str]:
		# Public market data - no authentication required
		return {}

	def fetch_open_markets(self) -> List[Dict[str, Any]]:
		"""Fetch open markets and filter to sports only.

		Returns an empty list if API details are missing or any error occurs.
		"""

		if not self.base_url:
			return []

		try:
			# Polymarket CLOB API endpoint for markets
			url = self.base_url.rstrip("/") + "/markets"
			# Don't filter by closed - just get all markets and filter by accepting_orders
			params = {}
			all_markets = []
			
			# Fetch multiple pages to find sports markets
			for page in range(10):  # Fetch up to 10 pages (10000 markets)
				response = requests.get(url, params=params, headers=self._headers(), timeout=API_TIMEOUT_SECONDS)
				response.raise_for_status()
				data = response.json()
				
				if isinstance(data, dict) and "data" in data:
					markets = data.get("data", [])
					
					# Light client-side filter: only skip obviously archived/closed
					filtered_page = []
					for m in markets:
						# Skip if archived
						if m.get("archived") is True:
							continue
						# Skip if not accepting orders
						if m.get("accepting_orders") is not True:
							continue
						filtered_page.append(m)
					
					all_markets.extend(filtered_page)
					
					# Check if there's a next page
					next_cursor = data.get("next_cursor")
					if not next_cursor or len(markets) == 0:
						break
					params["next_cursor"] = next_cursor
				else:
					break
			
			print(f"[INFO] Polymarket: fetched {len(all_markets)} markets with accepting_orders=true (from {page+1} pages)")
			return filter_open_sports_markets(all_markets)
		except Exception as e:
			# Defensive: prefer skipping on any failure.
			print(f"[ERROR] Polymarket: {type(e).__name__}: {e}")
			return []
