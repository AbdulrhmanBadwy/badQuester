"""Phase 1 tests: PySide6 AchievementsScreen parity, responsive grid, caching, and widget budget."""

from __future__ import annotations

import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase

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

        self.assertEqual(len(screen.unlocked_cards), len(expected.unlocked_badges))
        self.assertEqual(len(screen.locked_cards), len(expected.locked_targets))

        # Performance widget budget: every card has <= 10 child QWidgets
        for card in (*screen.unlocked_cards, *screen.locked_cards):
            child_count = len(card.findChildren(QWidget))
            self.assertLessEqual(
                child_count,
                10,
                f"Achievement card exceeded 10-widget budget ({child_count})",
            )

        # Clean revisit reuses exact card widget instances (0 rebuilds)
        cached_first_unlocked = screen.unlocked_cards[0]
        cached_first_locked = screen.locked_cards[0]
        self.app.navigate("dashboard")
        self.app.navigate("achievements")
        self.assertIs(screen.unlocked_cards[0], cached_first_unlocked)
        self.assertIs(screen.locked_cards[0], cached_first_locked)

        # Responsive breakpoints: 1100 -> 3, 800 -> 2, 600 -> 1
        for width, expected_cols in ((1100, 3), (800, 2), (600, 1)):
            screen._on_viewport_resize(width)
            self.qapp.processEvents()
            self.assertEqual(screen.current_cols, expected_cols)


if __name__ == "__main__":
    unittest.main()
