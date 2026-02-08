# Implement a client that fetches live sports data
# from an external API (e.g. soccer API).
# It should normalize responses into internal models.
# IMPORTANT: Do NOT trust a game as finished unless
# the external API explicitly marks it as finished.

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

import requests

from .models import SoccerGameState
from .soccer import normalize_soccer_payload


class SportsAPIClient:
	"""Safe placeholder client for sports data.

	This client does not call any real API unless a fetcher is provided.
	"""

	def __init__(
		self,
		base_url: Optional[str] = None,
		api_key: Optional[str] = None,
		timeout_seconds: int = 8,
		fetcher: Optional[Callable[[str, Dict[str, Any], int], Any]] = None,
	) -> None:
		self.base_url = base_url
		self.api_key = api_key
		self.timeout_seconds = timeout_seconds
		self._fetcher = fetcher

	def _default_fetcher(self, endpoint: str, params: Dict[str, Any], timeout: int) -> Any:
		if not self.base_url:
			# Safe placeholder: no API configured.
			return None
		url = self.base_url.rstrip("/") + "/" + endpoint.lstrip("/")
		headers = {}
		if self.api_key:
			headers["x-apisports-key"] = self.api_key
		response = requests.get(url, params=params, headers=headers, timeout=timeout)
		response.raise_for_status()
		return response.json()

	def fetch_live_soccer(self, params: Optional[Dict[str, Any]] = None) -> List[SoccerGameState]:
		"""Fetch and normalize live soccer data.

		Returns an empty list if the client is not configured or any error occurs.
		"""

		params = params or {}
		# API-Football uses 'live=all' to get all live fixtures
		params["live"] = "all"
		try:
			fetcher = self._fetcher or self._default_fetcher
			payload = fetcher("fixtures", params, self.timeout_seconds)
			print(f"[DEBUG] API-Football response type: {type(payload).__name__}")
			if isinstance(payload, dict):
				print(f"[DEBUG] API-Football response keys: {list(payload.keys())}")
				if 'errors' in payload and payload['errors']:
					print(f"[DEBUG] API-Football errors: {payload['errors']}")
			games = normalize_soccer_payload(payload)
			print(f"[DEBUG] API-Football normalized {len(games)} live games")
			return games
		except Exception as e:
			# Defensive: do not raise; prefer skipping.
			print(f"[DEBUG] API-Football fetch error: {type(e).__name__}: {e}")
			return []
