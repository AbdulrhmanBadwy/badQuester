"""Statistics and progress summary calculation service for badQuester."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from src.models.daily_quest import DailyQuest
from src.models.quest import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services.quest_service import QuestServiceError
from src.services.streak_service import StreakInfo, StreakService
from src.services.xp_service import LevelProgress, XPService
from src.storage.json_manager import AppData, JsonManager, StorageError

XP_TO_DIFFICULTY: dict[int, str] = {xp: diff for diff, xp in DIFFICULTY_XP.items()}


@dataclass(frozen=True)
class ActivityItem:
    """Unified representation of a recent normal or daily quest completion."""

    record_id: str
    quest_id: str
    title: str
    quest_type: str  # "Normal" or "Daily"
    category: str
    difficulty: str
    xp_awarded: int
    completed_at: str


@dataclass(frozen=True)
class StatisticsSummary:
    """Complete calculated statistics snapshot for Dashboard and Statistics screens."""

    level_progress: LevelProgress
    streak: StreakInfo
    active_normal_quests_count: int
    active_daily_quests_count: int
    active_daily_completed_today: int
    daily_completions_today: int
    completed_normal_quests: int
    daily_completions_count: int
    total_completions: int
    completions_by_category: dict[str, int]
    completions_by_difficulty: dict[str, int]
    recent_activity: list[ActivityItem]


class StatisticsService:
    """Aggregates XP, streak, quest counts, breakdowns, and recent activity."""

    def __init__(self, storage: JsonManager | None = None) -> None:
        self._storage: JsonManager = storage if storage is not None else JsonManager()

    # ------------------------------------------------------------------
    # Pure Calculation Methods (Stateless)
    # ------------------------------------------------------------------

    @staticmethod
    def calculate_category_counts(data: AppData) -> dict[str, int]:
        """Count all normal and daily quest completions grouped by category."""
        counts: dict[str, int] = {category: 0 for category in QUEST_CATEGORIES}
        daily_map: dict[str, DailyQuest] = {dq.id: dq for dq in data.daily_quests}

        for record in data.quest_history:
            counts[record.category] = counts.get(record.category, 0) + 1

        for record in data.daily_completions:
            dq = daily_map.get(record.daily_quest_id)
            category = dq.category if dq is not None else "Other"
            counts[category] = counts.get(category, 0) + 1

        return counts

    @staticmethod
    def calculate_difficulty_counts(data: AppData) -> dict[str, int]:
        """Count all normal and daily quest completions grouped by difficulty."""
        counts: dict[str, int] = {difficulty: 0 for difficulty in DIFFICULTY_XP}
        daily_map: dict[str, DailyQuest] = {dq.id: dq for dq in data.daily_quests}

        for record in data.quest_history:
            counts[record.difficulty] = counts.get(record.difficulty, 0) + 1

        for record in data.daily_completions:
            # Derive historical difficulty from xp_awarded so later quest edits
            # do not retroactively alter historical difficulty breakdowns.
            difficulty = XP_TO_DIFFICULTY.get(record.xp_awarded)
            if difficulty is None:
                dq = daily_map.get(record.daily_quest_id)
                difficulty = dq.difficulty if dq is not None else "Easy"
            counts[difficulty] = counts.get(difficulty, 0) + 1

        return counts

    @staticmethod
    def build_recent_activity(
        data: AppData,
        limit: int | None = 10,
    ) -> list[ActivityItem]:
        """Build a reverse-chronological list of normal and daily completion records."""
        if limit is not None and limit <= 0:
            return []

        daily_map: dict[str, DailyQuest] = {dq.id: dq for dq in data.daily_quests}
        items: list[ActivityItem] = []

        for record in data.quest_history:
            items.append(
                ActivityItem(
                    record_id=record.id,
                    quest_id=record.quest_id,
                    title=record.title,
                    quest_type="Normal",
                    category=record.category,
                    difficulty=record.difficulty,
                    xp_awarded=record.xp_awarded,
                    completed_at=record.completed_at,
                )
            )

        for record in data.daily_completions:
            dq = daily_map.get(record.daily_quest_id)
            title = dq.title if dq is not None else record.daily_quest_id
            category = dq.category if dq is not None else "Other"
            difficulty = XP_TO_DIFFICULTY.get(
                record.xp_awarded,
                dq.difficulty if dq is not None else "Easy",
            )
            items.append(
                ActivityItem(
                    record_id=record.id,
                    quest_id=record.daily_quest_id,
                    title=title,
                    quest_type="Daily",
                    category=category,
                    difficulty=difficulty,
                    xp_awarded=record.xp_awarded,
                    completed_at=record.completed_at,
                )
            )

        items.sort(
            key=lambda item: datetime.fromisoformat(item.completed_at),
            reverse=True,
        )
        if limit is not None:
            return items[:limit]
        return items

    @classmethod
    def calculate_summary_from_data(
        cls,
        data: AppData,
        today: date | datetime | str | None = None,
        recent_limit: int | None = 10,
    ) -> StatisticsSummary:
        """Compute a full StatisticsSummary from an already-loaded AppData snapshot."""
        ref_today = StreakService._resolve_today(today)
        today_iso = ref_today.isoformat()

        level_progress = XPService.calculate_progress_from_data(data)
        streak_info = StreakService.calculate_streak_from_data(data, today=ref_today)

        active_daily_ids = {dq.id for dq in data.daily_quests if dq.is_active}
        completed_today_records = [
            dc for dc in data.daily_completions if dc.completed_date == today_iso
        ]
        active_daily_completed_today = sum(
            1 for dc in completed_today_records if dc.daily_quest_id in active_daily_ids
        )

        completed_normal = len(data.quest_history)
        daily_count = len(data.daily_completions)

        return StatisticsSummary(
            level_progress=level_progress,
            streak=streak_info,
            active_normal_quests_count=len(data.quests),
            active_daily_quests_count=len(active_daily_ids),
            active_daily_completed_today=active_daily_completed_today,
            daily_completions_today=len(completed_today_records),
            completed_normal_quests=completed_normal,
            daily_completions_count=daily_count,
            total_completions=completed_normal + daily_count,
            completions_by_category=cls.calculate_category_counts(data),
            completions_by_difficulty=cls.calculate_difficulty_counts(data),
            recent_activity=cls.build_recent_activity(data, limit=recent_limit),
        )

    # ------------------------------------------------------------------
    # Storage-Backed Convenience Methods
    # ------------------------------------------------------------------

    def _load_data(self) -> AppData:
        try:
            return self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    def get_statistics_summary(
        self,
        today: date | datetime | str | None = None,
        recent_limit: int | None = 10,
    ) -> StatisticsSummary:
        """Load current data.json once and return a complete StatisticsSummary."""
        data = self._load_data()
        return self.calculate_summary_from_data(
            data=data,
            today=today,
            recent_limit=recent_limit,
        )

    def get_category_statistics(self) -> dict[str, int]:
        """Return completion counts grouped by all six quest categories."""
        return self.calculate_category_counts(self._load_data())

    def get_difficulty_statistics(self) -> dict[str, int]:
        """Return completion counts grouped by Easy, Medium, and Hard."""
        return self.calculate_difficulty_counts(self._load_data())

    def get_recent_activity(self, limit: int | None = 10) -> list[ActivityItem]:
        """Return the most recent quest completion records."""
        return self.build_recent_activity(self._load_data(), limit=limit)
