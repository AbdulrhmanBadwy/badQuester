"""Unit tests for Phase 3 — Core Quest Management (QuestService)."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import tempfile
import unittest

from src.services import (
    InvalidQuestOperationError,
    QuestNotFoundError,
    QuestService,
    QuestValidationError,
)
from src.storage import JsonManager


class TestQuestServiceNormalQuests(unittest.TestCase):
    """Tests for normal quest creation, editing, deletion, completion, and history."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.service = QuestService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_create_and_filter_normal_quests(self) -> None:
        t0 = datetime(2026, 12, 7, 9, 0, 0)
        q1 = self.service.create_quest(
            title="  Learn Tkinter  ",
            description="Build layout",
            category="Programming",
            difficulty="Medium",
            now=t0,
        )
        q2 = self.service.create_quest(
            title="Morning Run",
            category="Health",
            difficulty="Easy",
            now=t0,
        )

        self.assertEqual(q1.title, "Learn Tkinter")
        self.assertEqual(q1.xp_reward, 25)
        self.assertEqual(q2.xp_reward, 10)

        # Verify persisted across new service/storage instance
        reloaded_service = QuestService(JsonManager(self.data_path))
        self.assertEqual(len(reloaded_service.get_active_quests()), 2)
        self.assertEqual(
            [q.id for q in reloaded_service.get_active_quests(category="Programming")],
            [q1.id],
        )
        self.assertEqual(
            [q.id for q in reloaded_service.get_active_quests(difficulty="Easy")],
            [q2.id],
        )

    def test_create_quest_validation_errors(self) -> None:
        with self.assertRaises(QuestValidationError):
            self.service.create_quest(title="   ", category="Programming", difficulty="Easy")
        with self.assertRaises(QuestValidationError):
            self.service.create_quest(title="Valid", category="Invalid", difficulty="Easy")
        with self.assertRaises(QuestValidationError):
            self.service.create_quest(title="Valid", category="Programming", difficulty="Boss")

    def test_edit_active_normal_quest_recalculates_xp(self) -> None:
        t0 = datetime(2026, 12, 7, 9, 0, 0)
        created = self.service.create_quest(
            title="Draft Docs",
            description="v1",
            category="Education",
            difficulty="Easy",
            now=t0,
        )
        updated = self.service.edit_quest(
            quest_id=created.id,
            title="Finalize Architecture Docs",
            description="v2",
            category="Programming",
            difficulty="Hard",
        )
        self.assertEqual(updated.id, created.id)
        self.assertEqual(updated.created_at, created.created_at)
        self.assertEqual(updated.title, "Finalize Architecture Docs")
        self.assertEqual(updated.category, "Programming")
        self.assertEqual(updated.difficulty, "Hard")
        self.assertEqual(updated.xp_reward, 50)
        self.assertEqual(self.service.get_quest(created.id), updated)

    def test_complete_normal_quest_moves_snapshot_and_prevents_repeat_or_edit(self) -> None:
        created_dt = datetime(2026, 12, 6, 14, 0, 0)
        completed_dt = datetime(2026, 12, 7, 15, 30, 0)
        quest = self.service.create_quest(
            title="Build QuestService",
            description="Phase 3",
            category="Programming",
            difficulty="Hard",
            now=created_dt,
        )

        record = self.service.complete_quest(quest.id, now=completed_dt)
        self.assertEqual(record.quest_id, quest.id)
        self.assertEqual(record.title, "Build QuestService")
        self.assertEqual(record.xp_awarded, 50)
        self.assertEqual(record.created_at, "2026-12-06T14:00:00")
        self.assertEqual(record.completed_at, "2026-12-07T15:30:00")

        # Removed from active quests
        self.assertEqual(self.service.get_active_quests(), [])
        with self.assertRaises(QuestNotFoundError):
            self.service.get_quest(quest.id)

        # Cannot complete again, edit, or delete completed quest
        with self.assertRaises(InvalidQuestOperationError):
            self.service.complete_quest(quest.id, now=completed_dt)
        with self.assertRaises(InvalidQuestOperationError):
            self.service.edit_quest(
                quest_id=quest.id,
                title="Hack",
                category="Other",
                difficulty="Easy",
            )
        with self.assertRaises(InvalidQuestOperationError):
            self.service.delete_quest(quest.id)

        # Hiding from visible history preserves underlying record
        self.service.hide_history_record(record.id)
        self.assertEqual(self.service.get_quest_history(include_hidden=False), [])
        full_history = self.service.get_quest_history(include_hidden=True)
        self.assertEqual(len(full_history), 1)
        self.assertEqual(full_history[0].xp_awarded, 50)

    def test_delete_active_normal_quest_awards_no_history(self) -> None:
        quest = self.service.create_quest(
            title="Temporary Task",
            category="Personal",
            difficulty="Easy",
        )
        self.service.delete_quest(quest.id)
        self.assertEqual(self.service.get_active_quests(), [])
        self.assertEqual(self.service.get_quest_history(include_hidden=True), [])
        with self.assertRaises(QuestNotFoundError):
            self.service.delete_quest(quest.id)


