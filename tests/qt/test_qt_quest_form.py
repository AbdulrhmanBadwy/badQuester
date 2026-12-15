"""Phase 6 tests: PySide6 QuestFormScreen (Enter/Shift+Enter, edit prefill, validation, clipboard)."""

from __future__ import annotations

import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase

if HAS_PYSIDE6:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QKeyEvent, QKeySequence

    from src.ui_qt.screens import QuestFormScreen


class TestQtQuestFormScreen(QtAppTestCase):
    """Verifies Create/Edit Normal & Daily quests, multi-line subtasks, and validation resilience."""

    def test_create_edit_multiline_subtasks_and_enter_vs_shift_enter(self) -> None:
        self.app.show()
        self.app.navigate("quest_form", mode="create", quest_type="Normal", return_to="quests")
        self.qapp.processEvents()
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        assert form.title_edit is not None
        assert form.description_edit is not None
        assert form.difficulty_combo is not None
        assert form.category_combo is not None
        assert form.start_date_edit is not None
        assert form.deadline_edit is not None

        form.title_edit.setText("Ship Qt Migration")
        form.description_edit.setPlainText("Full PySide6 parity across all 7 screens.")
        form.category_combo.setCurrentText("Programming")
        form.difficulty_combo.setCurrentText("Hard")
        self.assertEqual(form.xp_preview_label.text(), "+50 XP")  # type: ignore[union-attr]

        form.start_date_edit.setText("2026-12-10")
        form.deadline_edit.setText("2026-12-20")

        # Add first subtask row and verify Shift+Enter inserts newline inside same row
        first_ed = form.add_subtask_row("Line A", focus=True)
        assert first_ed is not None
        self.qapp.processEvents()
        initial_h = first_ed.height()

        first_ed.keyPressEvent(
            QKeyEvent(
                QKeyEvent.Type.KeyPress,
                Qt.Key.Key_Return,
                Qt.KeyboardModifier.ShiftModifier,
            )
        )
        first_ed.insertPlainText("Line B")
        self.qapp.processEvents()
        self.assertEqual(len(form.subtask_inputs), 1)
        self.assertEqual(first_ed.toPlainText(), "Line A\nLine B")
        self.assertGreater(first_ed.height(), initial_h)

        # Plain Enter inserts and focuses a new subtask row directly below (index 1)
        first_ed.keyPressEvent(
            QKeyEvent(
                QKeyEvent.Type.KeyPress,
                Qt.Key.Key_Return,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        self.qapp.processEvents()
        self.assertEqual(len(form.subtask_inputs), 2)
        self.assertTrue(form.subtask_inputs[1].hasFocus())
        form.subtask_inputs[1].setPlainText("Second Subtask")

        # Save Normal quest -> create_task sound + persisted with multi-line subtask
        self.app.sound_manager.clear_history()
        form._handle_save()
        self.qapp.processEvents()
        self.assertIn("create_task", self.app.sound_manager.history)
        self.assertEqual(self.app.current_screen_name, "quests")

        created_list = self.quest_service.get_active_quests()
        self.assertEqual(len(created_list), 1)
        quest = created_list[0]
        self.assertEqual(quest.title, "Ship Qt Migration")
        self.assertEqual(quest.xp_reward, 50)
        self.assertEqual(len(quest.subtasks), 2)
        self.assertEqual(quest.subtasks[0].title, "Line A\nLine B")
        self.assertEqual(quest.subtasks[1].title, "Second Subtask")

        # Edit mode pre-fills every field including multi-line subtasks
        self.app.navigate(
            "quest_form",
            mode="edit",
            quest_type="Normal",
            quest_id=quest.id,
            return_to="quest_details",
        )
        self.qapp.processEvents()
        assert form.title_edit is not None
        self.assertEqual(form.title_edit.text(), "Ship Qt Migration")
        self.assertEqual(form.start_date_edit.text(), "2026-12-10")  # type: ignore[union-attr]
        self.assertEqual(form.deadline_edit.text(), "2026-12-20")  # type: ignore[union-attr]
        self.assertEqual(len(form.subtask_inputs), 2)
        self.assertEqual(form.subtask_inputs[0].toPlainText(), "Line A\nLine B")

        form.title_edit.setText("Ship Qt Migration v3")
        form.subtask_inputs[1].setPlainText("Updated Step 2")
        form._handle_save()
        self.qapp.processEvents()
        updated = self.quest_service.get_quest(quest.id)
        self.assertEqual(updated.title, "Ship Qt Migration v3")
        self.assertEqual(updated.subtasks[1].title, "Updated Step 2")
        self.assertEqual(self.app.current_screen_name, "quest_details")

    def test_repeated_invalid_submissions_daily_mode_clear_and_clipboard(self) -> None:
        self.app.navigate("quest_form", mode="create", quest_type="Normal", return_to="quests")
        self.qapp.processEvents()
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        assert form.title_edit is not None
        assert form.error_label is not None
        assert form.start_date_edit is not None
        assert form.deadline_edit is not None

        # Repeated invalid empty/whitespace submissions show VALIDATION ERROR cleanly
        self.app.sound_manager.clear_history()
        form.title_edit.setText("")
        form._handle_save()
        self.assertIn("VALIDATION ERROR", form.error_label.text())
        self.assertIn("error", self.app.sound_manager.history)

        form.title_edit.setText("    ")
        form._handle_save()
        self.assertIn("VALIDATION ERROR", form.error_label.text())

        # Invalid timeline (deadline before start_date) triggers validation error
        form.title_edit.setText("Bad Dates")
        form.start_date_edit.setText("2026-12-20")
        form.deadline_edit.setText("2026-12-10")
        form._handle_save()
        self.assertIn("VALIDATION ERROR", form.error_label.text())

        # Native clipboard operations on NeoLineEdit (selectAll, copy, clear, paste, undo)
        form.title_edit.setText("Clipboard Test")
        form.title_edit.selectAll()
        form.title_edit.copy()
        form.title_edit.clear()
        form.title_edit.paste()
        self.assertEqual(form.title_edit.text(), "Clipboard Test")
        form.title_edit.undo()
        self.assertEqual(form.title_edit.text(), "")

        # Clear form resets fields and hides validation banner
        form.title_edit.setText("Something")
        form._handle_clear()
        self.assertEqual(form.title_edit.text(), "")
        self.assertFalse(form.error_panel.isVisibleTo(form))  # type: ignore[union-attr]

        # Switch to Daily hides timeline & subtasks sections and creates DailyQuest
        form._on_type_changed("Daily")
        self.qapp.processEvents()
        self.assertIsNone(form.start_date_edit)
        self.assertIsNone(form.subtasks_container)
        assert form.title_edit is not None
        form.title_edit.setText("Daily Read 20 Pages")
        form._handle_save()
        self.qapp.processEvents()
        self.assertEqual(len(self.quest_service.get_daily_quests()), 1)


if __name__ == "__main__":
    unittest.main()
