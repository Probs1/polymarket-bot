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
		timeout_seconds: int = 8,
		fetcher: Optional[Callable[[str, Dict[str, Any], int], Any]] = None,
	) -> None:
		self.base_url = base_url
		self.timeout_seconds = timeout_seconds
		self._fetcher = fetcher

	def _default_fetcher(self, endpoint: str, params: Dict[str, Any], timeout: int) -> Any:
		if not self.base_url:
			# Safe placeholder: no API configured.
			return None
		url = self.base_url.rstrip("/") + "/" + endpoint.lstrip("/")
		response = requests.get(url, params=params, timeout=timeout)
		response.raise_for_status()
		return response.json()

	def fetch_live_soccer(self, params: Optional[Dict[str, Any]] = None) -> List[SoccerGameState]:
		"""Fetch and normalize live soccer data.

		Returns an empty list if the client is not configured or any error occurs.
		"""

		params = params or {}
		try:
			fetcher = self._fetcher or self._default_fetcher
			payload = fetcher("soccer/live", params, self.timeout_seconds)
			return normalize_soccer_payload(payload)
		except Exception:
			# Defensive: do not raise; prefer skipping.
			return []
