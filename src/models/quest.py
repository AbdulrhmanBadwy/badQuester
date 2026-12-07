"""Normal quest and quest history data representations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
import uuid

from src.models.player import format_local_datetime, validate_iso_datetime

QUEST_CATEGORIES: tuple[str, ...] = (
    "Programming",
    "Education",
    "Health",
    "Reading",
    "Personal",
    "Other",
)

DIFFICULTY_XP: dict[str, int] = {
    "Easy": 10,
    "Medium": 25,
    "Hard": 50,
}


def is_strict_int(value: Any) -> bool:
    """Return True if value is an int and not a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def validate_non_empty_str(value: Any, field_name: str) -> str:
    """Validate that value is a string containing non-whitespace characters."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{field_name}' must be a non-empty string.")
    return value.strip()


def validate_category(category: Any) -> str:
    """Validate that category is one of the approved quest categories."""
    if not isinstance(category, str) or category not in QUEST_CATEGORIES:
        allowed = ", ".join(QUEST_CATEGORIES)
        raise ValueError(f"Invalid category {category!r}. Must be one of: {allowed}.")
    return category


def validate_difficulty(difficulty: Any) -> str:
    """Validate that difficulty is one of Easy, Medium, or Hard."""
    if not isinstance(difficulty, str) or difficulty not in DIFFICULTY_XP:
        allowed = ", ".join(DIFFICULTY_XP.keys())
        raise ValueError(f"Invalid difficulty {difficulty!r}. Must be one of: {allowed}.")
    return difficulty


def xp_for_difficulty(difficulty: str) -> int:
    """Return the fixed XP reward for a validated difficulty."""
    validated = validate_difficulty(difficulty)
    return DIFFICULTY_XP[validated]


def generate_id(prefix: str) -> str:
    """Generate a unique prefixed identifier (e.g., q_a1b2c3d4)."""
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


@dataclass
class Quest:
    """Represents an active one-time normal quest."""

    id: str
    title: str
    category: str
    difficulty: str
    xp_reward: int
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
        self.created_at = validate_iso_datetime(self.created_at, "created_at")

    @classmethod
    def create(
        cls,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        quest_id: str | None = None,
        now: datetime | None = None,
    ) -> Quest:
        """Create a new active normal Quest with automatic ID, XP, and timestamp."""
        validated_difficulty = validate_difficulty(difficulty)
        return cls(
            id=quest_id if quest_id is not None else generate_id("q"),
            title=title,
            description=description,
            category=category,
            difficulty=validated_difficulty,
            xp_reward=DIFFICULTY_XP[validated_difficulty],
            created_at=format_local_datetime(now),
        )

    @classmethod
    def from_dict(cls, data: Any) -> Quest:
        """Deserialize and validate a Quest from a JSON dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Quest item must be a JSON object.")
        required_fields = ("id", "title", "category", "difficulty", "xp_reward", "created_at")
        for field_name in required_fields:
            if field_name not in data:
                raise ValueError(f"Quest is missing required field '{field_name}'.")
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
            created_at=data["created_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the Quest to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "difficulty": self.difficulty,
            "xp_reward": self.xp_reward,
            "created_at": self.created_at,
        }


@dataclass
class QuestHistoryRecord:
    """Immutable snapshot of a completed normal quest stored in quest_history."""

    id: str
    quest_id: str
    title: str
    category: str
    difficulty: str
    xp_awarded: int
    created_at: str
    completed_at: str
    is_hidden: bool = False

    def __post_init__(self) -> None:
        self.id = validate_non_empty_str(self.id, "id")
        self.quest_id = validate_non_empty_str(self.quest_id, "quest_id")
        self.title = validate_non_empty_str(self.title, "title")
        self.category = validate_category(self.category)
        self.difficulty = validate_difficulty(self.difficulty)
        expected_xp = DIFFICULTY_XP[self.difficulty]
        if not is_strict_int(self.xp_awarded) or self.xp_awarded != expected_xp:
            raise ValueError(
                f"'xp_awarded' ({self.xp_awarded!r}) does not match difficulty "
                f"{self.difficulty!r} (expected {expected_xp})."
            )
        self.created_at = validate_iso_datetime(self.created_at, "created_at")
        self.completed_at = validate_iso_datetime(self.completed_at, "completed_at")
        if not isinstance(self.is_hidden, bool):
            raise ValueError("'is_hidden' must be a boolean.")

    @classmethod
    def from_quest(
        cls,
        quest: Quest,
        record_id: str | None = None,
        completed_at: datetime | None = None,
    ) -> QuestHistoryRecord:
        """Create a completion history snapshot from an active normal Quest."""
        return cls(
            id=record_id if record_id is not None else generate_id("qh"),
            quest_id=quest.id,
            title=quest.title,
            category=quest.category,
            difficulty=quest.difficulty,
            xp_awarded=quest.xp_reward,
            created_at=quest.created_at,
            completed_at=format_local_datetime(completed_at),
            is_hidden=False,
        )

    @classmethod
    def from_dict(cls, data: Any) -> QuestHistoryRecord:
        """Deserialize and validate a QuestHistoryRecord from a JSON dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Quest history record must be a JSON object.")
        required_fields = (
            "id",
            "quest_id",
            "title",
            "category",
            "difficulty",
            "xp_awarded",
            "created_at",
            "completed_at",
        )
        for field_name in required_fields:
            if field_name not in data:
                raise ValueError(f"Quest history record is missing required field '{field_name}'.")
        is_hidden = data.get("is_hidden", False)
        return cls(
            id=data["id"],
            quest_id=data["quest_id"],
            title=data["title"],
            category=data["category"],
            difficulty=data["difficulty"],
            xp_awarded=data["xp_awarded"],
            created_at=data["created_at"],
            completed_at=data["completed_at"],
            is_hidden=is_hidden,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the QuestHistoryRecord to a JSON-compatible dictionary."""
        payload: dict[str, Any] = {
            "id": self.id,
            "quest_id": self.quest_id,
            "title": self.title,
            "category": self.category,
            "difficulty": self.difficulty,
            "xp_awarded": self.xp_awarded,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }
        if self.is_hidden:
            payload["is_hidden"] = True
        return payload
