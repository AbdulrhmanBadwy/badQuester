"""Achievement evaluation, progress calculation, and automatic badge unlocking service."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from src.models.achievement import (
    ACHIEVEMENT_CATALOG,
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
class AchievementSummary:
    """Complete snapshot of unlocked badges, bonus XP, and locked target progress."""

    unlocked_count: int
    total_count: int
    bonus_xp_earned: int
    unlocked_badges: list[AchievementStatus]
    locked_targets: list[AchievementStatus]
    all_statuses: list[AchievementStatus]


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
        streak_info = StreakService.calculate_streak_from_data(data, today=today)
        best_streak = max(streak_info.current_streak, streak_info.longest_streak)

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
            "best_streak": best_streak,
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
        )

    def evaluate_and_unlock(
        self,
        now: datetime | None = None,
    ) -> list[AchievementUnlockRecord]:
        """Check all catalog achievements, persist newly met badges, and return new unlocks."""
        from src.services.quest_service import QuestService, QuestServiceError

        try:
            data = self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

        existing_ach_ids = {rec.achievement_id for rec in data.achievements}
        used_entity_ids = QuestService._collect_all_ids(data)
        newly_unlocked: list[AchievementUnlockRecord] = []

        # Run up to 2 passes so bonus XP from unlocked achievements can trigger level milestones.
        for _pass in range(2):
            metrics = self.compute_metrics(data, today=now)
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

        if newly_unlocked:
            try:
                self._storage.save(data)
            except StorageError as exc:
                raise QuestServiceError(str(exc)) from exc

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
