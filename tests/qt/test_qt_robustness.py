"""Regression coverage for cramped layouts, live settings and notification priority."""
from PySide6.QtGui import QColor, QPalette

from src.storage import JsonManager
from src.ui_qt.components.quest_card import QuestTitle
from src.ui_shared.tokens import MUTED_INK
from tests.qt.harness import QtAppTestCase, pump_until


class TestQtRobustness(QtAppTestCase):
    enable_file_watcher = True

    def test_long_title_fits_grid_list_dashboard_and_details(self) -> None:
        title = "LongIdentifier_" * 5
        quest = self.quest_service.create_quest(title, "Reading", "Easy")
        self.app.resize(820, 600)
        self.app.show()
        for name in ("dashboard", "quests", "quest_details"):
            self.app.navigate(name, quest_id=quest.id, quest_type="Normal")
            page = self.app.screens[name]
            for mode in (("grid", "list") if name == "quests" else (None,)):
                with self.subTest(name=name, mode=mode):
                    if mode:
                        page._on_view_mode_selected(mode)
                    self.qapp.processEvents()
                    scroll = page.scroll
                    self.assertTrue(pump_until(lambda: not scroll._resize_timer.isActive()))
                    self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                    self.assertLessEqual(scroll.content.minimumSizeHint().width(), scroll.viewport().width())
                    labels = [label for label in page.findChildren(QuestTitle) if label.isVisible()]
                    self.assertTrue(any(title.upper() in label.toolTip().upper() for label in labels))

    def test_profile_draft_survives_resize_and_watcher_reloads_preferences(self) -> None:
        self.app.resize(820, 600)
        self.app.show()
        self.app.navigate("settings")
        screen = self.app.screens["settings"]
        self.assertTrue(pump_until(lambda: screen._compact))
        screen.name_edit.setText("Draft")
        self.app.resize(1500, 900)
        self.assertTrue(pump_until(lambda: not screen._compact))
        self.assertEqual(screen.name_edit.text(), "Draft")
        external = JsonManager(self.data_path)
        for mode, sound in (("dark", False), ("light", True)):
            data = external.load()
            data.player.theme_preference = mode
            data.player.sound_enabled = sound
            data.player.role_title = mode
            external.save(data)
            self.assertTrue(pump_until(lambda: screen.role_title_edit.text() == mode))
            self.assertEqual(screen.name_edit.text(), "Draft")
            self.assertEqual(self.app.theme_manager.mode, mode)
            self.assertEqual(self.app.sound_manager.enabled, sound)
        screen._handle_save_profile()
        self.assertEqual(external.load().player.name, "Draft")

    def test_placeholder_palette_in_both_themes(self) -> None:
        self.app.show()
        self.app.navigate("quest_form")
        for mode in ("light", "dark"):
            self.app.apply_theme_preference(mode)
            self.qapp.processEvents()
            form = self.app.screens["quest_form"]
            for control in (form.title_edit, form.description_edit, form.deadline_edit):
                self.assertEqual(control.palette().color(QPalette.PlaceholderText), QColor(MUTED_INK if mode == "light" else "#A3A3AD"))

    def test_error_preempts_award_then_resumes_before_routine_updates(self) -> None:
        self.app.show()
        toast = self.app.toast
        self.app.show_toast("Completed", kind="level_up", medals=("field_operative",))
        self.app.show_toast("Saved")
        self.assertIn("عميل ميداني", toast.text)
        for _ in range(4):
            self.app.show_toast("Disk full", kind="error")
        self.assertEqual(self.app.sound_manager.history.count("error"), 1)
        self.assertEqual(len(toast._pending), 2)
        for i in range(100):
            self.app.show_toast(str(i))
        self.assertEqual(len(toast._pending), toast.MAX_PENDING)
        self.app.show_toast("Second error", kind="error")
        self.assertIn("Disk full", toast.text)
        toast.dismiss_label.click()
        self.assertIn("Second error", toast.text)
        toast.dismiss_label.click()
        self.assertIn("عميل ميداني", toast.text)
        toast.dismiss_label.click()
        self.assertIn("Saved", toast.text)
        self.app.hide_toast()
        self.assertFalse(toast._pending)
        self.assertFalse(toast._timer.isActive())

    def test_timeout_shows_queued_medals_without_attaching_them_to_error(self) -> None:
        self.app.show()
        self.app.show_toast("Error", kind="error", duration_ms=75)
        self.app.show_toast("Completed", kind="level_up", medals=("field_operative",))
        self.assertNotIn("عميل ميداني", self.app.toast.text)
        self.assertTrue(pump_until(lambda: "عميل ميداني" in self.app.toast.text))
