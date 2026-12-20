"""Live language switching, independent of the user's save or system theme."""

from __future__ import annotations

from datetime import date
import gc
import weakref

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from PySide6.QtCore import QEvent, QRect, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtGui import QColor, QImage, QPainter, QPalette
    from PySide6.QtWidgets import QLabel, QPushButton, QWidget

    from src.services import QuestService
    from src.storage import JsonManager
    from src.ui_qt.components.bar_chart import NeoBarChart
    from src.ui_qt.components.button import NeoButton
    from src.ui_qt.components.flow_layout import NeoFlowLayout
    from src.ui_qt.components.inputs import NeoComboBox, NeoLineEdit, NeoPlainTextEdit, _neo_standard_menu
    from src.ui_qt.painting import paint_neo_box
    from src.ui_qt.theme import QtFonts
    from src.ui_shared import i18n
    from src.ui_shared.charts import BarSpec
    from src.ui_shared.tokens import BADGE_STYLES, BUTTON_VARIANTS, INK, PRIMARY_YELLOW


def luminance(color: QColor) -> float:
    channels = (color.redF(), color.greenF(), color.blueF())
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
    return sum(v * w for v, w in zip(linear, (0.2126, 0.7152, 0.0722)))


class TestLiveLanguage(QtAppTestCase):
    language = "en"

    def flush(self) -> None:
        self.qapp.processEvents()
        self.qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.qapp.processEvents()

    def switch(self, code: str) -> None:
        self.quest_service.set_language(code)
        self.app._on_external_data_changed()
        self.flush()
        self.assertEqual(i18n.language, code)
        self.assertEqual(self.app.isRightToLeft(), code == "ar")

    def test_language_switch_reuses_application_stylesheet(self) -> None:
        from unittest.mock import patch

        with patch.object(self.qapp, "setStyleSheet", wraps=self.qapp.setStyleSheet) as install:
            self.switch("ar")
            self.switch("en")
            install.assert_not_called()

    def test_original_bq_artwork_is_identical_across_live_switches(self) -> None:
        from PySide6.QtGui import QIcon, QPixmap
        from src.ui_shared.assets import resolve_asset_path

        png = QPixmap(str(resolve_asset_path("icons", "badquester.png")))
        ico = QIcon(str(resolve_asset_path("icons", "badquester.ico")))
        self.assertFalse(png.isNull())
        self.assertFalse(ico.isNull())
        self.app.show()
        self.app.navigate("settings")
        settings = self.app.screens["settings"]
        for code, title in (("en", "badQuester"), ("ar", "المتخاذل"), ("en", "badQuester")):
            combo = settings.language_combo
            combo.setCurrentIndex(combo.findData(code))
            self.flush()
            self.assertEqual(self.app.windowTitle(), title)
            self.assertEqual(self.app.windowIcon().pixmap(48).toImage(), ico.pixmap(48).toImage())
            for parent in (self.app.sidebar, settings):
                self.assertIn(title, [label.text() for label in parent.findChildren(QLabel)])
                emblem = parent.findChild(QLabel, "brandEmblem")
                self.assertIsNotNone(emblem)
                self.assertEqual(emblem.accessibleName(), "BQ")
                expected = png.scaled(emblem.pixmap().size(), Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation)
                self.assertEqual(emblem.pixmap().toImage(), expected.toImage())

    def click_button(self, parent: QWidget, text: str) -> None:
        self.flush()
        button = next(b for b in parent.findChildren(NeoButton) if b.isVisible() and b.text() == text)
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.flush()

    def test_settings_round_trips_release_old_widgets_and_preserve_both_drafts(self) -> None:
        self.app.show()
        self.click_button(self.app.screens["dashboard"], "+ CREATE NEW QUEST")
        form = self.app.screens["quest_form"]
        form.title_edit.setText("مسودة API 42")
        form.description_edit.setPlainText("unsaved")
        form.add_subtask_row("Draft 1")
        QTest.mouseClick(self.app.sidebar._nav_buttons["settings"], Qt.MouseButton.LeftButton)
        self.flush()
        self.assertTrue(self.app.resume_draft.isVisible())
        self.assertEqual(self.app.resume_draft.text(), "Resume Quest Draft")
        settings = self.app.screens["settings"]
        settings.name_edit.setText("Draft Ali")
        combo = settings.language_combo
        router = self.app.router
        self.flush()
        retired = []
        counts = []
        for code in ("ar", "en") * 5:
            retired.extend(map(weakref.ref, (self.app.sidebar, self.app.header, settings.name_edit)))
            QTest.keyClick(combo, Qt.Key.Key_End if code == "ar" else Qt.Key.Key_Home)
            self.flush()
            self.assertIs(self.app.router, router)
            self.assertEqual(self.app.current_screen_name, "settings")
            self.assertEqual(self.app.windowTitle(), "المتخاذل" if code == "ar" else "badQuester")
            self.assertEqual(self.app.sidebar.x() > 0, code == "ar")
            self.assertEqual(QtFonts.language, code)
            self.assertEqual(settings.name_edit.text(), "Draft Ali")
            self.assertNotEqual(self.quest_service.get_player().name, "Draft Ali")
            self.assertEqual(self.quest_service.get_language(), code)
            self.assertEqual(self.app.toast.x() == 24, code == "ar")
            counts.append(len(self.app.findChildren(QWidget)))
        gc.collect()
        self.assertFalse([obj for obj in retired if obj() is not None])
        self.assertEqual(counts[2:4], counts[-2:])
        QTest.mouseClick(settings.theme_cards["dark"], Qt.MouseButton.LeftButton)
        QTest.keyClick(combo, Qt.Key.Key_End)
        self.assertEqual(self.app.theme_manager.mode, "dark")
        self.click_button(self.app.draft_bar, "متابعة مسودة المهمة")
        self.assertEqual(self.app.current_screen_name, "quest_form")
        self.assertFalse(self.app.draft_bar.isVisible())
        self.assertEqual(form.title_edit.text(), "مسودة API 42")
        self.assertEqual(form.description_edit.toPlainText(), "unsaved")
        self.assertIn("Draft 1", [w.toPlainText() for w in form.subtask_inputs])
        self.click_button(form, i18n.quests.text("SAVE QUEST ->"))
        self.assertEqual(self.app.current_screen_name, "dashboard")
        self.assertFalse(self.app.draft_bar.isVisible())
        self.assertEqual(self.app.dashboard_snapshot().active[0].title, "مسودة API 42")

    def test_discard_and_cancel_clear_suspended_edits(self) -> None:
        self.app.show()
        quest = self.quest_service.create_quest("Original", "Health", "Hard")
        self.app.navigate("quest_form", mode="edit", quest_id=quest.id)
        form = self.app.screens["quest_form"]
        form.title_edit.setText("Changed")
        for key in ("settings", "dashboard"):
            QTest.mouseClick(self.app.sidebar._nav_buttons[key], Qt.MouseButton.LeftButton)
            self.flush()
            self.assertTrue(self.app.draft_bar.isVisible())
        self.app.confirm_handler = lambda *_: False
        self.click_button(self.app.screens["dashboard"], "+ CREATE NEW QUEST")
        self.assertEqual(self.app.current_screen_name, "dashboard")
        self.click_button(self.app.draft_bar, "Resume Quest Draft")
        self.assertEqual(form.quest_id, quest.id)
        self.assertEqual(form.title_edit.text(), "Changed")
        self.click_button(form, "CANCEL")
        self.assertFalse(self.app.draft_bar.isVisible())
        self.assertEqual(self.quest_service.get_quest(quest.id).title, "Original")
        self.app.navigate("dashboard")
        self.click_button(self.app.screens["dashboard"], "+ CREATE NEW QUEST")
        form.title_edit.setText("Discard me")
        QTest.mouseClick(self.app.sidebar._nav_buttons["settings"], Qt.MouseButton.LeftButton)
        self.app.confirm_handler = lambda *_: True
        self.click_button(self.app.draft_bar, "Discard")
        self.assertFalse(self.app.draft_bar.isVisible())
        self.assertEqual(form.title_edit.text(), "")
        self.app.navigate("dashboard")
        self.click_button(self.app.screens["dashboard"], "+ CREATE NEW QUEST")
        self.assertEqual(form.title_edit.text(), "")
        QTest.mouseClick(self.app.sidebar._nav_buttons["settings"], Qt.MouseButton.LeftButton)
        self.assertFalse(self.app.draft_bar.isVisible())

    def test_screen_cache_tracks_language_without_a_storage_write(self) -> None:
        from src.ui_shared.screen_cache import build_screen_cache_token

        revision = self.quest_service.get_state_token()
        english = build_screen_cache_token(revision, ())
        self.app.apply_language("ar")
        self.assertEqual(revision, self.quest_service.get_state_token())
        self.assertNotEqual(english, build_screen_cache_token(revision, ()))

    def test_pending_search_cannot_cache_old_controls_after_language_switch(self) -> None:
        self.app.show()
        self.quest_service.create_quest("Review", "Health", "Easy")
        self.quest_service.create_quest("Other", "Reading", "Easy")
        self.app.navigate("quests")
        self.flush()
        quests = self.app.screens["quests"]
        quests.search_edit.setText("Review")
        self.assertTrue(quests._search_timer.isActive())
        self.app.navigate("settings")
        self.assertFalse(quests._search_timer.isActive())
        combo = self.app.screens["settings"].language_combo
        combo.setCurrentIndex(combo.findData("ar"))
        self.flush()
        # Simulate a late callback even though hide stopped the timer.
        quests._search_timer.timeout.emit()
        self.app.mark_screen_clean("quests")
        self.assertIsNone(self.app.router.compute_cache_token("quests", {}))
        self.app.navigate("quests")
        self.flush()
        self.assertEqual(quests.search_edit.placeholderText(), i18n.quests.text("Search quests..."))
        self.assertEqual(quests.search_edit.text(), "Review")
        self.assertEqual(len(quests.rendered_cards), 1)

    def test_filter_values_and_overlays_survive_external_language_changes(self) -> None:
        self.app.show()
        self.quest_service.create_quest("API 42", "Health", "Hard", deadline=date.today().isoformat())
        self.app.navigate("quests")
        quests = self.app.screens["quests"]
        quests.category_combo.setCurrentIndex(quests.category_combo.findData("Health"))
        quests.search_edit.setText("API")
        self.switch("ar")
        self.assertEqual(quests.category_combo.currentData(), "Health")
        self.assertEqual(quests.category_combo.currentText(), i18n.core.label("Health"))
        self.assertEqual(quests.search_edit.text(), "API")
        self.app.navigate("timeline")
        timeline = self.app.screens["timeline"]
        timeline.schedule()
        timeline.dialog.title.setText("Quick مسودة")
        timeline.dialog.start.setText("2027-01-01")
        timeline.dialog.difficulty.setCurrentIndex(timeline.dialog.difficulty.findData("Hard"))
        self.switch("en")
        self.assertEqual(timeline.dialog.title.text(), "Quick مسودة")
        self.assertEqual(timeline.dialog.start.text(), "2027-01-01")
        self.assertEqual(timeline.dialog.difficulty.currentData(), "Hard")
        timeline.dialog.reject()
        timeline.preview(timeline.entries[0])
        self.switch("ar")
        self.assertEqual(timeline.dialog.accessibleName(), i18n.timeline.text("preview"))
        timeline.dialog.reject()
        self.app.navigate("achievements")
        page = self.app.screens["achievements"]
        page.open_track(page.track_cards[0].track)
        metric = page.dialog.track.metric
        self.switch("en")
        self.assertEqual(page.dialog.track.metric, metric)
        self.assertEqual(page.track_cards[0].button.text(), i18n.achievements.TEXT["details"])
        page.dialog.reject()
        modal = self.app.modal
        modal.show_modal(lambda: i18n.quests.template("delete_title", "API 42"), "API 42")
        self.app.show_toast("Done", medals=("field_operative",))
        self.switch("ar")
        self.assertTrue(modal.is_open)
        self.assertEqual(modal.title_label.text(), i18n.quests.template("delete_title", "API 42"))
        self.assertEqual(modal.confirm_btn.text(), i18n.core.SHELL["confirm"])
        self.assertIn(i18n.achievements.achievement_title("field_operative"), self.app.toast.text)
        modal.cancel()

    def test_single_heatmap_mirror_and_custom_painting(self) -> None:
        self.app.show()
        self.app.navigate("statistics")
        screen = self.app.screens["statistics"]
        chart = NeoBarChart([BarSpec("A", 1, "1", INK), BarSpec("B", 2, "2", INK)])
        host = QWidget()
        flow = NeoFlowLayout(host)
        labels = [QLabel("A"), QLabel("B")]
        for label in labels:
            flow.addWidget(label)
        host.resize(240, 80)
        host.show()
        chart.show()
        self.addCleanup(host.close)
        self.addCleanup(chart.close)
        for code in ("en", "ar", "en"):
            self.switch(code)
            rtl = code == "ar"
            days = sorted((b for b in screen.findChildren(QPushButton)
                           if b.objectName().startswith("activity-") and b.isVisible()),
                          key=lambda b: b.objectName())
            self.assertEqual(len(days), 28)
            self.assertEqual(len({b.objectName() for b in days}), 28)
            for first, second in zip(days, days[1:]):
                if first.y() == second.y():
                    self.assertEqual(first.x() > second.x(), rtl)
            self.assertEqual(labels[0].x() > labels[1].x(), rtl)
            chart.grab()
            self.assertEqual(chart.last_bar_rects[0].x() > chart.last_bar_rects[1].x(), rtl)
            image = QImage(50, 30, QImage.Format.Format_ARGB32)
            image.fill(Qt.GlobalColor.transparent)
            with QPainter(image) as painter:
                paint_neo_box(painter, QRect(0, 0, 50, 30), PRIMARY_YELLOW, shadow=4)
            self.assertEqual(image.pixelColor(0 if rtl else 49, 29), QColor(INK))
            self.assertEqual(image.pixelColor(49 if rtl else 0, 29).alpha(), 0)

    def test_dark_palette_controls_and_selection_contrast(self) -> None:
        def check(foreground: QColor, background: QColor) -> None:
            low, high = sorted([luminance(foreground), luminance(background)])
            self.assertGreaterEqual((high + 0.05) / (low + 0.05), 4.5,
                                    (foreground.name(), background.name()))

        for bg, fg in BADGE_STYLES.values():
            check(QColor(fg), QColor(bg))
        for bg, fg, hover, hover_fg in BUTTON_VARIANTS.values():
            check(QColor(fg), QColor(bg))
            check(QColor(hover_fg), QColor(hover))
        role = QPalette.ColorRole
        original = self.qapp.palette()
        self.addCleanup(self.qapp.setPalette, original)
        for code in ("en", "ar"):
            self.switch(code)
            for mode in ("light", "dark"):
                dark = QPalette(QColor("#161616"))
                dark.setColor(role.Text, QColor("#ffffff"))
                dark.setColor(role.PlaceholderText, QColor("#dddddd"))
                self.qapp.setPalette(dark)
                self.app.theme_manager.apply(mode, force=True)
                field = NeoLineEdit(placeholder="test")
                menu = _neo_standard_menu(field)
                combo = NeoComboBox(["A", "B"])
                memo = NeoPlainTextEdit(placeholder="test")
                for widget in (field, menu, combo, combo.view(), memo):
                    widget.ensurePolished()
                    palette = widget.palette()
                    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive,
                                  QPalette.ColorGroup.Disabled):
                        for fg, bg in ((role.Text, role.Base), (role.ButtonText, role.Button),
                                       (role.PlaceholderText, role.Base), (role.WindowText, role.Window),
                                       (role.ToolTipText, role.ToolTipBase), (role.HighlightedText, role.Highlight)):
                            check(palette.color(group, fg), palette.color(group, bg))
                field.deleteLater()
                combo.deleteLater()
                memo.deleteLater()


