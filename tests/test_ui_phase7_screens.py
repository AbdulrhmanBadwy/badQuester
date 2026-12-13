"""UI integration tests for Phase 7 — Dashboard, Quest Management, Form, Details, and History."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from src.services import QuestService, StatisticsService, StreakService, XPService
from src.storage import JsonManager
from src.ui.app import BadQuesterApp
from src.ui.screens import (
    DashboardScreen,
    QuestDetailsScreen,
    QuestFormScreen,
    QuestsScreen,
)


class TestPhase7QuestScreens(unittest.TestCase):
    """End-to-end UI tests for Dashboard, Quests, Create/Edit Form, Details, and History."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.xp_service = XPService(self.storage)
        self.streak_service = StreakService(self.storage)
        self.stats_service = StatisticsService(self.storage)

        self.confirm_response = True
        self.app = BadQuesterApp(
            quest_service=self.quest_service,
            xp_service=self.xp_service,
            streak_service=self.streak_service,
            statistics_service=self.stats_service,
            confirm_handler=lambda _title, _msg: self.confirm_response,
        )
        self.app.update_idletasks()

    def tearDown(self) -> None:
        if self.app.winfo_exists():
            self.app.destroy()
        self._tmp_dir.cleanup()

    def test_create_edit_and_validation_in_quest_form(self) -> None:
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]

        # 1. Empty title validation error
        self.app.navigate("quest_form", mode="create", quest_type="Normal")
        form.title_var.set("   ")
        form._handle_save()
        self.assertEqual(len(self.quest_service.get_active_quests()), 0)
        self.assertIn("VALIDATION ERROR", form.error_label.cget("text"))  # type: ignore[union-attr]

        # 2. Create a Normal Quest via UI form
        form.title_var.set("Build Dashboard Screen")
        form.category_var.set("Programming")
        form.difficulty_var.set("Hard")
        form._update_xp_preview()
        self.assertEqual(form.xp_preview_label.cget("text"), "+50 XP")  # type: ignore[union-attr]
        assert form.description_text is not None
        form.description_text.insert("1.0", "Implement Stitch 3-card progress strip")
        form._handle_save()

        self.assertEqual(self.app.current_screen_name, "quests")
        quests = self.quest_service.get_active_quests()
        self.assertEqual(len(quests), 1)
        self.assertEqual(quests[0].xp_reward, 50)

        # 3. Edit the Normal Quest via UI form (Hard -> Medium = 25 XP)
        self.app.navigate(
            "quest_form",
            mode="edit",
            quest_type="Normal",
            quest_id=quests[0].id,
            return_to="quests",
        )
        form.title_var.set("Polish Dashboard Screen")
        form.difficulty_var.set("Medium")
        form._handle_save()

        edited = self.quest_service.get_quest(quests[0].id)
        self.assertEqual(edited.title, "Polish Dashboard Screen")
        self.assertEqual(edited.xp_reward, 25)

        # 4. Create a Daily Quest via UI form
        self.app.navigate("quest_form", mode="create", quest_type="Daily")
        form.title_var.set("Read 20 Pages")
        form.category_var.set("Reading")
        form.difficulty_var.set("Easy")
        form._handle_save()

        daily_list = self.quest_service.get_daily_quests()
        self.assertEqual(len(daily_list), 1)
        self.assertEqual(daily_list[0].title, "Read 20 Pages")

        # 5. Deactivated daily quest cannot be opened in edit mode
        self.quest_service.deactivate_daily_quest(daily_list[0].id)
        self.app.navigate(
            "quest_form",
            mode="edit",
            quest_type="Daily",
            quest_id=daily_list[0].id,
            return_to="quests",
        )
        self.assertEqual(self.app.current_screen_name, "quests")
        self.assertIn("ERROR //", self.app._toast_label.cget("text"))

    def test_dashboard_and_quest_details_actions_and_level_up_toast(self) -> None:
        dashboard: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]
        details: QuestDetailsScreen = self.app.screens["quest_details"]  # type: ignore[assignment]

        q1 = self.quest_service.create_quest("Quest One", "Programming", "Hard")   # 50 XP
        q2 = self.quest_service.create_quest("Quest Two", "Programming", "Hard")   # 50 XP -> Level 2!
        q3 = self.quest_service.create_quest("Quest Three", "Other", "Easy")       # To delete
        dq = self.quest_service.create_daily_quest("Morning Mobility", "Health", "Medium")

        self.app.navigate("dashboard")
        self.app.update_idletasks()

        # Complete q1 from Dashboard -> 50 XP, Level 1
        dashboard._complete_normal(q1.id)
        self.assertEqual(self.xp_service.get_total_xp(), 50)
        self.assertEqual(self.xp_service.get_current_level(), 1)

        # Complete q2 from Quest Details -> 100 XP, Level 2 + LEVEL UP toast!
        self.app.navigate("quest_details", quest_type="Normal", quest_id=q2.id, return_to="quests")
        self.app.update_idletasks()
        details._complete_normal(q2.id)
        self.assertEqual(self.xp_service.get_total_xp(), 100)
        self.assertEqual(self.xp_service.get_current_level(), 2)
        self.assertIn("LEVEL UP //", self.app._toast_label.cget("text"))

        # Cancel deletion of q3 -> remains active; confirm deletion -> removed with 0 XP change
        self.app.navigate("quest_details", quest_type="Normal", quest_id=q3.id, return_to="quests")
        self.confirm_response = False
        details._delete_normal(q3.id, q3.title)
        self.assertEqual(len(self.quest_service.get_active_quests()), 1)

        self.confirm_response = True
        details._delete_normal(q3.id, q3.title)
        self.assertEqual(len(self.quest_service.get_active_quests()), 0)
        self.assertEqual(self.xp_service.get_total_xp(), 100)

        # Inspect Daily Quest: complete today, deactivate, reactivate
        self.app.navigate("quest_details", quest_type="Daily", quest_id=dq.id, return_to="quests")
        details._complete_daily(dq.id)
        self.assertEqual(self.xp_service.get_total_xp(), 125)
        self.assertTrue(self.quest_service.is_daily_quest_completed_on(dq.id))

        details._deactivate_daily(dq.id, dq.title)
        self.assertFalse(self.quest_service.get_daily_quest(dq.id).is_active)

        details._reactivate_daily(dq.id)
        self.assertTrue(self.quest_service.get_daily_quest(dq.id).is_active)

    def test_all_quests_tab_displays_normal_and_daily_together_and_clean_title(self) -> None:
        self.assertEqual(self.app.title(), "badQuester")

        quests_screen: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
        q_done = self.quest_service.create_quest("Completed Normal", "Programming", "Medium")
        self.quest_service.create_quest("Pending Normal", "Programming", "Hard")
        dq_done = self.quest_service.create_daily_quest("Completed Daily", "Health", "Easy")
        self.quest_service.create_daily_quest("Pending Daily", "Reading", "Easy")

        self.quest_service.complete_quest(q_done.id)
        self.quest_service.complete_daily_quest(dq_done.id)

        self.app.navigate("quests")
        self.app.update_idletasks()

        self.assertEqual(quests_screen.active_tab, "all")
        # ALL tab displays all 4 tasks: Pending Normal, Pending Daily, Completed Daily, Completed Normal
        self.assertEqual(len(quests_screen.list_container.winfo_children()), 4)

    def test_quest_management_filters_and_visible_history_hiding(self) -> None:
        quests_screen: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]

        q_prog = self.quest_service.create_quest("Python CLI", "Programming", "Hard")
        q_read = self.quest_service.create_quest("Clean Architecture", "Reading", "Easy")

        self.app.navigate("quests", tab="normal")
        self.app.update_idletasks()
        self.assertEqual(len(quests_screen.list_container.winfo_children()), 2)

        # Display-only Category filter narrows visible cards without mutating data.json
        quests_screen.category_var.set("Reading")
        quests_screen._render_list()
        self.assertEqual(len(quests_screen.list_container.winfo_children()), 1)
        self.assertEqual(len(self.quest_service.get_active_quests()), 2)

        quests_screen._reset_filters()
        self.assertEqual(len(quests_screen.list_container.winfo_children()), 2)

        # Complete q_prog (50 XP), view Completed History tab, then hide from visible history
        quests_screen._handle_complete_normal(q_prog.id)
        self.app.navigate("quests", tab="history")
        self.app.update_idletasks()

        visible_records = self.quest_service.get_quest_history(include_hidden=False)
        self.assertEqual(len(visible_records), 1)

        quests_screen._handle_hide_history(visible_records[0].id, visible_records[0].title)
        self.assertEqual(self.quest_service.get_quest_history(include_hidden=False), [])
        # Underlying history & XP remain 100% preserved!
        self.assertEqual(len(self.quest_service.get_quest_history(include_hidden=True)), 1)
        self.assertEqual(self.xp_service.get_total_xp(), 50)
        self.assertEqual(q_read.id, self.quest_service.get_active_quests()[0].id)


if __name__ == "__main__":
    unittest.main()
