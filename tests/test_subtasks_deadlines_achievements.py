"""Unit & UI integration tests for Stitch Parity (Subtasks, Deadlines, Archive, Achievements, Modals)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
import unittest

from src.models import ACHIEVEMENT_CATALOG, allocate_subtask_xp
from src.services import (
    AchievementService,
    InvalidQuestOperationError,
    QuestService,
    QuestValidationError,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage import JsonManager
from src.ui.app import BadQuesterApp
from src.ui.components import (
    clipboard_copy,
    clipboard_cut,
    clipboard_paste,
    clipboard_select_all,
    handle_input_ctrl_shortcut,
)
from src.ui.screens import (
    AchievementsScreen,
    QuestDetailsScreen,
    QuestFormScreen,
    QuestsScreen,
    SettingsScreen,
)
from src.ui.theme import CREAM_BG, PAPER_BG, ThemePalette, get_main_bg


class TestSubtasksDeadlinesAndArchiveServices(unittest.TestCase):
    """Tests split-XP subtask mechanics, timeline/deadline urgency, and archiving."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.qs = QuestService(self.storage)
        self.xps = XPService(self.storage)
        self.sts = StreakService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_allocate_subtask_xp_sums_strictly_to_total(self) -> None:
        for total in (10, 25, 50):
            for count in range(1, 8):
                shares = allocate_subtask_xp(total, count)
                self.assertEqual(len(shares), count)
                self.assertEqual(sum(shares), total)
                self.assertLessEqual(max(shares) - min(shares), 1)
        self.assertEqual(allocate_subtask_xp(25, 4), [6, 6, 6, 7])
        self.assertEqual(allocate_subtask_xp(50, 3), [16, 17, 17])

    def test_subtask_toggle_live_xp_streak_and_no_double_count_on_complete(self) -> None:
        day1 = datetime(2026, 12, 10, 10, 0, 0)
        day2 = datetime(2026, 12, 11, 14, 0, 0)

        q = self.qs.create_quest(
            title="Ship Rate Limiter",
            category="Programming",
            difficulty="Medium",  # 25 XP -> [6, 6, 6, 7]
            subtask_titles=["Design Lua script", "Wire middleware", "Add headers", "Load test"],
            start_date="2026-12-10",
            deadline="2026-12-15",
            now=day1,
        )
        self.assertEqual([s.xp_share for s in q.subtasks], [6, 6, 6, 7])
        self.assertEqual(self.xps.get_total_xp(), 0)

        # Check off first 2 subtasks on day 1 -> +12 XP live, 50% progress, 1-day streak
        self.qs.toggle_subtask(q.id, q.subtasks[0].id, now=day1)
        q_after, _st, delta = self.qs.toggle_subtask(q.id, q.subtasks[1].id, now=day1)
        self.assertEqual(delta, 6)
        self.assertAlmostEqual(q_after.progress_percentage, 50.0)
        self.assertEqual(self.xps.get_total_xp(), 12)
        self.assertEqual(self.sts.get_current_streak(today="2026-12-10"), 1)

        # Uncheck subtask 2 -> -6 XP back to 6 XP
        _q, _st, neg_delta = self.qs.toggle_subtask(q.id, q.subtasks[1].id, now=day1)
        self.assertEqual(neg_delta, -6)
        self.assertEqual(self.xps.get_total_xp(), 6)

        # Edit quest difficulty from Medium (25) to Hard (50 -> [12, 12, 13, 13])
        edited = self.qs.edit_quest(
            quest_id=q.id,
            title=q.title,
            category=q.category,
            difficulty="Hard",
            description=q.description,
        )
        self.assertEqual([s.xp_share for s in edited.subtasks], [12, 12, 13, 13])
        self.assertTrue(edited.subtasks[0].is_completed)
        self.assertEqual(self.xps.get_total_xp(), 12)

        # Complete entire quest on day 2 -> total XP becomes 50 (no double-counting!), streak = 2 days
        rec = self.qs.complete_quest(q.id, now=day2)
        self.assertEqual(rec.xp_awarded, 50)
        self.assertEqual(self.xps.get_total_xp(), 50)
        self.assertTrue(all(s.is_completed for s in rec.subtasks))
        self.assertTrue(rec.completed_on_time)
        self.assertEqual(self.sts.get_current_streak(today="2026-12-11"), 2)

        # Checking off the LAST remaining subtask automatically completes the parent quest
        q_auto = self.qs.create_quest(
            title="Auto-Complete Parent Quest",
            category="Programming",
            difficulty="Easy",  # 10 XP -> [5, 5]
            subtask_titles=["Part 1", "Part 2"],
            now=day2,
        )
        self.qs.toggle_subtask(q_auto.id, q_auto.subtasks[0].id, now=day2)
        self.assertEqual(len(self.qs.get_active_quests()), 1)
        self.assertEqual(self.xps.get_total_xp(), 55)

        self.qs.toggle_subtask(q_auto.id, q_auto.subtasks[1].id, now=day2)
        self.assertEqual(self.qs.get_active_quests(), [])
        auto_rec = self.qs.get_history_record(q_auto.id)
        self.assertEqual(auto_rec.xp_awarded, 10)
        self.assertEqual(self.xps.get_total_xp(), 60)
        self.assertTrue(all(s.is_completed for s in auto_rec.subtasks))

    def test_timeline_validation_urgency_and_archiving(self) -> None:
        # Deadline earlier than Start Date is rejected
        with self.assertRaises(QuestValidationError):
            self.qs.create_quest(
                title="Invalid Window",
                category="Personal",
                difficulty="Easy",
                start_date="2026-12-15",
                deadline="2026-12-10",
            )

        ref = date(2026, 12, 12)
        overdue_q = self.qs.create_quest(
            title="Past Due",
            category="Programming",
            difficulty="Hard",
            start_date="2026-12-01",
            deadline="2026-12-08",
        )
        soon_q = self.qs.create_quest(
            title="Due Tomorrow",
            category="Health",
            difficulty="Easy",
            start_date="2026-12-10",
            deadline="2026-12-13",
        )
        self.assertEqual(overdue_q.urgency_state(ref), "overdue")
        self.assertEqual(soon_q.urgency_state(ref), "due_soon")
        self.assertEqual(overdue_q.timeline_elapsed_percentage(ref), 100.0)

        # Archive active quest -> hidden from get_active_quests, blocks completion until restored
        self.qs.archive_quest(overdue_q.id)
        self.assertEqual([q.id for q in self.qs.get_active_quests()], [soon_q.id])
        self.assertEqual([q.id for q in self.qs.get_archived_quests()], [overdue_q.id])
        with self.assertRaises(InvalidQuestOperationError):
            self.qs.complete_quest(overdue_q.id)

        self.qs.unarchive_quest(overdue_q.id)
        self.assertEqual(len(self.qs.get_active_quests()), 2)


