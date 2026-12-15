"""Unit and integration tests for Phase 5 — Streak & Statistics."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import tempfile
import unittest

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services import QuestService, StatisticsService, StreakService
from src.storage import JsonManager


class TestStreakService(unittest.TestCase):
    """Tests for StreakService streak rules, missed-day resets, and longest streak."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.streak_service = StreakService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_empty_history_streak_is_zero(self) -> None:
        info = self.streak_service.get_streak_info(today=date(2026, 12, 7))
        self.assertEqual(info.current_streak, 0)
        self.assertEqual(info.longest_streak, 0)
        self.assertEqual(info.total_streak_days, 0)
        self.assertFalse(info.completed_today)
        self.assertFalse(info.is_active)
        self.assertIsNone(info.last_completion_date)

    def test_mixed_normal_and_daily_streaks_and_same_day_deduplication(self) -> None:
        # Matches Business Rules 6.3:
        # Mon (Dec 7): Normal Quest -> 1
        # Tue (Dec 8): Daily Quest -> 2
        # Wed (Dec 9): Normal Quest -> 3
        # Thu (Dec 10): Multiple Quests (Normal + 2 Daily) -> still 4
        q1 = self.quest_service.create_quest("Q1", "Programming", "Easy")
        q2 = self.quest_service.create_quest("Q2", "Education", "Medium")
        q3 = self.quest_service.create_quest("Q3", "Health", "Hard")
        dq1 = self.quest_service.create_daily_quest("DQ1", "Reading", "Easy")
        dq2 = self.quest_service.create_daily_quest("DQ2", "Personal", "Easy")

        self.quest_service.complete_quest(q1.id, now=datetime(2026, 12, 7, 9, 0, 0))
        self.assertEqual(self.streak_service.get_current_streak(today="2026-12-07"), 1)

        self.quest_service.complete_daily_quest(dq1.id, now=datetime(2026, 12, 8, 10, 0, 0))
        self.assertEqual(self.streak_service.get_current_streak(today="2026-12-08"), 2)

        self.quest_service.complete_quest(q2.id, now=datetime(2026, 12, 9, 14, 0, 0))
        self.assertEqual(self.streak_service.get_current_streak(today="2026-12-09"), 3)

        # Before completing anything on Thursday Dec 10, yesterday's streak of 3 remains active
        morning_info = self.streak_service.get_streak_info(today="2026-12-10")
        self.assertEqual(morning_info.current_streak, 3)
        self.assertFalse(morning_info.completed_today)
        self.assertTrue(morning_info.is_active)

        # Multiple completions on Thursday Dec 10 count as 1 streak day -> streak becomes 4
        self.quest_service.complete_quest(q3.id, now=datetime(2026, 12, 10, 11, 0, 0))
        self.quest_service.complete_daily_quest(dq1.id, now=datetime(2026, 12, 10, 12, 0, 0))
        self.quest_service.complete_daily_quest(dq2.id, now=datetime(2026, 12, 10, 18, 0, 0))

        thu_info = self.streak_service.get_streak_info(today="2026-12-10")
        self.assertEqual(thu_info.current_streak, 4)
        self.assertEqual(thu_info.longest_streak, 4)
        self.assertEqual(thu_info.total_streak_days, 4)
        self.assertTrue(thu_info.completed_today)

    def test_missed_full_day_resets_current_streak_but_preserves_longest(self) -> None:
        # Matches Business Rules 6.4:
        # Mon (Dec 7): Yes -> Current 1, Longest 1
        # Tue (Dec 8): Yes -> Current 2, Longest 2
        # Wed (Dec 9): No (active during Wed as 2, broken once Thu arrives!)
        # Thu (Dec 10): No -> Current 0, Longest 2
        # Fri (Dec 11): Yes -> Current 1, Longest 2
        # Sat (Dec 12): Yes -> Current 2, Longest 2
        dq = self.quest_service.create_daily_quest("Daily Practice", "Programming", "Medium")

        self.quest_service.complete_daily_quest(dq.id, now=datetime(2026, 12, 7, 10, 0, 0))
        self.quest_service.complete_daily_quest(dq.id, now=datetime(2026, 12, 8, 10, 0, 0))

        # On Thursday Dec 10 (after missing all of Wednesday Dec 9), restart app & check streak
        restarted_streak = StreakService(JsonManager(self.data_path))
        thu_info = restarted_streak.get_streak_info(today=date(2026, 12, 10))
        self.assertEqual(thu_info.current_streak, 0)
        self.assertEqual(thu_info.longest_streak, 2)
        self.assertFalse(thu_info.is_active)

        # Friday Dec 11 restarts current streak at 1 while longest stays 2
        self.quest_service.complete_daily_quest(dq.id, now=datetime(2026, 12, 11, 9, 0, 0))
        fri_info = restarted_streak.get_streak_info(today=date(2026, 12, 11))
        self.assertEqual(fri_info.current_streak, 1)
        self.assertEqual(fri_info.longest_streak, 2)

        # Saturday Dec 12 -> current 2, longest 2; Sunday Dec 13 -> current 3, longest 3
        self.quest_service.complete_daily_quest(dq.id, now=datetime(2026, 12, 12, 9, 0, 0))
        self.quest_service.complete_daily_quest(dq.id, now=datetime(2026, 12, 13, 9, 0, 0))
        sun_info = restarted_streak.get_streak_info(today=date(2026, 12, 13))
        self.assertEqual(sun_info.current_streak, 3)
        self.assertEqual(sun_info.longest_streak, 3)


