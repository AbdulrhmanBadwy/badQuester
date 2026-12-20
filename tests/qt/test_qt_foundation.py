"""Phase 0b tests: Qt shell, lazy router, theme switch, toast, modal & closeEvent guard."""

from __future__ import annotations

import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase

if HAS_PYSIDE6:
    from PySide6.QtCore import QPoint, QTimer
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QStyle


class TestQtFoundation(QtAppTestCase):
    """Verifies QtBadQuesterApp shell routing, caching, live QSS theme, fonts, toast, and modal."""

    def test_all_eight_screens_registered_lazy_and_single_visible(self) -> None:
        self.assertEqual(self.app.current_screen_name, "dashboard")
        # Lazy instantiation: only dashboard has been built so far
        self.assertEqual(set(self.app.screens.keys()), {"dashboard"})

        for name in self.app.SCREEN_NAMES:
            self.app.navigate(name)
            self.qapp.processEvents()
            self.assertEqual(self.app.current_screen_name, name)
            self.assertIs(self.app.router.currentWidget(), self.app.screens[name])
            visible_pages = [
                self.app.router.widget(i)
                for i in range(self.app.router.count())
                if self.app.router.widget(i).isVisible()
            ]
            self.assertLessEqual(len(visible_pages), 1)

        self.assertEqual(len(self.app.screens), 8)
        with self.assertRaises(ValueError):
            self.app.navigate("non_existent_screen")

    def test_clean_revisit_uses_screen_cache_without_rebuilding(self) -> None:
        self.app.navigate("achievements")
        ach_screen = self.app.screens["achievements"]
        refresh_calls: list[int] = []
        orig_refresh = ach_screen.refresh

        def tracked_refresh() -> None:
            refresh_calls.append(1)
            orig_refresh()

        ach_screen.refresh = tracked_refresh  # type: ignore[method-assign]

        self.app.navigate("dashboard")
        self.app.navigate("achievements")
        self.assertEqual(refresh_calls, [])
        self.assertIs(self.app.screens["achievements"], ach_screen)

        # Mutating backend invalidates token -> revisit triggers rebuild
        self.quest_service.update_player_name("Operator Nova")
        self.app.navigate("dashboard")
        self.app.navigate("achievements")
        self.assertEqual(len(refresh_calls), 1)
        self.assertEqual(self.app.chip_name_label.text(), "Operator Nova")
        self.assertEqual(self.app.avatar_label.text(), "ON")

    def test_live_cream_paper_theme_switch_without_rebuilding_screens(self) -> None:
        self.app.show()
        self.qapp.processEvents()

        dash_id = id(self.app.screens["dashboard"])
        self.app.apply_theme_preference("paper")
        self.qapp.processEvents()
        self.assertEqual(self.app.theme_manager.mode, "paper")
        self.assertEqual(id(self.app.screens["dashboard"]), dash_id)
        self.assertIn("#FFFFFF", self.qapp.styleSheet().upper())

        # Probe the same logical page inset, away from RTL's left scrollbar.
        page = self.app.router.currentWidget()
        probe = QStyle.visualPos(page.layoutDirection(), page.rect(), QPoint(2, 2))
        viewport = page.scroll.viewport()
        self.assertTrue(viewport.rect().contains(viewport.mapFrom(page, probe)))
        page_img_paper = page.grab().toImage()
        self.assertEqual(
            page_img_paper.pixelColor(probe).name().upper(),
            "#FFFFFF",
        )

        self.app.apply_theme_preference("cream")
        self.qapp.processEvents()
        self.assertEqual(self.app.theme_manager.mode, "cream")
        self.assertEqual(id(self.app.screens["dashboard"]), dash_id)
        page_img_cream = self.app.router.currentWidget().grab().toImage()
        self.assertEqual(
            page_img_cream.pixelColor(probe).name().upper(),
            "#FAF7F0",
        )

    def test_resolved_regular_fonts_match_available_palestine_or_arabic_fallback(self) -> None:
        from PySide6.QtGui import QFont, QFontDatabase, QTextLayout
        from src.ui_qt.theme.fonts import QtFonts
        from src.ui_shared.typography import FONT_ROLES, normalize_family, resolve_families

        available = QFontDatabase.families()
        expected = resolve_families(available).body
        self.assertEqual(QtFonts.body_family, expected)
        self.assertEqual(QtFonts.headline_family, expected)
        self.assertEqual(QtFonts.mono_family, expected)
        for name in FONT_ROLES:
            font = QtFonts.get(name)
            self.assertIn(expected, font.families())
            for word in ("ببب", "المتخاذل"):
                with self.subTest(role=name, word=word):
                    layout = QTextLayout(word, font)
                    layout.beginLayout()
                    layout.createLine().setLineWidth(800)
                    layout.endLayout()
                    runs = layout.glyphRuns()
                    self.assertTrue(runs)
                    for run in runs:
                        self.assertEqual(normalize_family(run.rawFont().familyName()), normalize_family(expected))
                        glyphs = list(run.glyphIndexes())
                        self.assertTrue(glyphs)
                        self.assertNotIn(0, glyphs)
            self.assertEqual(font.weight(), QFont.Weight.Normal)
            self.assertEqual(font.letterSpacingType(), QFont.SpacingType.AbsoluteSpacing)
            self.assertEqual(font.letterSpacing(), 0.0)
        self.assertEqual(self.qapp.font(), QtFonts.body_md())

    def test_toast_variants_and_error_sound(self) -> None:
        self.app.sound_manager.clear_history()
        self.app.show_toast("Quest done!", kind="success", duration_ms=0)
        self.assertEqual(self.app.toast.text, "تمّ\nQuest done!")
        self.assertTrue(self.app.toast.isVisibleTo(self.app))

        self.app.show_toast("Reached Level 2!", kind="level_up", duration_ms=0)
        self.assertEqual(self.app.toast.text, "ارتقاء مستوى\nReached Level 2!")

        self.app.show_toast("Disk fault", kind="error", duration_ms=0)
        self.assertEqual(self.app.toast.text, "تعذّرت العملية\nDisk fault")
        self.assertIn("error", self.app.sound_manager.history)

        self.app.hide_toast()
        self.assertFalse(self.app.toast.isVisibleTo(self.app))

    def test_modal_confirm_cancel_and_close_event_exits_event_loop_cleanly(self) -> None:
        # 1. Confirm via local QEventLoop
        QTimer.singleShot(15, self.app.modal.confirm)
        self.assertTrue(self.app.confirm_action("Delete Quest", "Are you sure?"))
        self.assertFalse(self.app.modal.is_open)

        # 2. Cancel via local QEventLoop
        QTimer.singleShot(15, self.app.modal.cancel)
        self.assertFalse(self.app.confirm_action("Delete Quest", "Are you sure?"))
        self.assertFalse(self.app.modal.is_open)

        # 3. Adjustment 3b: window closeEvent() while modal is open cancels cleanly
        QTimer.singleShot(15, self.app.close)
        accepted = self.app.confirm_action("Reset Progress", "Confirm reset?")
        self.assertFalse(accepted)
        self.assertFalse(self.app.modal.is_open)


if __name__ == "__main__":
    unittest.main()
