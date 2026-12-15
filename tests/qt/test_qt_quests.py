"""Phase 7 tests: PySide6 QuestsScreen streaming, caching, filters, history-hiding & 200-quest perf."""

from __future__ import annotations

import time
import unittest

from src.models import Quest
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from src.ui_qt.screens import QuestsScreen


class TestQtQuestsScreen(QtAppTestCase):
    """Verifies progressive card streaming, cache reuse, filters/tabs, history hiding & 200-quest perf."""

    def test_progressive_streaming_generation_guard_and_clean_cache_reuse(self) -> None:
        for idx in range(14):
            self.quest_service.create_quest(
                title=f"Streamed Quest {idx + 1}",
                category="Programming",
                difficulty="Medium",
            )

        self.app.navigate("quests", tab="normal")
        quests_screen: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]

        # First synchronous paint renders INITIAL_SYNC_CARDS (6)
        self.assertEqual(len(quests_screen.rendered_cards), QuestsScreen.INITIAL_SYNC_CARDS)

        # Remaining 8 stream in async batches of 4
        done = pump_until(lambda: len(quests_screen.rendered_cards) == 14, timeout_s=2.5)
        self.assertTrue(done, f"Expected 14 streamed cards, got {len(quests_screen.rendered_cards)}")

        # Clean navigation away and back reuses exact widget instances (0 rebuilds)
        cached_first_card = quests_screen.rendered_cards[0]
        self.app.navigate("dashboard")
        self.app.navigate("quests", tab="normal")
        self.assertIs(quests_screen.rendered_cards[0], cached_first_card)

        # Data mutation invalidates cache token -> rebuilds to 15 cards
        self.quest_service.create_quest("Fresh Quest 15", "Other", "Easy")
        self.app.navigate("dashboard")
        self.app.navigate("quests", tab="normal")
        done15 = pump_until(lambda: len(quests_screen.rendered_cards) == 15, timeout_s=2.5)
        self.assertTrue(done15)
        self.assertIsNot(quests_screen.rendered_cards[0], cached_first_card)

        # Stale-generation guard: switching tab immediately after triggering stream cancels old batches
        self.app.navigate("quests", tab="normal")
        quests_screen._render_list()
        self.assertEqual(len(quests_screen.rendered_cards), QuestsScreen.INITIAL_SYNC_CARDS)
        quests_screen.tabs.select("archived")  # 0 archived quests -> cancels normal stream!
        pump_until(lambda: False, timeout_s=0.12)
        self.assertEqual(len(quests_screen.rendered_cards), 0)

    def test_all_tab_filters_view_modes_archive_and_history_hiding(self) -> None:
        q1 = self.quest_service.create_quest("Alpha Code", "Programming", "Hard")
        q2 = self.quest_service.create_quest("Beta Study", "Education", "Easy")
        dq = self.quest_service.create_daily_quest("Gamma Stretch", "Health", "Medium")
        q_done = self.quest_service.create_quest("Completed Mission", "Reading", "Medium")
        rec = self.quest_service.complete_quest(q_done.id)

        self.app.navigate("quests", tab="all")
        self.qapp.processEvents()
        qs: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
        # ALL tab shows Normal (2) + Daily (1) + Completed (1) = 4
        self.assertEqual(len(qs.rendered_cards), 4)

        # Category filter narrows to Programming (1)
        qs.category_combo.setCurrentText("Programming")
        self.qapp.processEvents()
        self.assertEqual(len(qs.rendered_cards), 1)
        self.assertEqual(qs.rendered_cards[0].title_label.text(), "Alpha Code")

        # Reset filters restores all 4
        qs._reset_filters()
        self.assertEqual(len(qs.rendered_cards), 4)

        # Search filter (direct debounce flush)
        qs.search_edit.setText("Beta")
        qs._on_search_debounced()
        self.assertEqual(len(qs.rendered_cards), 1)
        self.assertEqual(qs.rendered_cards[0].title_label.text(), "Beta Study")
        qs._reset_filters()

        # Grid -> List view switch
        qs.view_tabs.select("list")
        self.assertEqual(qs.view_mode, "list")
        self.assertEqual(len(qs.rendered_cards), 4)

        # Archive q2 -> moves to ARCHIVED tab
        qs._handle_archive(q2.id)
        qs.tabs.select("archived")
        self.assertEqual(len(qs.rendered_cards), 1)
        self.assertEqual(qs.rendered_cards[0].title_label.text(), "Beta Study")

        # History hiding preserves XP while removing from COMPLETED tab
        xp_before = self.xp_service.get_total_xp()
        qs.tabs.select("history")
        self.assertEqual(len(qs.rendered_cards), 1)
        self.app.confirm_handler = lambda _t, _m: True
        qs._handle_hide_history(rec.id, rec.title)
        self.assertEqual(len(qs.rendered_cards), 0)
        self.assertEqual(self.xp_service.get_total_xp(), xp_before)

        # Sanity keep unused references clear
        self.assertIsNotNone(q1.id)
        self.assertIsNotNone(dq.id)

    def test_200_quest_fixture_first_paint_performance(self) -> None:
        # Bulk-insert 200 quests via AppData in one atomic save so setup is fast
        data = self.storage.load()
        for idx in range(200):
            data.quests.append(
                Quest.create(
                    title=f"Bulk Mission {idx + 1:03d}",
                    category="Programming",
                    difficulty="Medium",
                    quest_id=f"q_bulk_{idx + 1:04d}",
                )
            )
        self.storage.save(data)

        t0 = time.perf_counter()
        self.app.navigate("quests", tab="normal")
        first_paint_ms = (time.perf_counter() - t0) * 1000.0

        qs: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
        self.assertEqual(len(qs.rendered_cards), QuestsScreen.INITIAL_SYNC_CARDS)
        # First synchronous paint of 6 above-the-fold cards stays snappy even with 200 quests
        self.assertLess(
            first_paint_ms,
            250.0,
            f"200-quest first paint took {first_paint_ms:.1f} ms (expected < 250 ms)",
        )


if __name__ == "__main__":
    unittest.main()
