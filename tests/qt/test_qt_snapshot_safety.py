"""Committed feedback, form conflicts and interactive startup load budget."""
from datetime import datetime
from unittest.mock import patch

from src.services import QuestService
from src.storage import JsonManager, StorageError
from tests.qt.harness import QtAppTestCase


class TestQtSnapshotSafety(QtAppTestCase):
    def test_normal_edit_merges_and_keeps_conflicting_draft(self) -> None:
        q = self.quest_service.create_quest("Read", "Reading", "Easy")
        other = QuestService(JsonManager(self.data_path))
        for conflict in (False, True):
            self.app.navigate("quest_form", mode="edit", quest_id=q.id, return_to="statistics")
            form = self.app.screens["quest_form"]
            form.title_edit.setText("Draft" if conflict else "Local")
            other.edit_quest(q.id, "Remote" if conflict else "Read", "Reading", "Easy",
                             description="External")
            self.app._on_external_data_changed()
            form._handle_save()
            self.assertEqual(other.get_quest(q.id).description, "External")
            if conflict:
                self.assertEqual(self.app.current_screen_name, "quest_form")
                self.assertIn("title changed", form.error_label.text())
                self.assertEqual(form.title_edit.text(), "Draft")
                self.assertEqual(other.get_quest(q.id).title, "Remote")
            else:
                self.assertEqual(other.get_quest(q.id).title, "Local")

    def test_completion_and_award_commit_together(self) -> None:
        for i in range(5):
            q = self.quest_service.create_quest(str(i), "Reading", "Easy")
            if i < 4:
                self.quest_service.complete_quest(q.id)
        before = self.data_path.read_bytes()
        with patch.object(self.storage, "_atomic_write", side_effect=StorageError("disk full")):
            self.assertFalse(self.app.complete_normal_quest_action(q.id))
        self.assertEqual(self.data_path.read_bytes(), before)
        with patch.object(self.storage, "save", wraps=self.storage.save) as save:
            self.assertTrue(self.app.complete_normal_quest_action(q.id))
            save.assert_called_once()
        data = JsonManager(self.data_path).load()
        self.assertEqual(len(data.quest_history), 5)
        self.assertIn("field_operative", {a.achievement_id for a in data.achievements})
        self.assertEqual(self.app.dashboard_snapshot().summary.total_completions, 5)

    def test_first_launch_load_budget_with_archive_and_backfill(self) -> None:
        from src.ui_qt.app import QtBadQuesterApp

        old = datetime(2020, 1, 1)
        for i in range(5):
            q = self.quest_service.create_quest(str(i), "Reading", "Easy", now=old)
            self.quest_service.complete_quest(q.id, now=old)
        self.quest_service.update_preferences(sound_enabled=False)
        with patch.object(self.storage, "load", wraps=self.storage.load) as load:
            self.storage.load()  # bootstrap validation
            window = QtBadQuesterApp(self.quest_service, self.xp_service, self.streak_service,
                                     self.stats_service, self.achievement_service)
            try:
                window.show()
                window.start_interactive_session()
                self.qapp.processEvents()
                window.check_startup_notifications()
                self.assertLessEqual(load.call_count, 6)
                self.assertEqual(window.dashboard_snapshot().summary.total_completions, 5)
            finally:
                window.close()
                window.deleteLater()
        data = self.storage.load()
        self.assertTrue(data.achievements)
        self.assertTrue(all(q.is_archived for q in data.quest_history))
