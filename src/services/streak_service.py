"""Centralized current and longest streak calculation service for badQuester."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable

from src.models.daily_quest import DailyCompletionRecord, validate_iso_date
from src.models.quest import QuestHistoryRecord
from src.services.quest_service import QuestServiceError
from src.storage.json_manager import AppData, JsonManager, StorageError


@dataclass(frozen=True)
class StreakInfo:
    """Immutable snapshot of calculated player streak metrics."""

    current_streak: int
    longest_streak: int
    total_streak_days: int
    completed_today: bool
    last_completion_date: str | None

    @property
    def is_active(self) -> bool:
        """Return True if the player currently holds a non-zero streak."""
        return self.current_streak > 0


class StreakService:
    """Single source of truth for streak day collection and streak calculations."""

    def __init__(self, storage: JsonManager | None = None) -> None:
        self._storage: JsonManager = storage if storage is not None else JsonManager()

    # ------------------------------------------------------------------
    # Pure Calculation Methods (Stateless)
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_today(today: date | datetime | str | None = None) -> date:
        """Normalize today into a local calendar date."""
        if today is None:
            return date.today()
        if isinstance(today, datetime):
            return today.date()
        if isinstance(today, date):
            return today
        validated = validate_iso_date(today, "today")
        return date.fromisoformat(validated)

    @staticmethod
    def collect_unique_completion_dates(
        quest_history: Iterable[QuestHistoryRecord],
        daily_completions: Iterable[DailyCompletionRecord],
    ) -> list[date]:
        """Combine normal and daily completion dates into sorted unique local dates."""
        unique_dates: set[date] = set()
        for record in quest_history:
            completed_dt = datetime.fromisoformat(record.completed_at)
            unique_dates.add(completed_dt.date())
        for record in daily_completions:
            completed_day = date.fromisoformat(record.completed_date)
            unique_dates.add(completed_day)
        return sorted(unique_dates)

    @classmethod
    def calculate_current_streak(
        cls,
        completion_dates: Iterable[date],
        today: date | datetime | str | None = None,
    ) -> int:
        """Calculate current consecutive achievement days as of `today`.

        - If completed today, count consecutive days backward starting from today.
        - If not completed today, but completed yesterday, the streak remains active
          for today and counts backward starting from yesterday.
        - If the latest completion is older than yesterday, current streak is 0.
        """
        ref_today = cls._resolve_today(today)
        eligible = sorted({d for d in completion_dates if d <= ref_today})
        if not eligible:
            return 0

        latest = eligible[-1]
        days_since_latest = (ref_today - latest).days
        if days_since_latest > 1:
            return 0

        streak = 1
        expected_prev = latest - timedelta(days=1)
        for idx in range(len(eligible) - 2, -1, -1):
            if eligible[idx] == expected_prev:
                streak += 1
                expected_prev -= timedelta(days=1)
            else:
                break
        return streak

    @staticmethod
    def calculate_longest_streak(completion_dates: Iterable[date]) -> int:
        """Calculate the longest historical sequence of consecutive completion days."""
        sorted_dates = sorted(set(completion_dates))
        if not sorted_dates:
            return 0

        longest = 1
        current_run = 1
        for idx in range(1, len(sorted_dates)):
            if sorted_dates[idx] - sorted_dates[idx - 1] == timedelta(days=1):
                current_run += 1
                if current_run > longest:
                    longest = current_run
            else:
                current_run = 1
        return longest

    @classmethod
    def calculate_streak_from_dates(
        cls,
        completion_dates: Iterable[date],
        today: date | datetime | str | None = None,
    ) -> StreakInfo:
        """Build a full StreakInfo summary from an iterable of completion dates."""
        ref_today = cls._resolve_today(today)
        unique_sorted = sorted(set(completion_dates))
        eligible = [d for d in unique_sorted if d <= ref_today]

        current = cls.calculate_current_streak(unique_sorted, today=ref_today)
        longest = cls.calculate_longest_streak(unique_sorted)
        completed_today = bool(eligible and eligible[-1] == ref_today)
        last_date_str = eligible[-1].isoformat() if eligible else None

        return StreakInfo(
            current_streak=current,
            longest_streak=longest,
            total_streak_days=len(unique_sorted),
            completed_today=completed_today,
            last_completion_date=last_date_str,
        )

    @classmethod
    def calculate_streak_from_data(
        cls,
        data: AppData,
        today: date | datetime | str | None = None,
    ) -> StreakInfo:
        """Calculate StreakInfo from an already-loaded AppData snapshot."""
        unique_dates = cls.collect_unique_completion_dates(
            quest_history=data.quest_history,
            daily_completions=data.daily_completions,
        )
        return cls.calculate_streak_from_dates(unique_dates, today=today)

    # ------------------------------------------------------------------
    # Storage-Backed Convenience Methods
    # ------------------------------------------------------------------

    def _load_data(self) -> AppData:
        try:
            return self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    def get_unique_completion_dates(self) -> list[date]:
        """Load completion history and return sorted unique local completion dates."""
        data = self._load_data()
        return self.collect_unique_completion_dates(
            quest_history=data.quest_history,
            daily_completions=data.daily_completions,
        )

    def get_streak_info(
        self,
        today: date | datetime | str | None = None,
    ) -> StreakInfo:
        """Load completion history from storage and return calculated StreakInfo."""
        data = self._load_data()
        return self.calculate_streak_from_data(data, today=today)

    def get_current_streak(
        self,
        today: date | datetime | str | None = None,
    ) -> int:
        """Return the player's current consecutive day streak as of `today`."""
        return self.get_streak_info(today=today).current_streak

    def get_longest_streak(self) -> int:
        """Return the player's all-time longest consecutive day streak."""
        return self.get_streak_info().longest_streak
