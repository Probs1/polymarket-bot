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
		# TODO: add required authentication headers when API details are available.
		if not self.api_key:
			return {}
		return {"Authorization": f"Bearer {self.api_key}"}

	def fetch_open_markets(self) -> List[Dict[str, Any]]:
		"""Fetch open markets and filter to sports only.

		Returns an empty list if API details are missing or any error occurs.
		"""

		if not self.base_url:
			# TODO: configure base URL once Polymarket API details are known.
			return []

		try:
			# TODO: replace endpoint path and params with official API details.
			url = self.base_url.rstrip("/") + "/markets"
			params = {"status": "open"}
			response = requests.get(url, params=params, headers=self._headers(), timeout=API_TIMEOUT_SECONDS)
			response.raise_for_status()
			data = response.json()
			return filter_open_sports_markets(data)
		except Exception:
			# Defensive: prefer skipping on any failure.
			return []
