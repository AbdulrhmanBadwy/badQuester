"""Normal quest, subtask, timeline/deadline, and quest history data representations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Sequence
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


def validate_optional_iso_date(value: Any, field_name: str) -> str | None:
    """Validate an optional YYYY-MM-DD calendar date (None or empty string -> None)."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"'{field_name}' must be a YYYY-MM-DD date string or None.")
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) != 10:
        raise ValueError(f"'{field_name}' must be a YYYY-MM-DD date string.")
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"'{field_name}' is not a valid ISO date: {value!r}") from exc
    return cleaned


def _resolve_ref_date(today: date | datetime | str | None = None) -> date:
    if today is None:
        return date.today()
    if isinstance(today, datetime):
        return today.date()
    if isinstance(today, date):
        return today
    return date.fromisoformat(today.strip())


def xp_for_difficulty(difficulty: str) -> int:
    """Return the fixed XP reward for a validated difficulty."""
    validated = validate_difficulty(difficulty)
    return DIFFICULTY_XP[validated]


def generate_id(prefix: str) -> str:
    """Generate a unique prefixed identifier (e.g., q_a1b2c3d4)."""
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def allocate_subtask_xp(total_xp: int, count: int) -> list[int]:
    """Deterministically partition `total_xp` into `count` integer shares summing to `total_xp`."""
    if not is_strict_int(total_xp) or total_xp < 0:
        raise ValueError(f"'total_xp' must be a non-negative integer, got {total_xp!r}.")
    if not is_strict_int(count) or count < 0:
        raise ValueError(f"'count' must be a non-negative integer, got {count!r}.")
    if count == 0:
        return []
    base, remainder = divmod(total_xp, count)
    cutoff = count - remainder
    return [base if idx < cutoff else base + 1 for idx in range(count)]


@dataclass
class Subtask:
    """Represents a single checkable subtask within a normal quest with split XP."""

    id: str
    title: str
    xp_share: int
    is_completed: bool = False
    completed_at: str | None = None

    def __post_init__(self) -> None:
        self.id = validate_non_empty_str(self.id, "subtask.id")
        self.title = validate_non_empty_str(self.title, "subtask.title")
        if not is_strict_int(self.xp_share) or self.xp_share < 0:
            raise ValueError(
                f"'subtask.xp_share' must be a non-negative integer, got {self.xp_share!r}."
            )
        if not isinstance(self.is_completed, bool):
            raise ValueError("'subtask.is_completed' must be a boolean.")
        if self.completed_at is not None:
            self.completed_at = validate_iso_datetime(self.completed_at, "subtask.completed_at")
        if not self.is_completed and self.completed_at is not None:
            raise ValueError("Incomplete subtask cannot have a 'completed_at' timestamp.")

    @classmethod
    def from_dict(cls, data: Any) -> Subtask:
        if not isinstance(data, dict):
            raise ValueError("Subtask item must be a JSON object.")
        for req in ("id", "title", "xp_share"):
            if req not in data:
                raise ValueError(f"Subtask is missing required field '{req}'.")
        return cls(
            id=data["id"],
            title=data["title"],
            xp_share=data["xp_share"],
            is_completed=data.get("is_completed", False),
            completed_at=data.get("completed_at"),
        )

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "title": self.title,
            "xp_share": self.xp_share,
            "is_completed": self.is_completed,
        }
        if self.completed_at is not None:
            payload["completed_at"] = self.completed_at
        return payload


def build_subtasks_for_quest(
    subtask_titles: Sequence[str] | None,
    total_xp: int,
    existing_subtasks: Sequence[Subtask] | None = None,
) -> list[Subtask]:
    """Build validated `Subtask` items with split XP, preserving completion state on edit."""
    if not subtask_titles:
        return []

    clean_titles: list[str] = []
    for raw_title in subtask_titles:
        if not isinstance(raw_title, str):
            raise ValueError("Subtask title must be a string.")
        stripped = raw_title.strip()
        if stripped:
            clean_titles.append(stripped)

    if not clean_titles:
        return []

    shares = allocate_subtask_xp(total_xp, len(clean_titles))
    existing_pool = list(existing_subtasks) if existing_subtasks else []
    used_indices: set[int] = set()
    used_ids: set[str] = set()
    result: list[Subtask] = []

    for idx, title in enumerate(clean_titles):
        matched: Subtask | None = None
        for ex_idx, ex in enumerate(existing_pool):
            if ex_idx not in used_indices and ex.title.lower() == title.lower():
                matched = ex
                used_indices.add(ex_idx)
                break

        if matched is not None and matched.id not in used_ids:
            st_id = matched.id
            is_done = matched.is_completed
            done_at = matched.completed_at
        else:
            st_id = generate_id("st")
            while st_id in used_ids:
                st_id = generate_id("st")
            is_done = False
            done_at = None

        used_ids.add(st_id)
        result.append(
            Subtask(
                id=st_id,
                title=title,
                xp_share=shares[idx],
                is_completed=is_done,
                completed_at=done_at,
            )
        )
    return result


