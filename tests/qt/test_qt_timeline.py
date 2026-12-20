from datetime import date, timedelta

from src.services import QuestService
from src.storage import JsonManager
from src.ui_shared.screens import SCREEN_NAMES, SCREEN_REGISTRY
from src.ui_shared.i18n import timeline_ar as ar
from src.ui_shared.i18n.ar import digits
from tests.qt.harness import QtAppTestCase, pump_until


class TimelineTestCase(QtAppTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.app.show()
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        QTest.mouseClick(self.app.sidebar._nav_buttons["timeline"], Qt.MouseButton.LeftButton)
        self.qapp.processEvents()
        self.screen = self.app.screens["timeline"]
        self.day = date.today()


class TestTimelineScreen(TimelineTestCase):
    def test_navigation_and_theme(self) -> None:
        self.assertEqual(len(SCREEN_NAMES), 8)
        self.assertIn("timeline", {spec.key for spec in SCREEN_REGISTRY})
        self.assertTrue(self.app.sidebar._nav_buttons["timeline"].isChecked())
        s = self.screen
        self.assertEqual(s.count, 0)
        s.filter_category("Health")
        for view, step in (("Month", 31), ("Week", 7), ("Day", 1), ("Gantt", 15)):
            start = date(2026, 12, 1)
            s.select(view, start)
            s.step(1)
            self.assertEqual(s.selected, start + timedelta(days=step))
            s.step(-1)
            self.assertEqual(s.selected, start)
            self.assertEqual(s.category, "Health")
            self.app.apply_theme_preference("dark")
            self.qapp.processEvents()
            self.app.apply_theme_preference("light")

    def test_schedule_plays_only_the_result_sound(self) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        self.screen.schedule(self.day)
        self.qapp.processEvents()
        dialog = self.screen.dialog
        sounds = self.app.sound_manager
        for title, deadline in (("", str(self.day)), ("   ", str(self.day)), ("Read", ""),
                                ("Read", "invalid"), ("Read", str(self.day - timedelta(days=1)))):
            dialog.title.setText(title)
            dialog.deadline.setText(deadline)
            sounds.reset_priority_lock()
            sounds.clear_history()
            QTest.mouseClick(dialog.submit, Qt.MouseButton.LeftButton)
            self.assertEqual(sounds.history, ["error"])
            self.assertTrue(dialog.error.isVisible())
            self.assertTrue(dialog.submit.isEnabled())
            if not title.strip():
                self.assertTrue(dialog.title.hasFocus())
                self.assertEqual(dialog.error.text(), ar.text("title_required"))
        self.assertFalse(self.quest_service.get_active_quests())
        dialog.deadline.setText(str(self.day))
        sounds.reset_priority_lock()
        sounds.clear_history()
        QTest.mouseClick(dialog.submit, Qt.MouseButton.LeftButton)
        self.assertEqual(sounds.history, ["create_task"])
        self.assertEqual(len(self.quest_service.get_active_quests()), 1)

    def test_in_window_schedule_presets_and_reward(self) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        from src.ui_qt.components import NeoButton

        day = date(2028, 2, 26)
        self.screen.select("Month", day)
        self.screen.header.cta_button.click()
        self.qapp.processEvents()
        dialog = self.screen.dialog
        self.assertFalse(dialog.isWindow())
        self.assertEqual((dialog.start.text(), dialog.deadline.text()), (str(day), str(day)))
        presets = {b.accessibleName(): b for b in dialog.findChildren(NeoButton)}
        presets[f"{ar.text('deadline')} {ar.text('+3D')}"].click()
        self.assertEqual(dialog.deadline.text(), "2028-02-29")
        presets[f"{ar.text('deadline')} {ar.text('+7D')}"].click()
        self.assertEqual(dialog.deadline.text(), "2028-03-04")
        presets[f"{ar.text('start')} {ar.text('CLEAR')}"].click()
        self.assertFalse(dialog.start.text())
        presets[f"{ar.text('deadline')} {ar.text('+7D')}"].click()
        self.assertEqual(dialog.deadline.text(), str(self.day + timedelta(days=7)))
        dialog.start.setText("invalid")
        presets[f"{ar.text('deadline')} {ar.text('+3D')}"].click()
        self.assertEqual(dialog.deadline.text(), str(self.day + timedelta(days=3)))
        presets[f"{ar.text('start')} {ar.text('TODAY')}"].click()
        presets[f"{ar.text('deadline')} {ar.text('TODAY')}"].click()
        self.assertEqual((dialog.start.text(), dialog.deadline.text()), (str(self.day), str(self.day)))
        presets[f"{ar.text('deadline')} {ar.text('CLEAR')}"].click()
        dialog.title.setText("Read")
        dialog.submit.click()
        self.assertTrue(dialog.error.isVisible())
        self.assertEqual(dialog.error.text(), ar.text("deadline_required"))
        self.assertFalse(dialog.deadline.text())
        for level, xp in (("Easy", 10), ("Medium", 25), ("Hard", 50)):
            dialog.difficulty.setCurrentIndex(dialog.difficulty.findData(level))
            self.assertEqual(dialog.reward.text, ar.xp(xp))
            self.assertEqual(dialog.reward.variant, "yellow")
        QTest.keyClick(dialog.title, Qt.Key.Key_Escape)
        self.assertIsNone(self.screen.dialog)

    def test_overlays_center_resize_and_close_at_supported_sizes(self) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        self.quest_service.create_quest("Preview", "Programming", "Hard", deadline=str(self.day))
        self.app.refresh_current_screen()
        for preview in (False, True):
            if preview:
                self.screen.preview(self.screen.entries[0])
            else:
                self.screen.schedule()
            dialog = self.screen.dialog
            for width, height in ((820, 600), (1024, 720), (1280, 800), (1920, 1080)):
                self.app.resize(width, height)
                self.qapp.processEvents()
                self.assertIs(dialog.window(), self.app)
                self.assertEqual(dialog.geometry(), self.app.rect())
                self.assertTrue(dialog.rect().contains(dialog.card.geometry()))
                self.assertLess(dialog.card.height(), 560)
                self.assertLessEqual((dialog.rect().center() - dialog.card.geometry().center()).manhattanLength(), 2)
                self.assertEqual((dialog.card.border_width, dialog.card.shadow_offset), (2, 4))
            for _ in range(16):
                QTest.keyClick(self.qapp.focusWidget(), Qt.Key.Key_Tab)
                self.assertTrue(dialog.isAncestorOf(self.qapp.focusWidget()))
            dialog.close_button.click()
            self.assertIsNone(self.screen.dialog)

    def test_quick_create_and_sync(self) -> None:
        s = self.screen
        s.schedule()
        dialog = s.dialog
        dialog.title.setText("Launch")
        dialog.difficulty.setCurrentIndex(dialog.difficulty.findData("Hard"))
        dialog.start.setText(str(self.day + timedelta(days=1)))
        dialog.save()
        self.assertTrue(dialog.error.text())
        self.assertEqual(dialog.title.text(), "Launch")
        dialog.start.clear()
        dialog.save()
        dialog.save()
        self.qapp.processEvents()
        self.assertEqual((s.view, s.count, s.entries[0].xp), ("Day", 1, 50))
        self.app.navigate("dashboard")
        self.assertEqual(self.app.screens["dashboard"].active_quest_cards[0].title_label.text(), "Launch")
        self.app.navigate("quests")
        self.assertEqual(len(self.app.screens["quests"].rendered_cards), 1)
        self.app.screens["quests"]._handle_complete_normal(s.entries[0].source_id)
        self.app.navigate("timeline")
        self.assertEqual(s.entries[0].status, "Completed")
        self.assertIn(digits(50), self.app.sidebar.xp_label.text())

    def test_preview_text_stays_readable_across_palettes(self) -> None:
        from dataclasses import replace
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QTextEdit
        from src.ui_shared.tokens import INK, ON_SECONDARY_BLUE, SECONDARY_BLUE

        self.quest_service.create_quest("مراجعة <Qt>", "Programming", "Hard", deadline=str(self.day))
        self.screen.refresh()
        original = self.qapp.palette()
        self.addCleanup(self.qapp.setPalette, original)
        for view, foreground, status, description in (
            ("Week", "white", "Active", ""),
            ("Gantt", "white", "Completed", "وصف طويل " * 60),
            ("Month", "black", "Overdue", "Read & review"),
        ):
            with self.subTest(view=view, status=status):
                palette = QPalette(original)
                palette.setColor(QPalette.ColorRole.Text, QColor(foreground))
                self.qapp.setPalette(palette)
                self.screen.select(view, self.day)
                entry = replace(self.screen.entries[0], status=status, description=description,
                                completed=self.day if status == "Completed" else None)
                canvas = self.screen.chart if view == "Gantt" else self.screen.grid
                canvas.preview.emit(entry)
                self.qapp.processEvents()
                dialog = self.screen.dialog
                summary = dialog.findChild(QTextEdit)
                self.assertTrue(summary.isReadOnly())
                self.assertFalse(summary.textCursor().hasSelection())
                self.assertIn(entry.title, summary.toPlainText())
                self.assertIn(description or ar.text("empty_description"), summary.toPlainText())
                colors = summary.viewport().palette()
                self.assertEqual(colors.text().color(), QColor(INK))
                self.assertEqual(colors.highlight().color(), QColor(SECONDARY_BLUE))
                self.assertEqual(colors.highlightedText().color(), QColor(ON_SECONDARY_BLUE))
                self.app.apply_theme_preference("dark")
                colors = summary.viewport().palette()
                self.assertEqual(colors.text().color(), QColor("#F5F5F0"))
                self.assertEqual(colors.highlight().color(), QColor("#FFD400"))
                self.assertEqual(colors.highlightedText().color(), QColor(INK))
                self.app.apply_theme_preference("light")
                dialog.reject()

    def test_form_across_views_preview_and_return(self) -> None:
        self.app.navigate("quest_form", mode="create", quest_type="Normal")
        f = self.app.screens["quest_form"]
        f.title_edit.setText("Two days")
        f.start_date_edit.setText("2026-12-07")
        f.deadline_edit.setText("2026-12-08")
        f._handle_save()
        self.app.navigate("timeline")
        s = self.screen
        monday = date(2026, 12, 7)
        s.filter_category(s.entries[0].category)
        for view in ("Month", "Week", "Gantt"):
            s.select(view, monday)
            self.qapp.processEvents()
            canvas = s.chart if view == "Gantt" else s.grid
            span = canvas.bars[0][1]
            self.assertEqual((span.first, span.last), (monday, monday + timedelta(days=1)))
        for day in (monday, monday + timedelta(days=1)):
            s.select("Day", day)
            self.assertEqual(s.count, 1)
        s.preview(s.entries[0])
        s.dialog.choose("Open")
        details = self.app.screens["quest_details"]
        self.assertEqual(details.return_to, "timeline")
        details._go_back()
        self.assertEqual((s.view, s.selected), ("Day", day))
        s.preview(s.entries[0])
        s.dialog.choose("Edit")
        f._navigate_back()
        self.assertEqual(self.app.current_screen_name, "timeline")
        s.act("Edit", s.entries[0])
        f.title_edit.setText("Edited")
        f._handle_save()
        self.assertEqual(s.entries[0].title, "Edited")
        self.app.confirm_handler = lambda *_: True
        s.act("Delete", s.entries[0])
        self.assertFalse(s.entries)


class TestTimelineExternalRefresh(TimelineTestCase):
    enable_file_watcher = True

    def test_external_refresh_preserves_draft_and_closes_stale_preview(self) -> None:
        s = self.screen
        s.select("Week")
        s.schedule()
        s.dialog.title.setText("Draft")
        external = QuestService(JsonManager(self.data_path))
        q = external.create_quest("External", "Health", "Easy", deadline=str(self.day))
        self.assertTrue(pump_until(lambda: s.count == 1))
        self.assertEqual(s.view, "Week")
        self.assertEqual(s.dialog.title.text(), "Draft")
        s.dialog.reject()
        s.preview(s.entries[0])
        external.delete_quest(q.id)
        self.assertTrue(pump_until(lambda: s.dialog is None and not s.entries))
