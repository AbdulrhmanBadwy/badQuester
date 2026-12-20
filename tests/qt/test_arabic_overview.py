"""Standalone Arabic overview contracts using synthetic in-memory data only."""

from dataclasses import replace
from datetime import date, datetime, time, timedelta
from types import SimpleNamespace
import re
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QPushButton, QToolTip, QWidget

from src.models.quest import Quest, QuestHistoryRecord
from src.models.daily_quest import DailyQuest, DailyCompletionRecord
from src.models.achievement import ACHIEVEMENT_BY_ID, AchievementUnlockRecord
from src.services.progress_review import Discipline, Habit
from src.services.statistics_service import DashboardSnapshot, StatisticsService
from src.storage.json_manager import AppData
from src.ui_qt.components import NeoBadge, NeoButton, NeoEyebrow, NeoBarChart
from src.ui_qt.screens.dashboard import DashboardScreen, _SevenDayStrip
from src.ui_qt.screens.statistics import StatisticsScreen
from src.ui_qt.theme import ThemeManager
from src.ui_shared.i18n.ar import digits, label, quest_count
from src.ui_shared.i18n import overview_ar as ar
from tests.qt.harness import ensure_qapplication, pump_until


class TestArabicOverview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qapp = ensure_qapplication()

    def setUp(self):
        self.widgets = []
        self.today = date.today()
        self.now = datetime.combine(self.today, time(12))

    def tearDown(self):
        QToolTip.hideText()
        for widget in reversed(self.widgets):
            widget.close()
            widget.deleteLater()
        self.qapp.processEvents()

    def data(self, populated=True):
        data = AppData.create_default('سارة', now=self.now - timedelta(days=40))
        data.player.role_title = 'مخططة'
        if not populated:
            return data
        old = self.now - timedelta(days=20)
        data.quests = [Quest.create('مهمة متأخرة', 'Programming', 'Hard', now=old,
                                   deadline=(self.today - timedelta(days=2)).isoformat()),
                       Quest.create('مهمة اليوم', 'Reading', 'Medium', now=old,
                                   deadline=self.today.isoformat(), subtask_titles=['أ', 'ب'])]
        habit = DailyQuest.create('قراءة منتظمة', 'Reading', 'Easy', now=old)
        missed = DailyQuest.create('تمرين', 'Health', 'Medium', now=old)
        data.daily_quests = [habit, missed]
        for offset in (0, 1, 4, 14, 18):
            stamp = self.now - timedelta(days=offset)
            data.daily_completions.append(DailyCompletionRecord.create(habit, now=stamp))
            quest = Quest.create('إنجاز محفوظ', 'Education', 'Easy', now=old,
                                 deadline=(stamp.date() - timedelta(days=offset % 2)).isoformat())
            data.quest_history.append(QuestHistoryRecord.from_quest(quest, completed_at=stamp))
        return data

    def screen(self, kind, data, width=820, height=600):
        summary = StatisticsService.calculate_summary_from_data(data, today=self.today, recent_limit=5)
        snapshot = DashboardSnapshot(data.player, summary, tuple(data.quests), tuple(data.daily_quests),
                                     frozenset(r.daily_quest_id for r in data.daily_completions
                                               if r.completed_date == self.today.isoformat()))
        app = SimpleNamespace(
            current_screen_name=kind, mark_screen_clean=Mock(), navigate=Mock(), screens={},
            dashboard_snapshot=Mock(return_value=snapshot),
            statistics_service=SimpleNamespace(get_statistics_summary=Mock(return_value=summary)),
            complete_normal_quest_action=Mock(return_value=True),
            complete_daily_quest_action=Mock(return_value=True),
        )
        screen = DashboardScreen(app) if kind == 'dashboard' else StatisticsScreen(app)
        app.screens[kind] = screen
        self.widgets.append(screen)
        screen.resize(width, height)
        screen.refresh(viewport_width=width - 56)
        screen.show()
        self.assertTrue(pump_until(lambda: not screen.scroll._resize_timer.isActive()))
        self.qapp.processEvents()
        return screen, app, summary

    def strings(self, screen):
        result = []
        for widget in (screen, *screen.findChildren(QWidget)):
            if isinstance(widget, (QLabel, QPushButton, NeoButton)):
                result.append(widget.text())
            elif isinstance(widget, (NeoEyebrow, NeoBadge)):
                result.append(widget.text)
            for value in (widget.toolTip(), widget.accessibleName(), widget.accessibleDescription()):
                result.append(value)
            if isinstance(widget, NeoBarChart):
                result.extend(value for bar in widget.bars for value in (bar.label, bar.value_text))
        return '\n'.join(result)

    def test_empty_and_populated_pages_have_no_english_or_ascii_counts(self):
        for populated in (False, True):
            for kind in ('dashboard', 'statistics'):
                with self.subTest(populated=populated, kind=kind):
                    screen, _, _ = self.screen(kind, self.data(populated))
                    text = self.strings(screen)
                    self.assertRegex(text, '[\u0600-\u06ff]')
                    self.assertIsNone(re.search('[A-Za-z0-9]', text), text)
                    self.assertEqual(screen.layoutDirection(), Qt.LayoutDirection.RightToLeft)
                    if kind == 'dashboard':
                        screen._toggle_feed_mode()
                    else:
                        screen._toggle_timeline_mode()
                    self.assertIsNone(re.search('[A-Za-z0-9]', self.strings(screen)))
                    self.assertFalse(screen.grab().isNull())

    def test_summary_reuses_best_streak_endpoint_and_preserves_legacy_label(self):
        for populated in (False, True):
            with self.subTest(populated=populated):
                data = self.data(populated)
                endpoint = StatisticsService.calculate_best_streak_end(data)
                legacy_label = StatisticsService.calculate_best_streak_label(data)
                with patch.object(StatisticsService, 'calculate_best_streak_end',
                                  wraps=StatisticsService.calculate_best_streak_end) as scan:
                    summary = StatisticsService.calculate_summary_from_data(data, today=self.today)
                scan.assert_called_once_with(data)
                self.assertEqual(summary.best_streak_end, endpoint)
                self.assertEqual(summary.best_streak_label, legacy_label)

    def test_summary_grammar_and_structured_facts_ignore_english_sentences(self):
        review = StatisticsService.calculate_summary_from_data(self.data(), today=self.today).review
        poisoned = replace(review, strength='DO NOT DISPLAY', bottleneck='DO NOT DISPLAY', hard_note='DO NOT DISPLAY')
        self.assertEqual(ar.strength(review), ar.strength(poisoned))
        self.assertEqual(ar.bottleneck(review), ar.bottleneck(poisoned))
        self.assertEqual(ar.hard_note(review), ar.hard_note(poisoned))
        self.assertIn('متأخر', ar.bottleneck(poisoned))
        self.assertIn('صعبة', ar.hard_note(poisoned))
        self.assertEqual(ar.focus_reason(replace(review.focus, reason='DO NOT DISPLAY')), label('Overdue'))
        for n, expected in ((0, 'لا أيام'), (1, 'يوم واحد'), (2, 'يومان'), (3, '٣ أيام'),
                            (11, '١١ يومًا'), (100, '١٠٠ يوم')):
            self.assertEqual(ar.days(n), expected)
            self.assertNotRegex(quest_count(n), '[0-9]')

    def test_user_names_titles_and_rank_are_not_uppercased_or_translated(self):
        data = self.data()
        data.player.name = 'Alex 123'
        data.player.role_title = 'Research Lead 456'
        data.quests[0].title = 'Read iOS 789'
        data.quest_history[0].title = 'Ship iOS 234'
        data.daily_quests[0].title = 'Habit iOS 567'
        for kind in ('dashboard', 'statistics'):
            screen, _, _ = self.screen(kind, data)
            visible = self.strings(screen)
            self.assertIn('Read iOS 789', visible)
            self.assertNotIn('READ IOS', visible)
            if kind == 'dashboard':
                self.assertIn('Alex 123', visible)
                self.assertIn('Research Lead 456', visible)
                screen._toggle_feed_mode()
            else:
                screen._toggle_timeline_mode()
            self.assertIn('Ship iOS 234', self.strings(screen))

    def test_unlocked_achievement_titles_and_descriptions_are_arabic_on_both_pages(self):
        data = self.data()
        data.achievements = [AchievementUnlockRecord.create(ACHIEVEMENT_BY_ID['field_operative'], now=self.now)]
        for kind in ('dashboard', 'statistics'):
            screen, _, _ = self.screen(kind, data)
            visible = self.strings(screen)
            self.assertIn('عميل ميداني', visible)
            self.assertNotRegex(visible, '[A-Za-z0-9]')

    def test_focus_reason_variants_and_personal_habit_insights_use_facts(self):
        for days_left, age, key in ((-2, 20, 'overdue'), (0, 0, 'due_today'),
                                    (1, 0, 'due_tomorrow'), (None, 20, 'stale'),
                                    (None, 0, 'open')):
            data = self.data(False)
            deadline = (self.today + timedelta(days=days_left)).isoformat() if days_left is not None else None
            data.quests = [Quest.create('Read iOS 123', 'Reading', 'Easy',
                                       now=self.now - timedelta(days=age), deadline=deadline)]
            focus = StatisticsService.calculate_summary_from_data(data, today=self.today).review.focus
            self.assertEqual(focus.reason_key, key)
            self.assertNotRegex(ar.focus_reason(focus), '[A-Za-z0-9]')
        data = self.data(False)
        data.daily_quests = [DailyQuest.create('Alex 123', 'Reading', 'Easy', now=self.now - timedelta(days=4))]
        review = StatisticsService.calculate_summary_from_data(data, today=self.today).review
        self.assertEqual(review.focus.reason_key, 'daily')
        best = Habit('personal', 'Alex 123', 4, 4, True)
        missed = Habit('missed', 'Sam 456', 1, 4, True)
        review = replace(review, best_habit=best, missed_habit=missed, discipline=Discipline(0, 0, 0, 0))
        self.assertIn('Alex 123', ar.strength(review))
        self.assertIn('Sam 456', ar.bottleneck(review))
        self.assertIn('٤', ar.strength(review))
        self.assertIn('٣', ar.bottleneck(review))

    def test_dashboard_badge_actions_feed_and_right_to_left_strip(self):
        screen, app, _ = self.screen('dashboard', self.data())
        badges = screen.active_quest_cards[0].findChildren(NeoBadge)
        self.assertEqual(next(b.text for b in badges if b.variant == 'error_solid'), label('Overdue'))
        with patch('src.ui_qt.screens.dashboard.draw_text', wraps=__import__(
                'src.ui_qt.painting.text', fromlist=['draw_text']).draw_text) as draw:
            strip = screen.findChild(_SevenDayStrip)
            strip.grab()
        rects = [args[1] for args, _ in draw.call_args_list]
        self.assertEqual(len(rects), 7)
        self.assertGreater(rects[0].x(), rects[-1].x())
        self.assertTrue(all(strip.rect().contains(rect) for rect in rects))
        point = strip._cell_rect(0).center()
        event = QMouseEvent(QEvent.Type.MouseMove, QPointF(point), QPointF(strip.mapToGlobal(point)),
                            Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        with patch('src.ui_qt.screens.dashboard.QToolTip.showText') as tooltip:
            self.qapp.sendEvent(strip, event)
            self.assertTrue(tooltip.called)
            self.assertIn(strip._days[0][0], tooltip.call_args.args[1])
        screen._complete_normal('normal-id')
        app.complete_normal_quest_action.assert_called_once_with('normal-id')
        screen._complete_daily('daily-id')
        app.complete_daily_quest_action.assert_called_once_with('daily-id')

    def test_statistics_heatmap_native_grid_charts_hover_and_focus_return_context(self):
        data = self.data()
        screen, app, summary = self.screen('statistics', data, 1366, 1080)
        self.assertEqual(screen.kpi_values['TOTAL XP'], digits(summary.level_progress.total_xp))
        cells = screen.scroll.content.findChildren(QPushButton)
        self.assertEqual(len(cells), 28)
        self.assertTrue(cells[-1].isChecked())
        for cell, day in zip(cells, summary.review.days):
            self.assertEqual(cell.text(), digits(day.day.day))
            self.assertEqual(cell.accessibleName(), cell.toolTip())
            self.assertNotRegex(cell.accessibleName(), '[A-Za-z0-9]')
        grid = cells[0].parentWidget().layout().itemAt(2).layout()
        headers = [grid.itemAtPosition(0, col).widget() for col in range(7)]
        self.assertEqual(headers[0].text(), 'السبت')
        self.assertGreater(headers[0].x(), headers[-1].x())
        cells[0].click()
        self.assertEqual(screen.findChild(QLabel, 'dayDetail').text(), cells[0].accessibleName())
        screen.findChild(NeoButton, 'focusAction').click()
        app.navigate.assert_called_with('quest_details', quest_id=data.quests[0].id,
                                       quest_type='Normal', return_to='statistics')
        for chart in (screen.weekly_chart, screen.xp_chart):
            chart.grab()
            self.assertGreater(chart.last_bar_rects[0].x(), chart.last_bar_rects[-1].x())
            self.assertTrue(all(chart.rect().contains(rect) for rect in chart.last_bar_rects))
            with patch('src.ui_qt.components.bar_chart.QToolTip.showText') as tooltip:
                point = chart.last_bar_rects[0].center()
                event = QMouseEvent(QEvent.Type.MouseMove, QPointF(point),
                                    QPointF(chart.mapToGlobal(point)), Qt.MouseButton.NoButton,
                                    Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
                self.qapp.sendEvent(chart, event)
                self.assertTrue(tooltip.called)
                self.assertEqual(tooltip.call_args.args[1], f'{chart.bars[0].label}: {chart.bars[0].value_text}')
        weekly, xp = screen.weekly_chart, screen.xp_chart
        screen._toggle_timeline_mode()
        self.assertIs(screen.weekly_chart, weekly)
        self.assertIs(screen.xp_chart, xp)

    def test_empty_focus_creates_normal_quest_with_statistics_return(self):
        screen, app, _ = self.screen('statistics', self.data(False))
        screen.findChild(NeoButton, 'focusAction').click()
        app.navigate.assert_called_with('quest_form', mode='create', quest_type='Normal', return_to='statistics')

    def test_both_themes_responsive_without_horizontal_scroll(self):
        for theme in ('cream', 'paper'):
            ThemeManager.instance().apply(theme)
            for kind in ('dashboard', 'statistics'):
                screen, _, _ = self.screen(kind, self.data())
                # 540 approximates the content available inside an 820px shell.
                for width, height in ((540, 600), (820, 600), (1024, 768), (1366, 900), (1920, 1080)):
                    with self.subTest(theme=theme, kind=kind, width=width):
                        screen.resize(width, height)
                        self.assertTrue(pump_until(lambda: not screen.scroll._resize_timer.isActive()))
                        self.qapp.processEvents()
                        self.assertLessEqual(screen.scroll.content.minimumSizeHint().width(), screen.scroll.viewport().width())
                        self.assertEqual(screen.scroll.horizontalScrollBar().maximum(), 0)
                        self.assertFalse(screen.grab().isNull())


if __name__ == '__main__':
    unittest.main()
