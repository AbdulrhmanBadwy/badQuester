"""UI integration tests for Phase 6 — Main UI, Stitch Neo-Brutalist shell, and Navigation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest

from src.services import QuestService, StatisticsService, StreakService, XPService
from src.storage import JsonManager
from src.ui.app import BadQuesterApp
from src.ui.components import BrutalistTabs, QuestCard
from src.ui.screens import QuestsScreen


class TestPhase6UINavigation(unittest.TestCase):
    """Verifies single-window navigation across all 6 screens and reusable Stitch widgets."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.xp_service = XPService(self.storage)
        self.streak_service = StreakService(self.storage)
        self.stats_service = StatisticsService(self.storage)

        self.app = BadQuesterApp(
            quest_service=self.quest_service,
            xp_service=self.xp_service,
            streak_service=self.streak_service,
            statistics_service=self.stats_service,
        )
        self.app.update_idletasks()

    def tearDown(self) -> None:
        if self.app.winfo_exists():
            self.app.destroy()
        self._tmp_dir.cleanup()

    def test_single_window_and_all_seven_screens_navigable(self) -> None:
        self.assertEqual(self.app.current_screen_name, "dashboard")
        self.assertEqual(len(self.app.screens), 7)

        for screen_name in BadQuesterApp.SCREEN_NAMES:
            self.app.navigate(screen_name)
            self.app.update_idletasks()
            self.assertEqual(self.app.current_screen_name, screen_name)
            # Confirm zero extra Toplevel windows were spawned
            toplevels = [
                child for child in self.app.winfo_children() if isinstance(child, tk.Toplevel)
            ]
            self.assertEqual(toplevels, [])

        with self.assertRaises(ValueError):
            self.app.navigate("non_existent_screen")

    def test_shell_status_and_statistics_screen_reflect_live_progress(self) -> None:
        q = self.quest_service.create_quest(
            title="Implement Stitch Theme",
            category="Programming",
            difficulty="Hard",
            now=datetime(2026, 12, 7, 10, 0, 0),
        )
        self.quest_service.complete_quest(q.id, now=datetime.now())
        self.quest_service.update_player_name("Alex Mercer")

        self.app.navigate("statistics")
        self.app.update_idletasks()

        self.assertEqual(self.app.chip_name_label.cget("text"), "Alex Mercer")
        self.assertEqual(self.app.avatar_label.cget("text"), "AM")
        self.assertEqual(self.app.sidebar.xp_label.cget("text"), "50 XP")
        self.assertEqual(self.app.sidebar.pct_label.cget("text"), "50%")
        self.assertEqual(self.app.sidebar.streak_label.cget("text"), "1D STREAK")

    def test_reusable_components_and_toast(self) -> None:
        selected: list[str] = []
        tabs = BrutalistTabs(
            self.app.screen_container,
            tabs=[("normal", "Normal (1)"), ("daily", "Daily (2)")],
            on_select=lambda key: selected.append(key),
        )
        tabs.select("daily")
        self.assertEqual(tabs.active_key, "daily")
        self.assertEqual(selected, ["daily"])

        clicked: list[bool] = []
        card = QuestCard(
            self.app.screen_container,
            title="Ship Neo-Brutalist Shell",
            category="Programming",
            difficulty="Medium",
            xp_value=25,
            description="Sharp 0px corners and 4px hard offset shadows.",
            meta_text=QuestCard.created_meta("2026-12-07T10:00:00"),
            actions=[("COMPLETE", "primary", lambda: clicked.append(True), True)],
        )
        card.update_idletasks()

        self.app.show_toast("Quest completed! +25 XP", kind="success", duration_ms=0)
        self.assertIn("OK // Quest completed!", self.app._toast_label.cget("text"))
        self.app.hide_toast()

    def test_screen_caching_single_mapped_screen_and_progressive_card_streaming(self) -> None:
        for idx in range(14):
            self.quest_service.create_quest(
                title=f"Streamed Quest {idx + 1}",
                category="Programming",
                difficulty="Medium",
            )

        self.app.navigate("quests", tab="normal")
        quests_screen: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]

        # Only the active screen remains gridded in screen_container
        for name, frame in self.app.screens.items():
            if name == "quests":
                self.assertNotEqual(frame.grid_info(), {})
            else:
                self.assertEqual(frame.grid_info(), {})

        # First synchronous paint renders INITIAL_SYNC_CARDS (6), then streams remaining 8
        self.assertEqual(
            len(quests_screen.list_container.winfo_children()),
            QuestsScreen.INITIAL_SYNC_CARDS,
        )
        deadline = time.monotonic() + 2.5
        while (
            len(quests_screen.list_container.winfo_children()) < 14
            and time.monotonic() < deadline
        ):
            time.sleep(0.022)
            self.app.update()
        self.assertEqual(len(quests_screen.list_container.winfo_children()), 14)

        # Clean navigation away and back reuses exact widget instances (0 rebuilds)
        cached_first_card = quests_screen.list_container.winfo_children()[0]
        self.app.navigate("dashboard")
        self.assertEqual(self.app.screens["quests"].grid_info(), {})
        self.assertNotEqual(self.app.screens["dashboard"].grid_info(), {})

        self.app.navigate("quests", tab="normal")
        self.assertIs(quests_screen.list_container.winfo_children()[0], cached_first_card)

        # Data mutation via QuestService invalidates cache token automatically
        self.quest_service.create_quest("Fresh Quest 15", "Other", "Easy")
        self.app.navigate("dashboard")
        self.app.navigate("quests", tab="normal")
        deadline = time.monotonic() + 2.5
        while (
            len(quests_screen.list_container.winfo_children()) < 15
            and time.monotonic() < deadline
        ):
            time.sleep(0.022)
            self.app.update()
        self.assertEqual(len(quests_screen.list_container.winfo_children()), 15)
        self.assertIsNot(quests_screen.list_container.winfo_children()[0], cached_first_card)


if __name__ == "__main__":
    unittest.main()
