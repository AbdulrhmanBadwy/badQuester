"""Phase 4 tests: PySide6 DashboardScreen actions, urgency sort, card budget & corruption safety."""

from __future__ import annotations

from datetime import date, timedelta
import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase
from src.ui_shared.i18n.ar import SHELL, label, number, quest_count
from src.ui_shared.i18n.achievements_ar import achievement_title
from src.ui_shared.formatting import format_xp
from src.ui_shared.i18n.quests_ar import template as quest_template, text as quest_text

if HAS_PYSIDE6:
    from PySide6.QtWidgets import QWidget

    from src.ui_qt.components import NeoBadge, NeoButton, QuestCard
    from src.ui_qt.screens import DashboardScreen


class TestQtDashboardScreen(QtAppTestCase):
    """Verifies Dashboard completion flows, level-up/achievement priority, sorting, and card budget."""

    def test_dashboard_details_and_form_return_paths_remain_arabic(self) -> None:
        quest = self.quest_service.create_quest('Read iOS 123', 'Reading', 'Easy')
        self.app.show()
        self.app.navigate('dashboard')
        self.app.refresh_current_screen()
        dash = self.app.screens['dashboard']
        card = next(c for c in dash.active_quest_cards if c.title_label.text() == quest.title)
        next(b for b in card.action_buttons if b.text() == quest_text('INSPECT ->')).click()
        self.assertEqual(self.app.current_screen_name, 'quest_details')
        details = self.app.screens['quest_details']
        self.assertEqual(details.quest_id, quest.id)
        next(b for b in details.findChildren(NeoButton)
             if b.text() == quest_template('back', label('dashboard'))).click()
        self.assertEqual(self.app.current_screen_name, 'dashboard')
        self.app.navigate('quest_form', mode='create', quest_type='Normal', return_to='dashboard')
        form = self.app.screens['quest_form']
        next(b for b in form.findChildren(NeoButton)
             if b.text() == quest_text('<- CANCEL & RETURN')).click()
        self.assertEqual(self.app.current_screen_name, 'dashboard')

    def test_due_today_briefing_uses_info_style(self) -> None:
        self.quest_service.create_quest("Today", "Other", "Easy", deadline=date.today().isoformat())
        self.app.check_startup_notifications()
        self.assertEqual(self.app.toast.kind, "info")
        self.assertEqual(self.app.toast.text, f"{SHELL['daily_briefing']}\n"
                         f"{SHELL['active_quests'].format(count=quest_count(1))} · "
                         f"{SHELL['due_within_day'].format(count=quest_count(1))}")

    def test_urgency_sorting_card_widget_budget_and_feed_toggle(self) -> None:
        today = date.today()
        q_none = self.quest_service.create_quest("No Deadline", "Other", "Easy")
        q_future = self.quest_service.create_quest(
            "Future Scheduled",
            "Education",
            "Medium",
            deadline=(today + timedelta(days=5)).isoformat(),
        )
        q_soon = self.quest_service.create_quest(
            "Due Today Mission",
            "Programming",
            "Hard",
            deadline=today.isoformat(),
            subtask_titles=["A", "B"],
        )
        q_overdue = self.quest_service.create_quest(
            "Overdue Mission",
            "Programming",
            "Hard",
            deadline=(today - timedelta(days=2)).isoformat(),
        )

        self.app.navigate("dashboard")
        self.app.refresh_current_screen()
        self.qapp.processEvents()
        dash: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]
        self.assertIsInstance(dash, DashboardScreen)

        # Urgency order: overdue -> due_soon -> scheduled -> none
        titles = [c.title_label.text() for c in dash.active_quest_cards]
        self.assertEqual(
            titles,
            [q_overdue.title, q_soon.title, q_future.title, q_none.title],
        )
        badges = dash.active_quest_cards[0].findChildren(NeoBadge)
        self.assertEqual(next(b.text for b in badges if b.variant == 'error_solid'), label('Overdue'))

        # Performance widget budget: every QuestCard <= 14 child QWidgets
        for card in dash.active_quest_cards:
            count = len(card.findChildren(QWidget))
            self.assertLessEqual(count, 14, f"QuestCard exceeded 14-widget budget ({count})")

        # Also test a worst-case 4-action Grid & List QuestCard widget budget
        heavy_grid = QuestCard(
            title="Worst Case Grid Card",
            category="Programming",
            difficulty="Hard",
            xp_value=50,
            quest_type_label="NORMAL",
            description="Detailed description copy for a quest with subtasks and deadline.",
            meta_text="OVERDUE · DEC 01",
            meta_urgent=True,
            subtask_summary="1/3 SUBTASKS",
            progress_percentage=33.3,
            actions=[
                ("COMPLETE", "success", lambda: None, True),
                ("EDIT", "secondary", lambda: None, True),
                ("ARCHIVE", "secondary", lambda: None, True),
                ("DELETE", "destructive", lambda: None, True),
            ],
        )
        self.assertLessEqual(len(heavy_grid.findChildren(QWidget)), 14)

        heavy_list = QuestCard(
            title="Worst Case List Card",
            category="Programming",
            difficulty="Hard",
            xp_value=50,
            quest_type_label="DAILY",
            meta_text="DUE TODAY",
            subtask_summary="2/2 SUBTASKS",
            progress_percentage=100.0,
            layout_mode="list",
            actions=[
                ("COMPLETE", "success", lambda: None, True),
                ("EDIT", "secondary", lambda: None, True),
                ("ARCHIVE", "secondary", lambda: None, True),
                ("DELETE", "destructive", lambda: None, True),
            ],
        )
        self.assertLessEqual(len(heavy_list.findChildren(QWidget)), 14)

        # Feed mode toggles cleanly
        self.assertEqual(dash.feed_mode, "achievements")
        dash._toggle_feed_mode()
        self.assertEqual(dash.feed_mode, "activity")

        # Startup briefing flags overdue quest
        self.app.check_startup_notifications()
        self.assertIn(SHELL['daily_briefing'], self.app.toast.text)
        self.assertIn(label('Overdue'), self.app.toast.text)

        # Responsive layout modes
        for width, expected in ((1300, (3, 2, 2)), (900, (3, 2, 1)), (700, (1, 1, 1))):
            dash._on_viewport_resize(width)
            self.qapp.processEvents()
            self.assertEqual(dash._layout_mode, expected)

    def test_complete_actions_level_up_sound_priority_and_corruption_safety(self) -> None:
        dash: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]

        q1 = self.quest_service.create_quest("Hard Mission 1", "Programming", "Hard")
        q2 = self.quest_service.create_quest("Hard Mission 2", "Programming", "Hard")
        q3 = self.quest_service.create_quest("Easy Mission 3", "Health", "Easy")
        q4 = self.quest_service.create_quest("Easy Mission 4", "Reading", "Easy")
        dq = self.quest_service.create_daily_quest("Daily Drill", "Health", "Easy")
        q_extra = self.quest_service.create_quest("Survives Corruption", "Other", "Easy")

        # 1st completion -> quest_complete sound, OK toast
        self.app.sound_manager.clear_history()
        dash._complete_normal(q1.id)
        self.assertEqual(self.app.sound_manager.history[-1], "quest_complete")
        self.assertIn(f"{SHELL['quest_completed']}\nHard Mission 1 · {format_xp(50, signed=True)}", self.app.toast.text)

        # 2nd hard completion -> crosses 100 XP -> LEVEL 2 + level_up sound
        self.app.sound_manager.clear_history()
        self.app.sound_manager.reset_priority_lock()
        dash._complete_normal(q2.id)
        self.assertEqual(self.app.sound_manager.history[-1], "level_up")
        self.assertEqual(self.app.toast.kind, "level_up")
        self.assertIn(SHELL['level_reached'].format(level=number(2)), self.app.toast.text)
        self.assertEqual(self.app.chip_level_label.text(), SHELL['operator_level'].format(level=number(2)))

        # 3rd & 4th completions
        self.app.sound_manager.reset_priority_lock()
        dash._complete_normal(q3.id)
        self.app.sound_manager.reset_priority_lock()
        dash._complete_normal(q4.id)

        # 5th completion (daily) unlocks FIELD OPERATIVE -> achievement_unlock wins priority
        self.app.sound_manager.clear_history()
        self.app.sound_manager.reset_priority_lock()
        dash._complete_daily(dq.id)
        self.assertEqual(self.app.sound_manager.history[-1], "achievement_unlock")
        self.assertIn(achievement_title('field_operative'), self.app.toast.text)

        # Mid-session corruption produces an error toast and preserves file bytes
        corrupted = "{broken_dashboard_mid_session"
        self.data_path.write_text(corrupted, encoding="utf-8")
        ok = self.app.complete_normal_quest_action(q_extra.id)
        self.assertFalse(ok)
        self.assertEqual(self.app.toast.kind, "error")
        self.assertEqual(self.data_path.read_text(encoding="utf-8"), corrupted)


if __name__ == "__main__":
    unittest.main()