def _validate_subtasks_collection(subtasks: Any, expected_total_xp: int) -> list[Subtask]:
    if subtasks is None:
        return []
    if not isinstance(subtasks, list):
        raise ValueError("'subtasks' must be a list of Subtask items.")
    seen_ids: set[str] = set()
    validated: list[Subtask] = []
    for item in subtasks:
        st = item if isinstance(item, Subtask) else Subtask.from_dict(item)
        if st.id in seen_ids:
            raise ValueError(f"Duplicate subtask id {st.id!r} within quest.")
        seen_ids.add(st.id)
        validated.append(st)
    if validated:
        share_sum = sum(st.xp_share for st in validated)
        if share_sum != expected_total_xp:
            raise ValueError(
                f"Subtask XP shares sum to {share_sum}, expected quest XP {expected_total_xp}."
            )
    return validated


@dataclass
class Quest:
    """Represents an active (or archived) one-time normal quest."""

    id: str
    title: str
    category: str
    difficulty: str
    xp_reward: int
    created_at: str
    description: str = ""
    start_date: str | None = None
    deadline: str | None = None
    subtasks: list[Subtask] = field(default_factory=list)
    is_archived: bool = False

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
        self.start_date = validate_optional_iso_date(self.start_date, "start_date")
        self.deadline = validate_optional_iso_date(self.deadline, "deadline")
        if self.start_date is not None and self.deadline is not None:
            if date.fromisoformat(self.deadline) < date.fromisoformat(self.start_date):
                raise ValueError("'deadline' cannot be earlier than 'start_date'.")
        self.subtasks = _validate_subtasks_collection(self.subtasks, self.xp_reward)
        if not isinstance(self.is_archived, bool):
            raise ValueError("'is_archived' must be a boolean.")

    @property
    def earned_subtask_xp(self) -> int:
        """Return total XP already earned from checked-off subtasks on this active quest."""
        return sum(st.xp_share for st in self.subtasks if st.is_completed)

    @property
    def remaining_xp(self) -> int:
        """Return unpaid XP remaining upon full completion of this quest."""
        return max(0, self.xp_reward - self.earned_subtask_xp)

    @property
    def completed_subtasks_count(self) -> int:
        return sum(1 for st in self.subtasks if st.is_completed)

    @property
    def total_subtasks_count(self) -> int:
        return len(self.subtasks)

    @property
    def progress_percentage(self) -> float:
        """Return 0..100 completion percentage derived from subtasks."""
        if not self.subtasks:
            return 0.0
        return (self.completed_subtasks_count / len(self.subtasks)) * 100.0

    def days_until_deadline(self, today: date | datetime | str | None = None) -> int | None:
        """Return signed day count until deadline (<0 overdue, 0 due today)."""
        if self.deadline is None:
            return None
        ref = _resolve_ref_date(today)
        return (date.fromisoformat(self.deadline) - ref).days

    def urgency_state(self, today: date | datetime | str | None = None) -> str:
        """Return 'overdue', 'due_soon' (0–1 days left), 'scheduled', or 'none'."""
        days_left = self.days_until_deadline(today)
        if days_left is None:
            return "none"
        if days_left < 0:
            return "overdue"
        if days_left <= 1:
            return "due_soon"
        return "scheduled"

    def timeline_elapsed_percentage(
        self,
        today: date | datetime | str | None = None,
    ) -> float | None:
        """Return 0..100 elapsed timeframe percentage when `deadline` is configured."""
        if self.deadline is None:
            return None
        ref = _resolve_ref_date(today)
        due = date.fromisoformat(self.deadline)
        start = (
            date.fromisoformat(self.start_date)
            if self.start_date is not None
            else datetime.fromisoformat(self.created_at).date()
        )
        if due <= start:
            return 100.0 if ref >= due else 0.0
        total_days = (due - start).days
        elapsed_days = (ref - start).days
        return max(0.0, min(100.0, (elapsed_days / total_days) * 100.0))

    @classmethod
    def create(
        cls,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        quest_id: str | None = None,
        now: datetime | None = None,
        start_date: str | None = None,
        deadline: str | None = None,
        subtask_titles: Sequence[str] | None = None,
        is_archived: bool = False,
    ) -> Quest:
        """Create a new active normal Quest with automatic ID, XP, subtasks, and timestamp."""
        validated_difficulty = validate_difficulty(difficulty)
        xp_reward = DIFFICULTY_XP[validated_difficulty]
        subtasks = build_subtasks_for_quest(subtask_titles, xp_reward)
        return cls(
            id=quest_id if quest_id is not None else generate_id("q"),
            title=title,
            description=description,
            category=category,
            difficulty=validated_difficulty,
            xp_reward=xp_reward,
            created_at=format_local_datetime(now),
            start_date=start_date,
            deadline=deadline,
            subtasks=subtasks,
            is_archived=is_archived,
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
        raw_subtasks = data.get("subtasks", [])
        if not isinstance(raw_subtasks, list):
            raise ValueError("Quest 'subtasks' must be a JSON array.")
        subtasks = [Subtask.from_dict(item) for item in raw_subtasks]
        return cls(
            id=data["id"],
            title=data["title"],
            description=description,
            category=data["category"],
            difficulty=data["difficulty"],
            xp_reward=data["xp_reward"],
            created_at=data["created_at"],
            start_date=data.get("start_date"),
            deadline=data.get("deadline"),
            subtasks=subtasks,
            is_archived=data.get("is_archived", False),
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the Quest to a JSON-compatible dictionary."""
        payload: dict[str, Any] = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "difficulty": self.difficulty,
            "xp_reward": self.xp_reward,
            "created_at": self.created_at,
        }
        if self.start_date is not None:
            payload["start_date"] = self.start_date
        if self.deadline is not None:
            payload["deadline"] = self.deadline
        if self.subtasks:
            payload["subtasks"] = [st.to_dict() for st in self.subtasks]
        if self.is_archived:
            payload["is_archived"] = True
        return payload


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
    description: str = ""
    start_date: str | None = None
    deadline: str | None = None
    subtasks: list[Subtask] = field(default_factory=list)
    is_archived: bool = False

    def __post_init__(self) -> None:
        self.id = validate_non_empty_str(self.id, "id")
        self.quest_id = validate_non_empty_str(self.quest_id, "quest_id")
        self.title = validate_non_empty_str(self.title, "title")
        if self.description is None:
            self.description = ""
        if not isinstance(self.description, str):
            raise ValueError("'description' must be a string.")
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
        self.start_date = validate_optional_iso_date(self.start_date, "start_date")
        self.deadline = validate_optional_iso_date(self.deadline, "deadline")
        if self.start_date is not None and self.deadline is not None:
            if date.fromisoformat(self.deadline) < date.fromisoformat(self.start_date):
                raise ValueError("'deadline' cannot be earlier than 'start_date'.")
        self.subtasks = _validate_subtasks_collection(self.subtasks, self.xp_awarded)
        if not isinstance(self.is_archived, bool):
            raise ValueError("'is_archived' must be a boolean.")

    @property
    def completed_on_time(self) -> bool:
        """Return True if this quest had a deadline and was completed on or before it."""
        if self.deadline is None:
            return False
        completed_date = datetime.fromisoformat(self.completed_at).date()
        return completed_date <= date.fromisoformat(self.deadline)

    @classmethod
    def from_quest(
        cls,
        quest: Quest,
        record_id: str | None = None,
        completed_at: datetime | None = None,
    ) -> QuestHistoryRecord:
        """Create a completion history snapshot from an active normal Quest."""
        completed_iso = format_local_datetime(completed_at)
        finalized_subtasks = [
            Subtask(
                id=st.id,
                title=st.title,
                xp_share=st.xp_share,
                is_completed=True,
                completed_at=st.completed_at if st.is_completed and st.completed_at else completed_iso,
            )
            for st in quest.subtasks
        ]
        return cls(
            id=record_id if record_id is not None else generate_id("qh"),
            quest_id=quest.id,
            title=quest.title,
            description=quest.description,
            category=quest.category,
            difficulty=quest.difficulty,
            xp_awarded=quest.xp_reward,
            created_at=quest.created_at,
            completed_at=completed_iso,
            is_hidden=False,
            start_date=quest.start_date,
            deadline=quest.deadline,
            subtasks=finalized_subtasks,
            is_archived=False,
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
        raw_subtasks = data.get("subtasks", [])
        if not isinstance(raw_subtasks, list):
            raise ValueError("QuestHistoryRecord 'subtasks' must be a JSON array.")
        subtasks = [Subtask.from_dict(item) for item in raw_subtasks]
        return cls(
            id=data["id"],
            quest_id=data["quest_id"],
            title=data["title"],
            description=data.get("description", "") or "",
            category=data["category"],
            difficulty=data["difficulty"],
            xp_awarded=data["xp_awarded"],
            created_at=data["created_at"],
            completed_at=data["completed_at"],
            is_hidden=data.get("is_hidden", False),
            start_date=data.get("start_date"),
            deadline=data.get("deadline"),
            subtasks=subtasks,
            is_archived=data.get("is_archived", False),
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
        if self.description:
            payload["description"] = self.description
        if self.start_date is not None:
            payload["start_date"] = self.start_date
        if self.deadline is not None:
            payload["deadline"] = self.deadline
        if self.subtasks:
            payload["subtasks"] = [st.to_dict() for st in self.subtasks]
        if self.is_hidden:
            payload["is_hidden"] = True
        if self.is_archived:
            payload["is_archived"] = True
        return payload
