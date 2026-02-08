# Implement soccer-specific helper functions:
# - is_late_game()
# - is_goal_explosion_required()
# - has_extra_time()
# - under_goals_confidence()

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

from .models import GameStatus, Score, SoccerGameState


FINISHED_STATUSES = {"ft", "full_time", "finished", "ended", "final"}
HALFTIME_STATUSES = {"ht", "halftime", "half_time"}
EXTRA_TIME_STATUSES = {"et", "extra_time"}
IN_PLAY_STATUSES = {"live", "in_play", "playing", "second_half", "first_half"}
NOT_STARTED_STATUSES = {"ns", "not_started", "scheduled"}
SUSPENDED_STATUSES = {"suspended", "interrupted", "abandoned"}
POSTPONED_STATUSES = {"postponed", "delayed"}
CANCELLED_STATUSES = {"cancelled", "canceled"}


def _get_nested(data: Dict[str, Any], path: Iterable[str]) -> Optional[Any]:
	current: Any = data
	for key in path:
		if not isinstance(current, dict):
			return None
		current = current.get(key)
	return current


def _get_first_value(data: Dict[str, Any], paths: Iterable[Iterable[str]]) -> Optional[Any]:
	for path in paths:
		value = _get_nested(data, path)
		if value is not None:
			return value
	return None


def _to_int(value: Any) -> Optional[int]:
	if value is None:
		return None
	try:
		return int(value)
	except (TypeError, ValueError):
		return None


def _to_str(value: Any) -> Optional[str]:
	if value is None:
		return None
	try:
		text = str(value).strip()
		return text if text else None
	except Exception:
		return None


def _normalize_status(raw_status: Optional[str]) -> GameStatus:
	if not raw_status:
		return GameStatus.UNKNOWN
	status = raw_status.strip().lower()
	if status in FINISHED_STATUSES:
		return GameStatus.FINISHED
	if status in HALFTIME_STATUSES:
		return GameStatus.HALFTIME
	if status in EXTRA_TIME_STATUSES:
		return GameStatus.EXTRA_TIME
	if status in IN_PLAY_STATUSES:
		return GameStatus.IN_PLAY
	if status in NOT_STARTED_STATUSES:
		return GameStatus.NOT_STARTED
	if status in SUSPENDED_STATUSES:
		return GameStatus.SUSPENDED
	if status in POSTPONED_STATUSES:
		return GameStatus.POSTPONED
	if status in CANCELLED_STATUSES:
		return GameStatus.CANCELLED
	return GameStatus.UNKNOWN


def _extract_team_name(entry: Dict[str, Any], side: str) -> Optional[str]:
	# Try common flat keys first
	flat_paths = [
		(f"{side}_team",),
		(f"{side}Team",),
		(f"{side}",),
		(f"team_{side}",),
		(f"{side}_name",),
		(f"{side}Name",),
	]
	value = _get_first_value(entry, flat_paths)
	if isinstance(value, dict):
		value = value.get("name") or value.get("short_name") or value.get("shortName")
	return _to_str(value)


def _extract_score(entry: Dict[str, Any]) -> Score:
	# Common nested structures: score.home/away, goals.home/away
	home = _get_first_value(entry, [("score", "home"), ("goals", "home")])
	away = _get_first_value(entry, [("score", "away"), ("goals", "away")])

	if home is None:
		home = _get_first_value(entry, [("home_score",), ("homeScore",), ("goalsHomeTeam",), ("score_home",)])
	if away is None:
		away = _get_first_value(entry, [("away_score",), ("awayScore",), ("goalsAwayTeam",), ("score_away",)])

	return Score(home=_to_int(home), away=_to_int(away))


def _extract_minute(entry: Dict[str, Any]) -> Optional[int]:
	return _to_int(
		_get_first_value(
			entry,
			[
				("minute",),
				("min",),
				("elapsed",),
				("time", "elapsed"),
				("clock", "minute"),
				("match_time",),
			],
		)
	)


def _extract_added_time(entry: Dict[str, Any]) -> Optional[int]:
	return _to_int(
		_get_first_value(
			entry,
			[
				("added_time",),
				("stoppage",),
				("injury_time",),
				("extra",),
				("time", "extra"),
				("clock", "added"),
			],
		)
	)


def _extract_status(entry: Dict[str, Any]) -> Tuple[GameStatus, Optional[str]]:
	raw_status = _get_first_value(
		entry,
		[
			("status",),
			("state",),
			("match_status",),
			("status_short",),
			("shortStatus",),
			("status_long",),
			("longStatus",),
		],
	)
	return _normalize_status(_to_str(raw_status)), _to_str(raw_status)


