"""Centralized XP and level calculation service for badQuester."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from src.models.achievement import AchievementUnlockRecord
from src.models.daily_quest import DailyCompletionRecord
from src.models.quest import (
    DIFFICULTY_XP,
    Quest,
    QuestHistoryRecord,
    is_strict_int,
    xp_for_difficulty,
)
from src.storage.json_manager import AppData, JsonManager, StorageError

XP_PER_LEVEL: int = 100


@dataclass(frozen=True)
class LevelProgress:
    """Immutable snapshot of calculated player XP and level progression."""

    total_xp: int
    normal_quest_xp: int
    daily_quest_xp: int
    current_level: int
    current_level_start_xp: int
    next_level_xp: int
    xp_in_current_level: int
    xp_to_next_level: int
    progress_percentage: float
    active_subtask_xp: int = 0
    achievement_xp: int = 0


@dataclass(frozen=True)
class LevelTransition:
    """Represents level progression before and after earning XP."""

    previous_xp: int
    added_xp: int
    new_total_xp: int
    previous_level: int
    new_level: int
    levels_gained: int

    @property
    def leveled_up(self) -> bool:
        """Return True if at least one level was gained."""
        return self.levels_gained > 0


class XPService:
    """Single source of truth for XP rewards, total XP, and level progression."""

    def __init__(self, storage: JsonManager | None = None) -> None:
        self._storage: JsonManager = storage if storage is not None else JsonManager()

    # ------------------------------------------------------------------
    # Pure Calculation Methods (Stateless)
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_non_negative_xp(value: int, field_name: str = "total_xp") -> int:
        if not is_strict_int(value) or value < 0:
            raise ValueError(f"'{field_name}' must be a non-negative integer, got {value!r}.")
        return value

    @staticmethod
    def get_xp_reward(difficulty: str) -> int:
        """Return the fixed XP reward for Easy (10), Medium (25), or Hard (50)."""
        return xp_for_difficulty(difficulty)

    @staticmethod
    def get_difficulty_xp_map() -> dict[str, int]:
        """Return a copy of the fixed difficulty-to-XP reward mapping."""
        return dict(DIFFICULTY_XP)

    @classmethod
    def calculate_total_xp_from_records(
        cls,
        quest_history: Iterable[QuestHistoryRecord],
        daily_completions: Iterable[DailyCompletionRecord],
    ) -> tuple[int, int, int]:
        """Return (mission_xp, normal_quest_xp, daily_quest_xp) from completion records."""
        normal_xp = sum(record.xp_awarded for record in quest_history)
        daily_xp = sum(record.xp_awarded for record in daily_completions)
        cls._validate_non_negative_xp(normal_xp, "normal_quest_xp")
        cls._validate_non_negative_xp(daily_xp, "daily_quest_xp")
        return normal_xp + daily_xp, normal_xp, daily_xp

    @classmethod
    def calculate_xp_breakdown(
        cls,
        quest_history: Iterable[QuestHistoryRecord],
        daily_completions: Iterable[DailyCompletionRecord],
        active_quests: Iterable[Quest] = (),
        achievements: Iterable[AchievementUnlockRecord] = (),
    ) -> tuple[int, int, int, int, int]:
        """Return (total_xp, normal_xp, daily_xp, active_subtask_xp, achievement_xp)."""
        _, normal_xp, daily_xp = cls.calculate_total_xp_from_records(
            quest_history=quest_history,
            daily_completions=daily_completions,
        )
        subtask_xp = sum(q.earned_subtask_xp for q in active_quests)
        ach_xp = sum(a.xp_awarded for a in achievements)
        cls._validate_non_negative_xp(subtask_xp, "active_subtask_xp")
        cls._validate_non_negative_xp(ach_xp, "achievement_xp")
        total = normal_xp + daily_xp + subtask_xp + ach_xp
        return total, normal_xp, daily_xp, subtask_xp, ach_xp

    @classmethod
    def calculate_level(cls, total_xp: int) -> int:
        """Calculate the current level from total XP (0–99 -> Lv 1, +1 per 100 XP)."""
        cls._validate_non_negative_xp(total_xp)
        return (total_xp // XP_PER_LEVEL) + 1

    @classmethod
    def calculate_xp_to_next_level(cls, total_xp: int) -> int:
        """Return remaining XP required to reach the next level threshold (1..100)."""
        cls._validate_non_negative_xp(total_xp)
        next_threshold = cls.calculate_level(total_xp) * XP_PER_LEVEL
        return next_threshold - total_xp

    @classmethod
    def calculate_progress_percentage(cls, total_xp: int) -> float:
        """Return percentage progress (0.0 to 99.0) within the current level."""
        cls._validate_non_negative_xp(total_xp)
        xp_in_level = total_xp % XP_PER_LEVEL
        return (xp_in_level / XP_PER_LEVEL) * 100.0

    @classmethod
    def calculate_progress_from_xp(
        cls,
        total_xp: int,
        normal_quest_xp: int | None = None,
        daily_quest_xp: int | None = None,
        active_subtask_xp: int = 0,
        achievement_xp: int = 0,
    ) -> LevelProgress:
        """Build a complete LevelProgress summary from an explicit total XP value."""
        cls._validate_non_negative_xp(total_xp)
        sub_xp = cls._validate_non_negative_xp(active_subtask_xp, "active_subtask_xp")
        ach_xp = cls._validate_non_negative_xp(achievement_xp, "achievement_xp")
        norm_xp = (
            max(0, total_xp - sub_xp - ach_xp)
            if normal_quest_xp is None
            else cls._validate_non_negative_xp(normal_quest_xp, "normal_quest_xp")
        )
        day_xp = (
            0
            if daily_quest_xp is None
            else cls._validate_non_negative_xp(daily_quest_xp, "daily_quest_xp")
        )
        if normal_quest_xp is not None or daily_quest_xp is not None:
            if norm_xp + day_xp + sub_xp + ach_xp != total_xp:
                raise ValueError(
                    f"XP components ({norm_xp} + {day_xp} + {sub_xp} + {ach_xp}) "
                    f"must equal total_xp ({total_xp})."
                )

        current_level = (total_xp // XP_PER_LEVEL) + 1
        level_start_xp = (current_level - 1) * XP_PER_LEVEL
        next_level_xp = current_level * XP_PER_LEVEL
        xp_in_level = total_xp - level_start_xp
        xp_to_next = next_level_xp - total_xp
        percentage = (xp_in_level / XP_PER_LEVEL) * 100.0

        return LevelProgress(
            total_xp=total_xp,
            normal_quest_xp=norm_xp,
            daily_quest_xp=day_xp,
            active_subtask_xp=sub_xp,
            achievement_xp=ach_xp,
            current_level=current_level,
            current_level_start_xp=level_start_xp,
            next_level_xp=next_level_xp,
            xp_in_current_level=xp_in_level,
            xp_to_next_level=xp_to_next,
            progress_percentage=percentage,
        )

    @classmethod
    def calculate_progress_from_data(cls, data: AppData) -> LevelProgress:
        """Calculate LevelProgress from an already-loaded AppData snapshot."""
        total_xp, normal_xp, daily_xp, subtask_xp, ach_xp = cls.calculate_xp_breakdown(
            quest_history=data.quest_history,
            daily_completions=data.daily_completions,
            active_quests=data.quests,
            achievements=data.achievements,
        )
        return cls.calculate_progress_from_xp(
            total_xp=total_xp,
            normal_quest_xp=normal_xp,
            daily_quest_xp=daily_xp,
            active_subtask_xp=subtask_xp,
            achievement_xp=ach_xp,
        )

    @classmethod
    def calculate_level_transition(cls, previous_xp: int, added_xp: int) -> LevelTransition:
        """Calculate level change (including multi-level jumps) after adding XP."""
        cls._validate_non_negative_xp(previous_xp, "previous_xp")
        cls._validate_non_negative_xp(added_xp, "added_xp")
        new_total_xp = previous_xp + added_xp
        prev_level = cls.calculate_level(previous_xp)
        new_level = cls.calculate_level(new_total_xp)
        return LevelTransition(
            previous_xp=previous_xp,
            added_xp=added_xp,
            new_total_xp=new_total_xp,
            previous_level=prev_level,
            new_level=new_level,
            levels_gained=new_level - prev_level,
        )

    # ------------------------------------------------------------------
    # Storage-Backed Convenience Methods
    # ------------------------------------------------------------------

    def get_level_progress(self) -> LevelProgress:
        """Load current completion records from storage and return LevelProgress."""
        from src.services.quest_service import QuestServiceError

        try:
            data = self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc
        return self.calculate_progress_from_data(data)

    def get_total_xp(self) -> int:
        """Return total XP earned across all stored completions, subtasks, and achievements."""
        return self.get_level_progress().total_xp

    def get_current_level(self) -> int:
        """Return the player's current level calculated from stored completions."""
        return self.get_level_progress().current_level

    def get_xp_to_next_level(self) -> int:
        """Return XP remaining until the player's next level threshold."""
        return self.get_level_progress().xp_to_next_level

    def get_level_progress_percentage(self) -> float:
        """Return percentage progress toward the next level from stored completions."""
        return self.get_level_progress().progress_percentage
