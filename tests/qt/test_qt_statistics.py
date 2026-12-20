"""Phase 3 tests: PySide6 StatisticsScreen KPIs, NeoBarChart pixel probes, and timeline toggle."""

from __future__ import annotations

from datetime import datetime, timedelta
import unittest

from src.ui_shared.charts import build_weekly_activity_bars, build_xp_history_bars
from src.ui_shared.tokens import CREAM_BG, INK, PAPER_BG
from src.ui_shared.formatting import format_xp
from src.ui_shared.i18n.ar import SHELL, digits, number
from src.ui_shared.i18n.overview_ar import days, template, text
from src.ui_shared.i18n.quests_ar import text as quest_text
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from PySide6.QtWidgets import QLabel, QPushButton
    from src.ui_qt.components import NeoButton
    from src.ui_qt.screens import StatisticsScreen


class TestQtStatisticsScreen(QtAppTestCase):
    """Verifies Statistics KPIs, bar chart specs & border pixels, and in-place timeline toggle."""

    def test_calendar_selection_and_focus_navigation(self) -> None:
        daily = self.quest_service.create_daily_quest("Read", "Reading", "Easy")
        self.app.show()
        self.app.navigate("statistics")
        self.qapp.processEvents()
        screen = self.app.screens["statistics"]
        cells = screen.scroll.content.findChildren(QPushButton)
        self.assertEqual(len(cells), 28)
        self.assertTrue(cells[-1].isChecked())
        cells[0].click()
        self.assertFalse(cells[-1].isChecked())
        self.assertEqual(screen.findChild(QLabel, "dayDetail").text(), cells[0].accessibleName())
        screen.findChild(NeoButton, "focusAction").click()
        self.assertEqual(self.app.current_screen_name, "quest_details")
        self.assertEqual(self.app.screens["quest_details"].quest_id, daily.id)
        details = self.app.screens["quest_details"]
        next(b for b in details.findChildren(NeoButton) if b.text() == quest_text("<- BACK TO STATISTICS")).click()
        self.assertEqual(self.app.current_screen_name, "statistics")

    def test_new_quest_returns_to_statistics_on_cancel_and_save(self) -> None:
        self.app.show()
        self.app.navigate("statistics")
        screen = self.app.screens["statistics"]
        screen.findChild(NeoButton, "focusAction").click()
        self.assertEqual(self.app.current_screen_name, "quest_form")
        form = self.app.screens["quest_form"]
        next(b for b in form.findChildren(NeoButton) if b.text() == quest_text("<- BACK TO STATISTICS")).click()
        self.assertEqual(self.app.current_screen_name, "statistics")

        screen.findChild(NeoButton, "focusAction").click()
        form.title_edit.setText("Read chapter one")
        form._handle_save()
        self.assertEqual(self.app.current_screen_name, "statistics")
        self.assertEqual(screen._last_summary.review.focus.title, "Read chapter one")

    def test_dashboard_fits_both_themes_and_aligns_saturday_first(self) -> None:
        then = datetime.now() - timedelta(days=12)
        self.quest_service.create_daily_quest("A long daily habit " * 5, "Reading", "Easy", now=then)
        self.quest_service.create_quest("An unfinished project " * 5, "Programming", "Hard", now=then)
        self.app.show()
        self.app.navigate("statistics")
        screen = self.app.screens["statistics"]
        for theme in ("paper", "cream"):
            self.app.apply_theme_preference(theme)
            for width in (820, 866, 1024, 1025, 1026, 1027, 1066, 1280, 1285, 1286, 1287, 1366, 1920):
                self.app.resize(width, 600 if width < 1024 else 1080)
                self.assertTrue(pump_until(lambda: not screen.scroll._resize_timer.isActive()))
                self.qapp.processEvents()
                content = screen.scroll.content
                viewport = screen.scroll.viewport().width()
                with self.subTest(theme=theme, width=width):
                    if width == 820:
                        bg = screen.scroll.viewport().grab().toImage().pixelColor(2, 2)
                        self.assertEqual(bg.name().upper(), PAPER_BG if theme == "paper" else CREAM_BG)
                    self.assertLessEqual(content.minimumSizeHint().width(), viewport)
                    self.assertLessEqual(content.width(), viewport)
                    self.assertEqual(screen.scroll.horizontalScrollBar().maximum(), 0)
                    cells = content.findChildren(QPushButton)
                    self.assertEqual(len(cells), 28)
                    days = screen._last_summary.review.days
                    for point, cell in zip(days, cells):
                        grid = cell.parentWidget().layout().itemAt(2).layout()
                        self.assertEqual(grid.getItemPosition(grid.indexOf(cell))[1],
                                         (point.day.weekday() + 2) % 7)

    def test_shell_status_kpis_charts_and_timeline_toggle(self) -> None:
        q = self.quest_service.create_quest(
            title="Implement Stitch Theme",
            category="Programming",
            difficulty="Hard",
            now=datetime(2026, 12, 7, 10, 0, 0),
        )
        self.quest_service.complete_quest(q.id, now=datetime.now())
        self.quest_service.update_player_name("Alex Mercer")

        self.app.show()
        self.app.navigate("statistics")
        self.qapp.processEvents()

        # Shell status parity with test_shell_status_and_statistics_screen_reflect_live_progress
        self.assertEqual(self.app.chip_name_label.text(), "Alex Mercer")
        self.assertEqual(self.app.avatar_label.text(), "AM")
        self.assertEqual(self.app.sidebar.xp_label.text(), format_xp(50))
        self.assertEqual(self.app.sidebar.pct_label.text(), f"{digits(50)}٪")
        self.assertEqual(self.app.sidebar.streak_label.text(), SHELL['streak'].format(days=number(1)))

        stats_screen: StatisticsScreen = self.app.screens["statistics"]  # type: ignore[assignment]
        summary = self.stats_service.get_statistics_summary(recent_limit=5)

        self.assertEqual(stats_screen.kpi_values["TOTAL XP"], digits(50))
        self.assertEqual(stats_screen.kpi_values["LEVEL"], template('level', 1))
        self.assertEqual(stats_screen.kpi_values["COMPLETED"], digits(1))
        self.assertEqual(stats_screen.kpi_values["STREAK"], days(1))
        self.assertEqual(stats_screen.kpi_values["BEST STREAK"], days(1))

        assert stats_screen.weekly_chart is not None
        assert stats_screen.xp_chart is not None
        self.assertEqual(stats_screen.weekly_chart.bars, build_weekly_activity_bars(summary))
        self.assertEqual(stats_screen.xp_chart.bars, build_xp_history_bars(summary))

        # Pixel probe on NeoBarChart: bar border pixel is crisp INK (#0A0A0A)
        chart_img = stats_screen.weekly_chart.grab().toImage()
        self.assertEqual(len(stats_screen.weekly_chart.last_bar_rects), 7)
        first_bar = stats_screen.weekly_chart.last_bar_rects[0]
        self.assertGreater(first_bar.x(), stats_screen.weekly_chart.last_bar_rects[-1].x())
        self.assertEqual(
            chart_img.pixelColor(first_bar.x(), first_bar.y()).name().upper(),
            INK,
        )

        # Toggling timeline mode re-renders ONLY the timeline card (charts stay identical instances)
        weekly_ref = stats_screen.weekly_chart
        xp_ref = stats_screen.xp_chart
        self.assertEqual(stats_screen.timeline_mode, "achievements")
        stats_screen._toggle_timeline_mode()
        self.qapp.processEvents()
        self.assertEqual(stats_screen.timeline_mode, "quests")
        self.assertIs(stats_screen.weekly_chart, weekly_ref)
        self.assertIs(stats_screen.xp_chart, xp_ref)

        # Exercise the actual debounced viewport signal at each breakpoint.
        for width, expected_mode in ((1366, (6, 2)), (1066, (3, 2)), (866, (2, 1))):
            self.app.resize(width, 800)
            self.assertTrue(pump_until(lambda: not stats_screen.scroll._resize_timer.isActive()))
            self.assertEqual(stats_screen._layout_mode, expected_mode)


if __name__ == "__main__":
    unittest.main()
