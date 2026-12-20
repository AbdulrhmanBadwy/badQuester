"""Arabic shell/control checks without save files or temporary directories."""

import unittest

from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication


@unittest.skipUnless(HAS_PYSIDE6, "PySide6 is not installed")
class TestArabicShell(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = ensure_qapplication()

    def setUp(self) -> None:
        from PySide6.QtWidgets import QWidget
        from src.ui_qt.theme import ThemeManager
        ThemeManager.instance().apply("light")
        self.host = QWidget()
        self.host.resize(820, 600)
        self.host.show()

    def tearDown(self) -> None:
        self.host.close()
        self.host.deleteLater()
        self.app.processEvents()

    def test_startup_is_arabic_egypt_rtl_and_translator_is_retained(self) -> None:
        from PySide6.QtCore import QLocale, Qt
        from src.ui_qt.localization import configure_arabic_application
        translator = self.app._arabic_translator
        configure_arabic_application(self.app)
        self.assertIs(self.app._arabic_translator, translator)
        self.assertEqual(QLocale().language(), QLocale.Language.Arabic)
        self.assertEqual(QLocale().territory(), QLocale.Country.Egypt)
        self.assertEqual(self.host.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertFalse(translator.isEmpty())

    def test_combo_plain_items_canonical_userdata_and_arrow_geometry(self) -> None:
        from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
        from src.ui_qt.components import NeoComboBox
        combo = NeoComboBox(["Plain", "Custom"], self.host)
        self.assertEqual(combo.itemText(0), "Plain")
        self.assertIsNone(combo.itemData(0))
        combo.addItem("صعب", "Hard")
        combo.setCurrentIndex(2)
        self.assertEqual(combo.currentData(), "Hard")
        combo.resize(200, 40)
        combo.show()
        self.app.processEvents()
        option = QStyleOptionComboBox()
        combo.initStyleOption(option)
        arrow = combo.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                            QStyle.SubControl.SC_ComboBoxArrow, combo)
        self.assertLess(arrow.center().x(), combo.width() // 2)
        edit_field = combo.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                                 QStyle.SubControl.SC_ComboBoxEditField, combo)
        self.assertGreater(edit_field.left(), arrow.right())
        self.assertFalse(combo.grab().isNull())

    def test_card_shadow_and_pressed_button_move_bottom_left(self) -> None:
        from PySide6.QtGui import QColor
        from src.ui_qt.components import NeoButton, NeoCard
        from src.ui_shared.tokens import CARD_BG, INK
        card = NeoCard(self.host, bg=CARD_BG, padding=10, shadow_offset=4)
        card.resize(140, 80)
        card.show()
        self.assertEqual(card.contentsMargins().left() - card.contentsMargins().right(), 4)
        image = card.grab().toImage()
        self.assertEqual(image.pixelColor(0, 79), QColor(INK))
        self.assertEqual(image.pixelColor(4, 0), QColor(INK))
        button = NeoButton("تأكيد", self.host, shadow_offset=2)
        button.resize(100, 40)
        button.show()
        raised = button.grab().toImage()
        self.assertEqual(raised.pixelColor(2, 0), QColor(INK))
        button.setDown(True)
        pressed = button.grab().toImage()
        self.assertEqual(pressed.pixelColor(0, 2), QColor(INK))

    def test_progress_flows_right_to_left_and_toggle_keeps_value(self) -> None:
        from PySide6.QtGui import QColor
        from src.ui_qt.components import NeoProgressBar, NeoToggle
        from src.ui_shared.tokens import PRIMARY_YELLOW, SECONDARY_BG
        bar = NeoProgressBar(self.host, percentage=25)
        bar.resize(100, 16)
        image = bar.grab().toImage()
        self.assertEqual(image.pixelColor(90, 8), QColor(PRIMARY_YELLOW))
        self.assertEqual(image.pixelColor(10, 8), QColor(SECONDARY_BG))
        toggle = NeoToggle(self.host, value=False)
        toggle.click()
        self.assertTrue(toggle.value)

    def test_flow_and_tabs_keep_first_item_on_right(self) -> None:
        from PySide6.QtWidgets import QLabel, QWidget
        from src.ui_qt.components import NeoTabs
        from src.ui_qt.components.flow_layout import NeoFlowLayout
        panel = QWidget(self.host)
        flow = NeoFlowLayout(panel)
        labels = [QLabel(text) for text in ("أول", "ثان")]
        for label in labels:
            label.setFixedSize(40, 24)
            flow.addWidget(label)
        panel.resize(180, 80)
        panel.show()
        flow.setGeometry(panel.rect())
        self.assertGreater(labels[0].x(), labels[1].x())
        tabs = NeoTabs([("first", "أول"), ("second", "ثان")], parent=self.host)
        tabs.show()
        self.app.processEvents()
        self.assertGreater(tabs._buttons['first'].x(), tabs._buttons['second'].x())
        tabs.select("second")
        self.assertEqual(tabs.active_key, "second")

    def test_palette_is_legible_in_every_group_and_theme(self) -> None:
        from PySide6.QtGui import QColor, QPalette
        from src.ui_qt.theme import ThemeManager
        from src.ui_shared.tokens import INK
        for mode in ("light", "dark"):
            ThemeManager.instance().apply(mode, force=True)
            palette = self.app.palette()
            for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
                for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText,
                             QPalette.ColorRole.ButtonText, QPalette.ColorRole.HighlightedText):
                    expected = INK if mode == "light" or role == QPalette.ColorRole.HighlightedText else "#F5F5F0"
                    self.assertEqual(palette.color(group, role), QColor(expected))
                self.assertNotEqual(palette.color(group, QPalette.ColorRole.Base), QColor(INK))

    def test_toast_bottom_left_arabic_unlocks_and_dismiss(self) -> None:
        from src.ui_qt.components import NeoToast
        toast = NeoToast(self.host)
        toast.show_toast("Synthetic API 42", medals=("field_operative", "zero_overdue"))
        self.app.processEvents()
        self.assertEqual(toast.x(), 24)
        self.assertEqual(self.host.rect().bottom() - toast.geometry().bottom(), 24)
        self.assertIn("عميل ميداني", toast.text)
        self.assertIn("Synthetic API 42", toast.text)
        toast.next_button.click()
        self.assertIn("بلا تأخير", toast.text)
        self.assertIn("+٤٠ نقطة خبرة", toast.text)
        toast.dismiss_label.click()
        self.assertTrue(toast.isHidden())

    def test_tracks_and_dialogs_render_all_arabic_requirements(self) -> None:
        from PySide6.QtWidgets import QLabel
        from src.models.achievement import ACHIEVEMENT_CATALOG
        from src.services.achievement_service import AchievementStatus, AchievementTrackStatus
        from src.ui_qt.components.achievement_cards import TrackCard, TrackDialog
        from src.ui_shared.i18n.achievements_ar import TRACKS, achievement_requirement
        for metric in TRACKS:
            definitions = sorted((d for d in ACHIEVEMENT_CATALOG if d.metric_key == metric), key=lambda d: d.tier)
            ranks = tuple(AchievementStatus(d, False, None, d.xp_reward, 0, d.target_value, 0) for d in definitions)
            track = AchievementTrackStatus(metric, ranks, 0, 0, None)
            card = TrackCard(track, lambda: None, {}, parent=self.host)
            card.resize(300, card.sizeHint().height())
            card.show()
            self.assertIn(TRACKS[metric], card.button.accessibleName())
            self.assertFalse(card.grab().isNull())
            dialog = TrackDialog(self.host, track)
            dialog.open()
            self.app.processEvents()
            self.assertTrue(self.host.rect().contains(dialog.card.geometry()))
            copy = "\n".join(label.text() for label in dialog.findChildren(QLabel))
            for definition in definitions:
                self.assertIn(achievement_requirement(definition.id), copy)
            dialog.reject()
            card.close()

    def test_complete_shell_achievements_and_names_with_in_memory_services(self) -> None:
        from copy import deepcopy
        from datetime import datetime
        from pathlib import Path
        from unittest.mock import Mock
        from PySide6.QtCore import Qt
        from src.services import AchievementService, QuestService, StatisticsService, StreakService, XPService
        from src.storage.json_manager import AppData, JsonManager
        from src.ui_qt.app import QtBadQuesterApp

        data = AppData.create_default("aLi أحمد 42", now=datetime(2026, 12, 7))
        storage = Mock(spec=JsonManager)
        storage.load.side_effect = lambda: deepcopy(data)
        storage.get_state_token.return_value = (1, 1, 1)
        window = QtBadQuesterApp(QuestService(storage), XPService(storage), StreakService(storage),
                                StatisticsService(storage), AchievementService(storage),
                                data_file_path=Path("synthetic-in-memory.json"), enable_file_watcher=False)
        try:
            window.show()
            self.assertEqual(window.layoutDirection(), Qt.LayoutDirection.RightToLeft)
            self.assertEqual(window.chip_name_label.text(), "aLi أحمد 42")
            self.assertIn("aLi أحمد 42", window.header.greeting_label.text())
            window.navigate("achievements")
            for width, height in ((1280, 800), (820, 600)):
                window.resize(width, height)
                self.app.processEvents()
                self.assertGreater(window.sidebar.x(), window.router.x())
                screen = window.screens['achievements']
                self.assertEqual(len(screen.track_cards), 8)
                self.assertFalse(window.grab().isNull())
                screen.open_track(screen.track_cards[0].track)
                self.app.processEvents()
                self.assertTrue(window.rect().contains(screen.dialog.card.geometry()))
                screen.dialog.reject()
            storage.save.assert_not_called()
        finally:
            window.close()
            window.deleteLater()
            self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