class TestWatchedLanguage(QtAppTestCase):
    language = "en"
    enable_file_watcher = True

    def test_local_toggle_reconciles_external_display_changes_before_debounce(self) -> None:
        self.app.show()
        self.app.navigate("settings")
        settings = self.app.screens["settings"]
        settings.name_edit.setText("Draft")
        writer = JsonManager(self.data_path)
        for language, theme in (("ar", "dark"), ("ar", "light"), ("en", "light")):
            with self.subTest(language=language, theme=theme):
                data = writer.load()
                data.settings["language"] = language
                data.player.theme_preference = theme
                writer.save(data)
                # No event processing between the external save and the local write.
                settings.notification_toggles["notify_daily_briefing"].click()
                self.assertEqual(self.app._last_state_token, self.quest_service.get_state_token())
                self.assertEqual(i18n.language, language)
                self.assertEqual(self.app.isRightToLeft(), language == "ar")
                self.assertEqual(self.app.theme_manager.mode, theme)
                self.assertEqual(settings.language_combo.currentData(), language)
                self.assertEqual(settings.name_edit.text(), "Draft")
                self.assertNotEqual(writer.load().player.notify_daily_briefing,
                                    data.player.notify_daily_briefing)

    def test_watcher_relocalizes_active_drafts_without_writing_back(self) -> None:
        writer = QuestService(JsonManager(self.data_path))
        self.app.show()
        self.app.navigate("quest_form")
        form = self.app.screens["quest_form"]
        form.title_edit.setText("Draft 42")
        form.add_subtask_row("subtask")
        form.category_combo.setCurrentIndex(form.category_combo.findData("Health"))
        writer.set_language("ar")
        original = self.data_path.read_bytes()
        self.assertTrue(pump_until(lambda: self.app.isRightToLeft()))
        self.assertEqual(form.title_edit.text(), "Draft 42")
        self.assertEqual(form.category_combo.currentData(), "Health")
        self.assertIn("subtask", [w.toPlainText() for w in form.subtask_inputs])
        self.assertEqual(self.data_path.read_bytes(), original)
        self.app.navigate("settings")
        settings = self.app.screens["settings"]
        settings.handle_edit.setText("@draft")
        writer.set_language("en")
        self.assertTrue(pump_until(lambda: not self.app.isRightToLeft()))
        self.assertEqual(settings.handle_edit.text(), "@draft")
        self.assertEqual(settings.language_combo.currentData(), "en")
