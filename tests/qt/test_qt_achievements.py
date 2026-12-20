"""Responsive achievement tracks, readability, caching and interactive awards."""

from __future__ import annotations

import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from PySide6.QtWidgets import QWidget

    from src.ui_qt.screens import AchievementsScreen


class TestQtAchievementsScreen(QtAppTestCase):
    """Verifies unlocked/locked counts, responsive columns, cache reuse, and <=10 widget budget."""

    def test_counts_responsive_columns_cache_reuse_and_widget_budget(self) -> None:
        # Unlock FIELD OPERATIVE (5 total completions)
        for idx in range(5):
            q = self.quest_service.create_quest(f"Quest {idx + 1}", "Programming", "Medium")
            self.quest_service.complete_quest(q.id)
        self.achievement_service.evaluate_and_unlock()

        expected = self.achievement_service.get_achievement_summary()
        self.assertGreaterEqual(expected.unlocked_count, 1)

        self.app.navigate("achievements")
        self.qapp.processEvents()
        screen: AchievementsScreen = self.app.screens["achievements"]  # type: ignore[assignment]
        self.assertIsInstance(screen, AchievementsScreen)

        self.assertEqual(len(screen.track_cards), len(expected.tracks))
        self.assertEqual(sum(rank.is_unlocked for card in screen.track_cards for rank in card.track.ranks),
                         expected.unlocked_count)
        for card in screen.track_cards:
            child_count = len(card.findChildren(QWidget))
            self.assertLessEqual(
                child_count,
                10,
                f"Achievement card exceeded 10-widget budget ({child_count})",
            )

        # Clean revisit reuses exact card widget instances (0 rebuilds)
        cached = list(screen.track_cards)
        self.app.navigate("dashboard")
        self.app.navigate("achievements")
        self.assertEqual(screen.track_cards, cached)

        # Responsive breakpoints: 1100 -> 3, 800 -> 2, 600 -> 1
        for width, expected_cols in ((1100, 3), (800, 2), (600, 1)):
            screen._on_viewport_resize(width)
            self.qapp.processEvents()
            self.assertEqual(screen.current_cols, expected_cols)

    def test_shrink_to_compact_reflows_without_rebuilding(self) -> None:
        self.app.resize(1360, 800)
        self.app.show()
        self.app.navigate("achievements")
        screen = self.app.screens["achievements"]
        self.assertTrue(pump_until(lambda: screen.current_cols == 3))
        cards = list(screen.track_cards)
        self.app.resize(820, 600)
        self.qapp.processEvents()
        self.assertEqual(screen.current_cols, 1)
        self.assertEqual(cards, screen.track_cards)
        self.assertLessEqual(screen.scroll.content.width(), screen.scroll.viewport().width())

    def test_dark_palette_compact_tracks_detail_and_notification(self) -> None:
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QLabel
        from src.ui_qt.components.achievement_cards import TrackCard
        from src.ui_shared.tokens import INK, MUTED_INK

        original = self.qapp.palette()
        self.addCleanup(self.qapp.setPalette, original)
        dark = QPalette(original)
        for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text):
            dark.setColor(role, QColor("white"))
        self.qapp.setPalette(dark)
        self.app.resize(820, 600)
        self.app.show()
        for i in range(4):
            q = self.quest_service.create_quest(f"Read {i}", "Reading", "Easy")
            self.quest_service.complete_quest(q.id)
        self.app.navigate("dashboard")
        dashboard = self.app.screens["dashboard"]
        self.assertTrue(pump_until(lambda: not dashboard.scroll._resize_timer.isActive()))
        featured = next(c for c in dashboard.findChildren(TrackCard) if c.isVisible())
        self.assertEqual(featured.track.name, "Quest Hunter")
        self.assertGreaterEqual(featured.height(), featured.minimumSizeHint().height())
        featured.button.click()
        screen = self.app.screens["achievements"]
        self.assertEqual(screen.dialog.track, featured.track)
        screen.dialog.reject()
        self.assertTrue(pump_until(lambda: not screen.scroll._resize_timer.isActive()))
        for key, count in (("near", 1), ("completed", 0), ("progress", 8), ("all", 8)):
            screen.tabs.select(key)
            self.qapp.processEvents()
            self.assertEqual(sum(c.isVisible() for c in screen.track_cards), count)
            self.assertEqual(screen.empty.isVisible(), not count)

        from src.ui_shared.palette import ThemePalette
        for mode in ("dark", "light"):
            self.app.apply_theme_preference(mode)
            colors = ThemePalette.colors()
            for card in screen.track_cards:
                card.button.click()
                self.qapp.processEvents()
                self.assertTrue(self.app.rect().contains(screen.dialog.card.geometry()))
                self.assertLessEqual(screen.scroll.content.width(), screen.scroll.viewport().width())
                for widget in (card, screen.dialog):
                    for label in widget.findChildren(QLabel):
                        self.assertIn(label.palette().windowText().color(), (QColor(colors.ink), QColor(colors.muted)), label.text())
                        self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
                screen.dialog.reject()

            toast = self.app.toast
            toast.show_toast("Quest completed", kind="level_up")
            toast.show_medals(("field_operative", "zero_overdue"))
            self.assertIn("عميل ميداني", toast.text)
            toast.next_button.click()
            self.assertIn("بلا تأخير", toast.text)
            self.assertIn("+٤٠ نقطة خبرة", toast.text)
            self.assertTrue(self.app.rect().contains(toast.geometry()))
            for label in (toast.title_label, toast.message_label):
                self.assertEqual(label.palette().windowText().color(), QColor(colors.ink))
            toast.hide_toast()

    def test_interactive_startup_backfills_once_and_respects_preferences(self) -> None:
        self.quest_service.update_preferences(notify_xp_milestone=False)
        for i in range(5):
            quest = self.quest_service.create_quest(f"Read {i}", "Reading", "Easy")
            self.quest_service.complete_quest(quest.id)
        self.app.show()
        self.app.start_interactive_session()
        self.assertEqual(self.achievement_service.get_achievement_summary().bonus_xp_earned, 25)
        self.assertTrue(self.app.toast.isHidden())
        self.assertEqual(self.achievement_service.evaluate_and_unlock(), [])

    def test_all_medals_earned_and_filter_survives_refresh(self) -> None:
        from src.models.achievement import ACHIEVEMENT_CATALOG, AchievementUnlockRecord
        from src.ui_qt.components.achievement_cards import TrackCard

        self.app.resize(820, 600)
        self.app.show()
        self.app.navigate("achievements")
        screen = self.app.screens["achievements"]
        screen.tabs.select("completed")
        data = self.storage.load()
        data.achievements = [AchievementUnlockRecord.create(d) for d in ACHIEVEMENT_CATALOG]
        self.storage.save(data)
        self.app.refresh_current_screen()
        self.qapp.processEvents()
        self.assertEqual(screen.tabs.active_key, "completed")
        self.assertEqual(len(screen.track_cards), 8)
        for card in screen.track_cards:
            self.assertTrue(card.isVisible())
            self.assertIsNone(card.track.next_rank)
            self.assertEqual(card.bar.percentage, 100)
            card.button.click()
            self.qapp.processEvents()
            self.assertTrue(self.app.rect().contains(screen.dialog.card.geometry()))
            screen.dialog.reject()
        screen.tabs.select("near")
        self.assertTrue(screen.empty.isVisible())
        self.app.navigate("dashboard")
        self.qapp.processEvents()
        self.assertFalse(any(c.isVisible() for c in self.app.screens["dashboard"].findChildren(TrackCard)))


if __name__ == "__main__":
    unittest.main()
