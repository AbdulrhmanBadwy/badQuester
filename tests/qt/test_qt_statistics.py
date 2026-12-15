"""Phase 3 tests: PySide6 StatisticsScreen KPIs, NeoBarChart pixel probes, and timeline toggle."""

from __future__ import annotations

from datetime import datetime
import unittest

from src.ui_shared.charts import build_weekly_activity_bars, build_xp_history_bars
from src.ui_shared.tokens import INK
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from src.ui_qt.screens import StatisticsScreen


class TestQtStatisticsScreen(QtAppTestCase):
    """Verifies Statistics KPIs, bar chart specs & border pixels, and in-place timeline toggle."""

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
        self.assertEqual(self.app.sidebar.xp_label.text(), "50 XP")
        self.assertEqual(self.app.sidebar.pct_label.text(), "50%")
        self.assertEqual(self.app.sidebar.streak_label.text(), "1D STREAK")

        stats_screen: StatisticsScreen = self.app.screens["statistics"]  # type: ignore[assignment]
        summary = self.stats_service.get_statistics_summary(recent_limit=5)

        self.assertEqual(stats_screen.kpi_values["TOTAL XP"], "50")
        self.assertEqual(stats_screen.kpi_values["LEVEL"], "LVL 1")
        self.assertEqual(stats_screen.kpi_values["COMPLETED"], "1")
        self.assertEqual(stats_screen.kpi_values["STREAK"], "1D")
        self.assertEqual(stats_screen.kpi_values["BEST STREAK"], "1D")

        assert stats_screen.weekly_chart is not None
        assert stats_screen.xp_chart is not None
        self.assertEqual(stats_screen.weekly_chart.bars, build_weekly_activity_bars(summary))
        self.assertEqual(stats_screen.xp_chart.bars, build_xp_history_bars(summary))

        # Pixel probe on NeoBarChart: bar border pixel is crisp INK (#0A0A0A)
        chart_img = stats_screen.weekly_chart.grab().toImage()
        self.assertEqual(len(stats_screen.weekly_chart.last_bar_rects), 7)
        first_bar = stats_screen.weekly_chart.last_bar_rects[0]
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
