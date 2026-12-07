"""UI integration tests for Phase 8 — Settings & Data Management."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from src.services import QuestService, StatisticsService, StreakService, XPService
from src.storage import JsonManager
from src.ui.app import BadQuesterApp
from src.ui.screens import SettingsScreen


class TestPhase8SettingsScreen(unittest.TestCase):
    """Verifies player name editing, JSON export, and confirmation-guarded reset."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.xp_service = XPService(self.storage)
        self.streak_service = StreakService(self.storage)
        self.stats_service = StatisticsService(self.storage)

        self.confirm_response = True
        self.last_confirm_message = ""

        def _confirm(_title: str, message: str) -> bool:
            self.last_confirm_message = message
            return self.confirm_response

        self.app = BadQuesterApp(
            quest_service=self.quest_service,
            xp_service=self.xp_service,
            streak_service=self.streak_service,
            statistics_service=self.stats_service,
            confirm_handler=_confirm,
        )
        self.app.update_idletasks()

    def tearDown(self) -> None:
        if self.app.winfo_exists():
            self.app.destroy()
        self._tmp_dir.cleanup()

    def test_edit_player_name_preserves_progress_and_updates_shell(self) -> None:
        q = self.quest_service.create_quest("Complete Spec", "Programming", "Hard")
        self.quest_service.complete_quest(q.id)

        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]
        self.app.navigate("settings")
        self.app.update_idletasks()

        # Invalid empty name rejected safely
        settings.player_name_var.set("    ")
        settings._handle_save_name()
        self.assertEqual(self.quest_service.get_player().name, "Player")
        self.assertIn("ERROR //", self.app._toast_label.cget("text"))

        # Valid name saved and reflected in top header without affecting XP/streak
        settings.player_name_var.set("  Commander Shepard  ")
        settings._handle_save_name()
        self.assertEqual(self.quest_service.get_player().name, "Commander Shepard")
        self.assertEqual(self.app.chip_name_label.cget("text"), "Commander Shepard")
        self.assertEqual(self.app.avatar_label.cget("text"), "CS")
        self.assertEqual(self.xp_service.get_total_xp(), 50)
        self.assertEqual(self.streak_service.get_current_streak(), 1)

    def test_export_data_and_confirmation_guarded_reset(self) -> None:
        q = self.quest_service.create_quest("Ship Settings", "Programming", "Hard")
        self.quest_service.complete_quest(q.id)
        dq = self.quest_service.create_daily_quest("Hydrate", "Health", "Easy")
        self.quest_service.complete_daily_quest(dq.id)
        self.quest_service.update_player_name("Badwy")

        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]
        self.app.navigate("settings")

        # 1. Cancelled export does nothing
        settings.export_path_provider = lambda: None
        settings._handle_export_data()

        # 2. Export produces a valid JSON backup matching current progress
        export_target = Path(self._tmp_dir.name) / "badQuester_export.json"
        settings.export_path_provider = lambda: export_target
        settings._handle_export_data()

        self.assertTrue(export_target.exists())
        exported_data = JsonManager(export_target).load()
        self.assertEqual(exported_data.player.name, "Badwy")
        self.assertEqual(len(exported_data.quest_history), 1)
        self.assertEqual(len(exported_data.daily_completions), 1)

        # 3. Cancelled reset leaves all progress untouched
        self.confirm_response = False
        settings._handle_reset_progress()
        self.assertIn("60 XP", self.last_confirm_message)
        self.assertEqual(self.xp_service.get_total_xp(), 60)
        self.assertEqual(self.quest_service.get_player().name, "Badwy")

        # 4. Confirmed reset restores clean initial state and refreshes UI shell
        self.confirm_response = True
        settings._handle_reset_progress()
        self.assertEqual(self.xp_service.get_total_xp(), 0)
        self.assertEqual(self.xp_service.get_current_level(), 1)
        self.assertEqual(self.streak_service.get_current_streak(), 0)
        self.assertEqual(self.quest_service.get_player().name, "Player")
        self.assertEqual(self.app.sidebar.xp_label.cget("text"), "0 XP")
        self.assertEqual(self.app.chip_level_label.cget("text"), "LVL 1")


if __name__ == "__main__":
    unittest.main()
