"""Phase 0b pixel-probe & interaction tests for Neo-Brutalist Qt primitives."""

from __future__ import annotations

import unittest

from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication

if HAS_PYSIDE6:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent
    from PySide6.QtWidgets import QWidget

    from src.ui_qt.components import (
        AutoGrowPlainTextEdit,
        NeoBadge,
        NeoButton,
        NeoCard,
        NeoCheckBox,
        NeoEyebrow,
        NeoProgressBar,
        NeoTabs,
        NeoToggle,
    )
    from src.ui_shared.sound import SoundManager, set_active_sound_manager
    from src.ui_shared.tokens import CARD_BG, CREAM_BG, INK, PRIMARY_YELLOW


class TestQtNeoPrimitives(unittest.TestCase):
    """Verifies 0px corners, 2px borders, 4/2px hard shadows, press shift, and zero-lag click."""

    def setUp(self) -> None:
        if not HAS_PYSIDE6:
            self.skipTest("PySide6-Essentials is not installed")
        self.qapp = ensure_qapplication()
        self.host = QWidget()
        self.host.setStyleSheet(f"background-color: {CREAM_BG};")
        self.host.resize(400, 300)

    def tearDown(self) -> None:
        if hasattr(self, "host"):
            self.host.close()
            self.host.deleteLater()
            self.qapp.processEvents()

    def test_neo_card_pixel_probes_0px_corners_2px_border_4px_shadow(self) -> None:
        card = NeoCard(self.host, bg=CARD_BG, padding=10, shadow_offset=4)
        card.setGeometry(0, 0, 200, 120)
        self.qapp.processEvents()

        # Probe logical coordinates: native RTL mirrors the physical shadow left.
        img = self.host.grab(card.geometry()).toImage().mirrored(True, False)
        w, h = img.width(), img.height()

        # Sharp 0px top-left corner & 2px solid ink border
        self.assertEqual(img.pixelColor(0, 0).name().upper(), INK)
        self.assertEqual(img.pixelColor(1, 1).name().upper(), INK)
        # Inner surface starts immediately at (2, 2)
        self.assertEqual(img.pixelColor(2, 2).name().upper(), CARD_BG)
        # Top-right strip (w-1, 0..3) exposes parent CREAM background (4px shadow offset)
        for y in range(4):
            self.assertEqual(img.pixelColor(w - 1, y).name().upper(), CREAM_BG)
        # Bottom-right corner (w-1, h-1) is solid ink 4px hard shadow
        self.assertEqual(img.pixelColor(w - 1, h - 1).name().upper(), INK)
        # Bottom-left strip (0..3, h-1) exposes parent CREAM background
        for x in range(4):
            self.assertEqual(img.pixelColor(x, h - 1).name().upper(), CREAM_BG)

    def test_neo_button_pixel_probes_raised_vs_pressed_and_single_click_sound(self) -> None:
        sm = SoundManager(enabled=True, audible=False)
        set_active_sound_manager(sm)
        clicks: list[int] = []

        btn = NeoButton(
            "COMPLETE",
            self.host,
            command=lambda: clicks.append(1),
            variant="primary",
            shadow_offset=2,
        )
        btn.setGeometry(0, 0, 160, 44)
        self.qapp.processEvents()

        # Raised state: 2px shadow offset
        raised_img = self.host.grab(btn.geometry()).toImage().mirrored(True, False)
        w, h = raised_img.width(), raised_img.height()
        self.assertEqual(raised_img.pixelColor(0, 0).name().upper(), INK)
        self.assertEqual(raised_img.pixelColor(2, 2).name().upper(), PRIMARY_YELLOW)
        self.assertEqual(raised_img.pixelColor(w - 1, 0).name().upper(), CREAM_BG)
        self.assertEqual(raised_img.pixelColor(w - 1, 1).name().upper(), CREAM_BG)
        self.assertEqual(raised_img.pixelColor(w - 1, h - 1).name().upper(), INK)

        # Pressed state: translates (+2, +2) and drops shadow
        btn.setDown(True)
        self.qapp.processEvents()
        pressed_img = self.host.grab(btn.geometry()).toImage().mirrored(True, False)
        self.assertEqual(pressed_img.pixelColor(0, 0).name().upper(), CREAM_BG)
        self.assertEqual(pressed_img.pixelColor(1, 1).name().upper(), CREAM_BG)
        self.assertEqual(pressed_img.pixelColor(2, 2).name().upper(), INK)
        self.assertEqual(pressed_img.pixelColor(4, 4).name().upper(), PRIMARY_YELLOW)
        btn.setDown(False)

        # Press + release fires click sound ONCE on press (no duplicate on release)
        sm.clear_history()
        center = QPoint(w // 2, h // 2)
        press_ev = QMouseEvent(
            QMouseEvent.Type.MouseButtonPress,
            center,
            center,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        release_ev = QMouseEvent(
            QMouseEvent.Type.MouseButtonRelease,
            center,
            center,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        btn.mousePressEvent(press_ev)
        self.assertEqual(sm.history, ["click"])
        btn.mouseReleaseEvent(release_ev)
        self.assertEqual(sm.history, ["click"])
        self.assertEqual(len(clicks), 1)

        # Programmatic invoke() also works
        btn.invoke()
        self.assertEqual(len(clicks), 2)

    def test_badge_progress_checkbox_toggle_eyebrow_tabs_and_autogrow(self) -> None:
        badge = NeoBadge("+50 XP", self.host, variant="yellow")
        self.assertEqual(badge.text, "+50 XP")
        badge.set_badge("OVERDUE", "error_solid")
        self.assertEqual(badge.text, "OVERDUE")
        self.assertEqual(badge.variant, "error_solid")
        badge.set_badge("COMPLETED", "ink_white")
        self.assertEqual(badge.variant, "ink_white")

        bar = NeoProgressBar(self.host, percentage=50.0)
        bar.set_progress(125.0)
        self.assertEqual(bar.percentage, 100.0)

        toggled_vals: list[bool] = []
        cb = NeoCheckBox(self.host, checked=False, on_toggle=toggled_vals.append)
        cb.toggle()
        self.assertTrue(cb.checked)
        self.assertEqual(toggled_vals, [True])

        switch_vals: list[bool] = []
        sw = NeoToggle(self.host, value=False, on_change=switch_vals.append)
        sw.set_value(True, notify=False)
        self.assertTrue(sw.value)
        self.assertEqual(switch_vals, [])
        sw.set_value(False, notify=True)
        self.assertEqual(switch_vals, [False])

        eyebrow = NeoEyebrow("ACTIVE MISSIONS", self.host)
        self.assertEqual(eyebrow.text, "ACTIVE MISSIONS")

        selected: list[str] = []
        tabs = NeoTabs(
            [("normal", "Normal (1)"), ("daily", "Daily (2)")],
            on_select=selected.append,
            parent=self.host,
        )
        self.assertEqual(tabs.active_key, "normal")
        tabs.select("daily")
        self.assertEqual(tabs.active_key, "daily")
        self.assertEqual(selected, ["daily"])

        # AutoGrowPlainTextEdit: Enter -> newRowRequested, Shift+Enter -> newline
        new_rows: list[int] = []
        editor = AutoGrowPlainTextEdit("Line 1", self.host)
        editor.newRowRequested.connect(lambda: new_rows.append(1))
        editor.keyPressEvent(
            QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
        )
        self.assertEqual(len(new_rows), 1)
        self.assertEqual(editor.toPlainText(), "Line 1")

        editor.keyPressEvent(
            QKeyEvent(
                QKeyEvent.Type.KeyPress,
                Qt.Key.Key_Return,
                Qt.KeyboardModifier.ShiftModifier,
            )
        )
        self.assertEqual(len(new_rows), 1)
        self.assertIn("\n", editor.toPlainText())


if __name__ == "__main__":
    unittest.main()
