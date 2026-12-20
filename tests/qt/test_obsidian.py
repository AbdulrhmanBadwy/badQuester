"""Live palette changes on existing controls, using isolated storage."""
from tests.qt.harness import QtAppTestCase
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.painting.medals import _art
from src.ui_shared.palette import DARK, LIGHT


class TestObsidian(QtAppTestCase):
    language = "en"

    def test_card_and_medal_follow_live_mode(self) -> None:
        card = NeoCard()
        card.resize(120, 80)
        keys = []
        for mode, colors in (("light", LIGHT), ("dark", DARK), ("light", LIGHT)):
            self.app.apply_theme_preference(mode)
            image = card.grab().toImage()
            for x, y, expected in ((0, 0, colors.border), (20, 20, colors.card),
                                   (119, 79, colors.shadow)):
                self.assertEqual(image.pixelColor(x, y).name().upper(), expected)
            keys.append(_art(0, "star", False).cacheKey())
        self.assertNotEqual(keys[0], keys[1])
        self.assertEqual(keys[0], keys[2])
        card.deleteLater()

    def test_cached_dashboard_and_theme_selection(self) -> None:
        from PySide6.QtWidgets import QLabel

        self.app.show()
        self.app.navigate("dashboard")
        page = self.app.screens["dashboard"]
        muted = [w for w in page.findChildren(QLabel) if w.property("role") == "muted"]
        self.assertTrue(muted)
        for mode, colors in (("dark", DARK), ("light", LIGHT)):
            self.app.apply_theme_preference(mode)
            self.qapp.processEvents()
            for label in muted:
                self.assertEqual(label.palette().windowText().color().name().upper(), colors.muted)
            self.app.navigate("settings")
            panel = self.app.screens["settings"].theme_cards[mode]
            self.assertEqual(panel._bg, colors.yellow)
            self.app.navigate("dashboard")

    def test_open_toasts_repaint_in_place(self) -> None:
        self.app.show()
        toast = self.app.toast
        for kind, border in (("success", DARK.green), ("info", DARK.blue),
                             ("error", DARK.red), ("level_up", DARK.yellow),
                             ("warning", DARK.yellow)):
            toast.clear()
            toast.show_toast("Review مراجعة API v2", kind=kind, duration_ms=0)
            copy = toast.text
            for mode, expected in (("dark", border), ("light", LIGHT.border)):
                self.app.apply_theme_preference(mode)
                self.qapp.processEvents()
                self.assertEqual(toast.text, copy)
                self.assertEqual(toast.grab().toImage().pixelColor(0, 0).name().upper(), expected)

