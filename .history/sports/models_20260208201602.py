# Define data models for sports game state including
# score, minute, added time, status, and rule flags.
# Use Pydantic models.

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, validator


class GameStatus(str, Enum):
	UNKNOWN = "unknown"
	NOT_STARTED = "not_started"
	IN_PLAY = "in_play"
	HALFTIME = "halftime"
	EXTRA_TIME = "extra_time"
	FINISHED = "finished"
	POSTPONED = "postponed"
	CANCELLED = "cancelled"
	SUSPENDED = "suspended"


class Score(BaseModel):
	home: Optional[int] = None
	away: Optional[int] = None

	@validator("home", "away")
	def non_negative(cls, value: Optional[int]) -> Optional[int]:
		if value is None:
			return value
		return max(0, value)


class SoccerGameState(BaseModel):
	game_id: str
	league: Optional[str] = None
	home_team: Optional[str] = None
	away_team: Optional[str] = None
	score: Score = Field(default_factory=Score)
	minute: Optional[int] = None
	added_time: Optional[int] = None
	status: GameStatus = GameStatus.UNKNOWN

	# Flags must be explicitly set by the API.
	is_finished: bool = False
	is_halftime: bool = False
	is_started: bool = False

	# Raw payload for debugging/traceability.
	raw: Dict[str, Any] = Field(default_factory=dict)

	@validator("minute", "added_time")
	def non_negative_ints(cls, value: Optional[int]) -> Optional[int]:
		if value is None:
			return value
		return max(0, value)
