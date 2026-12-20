"""Phase 7 tests: PySide6 QuestsScreen streaming, caching, filters, history-hiding & 210-quest perf."""

from __future__ import annotations

from datetime import date, timedelta
import time
import unittest
from unittest.mock import patch

from src.models import Quest
from src.ui_shared.i18n import quests_ar as qa
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from PySide6.QtWidgets import QWidget
    from src.ui_qt.screens import QuestsScreen


class TestQtQuestsScreen(QtAppTestCase):
    """Verifies progressive card streaming, cache reuse, filters/tabs, history hiding & 210-quest perf."""

    def test_inactive_daily_only_counts_and_appears_in_archived(self) -> None:
        habit = self.quest_service.create_daily_quest("Walk", "Health", "Easy")
        self.quest_service.complete_daily_quest(habit.id)
        self.quest_service.deactivate_daily_quest(habit.id)
        self.app.navigate("quests")
        screen = self.app.screens["quests"]
        for tab, label in (("all", qa.template("all_count", 0)), ("daily", qa.template("daily_count", 0)),
                           ("normal", qa.template("active_count", 0)), ("history", qa.template("completed_count", 0)),
                           ("archived", qa.template("archived_count", 1))):
            screen.tabs.select(tab)
            self.assertEqual(screen.tabs._buttons[tab].text(), label)
            self.assertEqual([c.title_label.text() for c in screen.rendered_cards],
                             ["Walk"] if tab == "archived" else [])
        self.quest_service.create_daily_quest("Read", "Reading", "Medium")
        screen.refresh()
        screen.tabs.select("daily")
        self.assertEqual(screen.tabs._buttons["daily"].text(), qa.template("daily_count", 1))
        self.assertEqual([c.title_label.text() for c in screen.rendered_cards], ["Read"])
        self.assertEqual(screen.daily_status_combo.findData("Inactive Only"), -1)
        screen.daily_status_combo.setCurrentIndex(screen.daily_status_combo.findData("Completed Today"))
        self.assertFalse(screen.rendered_cards)

    def test_overdue_card_surface_and_deferred_teardown(self) -> None:
        from src.ui_shared.tokens import ERROR_BG

        self.quest_service.create_quest(
            "Late mission", "Education", "Medium",
            deadline=(date.today() - timedelta(days=1)).isoformat(),
            subtask_titles=["Read the chapter"],
        )
        self.app.show()
        self.app.navigate("quests", tab="normal")
        screen = self.app.screens["quests"]
        for mode in ("grid", "list"):
            screen.view_tabs.select(mode, notify=True)
            card = screen.rendered_cards[0]
            self.assertEqual(card.surface_bg, ERROR_BG)
            screen.refresh()
            self.assertTrue(card.isHidden())
            self.assertIs(card.parentWidget(), screen.list_container)

    def test_progressive_streaming_generation_guard_and_clean_cache_reuse(self) -> None:
        self.app.show()
        for idx in range(14):
            self.quest_service.create_quest(
                title=f"Streamed Quest {idx + 1}",
                category="Programming",
                difficulty="Medium",
            )

        self.app.navigate("quests", tab="normal")
        quests_screen: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]

        # First synchronous paint renders INITIAL_SYNC_CARDS (6)
        self.assertEqual(QuestsScreen.INITIAL_SYNC_CARDS, 6)
        self.assertEqual(QuestsScreen.ASYNC_CARD_BATCH_SIZE, 12)
        self.assertEqual(len(quests_screen.rendered_cards), QuestsScreen.INITIAL_SYNC_CARDS)

        self.app.navigate("dashboard")
        self.assertFalse(quests_screen._batch_timer.isActive())
        self.app.navigate("quests", tab="normal")
        # Remaining 8 fit in a single asynchronous batch of 12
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
        qs.category_combo.setCurrentIndex(qs.category_combo.findData("Programming"))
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
        sounds = self.app.sound_manager
        sounds.clear_history()
        qs._handle_archive("missing")
        self.assertEqual(sounds.history, ["error"])
        sounds.reset_priority_lock()
        sounds.clear_history()
        card = next(c for c in qs.rendered_cards if c.title_label.text() == q2.title)
        next(b for b in card.action_buttons if b.objectName() == "quest_action_archive").invoke()
        self.assertEqual(sounds.history, ["delete"])
        qs.tabs.select("archived")
        self.assertEqual(len(qs.rendered_cards), 1)
        self.assertEqual(qs.rendered_cards[0].title_label.text(), "Beta Study")

        # History hiding preserves XP while removing from COMPLETED tab
        xp_before = self.xp_service.get_total_xp()
        qs.tabs.select("history")
        self.assertEqual(len(qs.rendered_cards), 1)
        sounds.reset_priority_lock()
        sounds.clear_history()
        hide = next(b for b in qs.rendered_cards[0].action_buttons if b.objectName() == "quest_action_hide")
        self.app.confirm_handler = lambda _t, _m: False
        hide.invoke()
        self.assertEqual(sounds.history, [])
        self.app.confirm_handler = lambda _t, _m: True
        hide.invoke()
        self.assertEqual(sounds.history, ["delete"])
        self.assertEqual(len(qs.rendered_cards), 0)
        self.assertEqual(self.xp_service.get_total_xp(), xp_before)

        # Sanity keep unused references clear
        self.assertIsNotNone(q1.id)
        self.assertIsNotNone(dq.id)

    def test_210_quest_fixture_first_paint_and_streaming_performance(self) -> None:
        # Bulk-insert 210 quests via AppData in one atomic save so setup is fast
        data = self.storage.load()
        for idx in range(210):
            data.quests.append(
                Quest.create(
                    title=f"Bulk Mission {idx + 1:03d}",
                    category="Programming",
                    difficulty="Medium",
                    quest_id=f"q_bulk_{idx + 1:04d}",
                )
            )
        self.storage.save(data)

        batch_ticks = 0
        original_batch_tick = QuestsScreen._on_batch_tick

        def counted_batch_tick(screen: QuestsScreen) -> None:
            nonlocal batch_ticks
            batch_ticks += 1
            original_batch_tick(screen)

        with patch.object(QuestsScreen, "_on_batch_tick", counted_batch_tick):
            t0 = time.perf_counter()
            self.app.navigate("quests", tab="normal")
            first_paint_ms = (time.perf_counter() - t0) * 1000.0

            qs: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
            self.assertEqual(len(qs.rendered_cards), QuestsScreen.INITIAL_SYNC_CARDS)
            # First synchronous paint of 6 above-the-fold cards stays snappy even with 210 quests
            self.assertLess(
                first_paint_ms,
                250.0,
                f"210-quest first paint took {first_paint_ms:.1f} ms (expected < 250 ms)",
            )

            stream_started = time.perf_counter()
            done = pump_until(lambda: len(qs.rendered_cards) == 210, timeout_s=8.0)
            stream_elapsed_ms = (time.perf_counter() - stream_started) * 1000.0
            self.assertTrue(done, f"Expected 210 streamed cards, got {len(qs.rendered_cards)}")

        expected_ticks = (
            210 - QuestsScreen.INITIAL_SYNC_CARDS + QuestsScreen.ASYNC_CARD_BATCH_SIZE - 1
        ) // QuestsScreen.ASYNC_CARD_BATCH_SIZE
        self.assertEqual(batch_ticks, expected_ticks)
        self.assertLess(
            stream_elapsed_ms,
            5000.0,
            f"210-quest stream took {stream_elapsed_ms:.1f} ms (expected < 5000 ms)",
        )

    def test_no_horizontal_overflow_across_resolutions_grid_and_list(self) -> None:
        """5-action Normal quest + Daily quest must never clip right edge in GRID or LIST views."""
        q_normal = self.quest_service.create_quest(
            title="Build Responsive Neo-Brutalist List Card With Five Actions",
            category="Programming",
            difficulty="Hard",
            description="Long quest description to verify clean word wrapping across window sizes.",
            deadline=(date.today() - timedelta(days=2)).isoformat(),
            subtask_titles=["Audit widths", "Refactor list card", "Verify 820x600"],
        )
        dq = self.quest_service.create_daily_quest(
            title="Daily Architecture & Isolation Verification",
            category="Programming",
            difficulty="Medium",
            description="Verify strict layer isolation and zero horizontal clipping.",
        )

        self.app.show()

        def _flush_layout() -> None:
            for _ in range(8):
                self.qapp.processEvents()

        for width, height in ((1920, 1080), (1280, 800), (1024, 720), (820, 600)):
            self.app.resize(width, height)
            _flush_layout()

            self.app.navigate("quests", tab="all")
            qs: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
            for mode in ("grid", "list"):
                qs.view_tabs.select(mode, notify=True)
                qs._apply_responsive_chrome(qs.scroll.viewport_width())
                qs.refresh()
                _flush_layout()

                # Verify 5-action Normal card is present and within widget budget (<= 14 children)
                self.assertGreaterEqual(len(qs.rendered_cards), 2)
                normal_card = next(
                    c for c in qs.rendered_cards if c.title_label.text() == q_normal.title
                )
                self.assertEqual(len(normal_card.action_buttons), 5)
                self.assertLessEqual(
                    len(normal_card.findChildren(QWidget)),
                    14,
                    f"QuestCard ({mode}) exceeded 14-widget budget",
                )

                content_w = qs.scroll.widget().width()
                vp_w = qs.scroll.viewport().width()
                self.assertLessEqual(
                    content_w,
                    vp_w,
                    f"QuestsScreen ({mode}) overflowed at {width}x{height}: "
                    f"content={content_w}px > viewport={vp_w}px",
                )

        # Also verify every other screen stays strictly within viewport width at 820x600 minimum
        self.app.resize(820, 600)
        _flush_layout()
        for screen_name, nav_kwargs in (
            ("dashboard", {}),
            ("quests", {"tab": "daily"}),
            ("quest_details", {"quest_type": "Normal", "quest_id": q_normal.id}),
            ("quest_details", {"quest_type": "Daily", "quest_id": dq.id}),
            ("quest_form", {"mode": "create", "quest_type": "Normal"}),
            ("statistics", {}),
            ("achievements", {}),
            ("settings", {}),
        ):
            self.app.navigate(screen_name, **nav_kwargs)
            screen = self.app.screens[screen_name]
            if hasattr(screen, "_on_viewport_resize"):
                screen._on_viewport_resize(screen.scroll.viewport_width())
            _flush_layout()
            content_w = screen.scroll.widget().width()
            vp_w = screen.scroll.viewport().width()
            self.assertLessEqual(
                content_w,
                vp_w,
                f"Screen '{screen_name}' ({nav_kwargs}) overflowed at 820x600: "
                f"content={content_w}px > viewport={vp_w}px",
            )


if __name__ == "__main__":
    unittest.main()
