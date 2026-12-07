"""Unit and integration tests for Phase 4 — XP & Level System (XPService)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tempfile
import unittest

from src.services import (
    XP_PER_LEVEL,
    InvalidQuestOperationError,
    QuestService,
    XPService,
)
from src.storage import JsonManager


class TestXPServicePureCalculations(unittest.TestCase):
    """Tests for stateless XP reward, level boundary, progress, and multi-level jump math."""

    def test_fixed_xp_rewards_by_difficulty(self) -> None:
        self.assertEqual(XP_PER_LEVEL, 100)
        self.assertEqual(XPService.get_xp_reward("Easy"), 10)
        self.assertEqual(XPService.get_xp_reward("Medium"), 25)
        self.assertEqual(XPService.get_xp_reward("Hard"), 50)
        self.assertEqual(
            XPService.get_difficulty_xp_map(),
            {"Easy": 10, "Medium": 25, "Hard": 50},
        )
        with self.assertRaises(ValueError):
            XPService.get_xp_reward("Extreme")

    def test_level_thresholds_and_progress_boundaries(self) -> None:
        cases = [
            # (total_xp, expected_level, expected_to_next, expected_pct)
            (0, 1, 100, 0.0),
            (10, 1, 90, 10.0),
            (99, 1, 1, 99.0),
            (100, 2, 100, 0.0),
            (125, 2, 75, 25.0),
            (199, 2, 1, 99.0),
            (200, 3, 100, 0.0),
            (299, 3, 1, 99.0),
            (300, 4, 100, 0.0),
            (499, 5, 1, 99.0),
            (500, 6, 100, 0.0),
            (599, 6, 1, 99.0),
        ]
        for total_xp, level, to_next, pct in cases:
            with self.subTest(total_xp=total_xp):
                progress = XPService.calculate_progress_from_xp(total_xp)
                self.assertEqual(progress.current_level, level)
                self.assertEqual(progress.xp_to_next_level, to_next)
                self.assertAlmostEqual(progress.progress_percentage, pct)
                self.assertEqual(XPService.calculate_level(total_xp), level)
                self.assertEqual(XPService.calculate_xp_to_next_level(total_xp), to_next)
                self.assertAlmostEqual(XPService.calculate_progress_percentage(total_xp), pct)

    def test_single_and_multiple_level_jumps(self) -> None:
        # No level up
        no_jump = XPService.calculate_level_transition(previous_xp=10, added_xp=25)
        self.assertEqual(no_jump.new_total_xp, 35)
        self.assertEqual(no_jump.previous_level, 1)
        self.assertEqual(no_jump.new_level, 1)
        self.assertEqual(no_jump.levels_gained, 0)
        self.assertFalse(no_jump.leveled_up)

        # Single level up preserving remainder XP (85 + 50 = 135 -> Level 2 with 35 XP in level)
        single = XPService.calculate_level_transition(previous_xp=85, added_xp=50)
        self.assertEqual(single.new_total_xp, 135)
        self.assertEqual(single.previous_level, 1)
        self.assertEqual(single.new_level, 2)
        self.assertEqual(single.levels_gained, 1)
        self.assertTrue(single.leveled_up)

        # Exact Business Rules spec example: 90 + 250 = 340 -> Level 1 to Level 4 (+3 levels)
        multi = XPService.calculate_level_transition(previous_xp=90, added_xp=250)
        self.assertEqual(multi.new_total_xp, 340)
        self.assertEqual(multi.previous_level, 1)
        self.assertEqual(multi.new_level, 4)
        self.assertEqual(multi.levels_gained, 3)
        self.assertTrue(multi.leveled_up)

    def test_rejects_negative_or_boolean_xp(self) -> None:
        with self.assertRaises(ValueError):
            XPService.calculate_level(-1)
        with self.assertRaises(ValueError):
            XPService.calculate_level(True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            XPService.calculate_level_transition(10, -5)


class TestXPServiceStorageIntegration(unittest.TestCase):
    """Integration tests between QuestService, JsonManager, and XPService."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.xp_service = XPService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_xp_and_level_progression_with_quests_and_history_preservation(self) -> None:
        # Initial state: 0 XP, Level 1, 100 XP to next level
        initial = self.xp_service.get_level_progress()
        self.assertEqual(initial.total_xp, 0)
        self.assertEqual(initial.current_level, 1)
        self.assertEqual(initial.xp_to_next_level, 100)
        self.assertAlmostEqual(initial.progress_percentage, 0.0)

        day1 = datetime(2026, 12, 7, 10, 0, 0)
        day2 = datetime(2026, 12, 8, 10, 0, 0)

        # Create 2 Hard normal quests (50 XP each), 1 Easy to delete, and 1 Medium daily quest (25 XP)
        q1 = self.quest_service.create_quest(
            title="Build Models", category="Programming", difficulty="Hard", now=day1
        )
        q2 = self.quest_service.create_quest(
            title="Build Services", category="Programming", difficulty="Hard", now=day1
        )
        q_deleted = self.quest_service.create_quest(
            title="Discarded Task", category="Other", difficulty="Easy", now=day1
        )
        dq = self.quest_service.create_daily_quest(
            title="Study 30m", category="Education", difficulty="Medium", now=day1
        )

        # Deleting an uncompleted quest awards 0 XP
        self.quest_service.delete_quest(q_deleted.id)
        self.assertEqual(self.xp_service.get_total_xp(), 0)

        # Complete q1 (50 XP) + dq on day 1 (25 XP) = 75 XP (Level 1, 25 to next, 75%)
        qh1 = self.quest_service.complete_quest(q1.id, now=day1)
        self.quest_service.complete_daily_quest(dq.id, now=day1)

        self.assertEqual(self.xp_service.get_total_xp(), 75)
        self.assertEqual(self.xp_service.get_current_level(), 1)
        self.assertEqual(self.xp_service.get_xp_to_next_level(), 25)
        self.assertAlmostEqual(self.xp_service.get_level_progress_percentage(), 75.0)

        # Duplicate completion attempts fail and do NOT award extra XP
        with self.assertRaises(InvalidQuestOperationError):
            self.quest_service.complete_quest(q1.id, now=day1)
        with self.assertRaises(InvalidQuestOperationError):
            self.quest_service.complete_daily_quest(dq.id, now=day1)
        self.assertEqual(self.xp_service.get_total_xp(), 75)

        # Complete q2 (50 XP) + dq on day 2 (25 XP) -> 75 + 75 = 150 XP (Level 2, 50 to next, 50%)
        self.quest_service.complete_quest(q2.id, now=day2)
        self.quest_service.complete_daily_quest(dq.id, now=day2)

        progress = self.xp_service.get_level_progress()
        self.assertEqual(progress.total_xp, 150)
        self.assertEqual(progress.normal_quest_xp, 100)
        self.assertEqual(progress.daily_quest_xp, 50)
        self.assertEqual(progress.current_level, 2)
        self.assertEqual(progress.next_level_xp, 200)
        self.assertEqual(progress.xp_to_next_level, 50)
        self.assertAlmostEqual(progress.progress_percentage, 50.0)

        # Hiding completed quest from visible history & deactivating daily quest preserve all XP
        self.quest_service.hide_history_record(qh1.id)
        self.quest_service.deactivate_daily_quest(dq.id)

        after_hide = self.xp_service.get_level_progress()
        self.assertEqual(after_hide.total_xp, 150)
        self.assertEqual(after_hide.current_level, 2)


if __name__ == "__main__":
    unittest.main()