class TestStatisticsService(unittest.TestCase):
    """Tests for StatisticsService summaries, breakdowns, and recent activity."""

    def test_review_windows_and_subtask_only_day(self) -> None:
        service = self.quest_service
        daily = service.create_daily_quest("Read", "Reading", "Easy")
        for day in (17, 18, 24, 25, 31):
            service.complete_daily_quest(daily.id, now=datetime(2026, 12, day))
        q = service.create_quest("Study", "Education", "Hard", subtask_titles=["A", "B"])
        service.toggle_subtask(q.id, q.subtasks[0].id, now=datetime(2026, 12, 30))
        review = self.stats_service.get_statistics_summary(today="2026-12-31").review
        self.assertEqual(len(review.days), 28)
        self.assertEqual(review.days[0].day, date(2026, 12, 4))
        self.assertEqual(review.days[-2].quests, 0)
        self.assertTrue(review.days[-2].active)
        self.assertEqual(review.comparisons, [
            ("Active days", 3, 2), ("Quests finished", 2, 2), ("XP earned", 45, 20)
        ])

    def test_focus_priorities_and_exclusions(self) -> None:
        service = self.quest_service
        today = datetime(2026, 12, 15)

        def focus_id() -> str | None:
            focus = self.stats_service.get_statistics_summary(today=today).review.focus
            return focus.quest_id if focus else None

        service.create_quest("Later", "Education", "Easy", now=today, start_date="2026-12-16")
        self.assertIsNone(focus_id())
        open_quest = service.create_quest("Study", "Education", "Easy", now=today)
        daily = service.create_daily_quest("Read", "Reading", "Easy", now=today)
        due = service.create_quest("Submit", "Education", "Easy", now=today, deadline="2026-12-15")
        self.assertEqual(focus_id(), due.id)
        service.archive_quest(due.id)
        self.assertEqual(focus_id(), daily.id)
        service.complete_daily_quest(daily.id, now=today)
        self.assertEqual(focus_id(), open_quest.id)

    def test_normal_profiles_deadlines_and_open_age(self) -> None:
        service = self.quest_service
        created = datetime(2026, 12, 1)
        for day in (5, 6):
            quest = service.create_quest("Book", "Reading", "Medium", now=created,
                                         deadline="2026-12-05")
            service.complete_quest(quest.id, now=datetime(2026, 12, day))
        task = service.create_quest("Late", "Education", "Hard", now=created,
                                    deadline="2026-12-08")
        service.create_quest("New", "Education", "Hard", now=created, start_date="2026-12-08")
        archived = service.create_quest("Past", "Reading", "Hard", now=created)
        service.archive_quest(archived.id)
        extra = service.create_quest("No date", "Reading", "Easy", now=created)
        service.complete_quest(extra.id, now=created)
        review = self.stats_service.get_statistics_summary(today="2026-12-15").review
        self.assertEqual(review.focus.quest_id, task.id)
        self.assertEqual(review.strongest.name, "Reading")
        self.assertEqual(review.strongest.rate, 1)
        self.assertEqual(review.neglected.name, "Education")
        self.assertEqual(review.neglected.open_count, 2)
        self.assertEqual((review.neglected.overdue, review.neglected.stale), (1, 1))
        self.assertEqual(review.discipline.rate, 0.5)
        self.assertEqual([d.share for d in review.difficulties], [1/3, 2/3, 0])
        self.assertIn("1 overdue", review.hard_note)

    def test_habit_eligibility_rolling_cutoff_and_weekday_ties(self) -> None:
        service = self.quest_service
        first = datetime(2026, 11, 1)
        missed = service.create_daily_quest("Walk", "Health", "Easy", now=first)
        inactive = service.create_daily_quest("Paused", "Health", "Easy", now=first)
        service.deactivate_daily_quest(inactive.id)
        for when in (datetime(2026, 11, 17), datetime(2026, 11, 18), datetime(2026, 11, 25)):
            service.complete_daily_quest(missed.id, now=when)
        new = service.create_daily_quest("Read", "Reading", "Easy", now=datetime(2026, 12, 14))
        service.complete_daily_quest(new.id, now=datetime(2026, 12, 14))
        service.create_daily_quest("Today", "Health", "Easy", now=datetime(2026, 12, 15))
        review = self.stats_service.get_statistics_summary(today="2026-12-15").review
        self.assertEqual(review.best_habit.quest_id, new.id)
        self.assertEqual(review.best_habit.rate, 1)
        self.assertEqual(review.missed_habit.misses, 25)
        self.assertEqual(review.focus.quest_id, missed.id)
        self.assertEqual(review.rhythm, (0, 0, 1, 0, 2, 0, 0))
        self.assertEqual(review.peak, ("Wed",))
        self.assertEqual(review.quiet, ("Sat", "Sun", "Tue", "Thu", "Fri"))
        self.assertIsNone(review.strongest)
        self.assertIsNone(review.discipline.rate)
        self.assertTrue(all(p.rate is None and p.share is None for p in review.difficulties))

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.stats_service = StatisticsService(self.storage)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_empty_statistics_return_zeroes_without_errors(self) -> None:
        summary = self.stats_service.get_statistics_summary(today="2026-12-07")
        self.assertIsNone(summary.review.focus)
        self.assertIsNone(summary.review.best_habit)
        self.assertIsNone(summary.review.missed_habit)
        self.assertEqual(summary.review.strength, "Not enough data yet")
        self.assertEqual(summary.review.bottleneck, "Not enough data yet")
        self.assertFalse(summary.review.peak or summary.review.quiet)
        self.assertEqual(summary.level_progress.total_xp, 0)
        self.assertEqual(summary.level_progress.current_level, 1)
        self.assertEqual(summary.streak.current_streak, 0)
        self.assertEqual(summary.streak.longest_streak, 0)
        self.assertEqual(summary.active_normal_quests_count, 0)
        self.assertEqual(summary.active_daily_quests_count, 0)
        self.assertEqual(summary.completed_normal_quests, 0)
        self.assertEqual(summary.daily_completions_count, 0)
        self.assertEqual(summary.total_completions, 0)
        self.assertEqual(
            summary.completions_by_category,
            {category: 0 for category in QUEST_CATEGORIES},
        )
        self.assertEqual(
            summary.completions_by_difficulty,
            {difficulty: 0 for difficulty in DIFFICULTY_XP},
        )
        self.assertEqual(summary.recent_activity, [])

    def test_full_statistics_counts_breakdowns_and_recent_activity(self) -> None:
        # Active quests
        q_done = self.quest_service.create_quest(
            title="Write Unit Tests",
            category="Programming",
            difficulty="Hard",
            now=datetime(2026, 12, 6, 9, 0, 0),
        )
        self.quest_service.create_quest(
            title="Pending Normal Quest",
            category="Personal",
            difficulty="Easy",
            now=datetime(2026, 12, 6, 9, 30, 0),
        )

        dq1 = self.quest_service.create_daily_quest(
            title="Read Chapter",
            category="Reading",
            difficulty="Easy",
            now=datetime(2026, 12, 6, 8, 0, 0),
        )
        dq2 = self.quest_service.create_daily_quest(
            title="Workout",
            category="Health",
            difficulty="Medium",
            now=datetime(2026, 12, 6, 8, 0, 0),
        )

        # Day 1 (Dec 6): complete dq1 (Easy = 10 XP)
        self.quest_service.complete_daily_quest(
            dq1.id, now=datetime(2026, 12, 6, 10, 0, 0)
        )

        # Edit dq1 difficulty from Easy (10) -> Medium (25) before Day 2
        self.quest_service.edit_daily_quest(
            daily_quest_id=dq1.id,
            title="Read Two Chapters",
            category="Reading",
            difficulty="Medium",
        )

        # Day 2 (Dec 7): complete q_done (Hard = 50 XP), dq1 (Medium = 25 XP), dq2 (Medium = 25 XP)
        qh = self.quest_service.complete_quest(
            q_done.id, now=datetime(2026, 12, 7, 11, 0, 0)
        )
        self.quest_service.complete_daily_quest(
            dq1.id, now=datetime(2026, 12, 7, 13, 0, 0)
        )
        self.quest_service.complete_daily_quest(
            dq2.id, now=datetime(2026, 12, 7, 15, 0, 0)
        )

        # Hide qh from visible UI history & deactivate dq2 AFTER completing today
        self.quest_service.hide_history_record(qh.id)
        self.quest_service.deactivate_daily_quest(dq2.id)

        summary = self.stats_service.get_statistics_summary(
            today=date(2026, 12, 7),
            recent_limit=3,
        )

        # XP: 10 + 50 + 25 + 25 = 110 -> Level 2
        self.assertEqual(summary.level_progress.total_xp, 110)
        self.assertEqual(summary.level_progress.current_level, 2)

        # Streak: Dec 6 & Dec 7 -> 2 days
        self.assertEqual(summary.streak.current_streak, 2)
        self.assertEqual(summary.streak.longest_streak, 2)

        # Quest & completion counts
        self.assertEqual(summary.active_normal_quests_count, 1)
        self.assertEqual(summary.active_daily_quests_count, 1)  # dq1 active, dq2 deactivated
        self.assertEqual(summary.active_daily_completed_today, 1)  # dq1
        self.assertEqual(summary.daily_completions_today, 2)  # dq1 + dq2
        self.assertEqual(summary.completed_normal_quests, 1)
        self.assertEqual(summary.daily_completions_count, 3)
        self.assertEqual(summary.total_completions, 4)

        # Category breakdown: Programming=1, Reading=2, Health=1, others=0
        self.assertEqual(summary.completions_by_category["Programming"], 1)
        self.assertEqual(summary.completions_by_category["Reading"], 2)
        self.assertEqual(summary.completions_by_category["Health"], 1)
        self.assertEqual(summary.completions_by_category["Education"], 0)
        self.assertEqual(sum(summary.completions_by_category.values()), 4)

        # Historical difficulty breakdown: Easy=1 (Day 1 dq1), Medium=2 (Day 2 dq1 & dq2), Hard=1 (q_done)
        self.assertEqual(
            summary.completions_by_difficulty,
            {"Easy": 1, "Medium": 2, "Hard": 1},
        )

        # Recent activity: top 3 in reverse chronological order
        self.assertEqual(len(summary.recent_activity), 3)
        self.assertEqual(
            [item.completed_at for item in summary.recent_activity],
            [
                "2026-12-07T15:00:00",
                "2026-12-07T13:00:00",
                "2026-12-07T11:00:00",
            ],
        )
        self.assertEqual(
            [item.quest_type for item in summary.recent_activity],
            ["Daily", "Daily", "Normal"],
        )

        # Weekly activity (Dec 7, 2026 is a Monday -> 3 completions on MON, 0 others)
        self.assertEqual(len(summary.weekly_activity), 7)
        self.assertEqual(summary.weekly_activity[0].day_label, "MON")
        self.assertTrue(summary.weekly_activity[0].is_today)
        self.assertEqual(summary.weekly_activity[0].count, 3)
        self.assertAlmostEqual(summary.weekly_activity_avg, 3 / 7.0)

        # 6-week XP history (Dec 6 is prior ISO week W49 = 10 XP; Dec 7 is current W50 = 100 XP)
        self.assertEqual(len(summary.xp_history_6_weeks), 6)
        self.assertEqual(summary.xp_history_6_weeks[-1].xp, 100)
        self.assertTrue(summary.xp_history_6_weeks[-1].is_current_week)
        self.assertEqual(summary.xp_history_6_weeks[-2].xp, 10)
        self.assertEqual(summary.xp_history_peak, 100)

        # 7-day XP, 30-day completions, completion rate, and best streak label
        self.assertEqual(summary.xp_last_7_days, 110)
        self.assertEqual(summary.completions_last_30_days, 4)
        self.assertAlmostEqual(summary.completion_rate, 80.0)  # 4 done / (4 done + 1 active normal)
        self.assertEqual(summary.best_streak_label, "DEC 2026")


if __name__ == "__main__":
    unittest.main()
