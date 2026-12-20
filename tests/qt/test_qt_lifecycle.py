"""Exercise blocking confirmation, context menu and audio gesture lifetimes."""

from PySide6.QtCore import QEvent, QEventLoop, QPoint, Qt, QTimer
from PySide6.QtGui import QAction, QContextMenuEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu

from src.ui_qt.components import NeoButton
from tests.qt.harness import QtAppTestCase


class TestQtLifecycle(QtAppTestCase):
    def test_restore_failure_emits_only_error(self) -> None:
        from unittest.mock import patch
        from src.services.quest_service import QuestServiceError

        quest = self.quest_service.create_quest("Restore", "Other", "Easy")
        self.quest_service.archive_quest(quest.id)
        self.app.show()
        self.app.navigate("quests", tab="archived")
        self.qapp.processEvents()
        manager = self.app.sound_manager
        manager.clear_history()
        button = next(b for b in self.app.screens["quests"].findChildren(NeoButton)
                      if b.objectName() == "quest_action_restore" and b.isVisible())
        with patch.object(self.quest_service, "unarchive_quest", side_effect=QuestServiceError("Failed")):
            QTest.mouseClick(button, Qt.LeftButton)
        self.assertEqual(manager.history, ["error"])

    def test_confirmation_focus_loop_cleanup_and_shutdown(self) -> None:
        self.app.show()
        self.qapp.processEvents()
        modal = self.app.modal
        modal.show_modal("Confirm", "Test")
        for key in (Qt.Key_Tab, Qt.Key_Backtab):
            for _ in range(8):
                QTest.keyClick(self.app.focusWidget(), key)
                self.assertTrue(modal.isAncestorOf(self.app.focusWidget()))
        modal.cancel()
        for _ in range(10):
            QTimer.singleShot(0, modal.cancel)
            self.assertFalse(self.app.confirm_action("Confirm", "Test"))
        self.qapp.sendPostedEvents(None, QEvent.DeferredDelete)
        self.assertFalse(modal.findChildren(QEventLoop))
        self.app.close()
        self.assertFalse(self.app._midnight.isActive())

    def test_context_menus_and_actions_are_disposed(self) -> None:
        self.app.navigate("quest_form")
        form = self.app.screens["quest_form"]
        event = QContextMenuEvent(QContextMenuEvent.Mouse, QPoint(), QPoint())
        for field in (form.title_edit, form.description_edit):
            before = len(field.findChildren(QAction))
            for _ in range(25):
                QTimer.singleShot(0, lambda: self.qapp.activePopupWidget().close())
                field.contextMenuEvent(event)
            self.qapp.sendPostedEvents(None, QEvent.DeferredDelete)
            self.assertFalse(field.findChildren(QMenu))
            self.assertEqual(len(field.findChildren(QAction)), before)

    def test_completion_click_only_emits_semantic_sound(self) -> None:
        self.quest_service.create_quest("Test", "Other", "Easy")
        self.app.show()
        self.app.navigate("quests")
        self.qapp.processEvents()
        manager = self.app.sound_manager
        manager.clear_history()
        button = next(b for b in self.app.screens["quests"].findChildren(NeoButton)
                       if b.objectName() == "quest_action_complete" and b.isVisible())
        QTest.mouseClick(button, Qt.LeftButton)
        self.assertEqual(manager.history, ["quest_complete"])
