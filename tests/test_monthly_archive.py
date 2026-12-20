"""Monthly archiving uses isolated saves and real service calculations."""

from datetime import date, datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.services import QuestService, QuestServiceError, StatisticsService
from src.storage import AppData, DataValidationError, JsonManager, StorageError


class TestMonthlyArchive(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "data.json"
        self.storage = JsonManager(self.path)
        self.service = QuestService(self.storage)
        self.old = datetime(2024, 2, 29, 23, 59)
        self.first = date(2024, 3, 1)

    def test_leap_month_boundary_and_scheduled_work(self) -> None:
        create = self.service.create_quest
        prior = create("Earlier", "Reading", "Easy", now=self.old)
        late = create("Lapsed", "Reading", "Easy", now=self.old, deadline="2024-02-29")
        archived = create("Existing", "Reading", "Easy", now=self.old)
        self.service.archive_quest(archived.id)
        for key in ("start_date", "deadline"):
            for value in ("2024-03-01", "2024-04-05"):
                create("Scheduled", "Reading", "Easy", now=self.old, **{key: value})
        create("New", "Reading", "Easy", now=datetime(2024, 3, 1))
        recent = create("Just finished", "Health", "Easy", now=self.old)
        self.service.complete_quest(recent.id, now=datetime(2024, 3, 1))
        done = create("Old", "Reading", "Easy", now=self.old, deadline="2024-06-01")
        record = self.service.complete_quest(done.id, now=self.old)
        plan = self.service.run_monthly_archive(self.first)
        self.assertEqual(plan.unfinished_ids, {prior.id, late.id})
        self.assertEqual(plan.completed_ids, {record.id})
        self.assertEqual(len(self.service.get_active_quests()), 5)
        self.assertEqual(len(self.service.get_quest_history()), 1)
        self.assertEqual(len(self.service.get_archived_quests()), 3)

    def test_restore_survives_restart_clock_rollback_and_reenable(self) -> None:
        q = self.service.create_quest("Old", "Reading", "Easy", now=self.old)
        self.service.run_monthly_archive(date(2024, 12, 1))
        self.service.unarchive_quest(q.id)
        fresh = QuestService(JsonManager(self.path))
        fresh.set_monthly_archive_enabled(False)
        fresh.set_monthly_archive_enabled(True)
        before = fresh.get_state_token()
        self.assertIsNone(fresh.run_monthly_archive(date(2024, 12, 31)))
        self.assertIsNone(fresh.run_monthly_archive(date(2024, 11, 30)))
        self.assertEqual(before, fresh.get_state_token())
        self.assertFalse(fresh.get_quest(q.id).is_archived)
        self.assertEqual(fresh.run_monthly_archive(date(2025, 1, 1)).count, 1)

    def test_disabled_skips_months_then_catches_up(self) -> None:
        self.assertEqual(self.service.run_monthly_archive(self.first).count, 0)
        self.service.set_monthly_archive_enabled(False)
        q = self.service.create_quest("Work", "Programming", "Hard", now=self.old)
        token = self.service.get_state_token()
        self.assertIsNone(self.service.run_monthly_archive(date(2025, 5, 1)))
        self.assertEqual(token, self.service.get_state_token())
        self.assertEqual(self.service.get_monthly_archive_settings().last_month, "2024-03")
        self.service.set_monthly_archive_enabled(True)
        self.assertIsNone(self.service.run_monthly_archive(self.first))
        self.assertEqual(self.service.run_monthly_archive(date(2025, 5, 1)).unfinished_ids, {q.id})

    def test_daily_history_subtasks_and_statistics_survive(self) -> None:
        daily = self.service.create_daily_quest("Read", "Reading", "Easy", now=self.old)
        self.service.complete_daily_quest(daily.id, now=self.old)
        q = self.service.create_quest("Work", "Programming", "Hard", now=self.old,
                                      subtask_titles=["First", "Second"])
        self.service.toggle_subtask(q.id, q.subtasks[0].id, now=self.old)
        done = self.service.create_quest("Walk", "Health", "Hard", now=self.old,
                                         deadline="2024-02-29")
        self.service.complete_quest(done.id, now=self.old)
        before = self.storage.load()
        stats = StatisticsService(self.storage)
        original = stats.get_statistics_summary(today=self.first)
        self.assertEqual(self.service.run_monthly_archive(self.first).count, 2)
        after = JsonManager(self.path).load()
        self.assertEqual(before.daily_quests, after.daily_quests)
        self.assertEqual(before.daily_completions, after.daily_completions)
        self.assertEqual(before.quest_history[0].completed_at, after.quest_history[0].completed_at)
        current = stats.get_statistics_summary(today=self.first)
        for field in ("level_progress", "streak", "total_completions", "completions_by_category",
                      "completions_by_difficulty", "recent_activity", "xp_history_6_weeks"):
            self.assertEqual(getattr(original, field), getattr(current, field), field)
        self.assertEqual(original.review.days, current.review.days)
        self.assertEqual(original.review.best_habit, current.review.best_habit)
        self.assertEqual(current.review.discipline.on_time, 1)
        self.assertEqual(current.active_normal_quests_count, 0)
        self.assertEqual(current.review.focus.quest_id, daily.id)

    def test_failed_save_preserves_flags_and_marker_for_retry(self) -> None:
        self.service.create_quest("Work", "Reading", "Easy", now=self.old)
        before = self.path.read_bytes()
        with patch.object(self.storage, "_atomic_write", side_effect=StorageError("disk full")):
            with self.assertRaises(QuestServiceError):
                self.service.run_monthly_archive(self.first)
        self.assertEqual(before, self.path.read_bytes())
        self.assertIsNone(self.service.get_monthly_archive_settings().last_month)
        self.assertEqual(self.service.run_monthly_archive(self.first).count, 1)

    def test_optional_settings_v1_v2_roundtrip_and_validation(self) -> None:
        for version in (1, 2):
            payload = AppData.create_default().to_dict()
            payload["schema_version"] = version
            if version == 1:
                del payload["achievements"]
            self.path.write_text(json.dumps(payload), encoding="utf-8")
            service = QuestService(JsonManager(self.path))
            self.assertTrue(service.get_monthly_archive_settings().enabled)
            self.assertEqual(JsonManager(self.path).load().settings, {"language": "en"})
            service.run_monthly_archive(self.first)
            service.update_player_name("Updated")
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema_version"], 2)
            self.assertEqual(raw["settings"], {
                "language": "en",
                "auto_archive_monthly_quests": True, "last_monthly_archive_month": "2024-03",
            })
        for settings in ([], {"auto_archive_monthly_quests": 1},
                         {"last_monthly_archive_month": "2024-13"},
                         {"last_monthly_archive_month": "2024-3"}):
            with self.assertRaises(DataValidationError):
                JsonManager.validate_dict({**payload, "settings": settings})