def _extract_finished_flag(entry: Dict[str, Any]) -> bool:
	for key in ("finished", "is_finished", "completed", "full_time", "final"):
		value = entry.get(key)
		if isinstance(value, bool):
			return value
	return False


def _extract_started_flag(entry: Dict[str, Any]) -> bool:
	value = entry.get("started")
	return bool(value) if isinstance(value, bool) else False


def _extract_halftime_flag(entry: Dict[str, Any]) -> bool:
	value = entry.get("halftime")
	return bool(value) if isinstance(value, bool) else False


def normalize_soccer_payload(payload: Any) -> List[SoccerGameState]:
	"""Normalize raw API payloads into SoccerGameState models.

	This function is defensive: it skips entries without required identifiers
	and never assumes a match is finished unless explicitly stated.
	"""

	if payload is None:
		return []

	entries: List[Dict[str, Any]] = []

	if isinstance(payload, list):
		entries = [e for e in payload if isinstance(e, dict)]
	elif isinstance(payload, dict):
		# Common containers: matches, fixtures, events, response, data
		container = None
		for key in ("matches", "fixtures", "events", "response", "data"):
			value = payload.get(key)
			if isinstance(value, list):
				container = value
				break
		if container is None:
			entries = [payload]
		else:
			entries = [e for e in container if isinstance(e, dict)]
	else:
		return []

	normalized: List[SoccerGameState] = []

	for entry in entries:
		try:
			game_id = _to_str(entry.get("id") or entry.get("game_id") or entry.get("fixture_id"))
			if not game_id:
				# Skip unknown entries; safer than guessing identifiers.
				continue

			league = _to_str(_get_first_value(entry, [("league",), ("competition",), ("tournament",)]))

			home_team = _extract_team_name(entry, "home")
			away_team = _extract_team_name(entry, "away")

			score = _extract_score(entry)
			minute = _extract_minute(entry)
			added_time = _extract_added_time(entry)

			status, raw_status = _extract_status(entry)
			is_finished = _extract_finished_flag(entry) or status == GameStatus.FINISHED
			is_halftime = _extract_halftime_flag(entry) or status == GameStatus.HALFTIME
			is_started = _extract_started_flag(entry) or status in {
				GameStatus.IN_PLAY,
				GameStatus.HALFTIME,
				GameStatus.EXTRA_TIME,
				GameStatus.FINISHED,
			}

			# Never infer finished from minute/score.
			if status != GameStatus.FINISHED and not _extract_finished_flag(entry):
				is_finished = False

			normalized.append(
				SoccerGameState(
					game_id=game_id,
					league=league,
					home_team=home_team,
					away_team=away_team,
					score=score,
					minute=minute,
					added_time=added_time,
					status=status,
					is_finished=is_finished,
					is_halftime=is_halftime,
					is_started=is_started,
					raw={"status_raw": raw_status, **entry},
				)
			)
		except Exception:
			# Defensive: skip malformed entries rather than failing the batch.
			continue

	return normalized


def is_late_game(game: SoccerGameState, late_minute: int = 80) -> bool:
	if not game.is_started or game.is_finished:
		return False
	if game.minute is None:
		return False
	return game.minute >= late_minute


def is_goal_explosion_required(game: SoccerGameState, max_additional_goals: int = 2) -> bool:
	"""Return True if scoring would require an unusually high number of goals soon.

	This is conservative and returns False when information is insufficient.
	"""

	if not game.is_started or game.is_finished:
		return False
	if game.minute is None or game.score.home is None or game.score.away is None:
		return False

	remaining = max(0, 90 - game.minute)
	if remaining >= 10:
		return False

	total_goals = game.score.home + game.score.away
	return total_goals <= max_additional_goals


def has_extra_time(game: SoccerGameState) -> bool:
	return game.status == GameStatus.EXTRA_TIME


def under_goals_confidence(game: SoccerGameState, line: float) -> float:
	"""Conservative confidence estimate that total goals stay under a line.

	This never returns certainty and favors skipping when unsure.
	"""

	if line <= 0:
		return 0.0
	if game.score.home is None or game.score.away is None:
		return 0.0

	total_goals = game.score.home + game.score.away

	if game.is_finished:
		return 0.98 if total_goals < line else 0.0

	if not game.is_started or game.minute is None:
		return 0.0

	remaining = max(0, 90 - game.minute)
	progress = max(0.0, min(1.0, game.minute / 90.0))
	goal_pressure = max(0.0, 1.0 - (total_goals / max(line, 1.0)))
	time_buffer = max(0.0, 1.0 - (remaining / 90.0))

	confidence = 0.1 + 0.6 * progress * goal_pressure + 0.2 * time_buffer
	return max(0.0, min(0.95, confidence))
