"""Standalone widget contracts: synthetic projections only; no save files."""
from dataclasses import replace
from datetime import date, timedelta
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QTextEdit, QWidget

from src.services.timeline_service import TimelineEntry, TimelineService
from src.ui_qt.components import NeoButton
from src.ui_qt.components.calendar_grid import CalendarGrid
from src.ui_qt.components.gantt_chart import GanttChart
from src.ui_qt.components.timeline_dialogs import QuestPreview, QuickSchedule
from src.ui_qt.screens.timeline import TimelineScreen
from src.ui_qt.theme import ThemeManager
from src.ui_shared.i18n import timeline_ar as ar
from src.ui_shared.i18n.ar import digits, label
from src.ui_shared.tokens import INK, SUCCESS_GREEN
from tests.qt.harness import ensure_qapplication

DAY = timedelta(days=1)
SAT = date(2026, 12, 26)
LEFT = Qt.MouseButton.LeftButton


def entry(first=SAT + 2 * DAY, last=SAT + 4 * DAY, **changes):
    value = TimelineEntry("synthetic", "Normal", "مراجعة Qt 123 <نص>", "Reading", "Medium",
                          25, "وصف & محفوظ 456", first, last, None, 40, "Active")
    return replace(value, **changes)


class TestArabicTimeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qapp = ensure_qapplication()

    def setUp(self):
        self.widgets = []

    def tearDown(self):
        for widget in reversed(self.widgets):
            widget.close()
        self.qapp.processEvents()

    def show(self, widget, width=820):
        self.widgets.append(widget)
        widget.resize(width, widget.height())
        widget.show()
        self.qapp.processEvents()
        return widget

    def calendar(self, entries, weeks=1, width=820):
        return self.show(CalendarGrid(entries, SAT, SAT + (weeks * 7 - 1) * DAY, SAT, SAT), width)

    def chart(self, entries, width=820):
        return self.show(GanttChart(entries, SAT, SAT), width)

    def point(self, canvas, day, y):
        if isinstance(canvas, CalendarGrid):
            cell = canvas.cells[day]
            return QPoint(cell.center().x(), cell.top() + (y - canvas.HEADER) % canvas.row_height)
        left, end = canvas.column_bounds((day - SAT).days)
        return QPoint((left + end - 1) // 2, y)

    def drag(self, canvas, origin, target, expected, *, grabbed=None):
        results = []
        canvas.reschedule.connect(lambda e, dates: results.append((e, dates)))
        QTest.mousePress(canvas, LEFT, pos=origin)
        if grabbed is not None:
            self.assertIsNotNone(canvas.gesture)
            self.assertEqual(canvas.gesture.grabbed, grabbed)
        QTest.mouseMove(canvas, target)
        self.assertEqual(canvas.proposal, expected)
        self.assertTrue(canvas._preview_bars)
        for rect in canvas._preview_bars:
            self.assertGreater(rect.width(), 0)
            self.assertTrue(canvas.rect().contains(rect))
        self.assertTrue(canvas.rect().contains(canvas._badge))
        self.assertFalse(results)
        QTest.mouseRelease(canvas, LEFT, pos=target)
        self.assertEqual([dates for _, dates in results], [expected])
        self.assertIsNone(canvas.gesture)
        self.assertIsNone(canvas.proposal)

    def test_both_directions_saturday_friday_drag_and_edge_resizes(self) -> None:
        for make in (self.calendar, self.chart):
            for direction in (Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.RightToLeft):
                with self.subTest(canvas=make.__name__, direction=direction):
                    rtl = direction == Qt.LayoutDirection.RightToLeft
                    canvas = make([entry(SAT, SAT)])
                    canvas.setLayoutDirection(direction)
                    rect, span = canvas.bars[0]
                    friday = self.point(canvas, SAT + 6 * DAY, rect.center().y())
                    self.assertEqual(friday.x() < rect.center().x(), rtl)
                    self.drag(canvas, rect.center(), friday, (SAT + 6 * DAY, SAT + 6 * DAY), grabbed=SAT)
                    canvas = make([entry()])
                    canvas.setLayoutDirection(direction)
                    rect, span = canvas.bars[0]
                    y = rect.center().y()
                    start = QPoint(rect.right() - 2 if rtl else rect.left() + 2, y)
                    end = QPoint(rect.left() + 2 if rtl else rect.right() - 2, y)
                    self.drag(canvas, start, self.point(canvas, SAT, y), (SAT, SAT + 4 * DAY))
                    self.drag(canvas, end, self.point(canvas, SAT + 6 * DAY, y),
                              (SAT + 2 * DAY, SAT + 6 * DAY))

    def test_calendar_saturday_rightmost_exact_boundaries_and_headers(self):
        for width in (541, 820, 1024, 1920):
            grid = self.calendar([], weeks=6, width=width)
            self.assertEqual(grid.layoutDirection(), Qt.LayoutDirection.RightToLeft)
            self.assertEqual(ar.WEEKDAYS[SAT.weekday()], "السبت")
            self.assertEqual(ar.WEEKDAYS[(SAT + 6 * DAY).weekday()], "الجمعة")
            for row in range(6):
                cells = [grid.cells[SAT + (row * 7 + i) * DAY] for i in range(7)]
                self.assertGreater(cells[0].left(), cells[6].left())
                self.assertEqual(sum(cell.width() for cell in cells), width - 8)
                for i, cell in enumerate(cells):
                    day = SAT + (row * 7 + i) * DAY
                    self.assertGreater(cell.width(), 0)
                    for point in (cell.topLeft(), cell.topRight(), cell.bottomLeft(), cell.bottomRight()):
                        self.assertEqual(grid.day_at(point), day)
                    if i < 6:
                        self.assertEqual(cells[i + 1].right() + 1, cell.left())
            self.assertIsNone(grid.day_at(QPoint(1, grid.HEADER)))
            self.assertFalse(grid.grab().isNull())

    def test_gantt_right_label_exact_columns_and_hit_testing(self):
        for width in (541, 820, 1024, 1920):
            chart = self.chart([entry(SAT, SAT + 14 * DAY)], width)
            total = 0
            for i in range(15):
                x, end = chart.column_bounds(i)
                self.assertEqual(chart.x_for(i), end)
                self.assertEqual(chart.x_for(i + 1), x)
                total += end - x
                for px in (x, end - 1):
                    self.assertEqual(chart.day_at(QPoint(px, chart.HEADER)), SAT + i * DAY)
                rect = chart.bar_rect(0, SAT + i * DAY, SAT + i * DAY)
                self.assertEqual((rect.left(), rect.right() + 1), (x, end))
                if i:
                    self.assertEqual(end, chart.column_bounds(i - 1)[0])
            self.assertEqual(total, width - chart.label_width - 6)
            self.assertIsNone(chart.day_at(QPoint(chart.column_bounds(0)[1], chart.HEADER)))
            self.assertIsNone(chart.day_at(QPoint(1, chart.HEADER)))
            self.assertFalse(chart.grab().isNull())

    def test_calendar_header_paint_bounds_match_hit_cells(self):
        import src.ui_qt.components.calendar_grid as module
        grid = self.calendar([], width=821)
        with patch.object(module, "caption", wraps=module.caption) as captions:
            grid.grab()
        headers = {args[2]: args[1] for args, _ in captions.call_args_list if args[2] in ar.WEEKDAYS}
        self.assertEqual(len(headers), 7)
        for i in range(7):
            day = SAT + i * DAY
            header = headers[ar.WEEKDAYS[day.weekday()]]
            cell = grid.cells[day]
            self.assertEqual((header.left(), header.right()), (cell.left(), cell.right()))

    def test_calendar_day_open_overflow_and_empty_cell_schedule(self):
        values = [replace(entry(SAT, SAT), source_id=str(i)) for i in range(5)]
        grid = self.calendar(values, weeks=6)
        opened, scheduled = [], []
        grid.day_opened.connect(opened.append)
        grid.schedule.connect(scheduled.append)
        cell = grid.cells[SAT]
        self.assertEqual(grid.overflow[SAT], 2)
        QTest.mouseClick(grid, LEFT, pos=cell.topRight() + QPoint(-8, 10))
        QTest.mouseClick(grid, LEFT, pos=cell.bottomRight() + QPoint(-8, -10))
        self.assertEqual(opened, [SAT, SAT])
        QTest.mouseDClick(grid, LEFT, pos=grid.cells[SAT + DAY].center())
        self.assertEqual(scheduled, [SAT + DAY])

    def test_calendar_move_wraps_week_and_year_with_feedback(self):
        value = entry(SAT + 4 * DAY, SAT + 5 * DAY)
        grid = self.calendar([value], weeks=3)
        rect, _ = grid.bars[0]
        origin = self.point(grid, value.first, rect.center().y())
        target = self.point(grid, SAT + 7 * DAY, rect.center().y())
        self.drag(grid, origin, target, (SAT + 7 * DAY, SAT + 8 * DAY))

    def test_two_day_bar_explicit_grab_preserves_day_offset(self):
        value = entry(SAT + 2 * DAY, SAT + 3 * DAY)
        for factory in (self.calendar, self.chart):
            for width in (820, 821):
                for offset in (0, 1):
                    with self.subTest(canvas=factory.__name__, width=width, offset=offset):
                        canvas = factory([value], width=width)
                        rect, span = canvas.bars[0]
                        grabbed = value.first + offset * DAY
                        origin = self.point(canvas, grabbed, rect.center().y())
                        target = self.point(canvas, SAT, rect.center().y())
                        self.assertEqual(canvas.day_at(origin), grabbed)
                        self.assertEqual(canvas.operation(origin, rect, span), "move")
                        self.drag(canvas, origin, target,
                                  (SAT - offset * DAY, SAT + (1 - offset) * DAY), grabbed=grabbed)

    def test_physical_right_resizes_start_and_left_resizes_end(self):
        for factory in (self.calendar, self.chart):
            for mode, edge, day, expected in (
                ("left", "right", SAT + DAY, (SAT + DAY, SAT + 4 * DAY)),
                ("right", "left", SAT + 6 * DAY, (SAT + 2 * DAY, SAT + 6 * DAY)),
            ):
                canvas = factory([entry()])
                rect, span = canvas.bars[0]
                origin = QPoint(rect.right() - 2 if edge == "right" else rect.left() + 2, rect.center().y())
                self.assertEqual(canvas.operation(origin, rect, span), mode)
                self.drag(canvas, origin, self.point(canvas, day, origin.y()), expected)

    def test_clipped_handles_swap_and_move_preserves_hidden_dates(self):
        for factory, end in ((self.calendar, SAT + 6 * DAY), (self.chart, SAT + 14 * DAY)):
            for value, right_mode, left_mode in (
                (entry(SAT - 3 * DAY, end - DAY), "move", "right"),
                (entry(SAT + DAY, end + 3 * DAY), "left", "move"),
                (entry(SAT - 3 * DAY, end + 3 * DAY), "move", "move"),
            ):
                canvas = factory([value])
                rect, span = canvas.bars[0]
                self.assertEqual(canvas.operation(QPoint(rect.right(), rect.center().y()), rect, span), right_mode)
                self.assertEqual(canvas.operation(QPoint(rect.left(), rect.center().y()), rect, span), left_mode)
            rect, _ = canvas.bars[0]
            origin = rect.center()
            grabbed = canvas.day_at(origin)
            self.drag(canvas, origin, self.point(canvas, grabbed + DAY, origin.y()), value.shifted(1))

    def test_gantt_move_crosses_year_and_feedback_outside_is_empty(self):
        value = entry(SAT + 4 * DAY, SAT + 6 * DAY)
        chart = self.chart([value])
        origin = chart.bars[0][0].center()
        self.drag(chart, origin, self.point(chart, SAT + 8 * DAY, origin.y()), value.shifted(3))
        QTest.mousePress(chart, LEFT, pos=origin)
        self.assertEqual(chart.feedback(SAT + 20 * DAY, SAT + 21 * DAY), [])
        QTest.keyClick(chart, Qt.Key.Key_Escape)

    def test_calendar_resize_across_week_and_clamp(self):
        value = entry(SAT + 4 * DAY, SAT + 5 * DAY)
        grid = self.calendar([value], weeks=3)
        rect, _ = grid.bars[0]
        origin = QPoint(rect.left() + 2, rect.center().y())
        QTest.mousePress(grid, LEFT, pos=origin)
        target = self.point(grid, SAT + 8 * DAY, origin.y())
        QTest.mouseMove(grid, target)
        self.assertEqual(grid.proposal, (value.start, SAT + 8 * DAY))
        self.assertEqual(len(grid._preview_bars), 2)
        QTest.keyClick(grid, Qt.Key.Key_Escape)
        self.drag(grid, origin, self.point(grid, SAT + DAY, origin.y()), (value.start, value.start))

    def test_cancel_and_completed_click_preview_do_not_reschedule(self):
        for factory in (self.calendar, self.chart):
            canvas = factory([entry()])
            rect, _ = canvas.bars[0]
            results = []
            canvas.reschedule.connect(lambda *args: results.append(args))
            for reason in ("escape", "outside", "lost"):
                origin = rect.center()
                QTest.mousePress(canvas, LEFT, pos=origin)
                QTest.mouseMove(canvas, origin + QPoint(-40, 0))
                self.assertIsNotNone(canvas.proposal)
                if reason == "escape":
                    QTest.keyClick(canvas, Qt.Key.Key_Escape)
                elif reason == "lost":
                    self.qapp.sendEvent(canvas, QEvent(QEvent.Type.UngrabMouse))
                target = QPoint(0, 0) if reason == "outside" else origin + QPoint(-40, 0)
                QTest.mouseRelease(canvas, LEFT, pos=target)
                self.assertIsNone(canvas.proposal)
            self.assertFalse(results)
            value = entry(completed=SAT + 3 * DAY, status="Completed", progress=100)
            canvas = factory([value])
            rect, span = canvas.bars[0]
            self.assertEqual(canvas.operation(rect.topRight(), rect, span), "preview")
            previews = []
            canvas.preview.connect(previews.append)
            QTest.mouseClick(canvas, LEFT, pos=rect.center())
            self.assertEqual(previews, [value])

    def test_gantt_progress_paints_from_right_and_completion_marker_is_in_day(self):
        for theme in ("light", "dark"):
            ThemeManager.instance().apply(theme)
            chart = self.chart([entry(SAT, SAT + 9 * DAY, progress=40)])
            rect, _ = chart.bars[0]
            image = chart.grab().toImage()
            ratio = image.devicePixelRatio()
            def pixel(x, y):
                return image.pixelColor(int(x * ratio), int(y * ratio))
            self.assertEqual(pixel(rect.right() - 10, rect.top() + 3), QColor("#22C55E" if theme == "dark" else SUCCESS_GREEN))
            self.assertNotEqual(pixel(rect.left() + 10, rect.top() + 3), QColor("#22C55E" if theme == "dark" else SUCCESS_GREEN))
            chart = self.chart([entry(SAT, SAT + 9 * DAY, completed=SAT + 3 * DAY, status="Completed", progress=100)])
            image = chart.grab().toImage()
            x, end = chart.column_bounds(3)
            y = chart.bars[0][0].bottom() - 5  # completion stripe, above the border and shadow
            self.assertEqual(image.pixelColor(int((x + 4) * ratio), int(y * ratio)), QColor(INK))
            marker = self.chart([entry(SAT - 5 * DAY, SAT - 3 * DAY, completed=SAT + DAY, status="Completed", progress=100)])
            self.assertTrue(marker.bars[0][1].marker)
            self.assertEqual(marker.day_at(marker.bars[0][0].center()), SAT + DAY)

    def test_quick_schedule_stores_keys_ascii_dates_and_preserves_content(self):
        host = self.show(QWidget())
        host.resize(820, 600)
        service = Mock()
        service.create_quest.return_value = object()
        dialog = QuickSchedule(host, service, SAT, "Reading")
        dialog.open()
        self.qapp.processEvents()
        self.assertEqual(dialog.category.currentData(), "Reading")
        self.assertEqual(dialog.category.currentText(), label("Reading"))
        dialog.difficulty.setCurrentIndex(dialog.difficulty.findData("Hard"))
        self.assertEqual(dialog.reward.text, ar.xp(50))
        self.assertEqual(dialog.start.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        title = "عنوان 123 & <Qt>"
        dialog.title.setText(title)
        dialog.start.setText("٢٠٢٦-١٢-٢٦")
        dialog.deadline.setText("۲۰۲۷-۰۱-۰۲")
        with patch("src.ui_qt.components.timeline_dialogs.play_ui_sound"):
            dialog.save()
        service.create_quest.assert_called_once_with(title, "Reading", "Hard", start_date="2026-12-26", deadline="2027-01-02")

    def test_quick_schedule_arabic_presets_and_safe_errors(self):
        from src.services import QuestServiceError
        host = self.show(QWidget())
        service = Mock()
        dialog = QuickSchedule(host, service, SAT, None)
        dialog.open()
        self.qapp.processEvents()
        with patch("src.ui_qt.components.timeline_dialogs.play_ui_sound"):
            dialog.save()
            self.assertEqual(dialog.error.text(), ar.text("title_required"))
            service.create_quest.assert_not_called()
            dialog.start.setText("٢٠٢٨-٠٢-٢٦")
            presets = {b.accessibleName(): b for b in dialog.findChildren(NeoButton)}
            presets[f"{ar.text('deadline')} {ar.text('+3D')}"].click()
            self.assertEqual(dialog.deadline.text(), "2028-02-29")
            dialog.title.setText("لا تغيّر 123")
            service.create_quest.side_effect = QuestServiceError("private path C:/secret date")
            dialog.save()
            self.assertNotIn("secret", dialog.error.text())
            self.assertFalse(any("a" <= char.lower() <= "z" for char in dialog.error.text()))
            self.assertTrue(dialog.submit.isEnabled())
            self.assertEqual(dialog.title.text(), "لا تغيّر 123")
        dialog.reject()

    def test_dialog_bounds_and_preview_user_content_at_supported_sizes(self):
        host = self.show(QWidget())
        for theme in ("light", "dark"):
            ThemeManager.instance().apply(theme)
            for size in ((820, 600), (1024, 720), (1920, 1080)):
                host.resize(*size)
                for preview in (False, True):
                    dialog = QuestPreview(host, entry()) if preview else QuickSchedule(host, Mock(), SAT, None)
                    dialog.open()
                    self.qapp.processEvents()
                    self.assertEqual(dialog.layoutDirection(), Qt.LayoutDirection.RightToLeft)
                    self.assertTrue(dialog.rect().contains(dialog.card.geometry()), (theme, size, preview, dialog.card.geometry()))
                    for button in dialog.findChildren(NeoButton):
                        self.assertTrue(dialog.card.rect().contains(button.geometry()))
                    if preview:
                        summary = dialog.findChild(QTextEdit).toPlainText()
                        self.assertIn(entry().title, summary)
                        self.assertIn(entry().description, summary)
                    dialog.reject()
                    self.qapp.processEvents()

    def test_screen_views_and_day_copy_with_in_memory_service(self):
        value = entry()
        projected = SimpleNamespace(id=value.source_id, title=value.title, category=value.category,
                                    difficulty=value.difficulty, description=value.description,
                                    start_date=str(value.start), deadline=str(value.deadline), xp_reward=value.xp,
                                    subtasks=[])
        service = Mock()
        service.get_state_token.return_value = "memory-only"
        service.get_active_quests.return_value = [projected]
        service.get_quest_history.return_value = []
        app = SimpleNamespace(quest_service=service, current_screen_name="timeline", mark_screen_clean=Mock())
        host = self.show(QWidget())
        screen = TimelineScreen(app, host)
        self.widgets.append(screen)
        for theme in ("light", "dark"):
            ThemeManager.instance().apply(theme)
            for size in ((580, 600), (820, 600), (1920, 1080)):
                host.resize(*size)
                screen.resize(*size)
                screen.show()
                for view in screen.VIEWS:
                    screen.select(view, SAT + 2 * DAY)
                    self.qapp.processEvents()
                    self.assertEqual(screen.count, 1)
                    self.assertEqual(screen.scroll.horizontalScrollBar().maximum(), 0, (view, theme, size))
                    buttons = screen.findChildren(NeoButton)
                    self.assertIn(ar.text("schedule"), [b.text() for b in buttons])
                    if view == "Day":
                        labels = [w.text() for w in screen.findChildren(QLabel)]
                        self.assertIn(value.title, labels)
                        self.assertTrue(any(ar.progress(0) in s for s in labels))


if __name__ == "__main__":
    unittest.main()