class TestQuestServiceDailyQuests(unittest.TestCase):
    """Tests for daily quest lifecycle, once-per-day completion, and deactivation."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.service = QuestService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_daily_quest_once_per_day_and_next_day_completion(self) -> None:
        day1_morning = datetime(2026, 12, 7, 8, 0, 0)
        day1_evening = datetime(2026, 12, 7, 21, 0, 0)
        day2_morning = datetime(2026, 12, 8, 9, 0, 0)

        dq = self.service.create_daily_quest(
            title="Read 15 Pages",
            description="Non-fiction",
            category="Reading",
            difficulty="Easy",
            now=day1_morning,
        )

        self.assertFalse(self.service.is_daily_quest_completed_on(dq.id, date(2026, 12, 7)))
        c1 = self.service.complete_daily_quest(dq.id, now=day1_morning)
        self.assertEqual(c1.completed_date, "2026-12-07")
        self.assertEqual(c1.xp_awarded, 10)
        self.assertTrue(self.service.is_daily_quest_completed_on(dq.id, date(2026, 12, 7)))

        # Duplicate completion on same local calendar day is rejected
        with self.assertRaises(InvalidQuestOperationError):
            self.service.complete_daily_quest(dq.id, now=day1_evening)

        # Filtering by completed_today
        self.assertEqual(
            [q.id for q in self.service.get_daily_quests(completed_today=True, today="2026-12-07")],
            [dq.id],
        )
        self.assertEqual(
            self.service.get_daily_quests(completed_today=False, today="2026-12-07"),
            [],
        )

        # Next local calendar day allows a new completion without duplicating the quest
        c2 = self.service.complete_daily_quest(dq.id, now=day2_morning)
        self.assertEqual(c2.completed_date, "2026-12-08")
        self.assertEqual(len(self.service.get_daily_quests(include_inactive=True)), 1)
        self.assertEqual(len(self.service.get_daily_completions(daily_quest_id=dq.id)), 2)

    def test_edit_deactivate_and_reactivate_daily_quest(self) -> None:
        day1 = datetime(2026, 12, 7, 10, 0, 0)
        day2 = datetime(2026, 12, 8, 10, 0, 0)

        dq = self.service.create_daily_quest(
            title="Stretch",
            category="Health",
            difficulty="Easy",
            now=day1,
        )
        first_completion = self.service.complete_daily_quest(dq.id, now=day1)
        self.assertEqual(first_completion.xp_awarded, 10)

        # Edit difficulty from Easy (10) -> Hard (50); past completion stays 10 XP
        edited = self.service.edit_daily_quest(
            daily_quest_id=dq.id,
            title="Full Mobility Routine",
            category="Health",
            difficulty="Hard",
            description="30 minutes",
        )
        self.assertEqual(edited.xp_reward, 50)
        self.assertEqual(self.service.get_daily_completions()[0].xp_awarded, 10)

        # Deactivate prevents completion and editing, but preserves history
        deactivated = self.service.deactivate_daily_quest(dq.id)
        self.assertFalse(deactivated.is_active)
        self.assertEqual(self.service.get_daily_quests(include_inactive=False), [])
        self.assertEqual(len(self.service.get_daily_quests(include_inactive=True)), 1)

        with self.assertRaises(InvalidQuestOperationError):
            self.service.deactivate_daily_quest(dq.id)
        with self.assertRaises(InvalidQuestOperationError):
            self.service.complete_daily_quest(dq.id, now=day2)
        with self.assertRaises(InvalidQuestOperationError):
            self.service.edit_daily_quest(
                daily_quest_id=dq.id,
                title="Try Edit While Inactive",
                category="Health",
                difficulty="Medium",
            )

        # Reactivate restores active status and preserves prior completion records
        reactivated = self.service.reactivate_daily_quest(dq.id)
        self.assertTrue(reactivated.is_active)
        with self.assertRaises(InvalidQuestOperationError):
            self.service.reactivate_daily_quest(dq.id)

        second_completion = self.service.complete_daily_quest(dq.id, now=day2)
        self.assertEqual(second_completion.xp_awarded, 50)
        completions = self.service.get_daily_completions(daily_quest_id=dq.id)
        self.assertEqual([c.xp_awarded for c in completions], [10, 50])

    def test_player_profile_and_data_helpers(self) -> None:
        dq = self.service.create_daily_quest(
            title="Code Review",
            category="Programming",
            difficulty="Medium",
        )
        self.service.complete_daily_quest(dq.id, now=datetime(2026, 12, 7, 12, 0, 0))

        updated_player = self.service.update_player_name("  QuestMaster  ")
        self.assertEqual(updated_player.name, "QuestMaster")
        self.assertEqual(len(self.service.get_daily_completions()), 1)

        export_file = Path(self._tmp_dir.name) / "exported.json"
        self.service.export_data(export_file)
        self.assertTrue(export_file.exists())

        self.service.reset_progress(player_name="FreshStart")
        self.assertEqual(self.service.get_player().name, "FreshStart")
        self.assertEqual(self.service.get_daily_completions(), [])


if __name__ == "__main__":
    unittest.main()
