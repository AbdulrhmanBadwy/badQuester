"""Shared quest completion, subtask toggle, and startup briefing controller logic."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.models import ACHIEVEMENT_BY_ID
from src.services import (
    AchievementService,
    QuestService,
    QuestServiceError,
    StatisticsService,
    XPService,
)


@dataclass(frozen=True)
class ActionOutcome:
    """UI-framework-agnostic outcome returned by shared quest actions.

    Note: For `toast_kind == "error"`, `sound` is left `None` because both shells'
    `show_toast(..., kind="error")` automatically trigger the `"error"` sound slot.
    """

    ok: bool
    toast: str | None = None
    toast_kind: str = "success"  # "success" | "level_up" | "error"
    sound: str | None = None
    toast_duration_ms: int = 4500
    # Two-part copy for shells that support a separate heading and detail.
    banner: tuple[str, str] | None = None
    unlock_ids: tuple[str, ...] = ()


class QuestActions:
    """Executes quest actions and derives exact Stitch toast copy & semantic sound."""

    def __init__(
        self,
        quest_service: QuestService,
        xp_service: XPService,
        achievement_service: AchievementService,
        statistics_service: StatisticsService,
    ) -> None:
        self.quest_service = quest_service
        self.xp_service = xp_service
        self.achievement_service = achievement_service
        self.statistics_service = statistics_service

    def _build_completion_outcome(
        self,
        base_msg: str,
        banner: tuple[str, str],
        prev_xp: int,
        new_unlock_ids: list[str],
        default_sound: str = "quest_complete",
    ) -> ActionOutcome:
        player = self.quest_service.get_player()
        new_total_xp = self.xp_service.get_total_xp()
        added_xp = max(0, new_total_xp - prev_xp)
        transition = self.xp_service.calculate_level_transition(prev_xp, added_xp)

        if new_unlock_ids and player.notify_xp_milestone:
            sound = "achievement_unlock"
        elif transition.leveled_up and player.notify_xp_milestone:
            sound = "level_up"
        else:
            sound = default_sound

        unlock_suffix = ""
        heading, detail = banner
        if new_unlock_ids and player.notify_xp_milestone:
            titles = [
                ACHIEVEMENT_BY_ID[aid].title
                for aid in new_unlock_ids
                if aid in ACHIEVEMENT_BY_ID
            ]
            if titles:
                unlock_suffix = f" · BADGE UNLOCKED: {', '.join(titles)}!"

        if transition.leveled_up and player.notify_xp_milestone:
            return ActionOutcome(
                ok=True,
                toast=f"{base_msg} — Reached LEVEL {transition.new_level}!{unlock_suffix}",
                banner=(f"Level {transition.new_level} reached", f"{heading} · {detail}"),
                toast_kind="level_up",
                unlock_ids=tuple(new_unlock_ids),
                sound=sound,
            )
        if unlock_suffix:
            return ActionOutcome(
                ok=True,
                toast=f"{base_msg}{unlock_suffix}",
                banner=(heading, detail),
                toast_kind="level_up",
                unlock_ids=tuple(new_unlock_ids),
                sound=sound,
            )
        return ActionOutcome(
            ok=True,
            toast=base_msg,
            banner=banner,
            toast_kind="success",
            sound=sound,
        )

    def complete_normal(self, quest_id: str) -> ActionOutcome:
        """Complete a normal quest, evaluate achievements, and return UI feedback."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            quest_before = self.quest_service.get_quest(quest_id)
            net_quest_xp = quest_before.remaining_xp
            award_ids: list[str] = []
            record = self.quest_service.complete_quest(
                quest_id, before_save=self.achievement_service.collect_awards(award_ids),
            )
            xp_display = net_quest_xp if quest_before.subtasks else record.xp_awarded
            return self._build_completion_outcome(
                base_msg=f"Quest '{record.title}' completed! +{xp_display} XP awarded",
                banner=("Quest completed", f"{record.title} · +{xp_display} XP"),
                prev_xp=prev_xp,
                new_unlock_ids=award_ids,
            )
        except QuestServiceError as exc:
            return ActionOutcome(ok=False, toast=str(exc), toast_kind="error")

    def toggle_subtask(self, quest_id: str, subtask_id: str) -> ActionOutcome:
        """Toggle a subtask on an active quest, award/revoke split XP, and evaluate badges."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            award_ids: list[str] = []
            quest, st, delta = self.quest_service.toggle_subtask(
                quest_id, subtask_id, before_save=self.achievement_service.collect_awards(award_ids),
            )
            auto_completed = bool(quest.subtasks) and all(
                item.is_completed for item in quest.subtasks
            )
            st_toast_title = (
                " / ".join(part.strip() for part in st.title.splitlines() if part.strip())
                or st.title.strip()
            )
            if delta >= 0 and st.is_completed:
                if auto_completed:
                    return self._build_completion_outcome(
                        banner=("All subtasks complete", f"{quest.title} · +{delta} XP · {quest.xp_reward} XP total"),
                        base_msg=(
                            f"All subtasks complete — Quest '{quest.title}' completed! "
                            f"+{delta} XP (+{quest.xp_reward} XP total)"
                        ),
                        prev_xp=prev_xp,
                        new_unlock_ids=award_ids,
                        default_sound="quest_complete",
                    )
                return self._build_completion_outcome(
                    base_msg=f"Subtask '{st_toast_title}' checked off! +{delta} XP",
                    banner=("Subtask completed", f"{st_toast_title} · +{delta} XP"),
                    prev_xp=prev_xp,
                    new_unlock_ids=award_ids,
                    default_sound="subtask_complete",
                )
            return ActionOutcome(
                ok=True,
                toast=f"Subtask '{st_toast_title}' marked pending ({delta} XP).",
                banner=("Subtask reopened", f"{st_toast_title} · {delta} XP"),
                toast_kind="success",
                sound="click",
            )
        except QuestServiceError as exc:
            return ActionOutcome(ok=False, toast=str(exc), toast_kind="error")

    def complete_daily(self, daily_quest_id: str) -> ActionOutcome:
        """Complete a daily quest for today, evaluate achievements, and return UI feedback."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            dq = self.quest_service.get_daily_quest(daily_quest_id)
            award_ids: list[str] = []
            record = self.quest_service.complete_daily_quest(
                daily_quest_id, before_save=self.achievement_service.collect_awards(award_ids),
            )
            return self._build_completion_outcome(
                base_msg=(
                    f"Daily quest '{dq.title}' completed for today! "
                    f"+{record.xp_awarded} XP awarded"
                ),
                banner=("Daily quest completed", f"{dq.title} · +{record.xp_awarded} XP today"),
                prev_xp=prev_xp,
                new_unlock_ids=award_ids,
            )
        except QuestServiceError as exc:
            return ActionOutcome(ok=False, toast=str(exc), toast_kind="error")

    def startup_briefing(self) -> ActionOutcome | None:
        """Build optional Daily Mission Briefing banner outcome on interactive app launch."""
        try:
            snapshot = self.statistics_service.dashboard_snapshot(date.today())
            if not snapshot.player.notify_daily_briefing:
                return None
            summary = snapshot.summary
            active_total = summary.active_normal_quests_count
            overdue = summary.overdue_quests_count
            due_soon = summary.due_soon_quests_count
            active = f"{active_total} active quest{'s' if active_total != 1 else ''}"
            if overdue > 0:
                return ActionOutcome(
                    ok=True,
                    toast=(
                        f"DAILY BRIEFING: {active_total} active quest(s) · "
                        f"{overdue} OVERDUE!"
                    ),
                    toast_kind="error",
                    toast_duration_ms=6500,
                    banner=("Daily briefing", f"{active} · {overdue} overdue"),
                )
            if due_soon > 0:
                return ActionOutcome(
                    ok=True,
                    toast=(
                        f"DAILY BRIEFING: {active_total} active quest(s) · "
                        f"{due_soon} due within 24h."
                    ),
                    toast_kind="level_up",
                    toast_duration_ms=6000,
                    banner=("Daily briefing", f"{active} · {due_soon} due within 24 hours"),
                )
        except QuestServiceError:
            return None
        return None
