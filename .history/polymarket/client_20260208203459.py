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
			params = {}
			response = requests.get(url, params=params, headers=self._headers(), timeout=API_TIMEOUT_SECONDS)
			response.raise_for_status()
			data = response.json()
			print(f"[DEBUG] Polymarket response type: {type(data).__name__}")
			if isinstance(data, dict):
				print(f"[DEBUG] Polymarket response keys: {list(data.keys())[:10]}")
			elif isinstance(data, list):
				print(f"[DEBUG] Polymarket returned {len(data)} items")
				if data:
					print(f"[DEBUG] First item keys: {list(data[0].keys())[:10] if isinstance(data[0], dict) else 'not a dict'}")
			filtered = filter_open_sports_markets(data)
			print(f"[DEBUG] After filtering: {len(filtered)} sports markets")
			return filtered
		except Exception as e:
			# Defensive: prefer skipping on any failure.
			print(f"[DEBUG] Polymarket fetch error: {type(e).__name__}: {e}")
			return []
