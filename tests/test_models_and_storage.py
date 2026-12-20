"""Unit tests for Phase 2 — Data Models and JSON Storage."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.models import (
    DailyCompletionRecord,
    DailyQuest,
    Player,
    Quest,
    QuestHistoryRecord,
)
from src.storage import (
    AppData,
    CorruptedDataError,
    DataValidationError,
    JsonManager,
)


class TestModels(unittest.TestCase):
    """Tests for Player, Quest, QuestHistoryRecord, DailyQuest, and DailyCompletionRecord."""

    def test_player_valid_and_invalid(self) -> None:
        now = datetime(2026, 12, 7, 10, 0, 0)
        player = Player.create_default(name="  Hero  ", now=now)
        self.assertEqual(player.name, "Hero")
        self.assertEqual(player.created_at, "2026-12-07T10:00:00")
        self.assertEqual(Player.from_dict(player.to_dict()), player)

        with self.assertRaises(ValueError):
            Player(name="   ", created_at="2026-12-07T10:00:00")
        with self.assertRaises(ValueError):
            Player(name="Hero", created_at="2026-12-07")

    def test_quest_and_history_snapshot(self) -> None:
        created = datetime(2026, 12, 5, 10, 0, 0)
        completed = datetime(2026, 12, 7, 11, 0, 0)
        quest = Quest.create(
            title="Finish Python Course",
            description="Complete final module",
            category="Programming",
            difficulty="Hard",
            quest_id="q_002",
            now=created,
        )
        self.assertEqual(quest.xp_reward, 50)
        self.assertEqual(Quest.from_dict(quest.to_dict()), quest)

        history = QuestHistoryRecord.from_quest(
            quest, record_id="qh_001", completed_at=completed
        )
        self.assertEqual(history.xp_awarded, 50)
        self.assertNotIn("is_hidden", history.to_dict())

        history.is_hidden = True
        reloaded_hidden = QuestHistoryRecord.from_dict(history.to_dict())
        self.assertTrue(reloaded_hidden.is_hidden)

    def test_quest_rejects_mismatched_xp_and_bool_int(self) -> None:
        with self.assertRaises(ValueError):
            Quest(
                id="q_bad",
                title="Test",
                category="Programming",
                difficulty="Easy",
                xp_reward=50,
                created_at="2026-12-07T10:00:00",
            )
        with self.assertRaises(ValueError):
            Quest(
                id="q_bool",
                title="Test",
                category="Programming",
                difficulty="Easy",
                xp_reward=True,  # type: ignore[arg-type]
                created_at="2026-12-07T10:00:00",
            )
        with self.assertRaises(ValueError):
            Quest.create(title="Test", category="InvalidCat", difficulty="Easy")

    def test_daily_quest_and_completion_record(self) -> None:
        now = datetime(2026, 12, 7, 12, 0, 0)
        dq = DailyQuest.create(
            title="Read 10 Pages",
            description="Read a book",
            category="Reading",
            difficulty="Easy",
            quest_id="dq_001",
            now=now,
        )
        self.assertEqual(dq.xp_reward, 10)
        self.assertTrue(dq.is_active)

        completion = DailyCompletionRecord.create(dq, record_id="dc_001", now=now)
        self.assertEqual(completion.completed_date, "2026-12-07")
        self.assertEqual(completion.xp_awarded, 10)
        self.assertEqual(DailyCompletionRecord.from_dict(completion.to_dict()), completion)

        with self.assertRaises(ValueError):
            DailyCompletionRecord(
                id="dc_mismatch",
                daily_quest_id="dq_001",
                completed_date="2026-12-06",
                xp_awarded=10,
                completed_at="2026-12-07T12:00:00",
            )


class TestJsonManager(unittest.TestCase):
    def test_large_theme_write_preserves_collections_and_checks_revision(self) -> None:
        manager = JsonManager(self.data_path)
        data = manager.load()
        data.player.name = 'مهمة "player"' * 12000
        manager.save(data)
        for theme in ("dark", "light"):
            result = manager.try_update_display(theme=theme)
            self.assertIsNotNone(result)
            data.player.theme_preference = theme
            self.assertEqual(JsonManager(self.data_path).load(), data)
        manager.try_update_display(language="ar")
        data.settings["language"] = "ar"
        self.assertEqual(JsonManager(self.data_path).load(), data)
        other = JsonManager(self.data_path)
        updated = other.load()
        updated.player.name = "External"
        other.save(updated)
        self.assertIsNone(manager.try_update_display(theme="dark"))
        self.assertEqual(manager.load().player.name, "External")

    def test_legacy_themes_are_normalized_without_writing(self) -> None:
        for version in (1, 2):
            for value in ("cream", "paper", "light", "dark"):
                manager = JsonManager(self.data_path)
                data = manager.initialize_if_missing()
                payload = manager.load().to_dict()
                payload["schema_version"] = version
                payload["player"]["theme_preference"] = value
                self.data_path.write_text(json.dumps(payload), encoding="utf-8")
                before = self.data_path.read_bytes()
                loaded = JsonManager(self.data_path).load()
                self.assertEqual(self.data_path.read_bytes(), before)
                self.assertEqual(loaded.player.theme_preference, "dark" if value == "dark" else "light")

    """Tests for JsonManager persistence, validation, and corruption safety."""

    def test_frozen_build_stores_data_in_user_roaming_profile(self) -> None:
        roaming_dir = Path(r"C:\Users\test\AppData\Roaming")
        with (
            patch.object(sys, "frozen", True, create=True),
            patch.dict(os.environ, {"APPDATA": str(roaming_dir)}),
        ):
            manager = JsonManager()

        self.assertEqual(manager.file_path, roaming_dir / "badQuester" / "data.json")

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.manager = JsonManager(self.data_path)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_creates_data_json_when_missing(self) -> None:
        self.assertFalse(self.manager.exists())
        data = self.manager.load()
        self.assertTrue(self.manager.exists())
        self.assertEqual(data.schema_version, 2)
        self.assertEqual(data.player.name, "Player")
        self.assertEqual(data.quests, [])
        self.assertEqual(data.quest_history, [])
        self.assertEqual(data.daily_quests, [])
        self.assertEqual(data.daily_completions, [])
        self.assertEqual(data.achievements, [])

    def test_spec_sample_json_loads_and_survives_restart(self) -> None:
        spec_sample = {
            "schema_version": 1,
            "player": {
                "name": "Player",
                "created_at": "2026-12-07T10:00:00",
            },
            "quests": [
                {
                    "id": "q_001",
                    "title": "Study Python",
                    "description": "Study for one hour",
                    "category": "Programming",
                    "difficulty": "Medium",
                    "xp_reward": 25,
                    "created_at": "2026-12-07T10:00:00",
                }
            ],
            "quest_history": [
                {
                    "id": "qh_001",
                    "quest_id": "q_002",
                    "title": "Finish Python Course",
                    "category": "Programming",
                    "difficulty": "Hard",
                    "xp_awarded": 50,
                    "created_at": "2026-12-05T10:00:00",
                    "completed_at": "2026-12-07T11:00:00",
                }
            ],
            "daily_quests": [
                {
                    "id": "dq_001",
                    "title": "Read 10 Pages",
                    "description": "Read a book",
                    "category": "Reading",
                    "difficulty": "Easy",
                    "xp_reward": 10,
                    "is_active": True,
                    "created_at": "2026-12-05T10:00:00",
                }
            ],
            "daily_completions": [
                {
                    "id": "dc_001",
                    "daily_quest_id": "dq_001",
                    "completed_date": "2026-12-07",
                    "xp_awarded": 10,
                    "completed_at": "2026-12-07T12:00:00",
                }
            ],
        }
        self.manager.save(spec_sample)

        restarted_manager = JsonManager(self.data_path)
        loaded = restarted_manager.load()
        self.assertEqual(loaded.schema_version, 2)
        self.assertEqual(loaded.player.name, "Player")
        self.assertEqual(loaded.player.created_at, "2026-12-07T10:00:00")
        self.assertEqual(loaded.player.theme_preference, "light")
        self.assertEqual([q.to_dict() for q in loaded.quests], spec_sample["quests"])
        self.assertEqual([qh.to_dict() for qh in loaded.quest_history], spec_sample["quest_history"])
        self.assertEqual([dq.to_dict() for dq in loaded.daily_quests], spec_sample["daily_quests"])
        self.assertEqual(
            [dc.to_dict() for dc in loaded.daily_completions],
            spec_sample["daily_completions"],
        )
        self.assertEqual(loaded.achievements, [])

    def test_daily_quest_difficulty_edit_preserves_old_completion_xp(self) -> None:
        now = datetime(2026, 12, 7, 12, 0, 0)
        dq = DailyQuest.create(
            title="Workout",
            category="Health",
            difficulty="Easy",
            quest_id="dq_010",
            now=now,
        )
        old_completion = DailyCompletionRecord.create(dq, record_id="dc_010", now=now)

        # Simulate editing daily quest difficulty later from Easy (10) to Hard (50)
        dq.difficulty = "Hard"
        dq.xp_reward = 50

        app_data = AppData(
            player=Player.create_default(now=now),
            daily_quests=[dq],
            daily_completions=[old_completion],
        )
        self.manager.save(app_data)
        reloaded = self.manager.load()
        self.assertEqual(reloaded.daily_quests[0].xp_reward, 50)
        self.assertEqual(reloaded.daily_completions[0].xp_awarded, 10)

    def test_corrupted_json_is_never_overwritten(self) -> None:
        corrupted_content = "{ broken json: [1, 2, "
        self.data_path.write_text(corrupted_content, encoding="utf-8")

        with self.assertRaises(CorruptedDataError):
            self.manager.load()

        self.assertEqual(self.data_path.read_text(encoding="utf-8"), corrupted_content)

    def test_failed_save_does_not_overwrite_valid_file(self) -> None:
        initial = self.manager.load()
        original_disk_text = self.data_path.read_text(encoding="utf-8")

        bad_payload = initial.to_dict()
        bad_payload["schema_version"] = 999

        with self.assertRaises(DataValidationError):
            self.manager.save(bad_payload)

        self.assertEqual(self.data_path.read_text(encoding="utf-8"), original_disk_text)

    def test_integrity_rules_enforced(self) -> None:
        base = AppData.create_default(now=datetime(2026, 12, 7, 10, 0, 0)).to_dict()

        # 1. Duplicate daily completion on the same date
        with_dup_daily = json.loads(json.dumps(base))
        with_dup_daily["daily_quests"] = [
            DailyQuest.create(
                title="Read",
                category="Reading",
                difficulty="Easy",
                quest_id="dq_1",
                now=datetime(2026, 12, 7, 9, 0, 0),
            ).to_dict()
        ]
        with_dup_daily["daily_completions"] = [
            {
                "id": "dc_1",
                "daily_quest_id": "dq_1",
                "completed_date": "2026-12-07",
                "xp_awarded": 10,
                "completed_at": "2026-12-07T10:00:00",
            },
            {
                "id": "dc_2",
                "daily_quest_id": "dq_1",
                "completed_date": "2026-12-07",
                "xp_awarded": 10,
                "completed_at": "2026-12-07T18:00:00",
            },
        ]
        with self.assertRaises(DataValidationError):
            self.manager.save(with_dup_daily)

        # 2. Orphan daily completion reference
        with_orphan = json.loads(json.dumps(base))
        with_orphan["daily_completions"] = [
            {
                "id": "dc_1",
                "daily_quest_id": "dq_missing",
                "completed_date": "2026-12-07",
                "xp_awarded": 10,
                "completed_at": "2026-12-07T10:00:00",
            }
        ]
        with self.assertRaises(DataValidationError):
            self.manager.save(with_orphan)

        # 3. Completed normal quest still present in active quests
        with_still_active = json.loads(json.dumps(base))
        q = Quest.create(
            title="Task",
            category="Personal",
            difficulty="Easy",
            quest_id="q_same",
            now=datetime(2026, 12, 7, 9, 0, 0),
        )
        with_still_active["quests"] = [q.to_dict()]
        with_still_active["quest_history"] = [
            QuestHistoryRecord.from_quest(
                q,
                record_id="qh_1",
                completed_at=datetime(2026, 12, 7, 10, 0, 0),
            ).to_dict()
        ]
        with self.assertRaises(DataValidationError):
            self.manager.save(with_still_active)

    def test_export_and_reset(self) -> None:
        now = datetime(2026, 12, 7, 10, 0, 0)
        data = AppData(
            player=Player(name="Adventurer", created_at="2026-12-07T10:00:00"),
            quests=[
                Quest.create(
                    title="Build Storage",
                    category="Programming",
                    difficulty="Medium",
                    quest_id="q_100",
                    now=now,
                )
            ],
        )
        self.manager.save(data)

        export_path = Path(self._tmp_dir.name) / "backup.json"
        self.manager.export(export_path)
        exported_loaded = JsonManager(export_path).load()
        self.assertEqual(exported_loaded.player.name, "Adventurer")
        self.assertEqual(len(exported_loaded.quests), 1)

        reset_data = self.manager.reset(player_name="NewHero", now=now)
        self.assertEqual(reset_data.player.name, "NewHero")
        self.assertEqual(self.manager.load().quests, [])


if __name__ == "__main__":
    unittest.main()
