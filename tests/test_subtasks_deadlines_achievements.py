"""Service tests for subtasks, deadlines, archive, and achievements."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
import tempfile
import unittest

from src.models import ACHIEVEMENT_CATALOG, allocate_subtask_xp
from src.services import (
    AchievementService,
    InvalidQuestOperationError,
    QuestService,
    QuestValidationError,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage import JsonManager
from src.ui_shared.actions import QuestActions


class TestSubtasksDeadlinesAndArchiveServices(unittest.TestCase):
    """Tests split-XP subtask mechanics, timeline/deadline urgency, and archiving."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.qs = QuestService(self.storage)
        self.xps = XPService(self.storage)
        self.sts = StreakService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_allocate_subtask_xp_sums_strictly_to_total(self) -> None:
        for total in (10, 25, 50):
            for count in range(1, 8):
                shares = allocate_subtask_xp(total, count)
                self.assertEqual(len(shares), count)
                self.assertEqual(sum(shares), total)
                self.assertLessEqual(max(shares) - min(shares), 1)
        self.assertEqual(allocate_subtask_xp(25, 4), [6, 6, 6, 7])
        self.assertEqual(allocate_subtask_xp(50, 3), [16, 17, 17])

    def test_subtask_toggle_live_xp_streak_and_no_double_count_on_complete(self) -> None:
        day1 = datetime(2026, 12, 10, 10, 0, 0)
        day2 = datetime(2026, 12, 11, 14, 0, 0)

        q = self.qs.create_quest(
            title="Ship Rate Limiter",
            category="Programming",
            difficulty="Medium",  # 25 XP -> [6, 6, 6, 7]
            subtask_titles=["Design Lua script", "Wire middleware", "Add headers", "Load test"],
            start_date="2026-12-10",
            deadline="2026-12-15",
            now=day1,
        )
        self.assertEqual([s.xp_share for s in q.subtasks], [6, 6, 6, 7])
        self.assertEqual(self.xps.get_total_xp(), 0)

        # Check off first 2 subtasks on day 1 -> +12 XP live, 50% progress, 1-day streak
        self.qs.toggle_subtask(q.id, q.subtasks[0].id, now=day1)
        q_after, _st, delta = self.qs.toggle_subtask(q.id, q.subtasks[1].id, now=day1)
        self.assertEqual(delta, 6)
        self.assertAlmostEqual(q_after.progress_percentage, 50.0)
        self.assertEqual(self.xps.get_total_xp(), 12)
        self.assertEqual(self.sts.get_current_streak(today="2026-12-10"), 1)

        # Uncheck subtask 2 -> -6 XP back to 6 XP
        _q, _st, neg_delta = self.qs.toggle_subtask(q.id, q.subtasks[1].id, now=day1)
        self.assertEqual(neg_delta, -6)
        self.assertEqual(self.xps.get_total_xp(), 6)

        # Edit quest difficulty from Medium (25) to Hard (50 -> [12, 12, 13, 13])
        edited = self.qs.edit_quest(
            quest_id=q.id,
            title=q.title,
            category=q.category,
            difficulty="Hard",
            description=q.description,
        )
        self.assertEqual([s.xp_share for s in edited.subtasks], [12, 12, 13, 13])
        self.assertTrue(edited.subtasks[0].is_completed)
        self.assertEqual(self.xps.get_total_xp(), 12)

        # Complete entire quest on day 2 -> total XP becomes 50 (no double-counting!), streak = 2 days
        rec = self.qs.complete_quest(q.id, now=day2)
        self.assertEqual(rec.xp_awarded, 50)
        self.assertEqual(self.xps.get_total_xp(), 50)
        self.assertTrue(all(s.is_completed for s in rec.subtasks))
        self.assertTrue(rec.completed_on_time)
        self.assertEqual(self.sts.get_current_streak(today="2026-12-11"), 2)

        # Checking off the LAST remaining subtask automatically completes the parent quest
        q_auto = self.qs.create_quest(
            title="Auto-Complete Parent Quest",
            category="Programming",
            difficulty="Easy",  # 10 XP -> [5, 5]
            subtask_titles=["Part 1", "Part 2"],
            now=day2,
        )
        self.qs.toggle_subtask(q_auto.id, q_auto.subtasks[0].id, now=day2)
        self.assertEqual(len(self.qs.get_active_quests()), 1)
        self.assertEqual(self.xps.get_total_xp(), 55)

        self.qs.toggle_subtask(q_auto.id, q_auto.subtasks[1].id, now=day2)
        self.assertEqual(self.qs.get_active_quests(), [])
        auto_rec = self.qs.get_history_record(q_auto.id)
        self.assertEqual(auto_rec.xp_awarded, 10)
        self.assertEqual(self.xps.get_total_xp(), 60)
        self.assertTrue(all(s.is_completed for s in auto_rec.subtasks))

    def test_timeline_validation_urgency_and_archiving(self) -> None:
        # Deadline earlier than Start Date is rejected
        with self.assertRaises(QuestValidationError):
            self.qs.create_quest(
                title="Invalid Window",
                category="Personal",
                difficulty="Easy",
                start_date="2026-12-15",
                deadline="2026-12-10",
            )

        ref = date(2026, 12, 12)
        overdue_q = self.qs.create_quest(
            title="Past Due",
            category="Programming",
            difficulty="Hard",
            start_date="2026-12-01",
            deadline="2026-12-08",
        )
        soon_q = self.qs.create_quest(
            title="Due Tomorrow",
            category="Health",
            difficulty="Easy",
            start_date="2026-12-10",
            deadline="2026-12-13",
        )
        self.assertEqual(overdue_q.urgency_state(ref), "overdue")
        self.assertEqual(soon_q.urgency_state(ref), "due_soon")
        self.assertEqual(overdue_q.timeline_elapsed_percentage(ref), 100.0)

        # Archive active quest -> hidden from get_active_quests, blocks completion until restored
        self.qs.archive_quest(overdue_q.id)
        self.assertEqual([q.id for q in self.qs.get_active_quests()], [soon_q.id])
        self.assertEqual([q.id for q in self.qs.get_archived_quests()], [overdue_q.id])
        with self.assertRaises(InvalidQuestOperationError):
            self.qs.complete_quest(overdue_q.id)

        self.qs.unarchive_quest(overdue_q.id)
        self.assertEqual(len(self.qs.get_active_quests()), 2)

    def test_multiline_subtask_toast_is_single_line(self) -> None:
        quest = self.qs.create_quest(
            "Multiline mission", "Programming", "Hard",
            subtask_titles=["First line\nSecond line", "Final step"],
        )
        actions = QuestActions(
            quest_service=self.qs,
            xp_service=self.xps,
            achievement_service=AchievementService(self.storage),
            statistics_service=StatisticsService(self.storage),
        )
        outcome = actions.toggle_subtask(quest.id, quest.subtasks[0].id)
        self.assertTrue(outcome.ok)
        self.assertIn("First line / Second line", outcome.toast or "")
        self.assertNotIn("\n", outcome.toast or "")


