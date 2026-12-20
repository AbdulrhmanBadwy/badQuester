"""Phase 5 tests: PySide6 QuestDetailsScreen subtasks, auto-complete, archive, delete, daily."""

from __future__ import annotations

from datetime import date, timedelta
import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase
from src.ui_shared.i18n.ar import SHELL

if HAS_PYSIDE6:
    from src.ui_qt.screens import QuestDetailsScreen


class TestQtQuestDetailsScreen(QtAppTestCase):
    """Verifies normal/history/daily/missing dossiers, split-XP subtasks, and mission actions."""

    def test_compact_english_timeline_dates_fit(self) -> None:
        from PySide6.QtWidgets import QLabel

        self.app.apply_language("en")
        self.app.resize(820, 600)
        self.app.show()
        q = self.quest_service.create_quest(
            "Review مراجعة " + "W" * 100, "Programming", "Easy",
            start_date="2025-09-18", deadline="2025-09-29",
        )
        self.app.navigate("quest_details", quest_id=q.id, quest_type="Normal")
        self.qapp.processEvents()
        scroll = self.app.screens["quest_details"].scroll
        labels = [w for w in scroll.content.findChildren(QLabel) if w.text().startswith("Timeline")]
        self.assertTrue(labels)
        self.assertTrue(all(w.wordWrap() for w in labels))
        self.assertEqual(scroll.content.width(), scroll.viewport().width())
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)

    def test_missing_selection_and_subtask_split_xp_auto_complete(self) -> None:
        self.app.navigate("quest_details")
        self.qapp.processEvents()
        details: QuestDetailsScreen = self.app.screens["quest_details"]  # type: ignore[assignment]
        self.assertEqual(details.rendered_view, "missing")

        today = date.today()
        q = self.quest_service.create_quest(
            "Build Qt Dossier",
            "Programming",
            "Medium",
            description="Implement interactive split-XP checklist.",
            start_date=(today - timedelta(days=1)).isoformat(),
            deadline=(today + timedelta(days=3)).isoformat(),
            subtask_titles=["Wire checkboxes", "Verify auto-complete"],
        )

        self.app.navigate(
            "quest_details",
            quest_type="Normal",
            quest_id=q.id,
            return_to="dashboard",
        )
        self.qapp.processEvents()
        self.assertEqual(details.rendered_view, "normal")
        self.assertEqual(len(details.subtask_rows), 2)

        st1_id = q.subtasks[0].id
        st2_id = q.subtasks[1].id

        # 1. Check first subtask -> awards split XP + subtask_complete sound
        self.app.sound_manager.clear_history()
        self.app.sound_manager.reset_priority_lock()
        details._toggle_subtask(q.id, st1_id)
        self.qapp.processEvents()
        self.assertEqual(self.app.sound_manager.history[-1], "subtask_complete")
        self.assertGreater(self.xp_service.get_total_xp(), 0)
        self.assertLess(self.xp_service.get_total_xp(), 25)
        self.assertEqual(details.rendered_view, "normal")

        # 2. Uncheck first subtask -> revokes XP + click sound
        self.app.sound_manager.clear_history()
        self.app.sound_manager.reset_priority_lock()
        details._toggle_subtask(q.id, st1_id)
        self.qapp.processEvents()
        self.assertEqual(self.app.sound_manager.history[-1], "click")
        self.assertEqual(self.xp_service.get_total_xp(), 0)
        self.assertIn(SHELL["subtask_reopened"], self.app.toast.text)

        # 3. Re-check st1 and check final st2 -> auto-completes quest into History celebration!
        self.app.sound_manager.reset_priority_lock()
        details._toggle_subtask(q.id, st1_id)
        self.app.sound_manager.reset_priority_lock()
        details._toggle_subtask(q.id, st2_id)
        self.qapp.processEvents()

        self.assertEqual(self.xp_service.get_total_xp(), 25)  # No double counting
        self.assertEqual(details.rendered_view, "history")
        self.assertEqual(len(self.quest_service.get_quest_history()), 1)
        self.assertEqual(self.quest_service.get_active_quests(), [])

        # Back returns to originating screen ("dashboard")
        details._go_back()
        self.assertEqual(self.app.current_screen_name, "dashboard")

    def test_archive_restore_delete_and_daily_lifecycle(self) -> None:
        q = self.quest_service.create_quest("Archivable Mission", "Work" if False else "Education", "Easy")
        self.app.navigate(
            "quest_details",
            quest_type="Normal",
            quest_id=q.id,
            return_to="quests",
        )
        self.qapp.processEvents()
        details: QuestDetailsScreen = self.app.screens["quest_details"]  # type: ignore[assignment]

        # Archive & restore
        self.app.sound_manager.clear_history()
        details._archive_item(q.id)
        self.assertEqual(self.app.sound_manager.history, ["delete"])
        self.assertTrue(self.quest_service.get_quest(q.id).is_archived)
        details._unarchive_item(q.id)
        self.assertFalse(self.quest_service.get_quest(q.id).is_archived)

        # Declined delete keeps quest
        self.app.confirm_handler = lambda _t, _m: False
        details._delete_normal(q.id, q.title)
        self.assertEqual(len(self.quest_service.get_active_quests()), 1)

        # Confirmed delete removes quest, plays delete sound, and goes back to quests
        self.app.sound_manager.clear_history()
        self.app.sound_manager.reset_priority_lock()
        self.app.confirm_handler = lambda _t, _m: True
        details._delete_normal(q.id, q.title)
        self.assertEqual(self.quest_service.get_active_quests(), [])
        self.assertIn("delete", self.app.sound_manager.history)
        self.assertEqual(self.app.current_screen_name, "quests")

        # Daily dossier: complete today, deactivate (declined -> confirmed), reactivate
        dq = self.quest_service.create_daily_quest("Morning Walk", "Health", "Medium")
        self.app.navigate(
            "quest_details",
            quest_type="Daily",
            quest_id=dq.id,
            return_to="quests",
        )
        self.qapp.processEvents()
        self.assertEqual(details.rendered_view, "daily")

        details._complete_daily(dq.id)
        self.assertTrue(self.quest_service.is_daily_quest_completed_on(dq.id))
        self.assertEqual(self.xp_service.get_total_xp(), 25)

        self.app.confirm_handler = lambda _t, _m: False
        details._deactivate_daily(dq.id, dq.title)
        self.assertTrue(self.quest_service.get_daily_quest(dq.id).is_active)

        self.app.confirm_handler = lambda _t, _m: True
        details._deactivate_daily(dq.id, dq.title)
        self.assertFalse(self.quest_service.get_daily_quest(dq.id).is_active)

        details._reactivate_daily(dq.id)
        self.assertTrue(self.quest_service.get_daily_quest(dq.id).is_active)


if __name__ == "__main__":
    unittest.main()
