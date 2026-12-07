"""Daily quest and daily completion history data representations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from src.models.player import format_local_datetime, validate_iso_datetime
from src.models.quest import (
    DIFFICULTY_XP,
    generate_id,
    is_strict_int,
    validate_category,
    validate_difficulty,
    validate_non_empty_str,
)

VALID_XP_VALUES: frozenset[int] = frozenset(DIFFICULTY_XP.values())


def validate_iso_date(value: Any, field_name: str) -> str:
    """Validate that value is a local calendar date string in YYYY-MM-DD format."""
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError(f"'{field_name}' must be a YYYY-MM-DD date string.")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"'{field_name}' is not a valid ISO date: {value!r}") from exc
    return value


@dataclass
class DailyQuest:
    """Represents a recurring daily quest."""

    id: str
    title: str
    category: str
    difficulty: str
    xp_reward: int
    is_active: bool
    created_at: str
    description: str = ""

    def __post_init__(self) -> None:
        self.id = validate_non_empty_str(self.id, "id")
        self.title = validate_non_empty_str(self.title, "title")
        if self.description is None:
            self.description = ""
        if not isinstance(self.description, str):
            raise ValueError("'description' must be a string.")
        self.category = validate_category(self.category)
        self.difficulty = validate_difficulty(self.difficulty)
        expected_xp = DIFFICULTY_XP[self.difficulty]
        if not is_strict_int(self.xp_reward) or self.xp_reward != expected_xp:
            raise ValueError(
                f"'xp_reward' ({self.xp_reward!r}) does not match difficulty "
                f"{self.difficulty!r} (expected {expected_xp})."
            )
        if not isinstance(self.is_active, bool):
            raise ValueError("'is_active' must be a boolean.")
        self.created_at = validate_iso_datetime(self.created_at, "created_at")

    @classmethod
    def create(
        cls,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        quest_id: str | None = None,
        is_active: bool = True,
        now: datetime | None = None,
    ) -> DailyQuest:
        """Create a new active DailyQuest with automatic ID, XP, and timestamp."""
        validated_difficulty = validate_difficulty(difficulty)
        return cls(
            id=quest_id if quest_id is not None else generate_id("dq"),
            title=title,
            description=description,
            category=category,
            difficulty=validated_difficulty,
            xp_reward=DIFFICULTY_XP[validated_difficulty],
            is_active=is_active,
            created_at=format_local_datetime(now),
        )

    @classmethod
    def from_dict(cls, data: Any) -> DailyQuest:
        """Deserialize and validate a DailyQuest from a JSON dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Daily quest item must be a JSON object.")
        required_fields = (
            "id",
            "title",
            "category",
            "difficulty",
            "xp_reward",
            "is_active",
            "created_at",
        )
        for field_name in required_fields:
            if field_name not in data:
                raise ValueError(f"Daily quest is missing required field '{field_name}'.")
        description = data.get("description", "")
        if description is None:
            description = ""
        return cls(
            id=data["id"],
            title=data["title"],
            description=description,
            category=data["category"],
            difficulty=data["difficulty"],
            xp_reward=data["xp_reward"],
            is_active=data["is_active"],
            created_at=data["created_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the DailyQuest to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "difficulty": self.difficulty,
            "xp_reward": self.xp_reward,
            "is_active": self.is_active,
            "created_at": self.created_at,
        }


@dataclass
class DailyCompletionRecord:
    """Represents a single completion of a DailyQuest on a specific local date."""

    id: str
    daily_quest_id: str
    completed_date: str
    xp_awarded: int
    completed_at: str

    def __post_init__(self) -> None:
        self.id = validate_non_empty_str(self.id, "id")
        self.daily_quest_id = validate_non_empty_str(self.daily_quest_id, "daily_quest_id")
        self.completed_date = validate_iso_date(self.completed_date, "completed_date")
        if not is_strict_int(self.xp_awarded) or self.xp_awarded not in VALID_XP_VALUES:
            allowed = sorted(VALID_XP_VALUES)
            raise ValueError(
                f"'xp_awarded' ({self.xp_awarded!r}) must be one of the fixed difficulty XP values: {allowed}."
            )
        self.completed_at = validate_iso_datetime(self.completed_at, "completed_at")
        completed_dt_date = datetime.fromisoformat(self.completed_at).date().isoformat()
        if completed_dt_date != self.completed_date:
            raise ValueError(
                f"'completed_date' ({self.completed_date}) does not match date of "
                f"'completed_at' ({self.completed_at})."
            )

    @classmethod
    def create(
        cls,
        daily_quest: DailyQuest,
        record_id: str | None = None,
        now: datetime | None = None,
    ) -> DailyCompletionRecord:
        """Create a daily completion record for the given DailyQuest using local time."""
        target_dt = (now if now is not None else datetime.now()).replace(microsecond=0)
        return cls(
            id=record_id if record_id is not None else generate_id("dc"),
            daily_quest_id=daily_quest.id,
            completed_date=target_dt.date().isoformat(),
            xp_awarded=daily_quest.xp_reward,
            completed_at=target_dt.isoformat(),
        )

    @classmethod
    def from_dict(cls, data: Any) -> DailyCompletionRecord:
        """Deserialize and validate a DailyCompletionRecord from a JSON dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Daily completion record must be a JSON object.")
        required_fields = (
            "id",
            "daily_quest_id",
            "completed_date",
            "xp_awarded",
            "completed_at",
        )
        for field_name in required_fields:
            if field_name not in data:
                raise ValueError(
                    f"Daily completion record is missing required field '{field_name}'."
                )
        return cls(
            id=data["id"],
            daily_quest_id=data["daily_quest_id"],
            completed_date=data["completed_date"],
            xp_awarded=data["xp_awarded"],
            completed_at=data["completed_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the DailyCompletionRecord to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "daily_quest_id": self.daily_quest_id,
            "completed_date": self.completed_date,
            "xp_awarded": self.xp_awarded,
            "completed_at": self.completed_at,
        }