class TestAchievementServices(unittest.TestCase):
    """Tests AchievementService unlocks and bonus XP."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.qs = QuestService(self.storage)
        self.xps = XPService(self.storage)
        self.sts = StreakService(self.storage)
        self.stats = StatisticsService(self.storage)
        self.achs = AchievementService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_achievement_unlocking_and_bonus_xp(self) -> None:
        self.assertEqual(len(ACHIEVEMENT_CATALOG), 40)
        # Complete 5 deadline quests on time across 3 consecutive days -> unlocks:
        # - iron_streak_1 (3-day streak, +25 XP)
        # - field_operative (5 total quests, +25 XP)
        # - zero_overdue (3 on-time deadline quests, +40 XP)
        base_day = datetime(2026, 12, 10, 12, 0, 0)
        for idx in range(5):
            dt = base_day + timedelta(days=min(idx, 2))
            q = self.qs.create_quest(
                title=f"Scheduled Mission {idx + 1}",
                category="Programming",
                difficulty="Hard",  # 5 * 50 = 250 mission XP
                deadline="2026-12-20",
                now=dt,
            )
            self.qs.complete_quest(q.id, now=dt)

        unlocked = self.achs.evaluate_and_unlock(now=base_day + timedelta(days=2))
        unlocked_ids = {u.achievement_id for u in unlocked}
        self.assertIn("iron_streak_1", unlocked_ids)
        self.assertIn("field_operative", unlocked_ids)
        self.assertIn("zero_overdue", unlocked_ids)

        # Re-evaluating is idempotent (no duplicate unlocks)
        self.assertEqual(self.achs.evaluate_and_unlock(now=base_day + timedelta(days=2)), [])

        progress = self.xps.get_level_progress()
        self.assertEqual(progress.normal_quest_xp, 250)
        self.assertEqual(progress.achievement_xp, 25 + 25 + 40)
        self.assertEqual(progress.total_xp, 340)


if __name__ == "__main__":
    unittest.main()
