# Define league reliability scores for sports competitions.
# Higher score = more reliable settlement and lower dispute risk.
# Use conservative defaults to avoid taking risk on unfamiliar leagues.

from __future__ import annotations

from typing import Dict

# Scores are in [0.0, 1.0]. Lower score => higher oracle/settlement risk.
# These are conservative placeholders and should be refined with evidence.
LEAGUE_RELIABILITY: Dict[str, float] = {
	# Soccer
	"soccer.epl": 0.85,
	"soccer.laliga": 0.82,
	"soccer.seriea": 0.80,
	"soccer.bundesliga": 0.80,
	"soccer.ligue1": 0.78,
	"soccer.uefa.champions": 0.86,
	"soccer.uefa.euro": 0.86,
	"soccer.fifa.worldcup": 0.90,
	"soccer.mls": 0.72,
	# Basketball
	"basketball.nba": 0.88,
	"basketball.wnba": 0.80,
	"basketball.ncaa": 0.70,
	# American Football
	"football.nfl": 0.88,
	"football.ncaa": 0.70,
	# Baseball
	"baseball.mlb": 0.82,
	# Hockey
	"hockey.nhl": 0.80,
	# Tennis
	"tennis.atp": 0.78,
	"tennis.wta": 0.78,
}

# Minimum reliability to even consider a market. Prefer skipping risk.
MIN_LEAGUE_RELIABILITY_TO_TRADE: float = 0.75


def get_league_reliability(league_key: str) -> float:
	"""Return the reliability score for a league key.

	Unknown leagues default to a low score, which encourages skipping.
	"""

	if not league_key:
		return 0.0

	normalized = league_key.strip().lower()
	return LEAGUE_RELIABILITY.get(normalized, 0.0)


def is_league_tradeable(league_key: str) -> bool:
	"""Conservatively decide if a league is eligible for trading."""

	return get_league_reliability(league_key) >= MIN_LEAGUE_RELIABILITY_TO_TRADE
