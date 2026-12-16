"""Achievement evaluation, progress calculation, and automatic badge unlocking service."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from typing import Callable

from src.models.achievement import (
    ACHIEVEMENT_CATALOG,
    TRACK_NAMES,
    AchievementDefinition,
    AchievementUnlockRecord,
)
from src.models.quest import DIFFICULTY_XP, generate_id
from src.services.streak_service import StreakService
from src.services.xp_service import XPService
from src.storage.json_manager import AppData, JsonManager, StorageError


@dataclass(frozen=True)
class AchievementStatus:
    """Calculated status and progress for a single catalog achievement."""

    definition: AchievementDefinition
    is_unlocked: bool
    unlocked_at: str | None
    xp_awarded: int
    current_value: int
    target_value: int
    progress_percentage: float


@dataclass(frozen=True)
class AchievementTrackStatus:
    metric: str
    ranks: tuple[AchievementStatus, ...]
    current: int
    best: int
    today_remaining: int | None

    @property
    def name(self) -> str:
        return TRACK_NAMES[self.metric]

    @property
    def next_rank(self) -> AchievementStatus | None:
        return next((rank for rank in self.ranks if not rank.is_unlocked), None)

    @property
    def remaining(self) -> int:
        target = self.next_rank
        return max(0, target.target_value - self.current) if target else 0

    @property
    def percentage(self) -> float:
        target = self.next_rank
        if not target:
            return 100.0
        # Level 1 is the starting point, not progress earned by a new player.
        baseline = 1 if self.metric == "level" else 0
        return min(100.0, 100 * (self.current - baseline) / (target.target_value - baseline))


@dataclass(frozen=True)
class AchievementSummary:
    """Complete snapshot of unlocked badges, bonus XP, and locked target progress."""

    unlocked_count: int
    total_count: int
    bonus_xp_earned: int
    unlocked_badges: list[AchievementStatus]
    locked_targets: list[AchievementStatus]
    all_statuses: list[AchievementStatus]
    tracks: tuple[AchievementTrackStatus, ...]

    @property
    def closest(self) -> AchievementTrackStatus | None:
        return max(
            (track for track in self.tracks if track.next_rank),
            key=lambda track: (track.percentage, track.today_remaining is not None),
            default=None,
        )


class AchievementService:
    """Evaluates milestone thresholds, persists unlocked badges, and reports target progress."""

    def __init__(self, storage: JsonManager | None = None) -> None:
        self._storage: JsonManager = storage if storage is not None else JsonManager()

    @staticmethod
    def compute_metrics(
        data: AppData,
        today: date | datetime | str | None = None,
    ) -> dict[str, int]:
        """Compute raw milestone counters from an already-loaded AppData snapshot."""
        day = StreakService._resolve_today(today)
        activity = StreakService.collect_unique_completion_dates(
            data.quest_history, data.daily_completions, data.quests,
        )
        streak = StreakService.calculate_streak_from_dates((d for d in activity if d <= day), day)
        counts = Counter(datetime.fromisoformat(r.completed_at).date() for r in data.quest_history)
        counts.update(date.fromisoformat(r.completed_date) for r in data.daily_completions)
        discipline = StreakService.calculate_streak_from_dates(
            (d for d, count in counts.items() if count >= 3 and d <= day), day,
        )

        total_completions = len(data.quest_history) + len(data.daily_completions)
        hard_xp = DIFFICULTY_XP["Hard"]
        hard_completions = sum(
            1 for r in data.quest_history if r.difficulty == "Hard"
        ) + sum(1 for dc in data.daily_completions if dc.xp_awarded == hard_xp)

        on_time_deadlines = sum(1 for r in data.quest_history if r.completed_on_time)

        completed_subtasks = sum(
            q.completed_subtasks_count for q in data.quests
        ) + sum(len(r.subtasks) for r in data.quest_history)

        mission_xp = (
            sum(r.xp_awarded for r in data.quest_history)
            + sum(dc.xp_awarded for dc in data.daily_completions)
            + sum(q.earned_subtask_xp for q in data.quests)
        )

        level_progress = XPService.calculate_progress_from_data(data)

        return {
            "best_streak": streak.longest_streak,
            "best_streak_current": streak.current_streak,
            "best_streak_today": int(not streak.completed_today),
            "daily_discipline": discipline.longest_streak,
            "daily_discipline_current": discipline.current_streak,
            "daily_discipline_today": max(0, 3 - counts[day]),
            "total_completions": total_completions,
            "hard_completions": hard_completions,
            "on_time_deadlines": on_time_deadlines,
            "completed_subtasks": completed_subtasks,
            "mission_xp": mission_xp,
            "level": level_progress.current_level,
        }

    @classmethod
    def calculate_summary_from_data(
        cls,
        data: AppData,
        today: date | datetime | str | None = None,
    ) -> AchievementSummary:
        """Build an AchievementSummary without mutating storage."""
        metrics = cls.compute_metrics(data, today=today)
        unlock_map: dict[str, AchievementUnlockRecord] = {
            rec.achievement_id: rec for rec in data.achievements
        }

        all_statuses: list[AchievementStatus] = []
        unlocked_badges: list[AchievementStatus] = []
        locked_targets: list[AchievementStatus] = []

        for defn in ACHIEVEMENT_CATALOG:
            raw_val = metrics.get(defn.metric_key, 0)
            rec = unlock_map.get(defn.id)
            if rec is not None:
                pct = 100.0
                curr = max(raw_val, defn.target_value)
                status = AchievementStatus(
                    definition=defn,
                    is_unlocked=True,
                    unlocked_at=rec.unlocked_at,
                    xp_awarded=rec.xp_awarded,
                    current_value=curr,
                    target_value=defn.target_value,
                    progress_percentage=pct,
                )
                unlocked_badges.append(status)
            else:
                curr = min(raw_val, defn.target_value)
                pct = (
                    min(100.0, (raw_val / defn.target_value) * 100.0)
                    if defn.target_value > 0
                    else 0.0
                )
                status = AchievementStatus(
                    definition=defn,
                    is_unlocked=False,
                    unlocked_at=None,
                    xp_awarded=defn.xp_reward,
                    current_value=curr,
                    target_value=defn.target_value,
                    progress_percentage=pct,
                )
                locked_targets.append(status)
            all_statuses.append(status)

        unlocked_badges.sort(
            key=lambda s: datetime.fromisoformat(s.unlocked_at) if s.unlocked_at else datetime.min,
            reverse=True,
        )
        locked_targets.sort(
            key=lambda s: (-s.progress_percentage, s.definition.target_value),
        )
        bonus_xp = sum(rec.xp_awarded for rec in data.achievements)

        return AchievementSummary(
            unlocked_count=len(unlocked_badges),
            total_count=len(ACHIEVEMENT_CATALOG),
            bonus_xp_earned=bonus_xp,
            unlocked_badges=unlocked_badges,
            locked_targets=locked_targets,
            all_statuses=all_statuses,
            tracks=tuple(
                AchievementTrackStatus(
                    metric=key,
                    ranks=tuple(sorted(
                        (s for s in all_statuses if s.definition.metric_key == key),
                        key=lambda s: s.definition.tier,
                    )),
                    current=metrics.get(f"{key}_current", metrics[key]),
                    best=metrics[key],
                    today_remaining=metrics.get(f"{key}_today"),
                )
                for key in TRACK_NAMES
            ),
        )

    def evaluate_and_unlock(
        self,
        now: datetime | None = None,
    ) -> list[AchievementUnlockRecord]:
        """Check all catalog achievements, persist newly met badges, and return new unlocks."""
        from src.services.quest_service import QuestServiceError

        try:
            data = self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

        newly_unlocked = self.unlock_in_snapshot(data, now)
        if newly_unlocked:
            try:
                self._storage.save(data)
            except StorageError as exc:
                raise QuestServiceError(str(exc)) from exc

        return newly_unlocked

    def collect_awards(self, ids: list[str]) -> Callable[[AppData], None]:
        """Join a quest mutation's single save and return its new IDs to the caller."""
        def collect(data: AppData) -> None:
            ids.extend(record.achievement_id for record in self.unlock_in_snapshot(data))

        return collect

    def unlock_in_snapshot(
        self, data: AppData, now: datetime | None = None,
    ) -> list[AchievementUnlockRecord]:
        """Stage awards on the caller's snapshot without writing to disk."""
        from src.services.quest_service import QuestService

        existing_ach_ids = {rec.achievement_id for rec in data.achievements}
        used_entity_ids = QuestService._collect_all_ids(data)
        newly_unlocked: list[AchievementUnlockRecord] = []

        # Only the level depends on bonus XP. Each productive pass consumes a new ID.
        metrics = self.compute_metrics(data, today=now)
        while True:
            unlocked_in_pass = False
            for defn in ACHIEVEMENT_CATALOG:
                if defn.id in existing_ach_ids:
                    continue
                if metrics.get(defn.metric_key, 0) >= defn.target_value:
                    cand_id = generate_id("ach")
                    while cand_id in used_entity_ids:
                        cand_id = generate_id("ach")
                    used_entity_ids.add(cand_id)

                    rec = AchievementUnlockRecord.create(
                        definition=defn,
                        record_id=cand_id,
                        now=now,
                    )
                    data.achievements.append(rec)
                    existing_ach_ids.add(defn.id)
                    newly_unlocked.append(rec)
                    unlocked_in_pass = True
            if not unlocked_in_pass:
                break
            metrics["level"] = XPService.calculate_progress_from_data(data).current_level

        return newly_unlocked

    def get_achievement_summary(
        self,
        today: date | datetime | str | None = None,
    ) -> AchievementSummary:
        """Load current storage data and return AchievementSummary."""
        from src.services.quest_service import QuestServiceError

        try:
            data = self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc
        return self.calculate_summary_from_data(data, today=today)