class TestAchievementsAndStitchUIScreens(unittest.TestCase):
    """Tests AchievementService unlocks, 7-screen UI parity, themes, settings, and BrutalistModal."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.qs = QuestService(self.storage)
        self.xps = XPService(self.storage)
        self.sts = StreakService(self.storage)
        self.stats = StatisticsService(self.storage)
        self.achs = AchievementService(self.storage)

    def tearDown(self) -> None:
        ThemePalette.set_mode("cream")
        self._tmp_dir.cleanup()

    def test_achievement_unlocking_and_bonus_xp(self) -> None:
        self.assertEqual(len(ACHIEVEMENT_CATALOG), 12)
        # Complete 5 deadline quests on time across 3 consecutive days -> unlocks:
        # - iron_streak_1 (3-day streak, +25 XP)
        # - field_operative (5 total quests, +25 XP)
        # - zero_overdue (3 on-time deadline quests, +40 XP)
        base_day = datetime(2026, 12, 10, 12, 0, 0)
        for idx in range(5):
            dt = base_day + timedelta(days=min(idx, 2))
            q = self.qs.create_quest(
                title=f"Scheduled Mission {idx + 1}",
                category="Programming",
                difficulty="Hard",  # 5 * 50 = 250 mission XP
                deadline="2026-12-20",
                now=dt,
            )
            self.qs.complete_quest(q.id, now=dt)

        unlocked = self.achs.evaluate_and_unlock(now=base_day + timedelta(days=2))
        unlocked_ids = {u.achievement_id for u in unlocked}
        self.assertIn("iron_streak_1", unlocked_ids)
        self.assertIn("field_operative", unlocked_ids)
        self.assertIn("zero_overdue", unlocked_ids)

        # Re-evaluating is idempotent (no duplicate unlocks)
        self.assertEqual(self.achs.evaluate_and_unlock(now=base_day + timedelta(days=2)), [])

        progress = self.xps.get_level_progress()
        self.assertEqual(progress.normal_quest_xp, 250)
        self.assertEqual(progress.achievement_xp, 25 + 25 + 40)
        self.assertEqual(progress.total_xp, 340)

    def test_ui_form_subtasks_details_toggle_grid_list_theme_and_modal(self) -> None:
        app = BadQuesterApp(
            quest_service=self.qs,
            xp_service=self.xps,
            streak_service=self.sts,
            statistics_service=self.stats,
            achievement_service=self.achs,
        )
        try:
            # 1. Create a quest with Timeline & 3 Subtasks via QuestFormScreen
            app.navigate("quest_form", mode="create", quest_type="Normal")
            form: QuestFormScreen = app.screens["quest_form"]  # type: ignore[assignment]
            form.title_var.set("Deploy Stitch v2 Parity")
            form.category_var.set("Programming")
            form.difficulty_var.set("Hard")  # 50 XP -> [16, 17, 17]
            form.start_date_var.set("2026-12-10")
            form.deadline_var.set("2026-12-20")
            v1 = form.add_subtask_row("Build models")
            v2 = form.add_subtask_row("Build services")
            v3 = form.add_subtask_row("Build 7 screens")
            self.assertEqual([v1.get(), v2.get(), v3.get()], ["Build models", "Build services", "Build 7 screens"])
            form._handle_save()

            quests = self.qs.get_active_quests()
            self.assertEqual(len(quests), 1)
            q = quests[0]
            self.assertEqual([s.xp_share for s in q.subtasks], [16, 17, 17])

            # 2. Switch QuestsScreen between Grid and List view & Sort modes
            quests_screen: QuestsScreen = app.screens["quests"]  # type: ignore[assignment]
            quests_screen.view_tabs.select("list")
            app.update_idletasks()
            self.assertEqual(quests_screen.view_mode, "list")
            quests_screen.sort_var.set("Deadline")
            quests_screen._render_list()
            quests_screen.view_tabs.select("grid")
            self.assertEqual(quests_screen.view_mode, "grid")

            # 3. Open QuestDetailsScreen, toggle subtask 1 (+16 XP), then complete quest (+34 XP = 50 XP)
            app.navigate("quest_details", quest_type="Normal", quest_id=q.id, return_to="quests")
            details: QuestDetailsScreen = app.screens["quest_details"]  # type: ignore[assignment]
            details._toggle_subtask(q.id, q.subtasks[0].id)
            self.assertEqual(self.xps.get_total_xp(), 16)

            details._complete_normal(q.id)
            self.assertEqual(self.xps.get_total_xp(), 50)
            self.assertEqual(details.quest_type, "History")

            # 4. Navigate to AchievementsScreen and verify rendering
            app.navigate("achievements")
            ach_screen: AchievementsScreen = app.screens["achievements"]  # type: ignore[assignment]
            app.update_idletasks()
            self.assertGreater(len(ach_screen.scroll.content.winfo_children()), 0)

            # 5. SettingsScreen: extended profile, live Cream -> Paper theme switch, notification toggle
            app.navigate("settings")
            settings: SettingsScreen = app.screens["settings"]  # type: ignore[assignment]
            settings.player_name_var.set("Alex Mercer")
            settings.handle_var.set("alex.mercer")
            settings.role_title_var.set("Systems Commander")
            settings.email_var.set("alex@quest.local")
            settings._handle_save_profile()

            saved_player = self.qs.get_player()
            self.assertEqual(saved_player.handle, "@alex.mercer")
            self.assertEqual(saved_player.role_title, "Systems Commander")
            self.assertEqual(saved_player.email, "alex@quest.local")

            settings._handle_theme_change("paper")
            self.assertEqual(get_main_bg(), PAPER_BG)
            self.assertEqual(self.qs.get_player().theme_preference, "paper")

            settings._handle_theme_change("cream")
            self.assertEqual(get_main_bg(), CREAM_BG)

            settings._handle_notification_toggle("notify_daily_briefing", False)
            self.assertFalse(self.qs.get_player().notify_daily_briefing)

            # 6. Verify in-window BrutalistModal confirm & cancel spawn ZERO Toplevel windows
            q_del = self.qs.create_quest("Modal Target", "Other", "Easy")
            app.after(20, app.modal.cancel_button.invoke)
            cancelled = app.confirm_action("Delete?", "Cancel test")
            self.assertFalse(cancelled)
            self.assertEqual(len(self.qs.get_active_quests()), 1)

            app.after(20, app.modal.confirm_button.invoke)
            accepted = app.confirm_action("Delete?", "Confirm test")
            self.assertTrue(accepted)
            self.assertEqual(
                [c for c in app.winfo_children() if isinstance(c, tk.Toplevel)],
                [],
            )
            self.assertIsNotNone(q_del.id)
        finally:
            if app.winfo_exists():
                app.destroy()

    def test_subtask_enter_creates_row_below_and_shift_enter_inserts_newline(self) -> None:
        app = BadQuesterApp(
            quest_service=self.qs,
            xp_service=self.xps,
            streak_service=self.sts,
            statistics_service=self.stats,
            achievement_service=self.achs,
        )
        try:
            app.navigate("quest_form", mode="create", quest_type="Normal")
            form: QuestFormScreen = app.screens["quest_form"]  # type: ignore[assignment]
            form.title_var.set("Multi-line Subtask Mission")
            form.category_var.set("Programming")
            form.difficulty_var.set("Hard")

            form.add_subtask_row("First line")
            form.add_subtask_row("Final step")
            self.assertEqual(len(form._subtask_inputs), 2)
            self.assertEqual(int(form._subtask_inputs[0].cget("height")), 1)

            # Shift+Enter inserts a newline inside the same subtask and expands height to 2 lines
            st0 = form._subtask_inputs[0]
            st0.mark_set("insert", "end-1c")
            res_shift = form._on_subtask_return(
                SimpleNamespace(state=0x0001),  # type: ignore[arg-type]
                0,
                st0,
                form._subtask_sync_fns[0],
            )
            self.assertEqual(res_shift, "break")
            st0.insert("insert", "Second line")
            app.update()
            # A responsive layout change can rebuild the rows during update().
            st0 = form._subtask_inputs[0]
            self.assertEqual(len(form.subtask_vars), 2)
            self.assertEqual(form.subtask_vars[0].get(), "First line\nSecond line")
            self.assertEqual(int(st0.cget("height")), 2)

            # Plain Enter inserts a new empty subtask directly below subtask 0 (at index 1)
            res_enter = form._on_subtask_return(
                SimpleNamespace(state=0),  # type: ignore[arg-type]
                0,
                st0,
                None,
            )
            self.assertEqual(res_enter, "break")
            self.assertEqual(
                [v.get() for v in form.subtask_vars],
                ["First line\nSecond line", "", "Final step"],
            )
            self.assertEqual(len(form._subtask_inputs), 3)

            # Type into the newly inserted middle subtask and save the quest
            st1 = form._subtask_inputs[1]
            st1.insert("1.0", "Middle step")
            form._handle_save()
            self.assertEqual(
                [v.get() for v in form.subtask_vars],
                ["First line\nSecond line", "Middle step", "Final step"],
            )
            saved = self.qs.get_active_quests()
            self.assertEqual(len(saved), 1)
            self.assertEqual(
                [s.title for s in saved[0].subtasks],
                ["First line\nSecond line", "Middle step", "Final step"],
            )

            # Toggling multi-line subtask formats single-line toast cleanly without raw newlines
            app.navigate(
                "quest_details",
                quest_type="Normal",
                quest_id=saved[0].id,
                return_to="quests",
            )
            details: QuestDetailsScreen = app.screens["quest_details"]  # type: ignore[assignment]
            details._toggle_subtask(saved[0].id, saved[0].subtasks[0].id)
            toast_text = str(app._toast_label.cget("text"))
            self.assertIn("First line / Second line", toast_text)
            self.assertNotIn("\n", toast_text)
        finally:
            if app.winfo_exists():
                app.destroy()

    def test_global_input_clipboard_copy_cut_paste_select_all_and_non_latin_shortcuts(self) -> None:
        app = BadQuesterApp(
            quest_service=self.qs,
            xp_service=self.xps,
            streak_service=self.sts,
            statistics_service=self.stats,
            achievement_service=self.achs,
        )
        try:
            def _collect_widgets(root_w: tk.Misc, cls: type) -> list:
                found = []
                for ch in root_w.winfo_children():
                    if isinstance(ch, cls):
                        found.append(ch)
                    found.extend(_collect_widgets(ch, cls))
                return found

            # 1. QuestFormScreen: Entry, Text, Multi-line Subtask Text, and readonly Combobox
            app.navigate("quest_form", mode="create", quest_type="Normal")
            form: QuestFormScreen = app.screens["quest_form"]  # type: ignore[assignment]
            entries = _collect_widgets(form, tk.Entry)
            combos = _collect_widgets(form, ttk.Combobox)
            self.assertGreaterEqual(len(entries), 3)  # title, start_date, deadline
            self.assertGreaterEqual(len(combos), 2)   # category, difficulty

            title_entry: tk.Entry = entries[0]
            title_entry.insert(0, "Clipboard Quest Title")
            self.assertTrue(clipboard_select_all(title_entry))
            self.assertTrue(clipboard_copy(title_entry))
            self.assertEqual(app.clipboard_get(), "Clipboard Quest Title")

            self.assertTrue(clipboard_cut(title_entry))
            self.assertEqual(title_entry.get(), "")
            self.assertTrue(clipboard_paste(title_entry))
            self.assertEqual(title_entry.get(), "Clipboard Quest Title")

            # Readonly Combobox supports Copy without allowing destructive Cut/Paste
            cat_combo: ttk.Combobox = combos[0]
            cat_combo.set("Reading")
            self.assertTrue(clipboard_copy(cat_combo))
            self.assertEqual(app.clipboard_get(), "Reading")
            self.assertFalse(clipboard_cut(cat_combo))
            self.assertFalse(clipboard_paste(cat_combo))

            # Description tk.Text: non-Latin keyboard layout Ctrl+A/C/X/V via virtual keycodes
            assert form.description_text is not None
            desc = form.description_text
            desc.insert("1.0", "Line A\nLine B")
            vk_a, vk_c, vk_v, vk_x = (
                (65, 67, 86, 88) if sys.platform == "win32" else (38, 54, 55, 53)
            )
            self.assertEqual(
                handle_input_ctrl_shortcut(
                    SimpleNamespace(widget=desc, keysym="??", keycode=vk_a, state=4)  # type: ignore[arg-type]
                ),
                "break",
            )
            self.assertEqual(
                handle_input_ctrl_shortcut(
                    SimpleNamespace(widget=desc, keysym="??", keycode=vk_c, state=4)  # type: ignore[arg-type]
                ),
                "break",
            )
            # No synthetic trailing newline copied from tk.Text
            self.assertEqual(app.clipboard_get(), "Line A\nLine B")

            self.assertEqual(
                handle_input_ctrl_shortcut(
                    SimpleNamespace(widget=desc, keysym="??", keycode=vk_x, state=4)  # type: ignore[arg-type]
                ),
                "break",
            )
            self.assertEqual(desc.get("1.0", "end-1c"), "")

            self.assertEqual(
                handle_input_ctrl_shortcut(
                    SimpleNamespace(widget=desc, keysym="??", keycode=vk_v, state=4)  # type: ignore[arg-type]
                ),
                "break",
            )
            self.assertEqual(desc.get("1.0", "end-1c"), "Line A\nLine B")

            # Pasting multi-line text into a Subtask input auto-expands height and syncs StringVar
            form.add_subtask_row("")
            st_input = form._subtask_inputs[0]
            app.clipboard_clear()
            app.clipboard_append("Step 1\nStep 2\nStep 3")
            self.assertTrue(clipboard_paste(st_input))
            app.update_idletasks()
            self.assertEqual(form.subtask_vars[0].get(), "Step 1\nStep 2\nStep 3")
            self.assertEqual(int(st_input.cget("height")), 3)

            # 2. QuestsScreen: pasting into search_entry immediately re-filters visible cards
            self.qs.create_quest("Alpha Mission", "Programming", "Easy")
            self.qs.create_quest("Omega Target", "Programming", "Hard")
            app.navigate("quests", tab="normal")
            quests_screen: QuestsScreen = app.screens["quests"]  # type: ignore[assignment]
            app.update_idletasks()
            self.assertEqual(len(quests_screen.list_container.winfo_children()), 2)

            app.clipboard_clear()
            app.clipboard_append("Omega")
            self.assertTrue(clipboard_paste(quests_screen.search_entry))
            app.update()
            self.assertEqual(len(quests_screen.list_container.winfo_children()), 1)

            # 3. SettingsScreen: pasting into profile Entry updates player name cleanly
            app.navigate("settings")
            settings: SettingsScreen = app.screens["settings"]  # type: ignore[assignment]
            settings_entries = _collect_widgets(settings, tk.Entry)
            self.assertGreaterEqual(len(settings_entries), 4)
            name_entry: tk.Entry = settings_entries[0]
            clipboard_select_all(name_entry)
            app.clipboard_clear()
            app.clipboard_append("Commander Paste")
            handle_input_ctrl_shortcut(
                SimpleNamespace(widget=name_entry, keysym="??", keycode=vk_v, state=4)  # type: ignore[arg-type]
            )
            settings._handle_save_profile()
            self.assertEqual(self.qs.get_player().name, "Commander Paste")

            self.assertEqual(
                [c for c in app.winfo_children() if isinstance(c, tk.Toplevel)],
                [],
            )
        finally:
            if app.winfo_exists():
                app.destroy()


if __name__ == "__main__":
    unittest.main()
