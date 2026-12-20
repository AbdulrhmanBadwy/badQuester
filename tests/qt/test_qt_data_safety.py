"""Zero data-loss & schema v2 safety tests for the PySide6 UI."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import main as app_entry
from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage.json_manager import AppData, JsonManager, SCHEMA_VERSION
from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestQtDataSafety(unittest.TestCase):
    """Guarantees schema v2 invariance, read-only byte identity, and corruption safety."""

    def setUp(self) -> None:
        if not HAS_PYSIDE6:
            self.skipTest("PySide6-Essentials is not installed")
        self.qapp = ensure_qapplication()
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp_dir.name)

    def tearDown(self) -> None:
        if hasattr(self, "_tmp_dir"):
            self._tmp_dir.cleanup()

    def test_schema_version_and_top_level_keys_unchanged(self) -> None:
        self.assertEqual(SCHEMA_VERSION, 2)
        default_dict = AppData.create_default().to_dict()
        self.assertEqual(
            set(default_dict.keys()),
            {
                "schema_version",
                "player",
                "quests",
                "quest_history",
                "daily_quests",
                "daily_completions",
                "achievements",
                "settings",
            },
        )

    def test_read_only_qt_navigation_preserves_v1_and_v2_files_byte_identically(self) -> None:
        from src.ui_qt.app import QtBadQuesterApp

        v1_payload = {
            "schema_version": 1,
            "player": {"name": "Legacy Operator", "created_at": "2026-01-01T10:00:00"},
            "quests": [
                {
                    "id": "q_legacy1",
                    "title": "Legacy Mission",
                    "description": "Created in v1",
                    "category": "Programming",
                    "difficulty": "Medium",
                    "xp_reward": 25,
                    "created_at": "2026-01-02T09:00:00",
                }
            ],
            "quest_history": [],
            "daily_quests": [],
            "daily_completions": [],
        }
        v1_path = self.tmp / "v1_data.json"
        v1_path.write_text(json.dumps(v1_payload, indent=2) + "\n", encoding="utf-8")

        v2_path = self.tmp / "v2_data.json"
        JsonManager(v2_path).initialize_if_missing(player_name="Modern Operator")

        for fixture_path in (v1_path, v2_path):
            before_hash = _sha256(fixture_path)
            storage = JsonManager(fixture_path)
            app = QtBadQuesterApp(
                quest_service=QuestService(storage),
                xp_service=XPService(storage),
                streak_service=StreakService(storage),
                statistics_service=StatisticsService(storage),
                achievement_service=AchievementService(storage),
                data_file_path=fixture_path,
                enable_file_watcher=False,
            )
            try:
                for screen_name in app.SCREEN_NAMES:
                    app.navigate(screen_name)
                    self.qapp.processEvents()
            finally:
                app.close()
                app.deleteLater()
                self.qapp.processEvents()

            self.assertEqual(
                _sha256(fixture_path),
                before_hash,
                f"Read-only Qt navigation mutated {fixture_path.name}",
            )

    def test_corrupted_file_never_overwritten_by_qt_bootstrap(self) -> None:
        corrupted = self.tmp / "corrupted.json"
        raw_corrupted = "{<<<CORRUPTED_QT_TEST>>>"
        corrupted.write_text(raw_corrupted, encoding="utf-8")

        captured: list[tuple[str, str]] = []
        rc = app_entry.main(
            data_file=corrupted,
            error_callback=lambda t, b: captured.append((t, b)),
            run_loop=False,
        )
        self.assertEqual(rc, 1)
        self.assertEqual(len(captured), 1)
        self.assertIn("save was not overwritten", captured[0][1])
        self.assertEqual(corrupted.read_text(encoding="utf-8"), raw_corrupted)


if __name__ == "__main__":
    unittest.main()
