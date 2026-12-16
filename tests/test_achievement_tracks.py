"""Milestone boundaries, legacy persistence and local-day discipline."""
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.models.achievement import ACHIEVEMENT_CATALOG, AchievementUnlockRecord, TRACK_NAMES
from src.services import AchievementService, QuestService, XPService
from src.storage import JsonManager


class TestAchievementTracks(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = JsonManager(Path(folder.name) / "data.json")
        self.quests = QuestService(self.storage)
        self.service = AchievementService(self.storage)
        self.start = datetime(2026, 3, 1, 12)

    def test_catalog_thresholds_and_unique_ids(self) -> None:
        self.assertEqual(len({a.id for a in ACHIEVEMENT_CATALOG}), 40)
        summary = self.service.get_achievement_summary()
        self.assertEqual(len(summary.tracks), 8)
        self.assertEqual(summary.closest.name, "Iron Streak")
        self.assertEqual(summary.closest.percentage, 0)
        self.assertEqual([tuple(r.target_value for r in t.ranks) for t in summary.tracks], [
            (3, 7, 14, 30, 100), (5, 25, 100, 500, 1000), (10, 30, 75, 150, 300),
            (3, 15, 50, 150, 300), (10, 50, 150, 500, 1000), (500, 2500, 10000, 25000, 50000),
            (20, 50, 100, 250, 500), (3, 7, 14, 30, 90),
        ])
        for track in summary.tracks:
            for tier, rank in enumerate(track.ranks):
                self.assertEqual(rank.definition.tier, tier)
                for offset in (-1, 0, 1):
                    metrics = dict.fromkeys(TRACK_NAMES, 0)
                    metrics[track.metric] = rank.target_value + offset
                    with (
                        patch.object(self.service, "compute_metrics", return_value=metrics),
                        patch.object(XPService, "calculate_progress_from_data",
                                     return_value=SimpleNamespace(current_level=metrics["level"])),
                    ):
                        unlocked = self.service.evaluate_and_unlock()
                    ids = {a.achievement_id for a in unlocked}
                    expected = {rank.definition.id} if offset == 0 else set()
                    self.assertEqual(ids, expected, (track.metric, tier, offset))
        self.assertIsNone(self.service.get_achievement_summary().closest)

    def test_daily_discipline_mixed_quests_break_and_restart(self) -> None:
        daily = self.quests.create_daily_quest("Run", "Health", "Easy", now=self.start)
        for i in (0, 1, 2, 5):
            day = self.start + timedelta(days=i)
            self.quests.complete_daily_quest(daily.id, now=day)
            for j in range(2):
                quest = self.quests.create_quest(f"Read {j}", "Reading", "Easy", now=day)
                self.quests.complete_quest(quest.id, now=day)
        partial = self.quests.create_quest("Study", "Education", "Easy", subtask_titles=["A", "B"],
                                           now=self.start)
        self.quests.toggle_subtask(partial.id, partial.subtasks[0].id, now=self.start + timedelta(days=3))
        day = self.start + timedelta(days=5)
        self.service.evaluate_and_unlock(now=day)
        summary = self.service.get_achievement_summary(day)
        track = summary.tracks[-1]
        self.assertTrue(track.ranks[0].is_unlocked)
        self.assertEqual((track.current, track.best, track.today_remaining, track.remaining), (1, 3, 0, 6))
        self.assertEqual(summary.tracks[0].best, 4)
        self.assertEqual(self.service.get_achievement_summary(day + timedelta(days=1)).tracks[-1].today_remaining, 3)
        self.assertEqual(self.service.get_achievement_summary(day + timedelta(days=2)).tracks[-1].current, 0)

    def test_legacy_bonus_preserved_and_level_chain_settles_once(self) -> None:
        data = self.storage.load()
        legacy = AchievementUnlockRecord.from_dict({
            "id": "ach_original", "achievement_id": "zero_overdue",
            "unlocked_at": "2025-01-01T00:00:00", "xp_awarded": 40,
        })
        data.achievements.append(legacy)
        self.storage.save(data)
        for i in range(36):
            quest = self.quests.create_quest(f"Build {i}", "Programming", "Hard")
            self.quests.complete_quest(quest.id)
        awards = self.service.evaluate_and_unlock()
        self.assertIn("system_architect", {r.achievement_id for r in awards})
        self.assertEqual(self.service.evaluate_and_unlock(), [])
        data = self.storage.load()
        self.assertEqual(data.achievements[0], legacy)
        self.assertEqual(self.service.compute_metrics(data)["mission_xp"], 1800)
