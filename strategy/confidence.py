# Implement a probabilistic confidence scoring system.
# This should combine:
# - game minute
# - score difference
# - added time
# - red cards
# - league reliability
#
# Output should be a float between 0 and 1.

from __future__ import annotations

from typing import Optional

from config.leagues import get_league_reliability
from sports.models import SoccerGameState

# Confidence must NEVER return 1.0
# Cap maximum confidence at 0.9995
MAX_CONFIDENCE = 0.9995


def _clamp(value: float, low: float = 0.0, high: float = MAX_CONFIDENCE) -> float:
	return max(low, min(value, high))


def _normalize_red_cards(value: Optional[int]) -> int:
	if value is None:
		return 0
	try:
		return max(0, int(value))
	except (TypeError, ValueError):
		return 0


def calculate_confidence(
	game: SoccerGameState,
	league_key: Optional[str] = None,
	red_cards_home: Optional[int] = None,
	red_cards_away: Optional[int] = None,
) -> float:
	"""Return a conservative probabilistic confidence score.

	Assumptions (explicit and conservative):
	- Confidence reflects the likelihood that the current match state
	  (leader or draw) persists to the final outcome.
	- If the game is finished, confidence returns 0.0 because the bot
	  must not trade resolved markets.
	- Missing or ambiguous data results in low confidence.
	- Red cards introduce volatility and reduce confidence.
	- League reliability provides a modest adjustment; it never implies certainty.
	"""

	if game is None:
		return 0.0

	# Never trade resolved markets.
	if game.is_finished:
		return 0.0

	if not game.is_started:
		return 0.0

	if game.minute is None or game.score.home is None or game.score.away is None:
		return 0.0

	minute = max(0, game.minute)
	added_time = max(0, game.added_time or 0)
	total_minutes = 90 + min(15, added_time)
	progress = min(1.0, minute / max(1, total_minutes))

	score_diff = abs(game.score.home - game.score.away)
	score_factor = min(0.5, 0.15 * score_diff)

	league_factor = get_league_reliability(league_key or game.league or "")
	league_adjustment = 0.15 * league_factor

	red_home = _normalize_red_cards(red_cards_home)
	red_away = _normalize_red_cards(red_cards_away)
	red_total = red_home + red_away
	red_penalty = 0.05 * red_total

	draw_penalty = 0.05 if score_diff == 0 else 0.0
	late_boost = 0.05 if (progress >= 0.75 and score_diff >= 2) else 0.0

	base = 0.1 + 0.5 * progress + score_factor + league_adjustment + late_boost
	confidence = base - red_penalty - draw_penalty

	return _clamp(confidence)
