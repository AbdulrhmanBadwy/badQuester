"""Cross-mode workflow checks on temporary storage."""
from datetime import datetime, timedelta

from src.models.quest import Quest, QuestHistoryRecord
from src.storage import JsonManager
from tests.qt.harness import QtAppTestCase, pump_until


class TestDisplayWorkflows(QtAppTestCase):
    def test_display_workflows(self) -> None:
        from tests.qt import test_arabic_timeline

        self.app.show()
        for language in ("en", "ar"):
            for mode in ("light", "dark"):
                with self.subTest(language=language, mode=mode):
                    self.quest_service.reset_progress()
                    self.quest_service.set_language(language)
                    self.quest_service.update_preferences(theme_preference=mode)
                    self.app._on_external_data_changed()
                    self.assertEqual(self.app.isRightToLeft(), language == "ar")
                    self.assertEqual(self.app.theme_manager.mode, mode)
                    self.check_actions()
                    case = test_arabic_timeline.TestArabicTimeline(
                        "test_both_directions_saturday_friday_drag_and_edge_resizes")
                    case.qapp = self.qapp
                    case.debug()
                    self.check_awards()
                    self.app.hide_toast()

    def check_actions(self) -> None:
        service = self.quest_service
        title = "Review مُرَاجَعَة API v2"
        args = (title, "Reading", "Medium")
        quest = service.create_quest(*args)
        changed = service.edit_quest(quest.id, title + " II", "Reading", "Medium",
                                     subtask_titles=["A", "ب", "C"])
        self.assertEqual(service.archive_quest(quest.id).title, title + " II")
        self.assertFalse(service.unarchive_quest(quest.id).is_archived)
        self.assertEqual(sum(s.xp_share for s in changed.subtasks), 25)
        for subtask in changed.subtasks:
            self.app.sound_manager.reset_priority_lock()
            self.app.sound_manager.clear_history()
            self.assertTrue(self.app.toggle_subtask_action(quest.id, subtask.id))
            self.assertEqual(len(self.app.sound_manager.history), 1)
        self.assertEqual(service.get_history_record(quest.id).xp_awarded, 25)
        disposable = service.create_quest(*args)
        service.delete_quest(disposable.id)
        self.assertNotIn(disposable.id, [q.id for q in self.storage.load().quests])
        habit = service.create_daily_quest(*args)
        service.edit_daily_quest(habit.id, title + " daily", "Reading", "Medium")
        self.assertTrue(self.app.complete_daily_quest_action(habit.id))
        self.assertFalse(service.deactivate_daily_quest(habit.id).is_active)
        self.assertTrue(service.reactivate_daily_quest(habit.id).is_active)
        summary = self.stats_service.get_statistics_summary()
        self.assertEqual((summary.total_completions, summary.daily_completions_today), (2, 1))
        self.assertEqual(summary.level_progress.total_xp, 50 + sum(
            medal.xp_reward for medal in self.storage.load().achievements))
        later = datetime.now().date() + timedelta(days=40)
        old = service.create_quest(*args)
        service.run_monthly_archive(later)
        self.assertTrue(service.get_quest(old.id).is_archived)
        self.assertIsNone(service.run_monthly_archive(later))
        self.app.navigate("settings")
        settings = self.app.screens["settings"]
        for enabled in (False, True):
            settings._handle_sound_toggle(enabled)
            saved = JsonManager(self.data_path).load()
            self.assertEqual(saved.player.sound_enabled, enabled)
            self.assertEqual(saved.player.theme_preference, self.app.theme_manager.mode)
            self.assertEqual(saved.settings["language"], "ar" if self.app.isRightToLeft() else "en")
        self.app.hide_toast()
        self.app.show_toast("Error", kind="error", duration_ms=100)
        self.app.show_toast("Completed", kind="level_up", medals=("field_operative",))
        self.assertEqual(self.app.toast.kind, "error")
        self.assertTrue(pump_until(lambda: self.app.toast.kind == "level_up"))

    def check_awards(self) -> None:
        data = self.storage.load()
        data.achievements.clear()
        now = datetime.now()
        for i in range(1000):
            when = now - timedelta(days=i % 100)
            q = Quest.create("API اختبار", "Reading", "Hard", now=when,
                             deadline=when.date().isoformat(), subtask_titles=["A"])
            data.quest_history.append(QuestHistoryRecord.from_quest(q, completed_at=when))
        self.storage.save(data)
        self.assertEqual(len(self.achievement_service.evaluate_and_unlock()), 40)
        self.assertFalse(self.achievement_service.evaluate_and_unlock())
        self.assertEqual(len(JsonManager(self.data_path).load().achievements), 40)
