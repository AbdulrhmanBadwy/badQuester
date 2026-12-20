"""Statistics and progress summary calculation service for badQuester."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from src.models.daily_quest import DailyQuest
from src.models.player import Player
from src.models.quest import Quest, DIFFICULTY_XP, QUEST_CATEGORIES
from src.services.achievement_service import AchievementService, AchievementSummary
from src.services.progress_review import ProgressReview, build_review
from src.services.monthly_archive_service import MonthlyArchiveSettings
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
class DailyActivityPoint:
    """Single day bucket for the 7-day weekly activity bar chart."""

    day_label: str  # "MON".."SUN"
    iso_date: str
    count: int
    is_today: bool
    is_weekend: bool


@dataclass(frozen=True)
class WeeklyXPPoint:
    """Single ISO-week bucket for the 6-week XP history bar chart."""

    week_label: str  # e.g. "W49"
    xp: int
    is_current_week: bool
    is_peak: bool
    iso_week: int = 0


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
    review: ProgressReview
    xp_last_7_days: int = 0
    completion_rate: float = 0.0
    completions_last_30_days: int = 0
    best_streak_label: str = "ALL-TIME"
    weekly_activity: list[DailyActivityPoint] = field(default_factory=list)
    weekly_activity_avg: float = 0.0
    xp_history_6_weeks: list[WeeklyXPPoint] = field(default_factory=list)
    xp_history_peak: int = 0
    achievement_summary: AchievementSummary | None = None
    overdue_quests_count: int = 0
    due_soon_quests_count: int = 0
    best_streak_end: date | None = None


@dataclass(frozen=True)
class DashboardSnapshot:
    player: Player
    summary: StatisticsSummary
    active: tuple[Quest, ...]
    daily: tuple[DailyQuest, ...]
    checked_in: frozenset[str]
    language: str = "en"
    monthly: MonthlyArchiveSettings = field(default_factory=lambda: MonthlyArchiveSettings(True, None))


class StatisticsService:
    """Aggregates XP, streak, quest counts, breakdowns, achievements, and recent activity."""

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

    @staticmethod
    def _collect_task_completion_dates(data: AppData) -> list[date]:
        """Return local dates for all full quest and daily quest completions."""
        dates: list[date] = []
        for record in data.quest_history:
            dates.append(datetime.fromisoformat(record.completed_at).date())
        for record in data.daily_completions:
            dates.append(date.fromisoformat(record.completed_date))
        return dates

    @staticmethod
    def _collect_xp_events(data: AppData) -> list[tuple[date, int]]:
        """Return (local_date, xp_awarded) tuples summing strictly to total XP."""
        events: list[tuple[date, int]] = []
        for record in data.quest_history:
            if record.subtasks:
                for st in record.subtasks:
                    ev_dt = (
                        datetime.fromisoformat(st.completed_at).date()
                        if st.completed_at
                        else datetime.fromisoformat(record.completed_at).date()
                    )
                    events.append((ev_dt, st.xp_share))
            else:
                events.append(
                    (datetime.fromisoformat(record.completed_at).date(), record.xp_awarded)
                )

        for record in data.daily_completions:
            events.append((date.fromisoformat(record.completed_date), record.xp_awarded))

        for quest in data.quests:
            for st in quest.subtasks:
                if st.is_completed and st.xp_share > 0:
                    ev_dt = (
                        datetime.fromisoformat(st.completed_at).date()
                        if st.completed_at
                        else datetime.fromisoformat(quest.created_at).date()
                    )
                    events.append((ev_dt, st.xp_share))

        for ach in data.achievements:
            events.append((datetime.fromisoformat(ach.unlocked_at).date(), ach.xp_awarded))

        return events

    @classmethod
    def calculate_weekly_activity(
        cls,
        data: AppData,
        today: date | datetime | str | None = None,
    ) -> tuple[list[DailyActivityPoint], float]:
        """Calculate Mon..Sun daily completion counts for the week containing `today`."""
        ref_today = StreakService._resolve_today(today)
        monday = ref_today - timedelta(days=ref_today.weekday())
        day_labels = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")

        counts_by_day: dict[date, int] = {}
        for event_date in cls._collect_task_completion_dates(data):
            counts_by_day[event_date] = counts_by_day.get(event_date, 0) + 1

        points: list[DailyActivityPoint] = []
        total_week = 0
        for offset in range(7):
            day = monday + timedelta(days=offset)
            count = counts_by_day.get(day, 0)
            total_week += count
            points.append(
                DailyActivityPoint(
                    day_label=day_labels[offset],
                    iso_date=day.isoformat(),
                    count=count,
                    is_today=(day == ref_today),
                    is_weekend=(offset >= 5),
                )
            )
        return points, total_week / 7.0

    @classmethod
    def calculate_xp_history_6_weeks(
        cls,
        data: AppData,
        today: date | datetime | str | None = None,
    ) -> tuple[list[WeeklyXPPoint], int]:
        """Calculate XP totals for the 6 ISO weeks ending with `today`'s ISO week."""
        ref_today = StreakService._resolve_today(today)
        current_monday = ref_today - timedelta(days=ref_today.weekday())
        week_mondays = [current_monday - timedelta(weeks=5 - idx) for idx in range(6)]
        xp_by_monday: dict[date, int] = {m: 0 for m in week_mondays}

        for event_date, xp in cls._collect_xp_events(data):
            event_monday = event_date - timedelta(days=event_date.weekday())
            if event_monday in xp_by_monday:
                xp_by_monday[event_monday] += xp

        raw_values = [xp_by_monday[m] for m in week_mondays]
        peak_xp = max(raw_values) if raw_values else 0

        peak_idx: int | None = None
        if peak_xp > 0:
            non_current_peaks = [
                idx for idx, val in enumerate(raw_values[:-1]) if val == peak_xp
            ]
            if non_current_peaks:
                peak_idx = non_current_peaks[-1]
            else:
                peak_idx = 5

        points: list[WeeklyXPPoint] = []
        for idx, monday in enumerate(week_mondays):
            iso_week = monday.isocalendar().week
            points.append(
                WeeklyXPPoint(
                    week_label=f"W{iso_week:02d}",
                    xp=raw_values[idx],
                    is_current_week=(idx == 5),
                    is_peak=(idx == peak_idx),
                    iso_week=iso_week,
                )
            )
        return points, peak_xp

    @staticmethod
    def calculate_best_streak_label(data: AppData) -> str:
        """Return 'MMM YYYY' for when the longest streak ended, or 'ALL-TIME' if empty."""
        best_end = StatisticsService.calculate_best_streak_end(data)
        return best_end.strftime("%b %Y").upper() if best_end else "ALL-TIME"

    @staticmethod
    def calculate_best_streak_end(data: AppData) -> date | None:
        """Expose the same best-run endpoint without presentation formatting."""
        unique_dates = StreakService.collect_unique_completion_dates(
            quest_history=data.quest_history,
            daily_completions=data.daily_completions,
            active_quests=data.quests,
        )
        if not unique_dates:
            return None

        longest = 1
        best_end = unique_dates[0]
        current_run = 1
        for idx in range(1, len(unique_dates)):
            if unique_dates[idx] - unique_dates[idx - 1] == timedelta(days=1):
                current_run += 1
                if current_run >= longest:
                    longest = current_run
                    best_end = unique_dates[idx]
            else:
                current_run = 1
                if longest == 1:
                    best_end = unique_dates[idx]
        return best_end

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
        ach_summary = AchievementService.calculate_summary_from_data(data, today=ref_today)

        active_non_archived_quests = [q for q in data.quests if not q.is_archived]
        overdue_count = sum(
            1 for q in active_non_archived_quests if q.urgency_state(ref_today) == "overdue"
        )
        due_soon_count = sum(
            1 for q in active_non_archived_quests if q.urgency_state(ref_today) == "due_soon"
        )

        active_daily_ids = {dq.id for dq in data.daily_quests if dq.is_active}
        completed_today_records = [
            dc for dc in data.daily_completions if dc.completed_date == today_iso
        ]
        active_daily_completed_today = sum(
            1 for dc in completed_today_records if dc.daily_quest_id in active_daily_ids
        )

        completed_normal = len(data.quest_history)
        daily_count = len(data.daily_completions)
        total_completions = completed_normal + daily_count

        xp_events = cls._collect_xp_events(data)
        task_dates = cls._collect_task_completion_dates(data)
        counts = Counter(task_dates)
        xp_by_date: Counter[date] = Counter()
        for day, amount in xp_events:
            xp_by_date[day] += amount
        active_dates = set(StreakService.collect_unique_completion_dates(
            data.quest_history, data.daily_completions, data.quests
        ))
        cutoff_7d = ref_today - timedelta(days=6)
        cutoff_30d = ref_today - timedelta(days=29)
        xp_last_7_days = sum(
            xp for ev_date, xp in xp_events if cutoff_7d <= ev_date <= ref_today
        )
        completions_last_30_days = sum(
            1 for ev_date in task_dates if cutoff_30d <= ev_date <= ref_today
        )

        pending_daily_today = max(0, len(active_daily_ids) - active_daily_completed_today)
        total_tracked = total_completions + len(active_non_archived_quests) + pending_daily_today
        completion_rate = (
            (total_completions / total_tracked * 100.0) if total_tracked > 0 else 0.0
        )

        weekly_activity, weekly_avg = cls.calculate_weekly_activity(data, today=ref_today)
        xp_history, xp_peak = cls.calculate_xp_history_6_weeks(data, today=ref_today)
        best_streak_end = cls.calculate_best_streak_end(data)
        best_streak_label = best_streak_end.strftime("%b %Y").upper() if best_streak_end else "ALL-TIME"

        return StatisticsSummary(
            review=build_review(data, ref_today, counts, xp_by_date, active_dates),
            level_progress=level_progress,
            streak=streak_info,
            active_normal_quests_count=len(active_non_archived_quests),
            active_daily_quests_count=len(active_daily_ids),
            active_daily_completed_today=active_daily_completed_today,
            daily_completions_today=len(completed_today_records),
            completed_normal_quests=completed_normal,
            daily_completions_count=daily_count,
            total_completions=total_completions,
            completions_by_category=cls.calculate_category_counts(data),
            completions_by_difficulty=cls.calculate_difficulty_counts(data),
            recent_activity=cls.build_recent_activity(data, limit=recent_limit),
            xp_last_7_days=xp_last_7_days,
            completion_rate=completion_rate,
            completions_last_30_days=completions_last_30_days,
            best_streak_label=best_streak_label,
            best_streak_end=best_streak_end,
            weekly_activity=weekly_activity,
            weekly_activity_avg=weekly_avg,
            xp_history_6_weeks=xp_history,
            xp_history_peak=xp_peak,
            achievement_summary=ach_summary,
            overdue_quests_count=overdue_count,
            due_soon_quests_count=due_soon_count,
        )

    # ------------------------------------------------------------------
    # Storage-Backed Convenience Methods
    # ------------------------------------------------------------------

    def _load_data(self) -> AppData:
        try:
            return self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    def dashboard_snapshot(self, today: date) -> DashboardSnapshot:
        """Project the shell and Dashboard from the same validated revision."""
        data = self._load_data()
        stamp = today.isoformat()
        return DashboardSnapshot(
            data.player,
            self.calculate_summary_from_data(data, today=today, recent_limit=5),
            tuple(q for q in data.quests if not q.is_archived),
            tuple(q for q in data.daily_quests if q.is_active),
            frozenset(r.daily_quest_id for r in data.daily_completions if r.completed_date == stamp),
            data.settings.get("language", "en"),
            MonthlyArchiveSettings.from_data(data),
        )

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
