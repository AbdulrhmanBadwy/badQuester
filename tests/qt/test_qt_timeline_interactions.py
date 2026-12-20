"""Exercise native mouse delivery and verify persisted results across routes."""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import patch

from src.services import QuestService
from src.storage import JsonManager
from src.ui_shared.formatting import format_editorial_date
from src.ui_shared.i18n import timeline_ar as ar
from src.ui_shared.i18n.ar import digits, label
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase

if HAS_PYSIDE6:
    from PySide6.QtCore import QEvent, QPoint, Qt
    from PySide6.QtGui import QColor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QLabel
    from src.ui_qt.components import NeoBadge
    from src.ui_qt.components.calendar_grid import ScheduleCanvas
    from src.ui_shared.tokens import INK, PRIMARY_YELLOW

    LEFT = Qt.MouseButton.LeftButton

MON = date(2026, 12, 28)
DAY = timedelta(days=1)


class TestScheduleGestures(QtAppTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.app.show()
        self.app.navigate("timeline")
        self.s = self.app.screens["timeline"]
        self.qapp.processEvents()

    def seed(self, view: str = "Month", first: date | None = MON, last: date | None = MON + DAY,
             selected: date = MON) -> None:
        self.q = self.quest_service.create_quest(
            "Publish", "Reading", "Medium",
            start_date=str(first) if first else None, deadline=str(last) if last else None,
        )
        self.app.refresh_shell_status()
        self.s.select(view, selected)
        self.qapp.processEvents()

    def drag(self, canvas: ScheduleCanvas, start: QPoint, end: QPoint,
             expected: tuple[date | None, date | None], *, grabbed: date | None = None) -> None:
        with patch.object(self.storage, "save", wraps=self.storage.save) as save:
            QTest.mousePress(canvas, LEFT, pos=start)
            if grabbed is not None:
                self.assertIsNotNone(canvas.gesture)
                self.assertEqual(canvas.gesture.grabbed, grabbed)
            QTest.mouseMove(canvas, end)
            self.assertEqual(canvas.proposal, expected)
            self.assertTrue(canvas.feedback(expected[0] or expected[1], expected[1] or expected[0]))
            save.assert_not_called()
            QTest.mouseRelease(canvas, LEFT, pos=end)
            save.assert_called_once()
        self.qapp.processEvents()
        q = self.quest_service.get_quest(self.q.id)
        self.assertEqual((q.start_date, q.deadline), tuple(str(d) if d else None for d in expected))

    def gantt(self, mode: str, delta: int, first: date, last: date) -> None:
        c = self.s.chart
        box, span = c.bars[0]
        x = {"left": box.right() - 2, "right": box.left() + 2, "move": box.center().x()}[mode]
        start = QPoint(x, box.center().y())
        self.assertEqual(c.operation(start, box, span), mode)
        QTest.mouseMove(c, start)
        cursor = Qt.CursorShape.OpenHandCursor if mode == "move" else Qt.CursorShape.SizeHorCursor
        self.assertEqual(c.cursor().shape(), cursor)
        grabbed = c.day_at(start)
        left, end = c.column_bounds((grabbed - c.first).days + delta)
        self.drag(c, start, QPoint((left + end - 1) // 2, start.y()), (first, last))

    def test_calendar_drag_after_settings_theme_switch(self) -> None:
        self.seed()
        self.app.navigate("settings")
        QTest.mouseClick(self.app.screens["settings"].theme_cards["dark"], LEFT)
        self.app.navigate("timeline")
        self.qapp.processEvents()
        self.assertEqual(self.app.theme_manager.mode, "dark")
        grid = self.s.grid
        start = QPoint(grid.cells[MON].center().x(), grid.bars[0][0].center().y())
        self.drag(grid, start, grid.cells[MON + DAY].center(), (MON + DAY, MON + 2 * DAY))

    def test_gantt_drag_after_external_theme_switch(self) -> None:
        self.seed("Gantt")
        external = QuestService(JsonManager(self.data_path))
        external.update_preferences(theme_preference="dark")
        self.app._on_external_data_changed()
        self.qapp.processEvents()
        self.assertEqual(self.app.theme_manager.mode, "dark")
        self.gantt("move", 1, MON + DAY, MON + 2 * DAY)

    def test_month_crosses_year_and_week_continuation_moves_whole_span(self) -> None:
        self.seed()
        grid = self.s.grid
        start = QPoint(grid.cells[MON].center().x(), grid.bars[0][0].center().y())
        self.drag(grid, start, grid.cells[MON + 3 * DAY].center(),
                  (MON + 3 * DAY, MON + 4 * DAY))
        grid = self.s.grid
        start = QPoint(grid.cells[MON + 3 * DAY].center().x(), grid.bars[0][0].center().y())
        self.drag(grid, start, grid.cells[MON + 4 * DAY].center(),
                  (MON + 4 * DAY, MON + 5 * DAY))
        self.assertEqual(self.app.toast.text, f"{ar.text('moved')}\nPublish\n"
                         f"{ar.date_text(MON + 4 * DAY, year=False)} – {ar.date_text(MON + 5 * DAY)} · {ar.duration(2)}")
        self.s.select("Week", MON)
        self.assertEqual(self.s.visible_range, (MON - 2 * DAY, MON + 4 * DAY))
        self.assertTrue(self.s.grid.lanes[0][1].continues_right)
        self.s.step(1)
        self.assertEqual(self.s.visible_range, (MON + 5 * DAY, MON + 11 * DAY))
        self.qapp.processEvents()
        grid = self.s.grid
        self.assertTrue(grid.bars[0][1].continues_left)
        # The visible continuation is the second day, so it lands on the drop date.
        self.drag(grid, grid.bars[0][0].center(), grid.cells[MON + 9 * DAY].center(),
                  (MON + 8 * DAY, MON + 9 * DAY))

    def test_middle_day_stays_under_pointer_in_all_views(self) -> None:
        self.seed(first=MON, last=MON + 2 * DAY)
        for i, view in enumerate(("Month", "Week", "Gantt")):
            self.s.select(view, MON)
            self.qapp.processEvents()
            canvas = self.s.chart if view == "Gantt" else self.s.grid
            start = canvas.bars[0][0].center()
            if view == "Gantt":
                left, right = canvas.column_bounds(4)
                end = QPoint((left + right - 1) // 2, start.y())
            else:
                end = canvas.cells[MON + (i + 2) * DAY].center()
            self.drag(canvas, start, end, (MON + (i + 1) * DAY, MON + (i + 3) * DAY))

    def test_calendar_resize_wraps_and_clamps_to_one_day(self) -> None:
        self.seed(selected=MON + 4 * DAY)
        grid = self.s.grid
        bar = grid.bars[0][0]
        self.drag(grid, QPoint(bar.left() + 2, bar.center().y()),
                  grid.cells[MON + 6 * DAY].center(), (MON, MON + 6 * DAY))
        self.assertEqual(self.app.toast.text,
                         f"{ar.text('duration_updated')}\nPublish\n"
                         f"{ar.date_text(MON)} – {ar.date_text(MON + 6 * DAY)} · {ar.duration(2)} ← {ar.duration(7)}")
        grid = self.s.grid
        bar, span = grid.bars[0]
        self.assertEqual(grid.operation(bar.topLeft(), bar, span), "move")
        self.drag(grid, QPoint(bar.right() - 2, bar.center().y()),
                  grid.cells[MON + 7 * DAY].center(), (MON + 6 * DAY, MON + 6 * DAY))
        self.s.select("Week", MON + 6 * DAY)
        self.qapp.processEvents()
        grid = self.s.grid
        bar = grid.bars[0][0]
        self.drag(grid, QPoint(bar.right() - 2, bar.center().y()),
                  grid.cells[MON + 5 * DAY].center(), (MON + 5 * DAY, MON + 6 * DAY))

    def test_drag_paints_square_preview_without_rebuilding(self) -> None:
        self.seed(selected=MON + 4 * DAY)
        for theme in ("dark", "light"):
            self.app.apply_theme_preference(theme)
            self.qapp.processEvents()
            grid = self.s.grid
            bar = grid.bars[0][0]
            start = QPoint(bar.left() + 2, bar.center().y())
            target = grid.cells[MON + 6 * DAY].center()
            QTest.mouseMove(grid, bar.center())
            QTest.mouseMove(grid, start)
            self.assertEqual(grid.cursor().shape(), Qt.CursorShape.SizeHorCursor, theme)
            QTest.mousePress(grid, LEFT, pos=start)
            with (patch.object(grid, "layout_bars") as layout,
                  patch.object(self.s, "refresh") as refresh,
                  patch.object(self.qapp, "setStyleSheet") as style,
                  patch.object(self.storage, "save") as save):
                QTest.mouseMove(grid, target)
                self.assertEqual(len(grid._preview_bars), 2)
                self.assertEqual(grid._label, f"{ar.date_range(MON, MON + 6 * DAY)} / {ar.duration(7)}")
                image = grid.grab().toImage()
                scale = image.devicePixelRatio()

                def pixel(point: QPoint) -> QColor:
                    return image.pixelColor(int((point.x() + 0.5) * scale), int((point.y() + 0.5) * scale))

                for rect in [*grid._preview_bars, grid._badge]:
                    for corner in (rect.topLeft(), rect.topRight(), rect.bottomLeft(), rect.bottomRight()):
                        self.assertEqual(pixel(corner), QColor("#E8E6DF" if theme == "dark" else INK))
                    self.assertEqual(pixel(rect.topLeft() + QPoint(1, 1)), QColor("#E8E6DF" if theme == "dark" else INK))
                    self.assertNotEqual(pixel(rect.topLeft() + QPoint(2, 2)), QColor("#E8E6DF" if theme == "dark" else INK))
                self.assertEqual(pixel(grid._badge.topLeft() + QPoint(3, 3)), QColor(PRIMARY_YELLOW))
                self.assertLessEqual(grid.fontMetrics().horizontalAdvance(grid._label), grid._badge.width() - 4)
                with patch.object(grid, "update") as update:
                    QTest.mouseMove(grid, target + QPoint(1, 1))
                    update.assert_not_called()
                outside = QPoint(5, 5)
                QTest.mouseMove(grid, outside)
                self.assertEqual(grid.cursor().shape(), Qt.CursorShape.ForbiddenCursor)
                self.assertFalse(grid._preview_bars)
                QTest.mouseRelease(grid, LEFT, pos=outside)
                for call in (layout, refresh, style, save):
                    call.assert_not_called()

    def test_month_splits_on_friday_and_starts_on_saturday(self) -> None:
        friday = date(2026, 12, 4)
        self.seed("Month", friday, friday + DAY, friday)
        grid = self.s.grid
        self.assertEqual([d.weekday() for d in list(grid.cells)[:7]], [5, 6, 0, 1, 2, 3, 4])
        (box1, left), (box2, right) = grid.bars
        self.assertTrue(left.continues_right and right.continues_left)
        self.assertEqual((left.last, right.first), (friday, friday + DAY))
        self.assertGreater(box2.top(), box1.top())
        self.assertGreater(box2.left(), box1.left())

    def test_single_endpoint_moves_and_resize_introduces_start(self) -> None:
        self.seed("Week", None, MON)
        grid = self.s.grid
        self.drag(grid, grid.bars[0][0].center(), grid.cells[MON + 3 * DAY].center(),
                  (None, MON + 3 * DAY))
        self.assertEqual(self.app.toast.text,
                         f"{ar.text('due_updated')}\nPublish · {ar.text('due')} {ar.date_text(MON + 3 * DAY)}")
        self.s.select("Gantt")
        self.qapp.processEvents()
        self.gantt("left", -2, MON + DAY, MON + 3 * DAY)
        self.quest_service.delete_quest(self.q.id)
        self.seed("Week", MON, None)
        grid = self.s.grid
        self.drag(grid, grid.bars[0][0].center(), grid.cells[MON + DAY].center(), (MON + DAY, None))
        self.s.select("Gantt")
        self.qapp.processEvents()
        self.gantt("right", 2, MON + DAY, MON + 3 * DAY)

    def test_gantt_move_resize_minimum_and_resync(self) -> None:
        self.seed("Gantt", MON + 3 * DAY, MON + 5 * DAY)
        self.gantt("move", 2, MON + 5 * DAY, MON + 7 * DAY)
        self.gantt("move", -2, MON + 3 * DAY, MON + 5 * DAY)
        self.gantt("left", -1, MON + 2 * DAY, MON + 5 * DAY)
        self.gantt("right", 2, MON + 2 * DAY, MON + 7 * DAY)
        self.gantt("left", 1, MON + 3 * DAY, MON + 7 * DAY)
        self.gantt("right", -6, MON + 3 * DAY, MON + 3 * DAY)
        self.gantt("right", 2, MON + 3 * DAY, MON + 5 * DAY)
        self.app.navigate("quests", tab="normal")
        self.assertEqual(self.app.screens["quests"].rendered_cards[0].title_label.text(), "Publish")
        self.app.navigate("timeline")
        for view in ("Month", "Week"):
            self.s.select(view)
            self.qapp.processEvents()
            span = self.s.grid.bars[0][1]
            self.assertEqual((span.first, span.last), (MON + 3 * DAY, MON + 4 * DAY))
            self.assertTrue(span.continues_right)

    def test_clipped_edges_and_cancellation(self) -> None:
        self.seed("Gantt", MON - DAY, MON + 16 * DAY)
        c = self.s.chart
        rect, span = c.bars[0]
        for x in (rect.left(), rect.right()):
            self.assertEqual(c.operation(QPoint(x, rect.center().y()), rect, span), "move")
        start = rect.center()
        end = start + QPoint(60, 0)
        with patch.object(self.storage, "save") as save:
            for reason in ("escape", "outside", "unchanged", "lost", "navigate"):
                QTest.mousePress(c, LEFT, pos=start)
                QTest.mouseMove(c, end)
                self.assertTrue(c.proposal)
                target = end
                if reason == "escape":
                    QTest.keyClick(c, Qt.Key.Key_Escape)
                elif reason == "outside":
                    target = QPoint(-10, 20)
                elif reason == "unchanged":
                    target = start
                elif reason == "lost":
                    self.qapp.sendEvent(c, QEvent(QEvent.Type.UngrabMouse))
                else:
                    self.app.navigate("dashboard")
                QTest.mouseRelease(c, LEFT, pos=target)
                self.assertIsNone(c.proposal)
            save.assert_not_called()

    def test_click_history_and_stale_release(self) -> None:
        self.seed()
        grid = self.s.grid
        origin = grid.bars[0][0].center()
        QTest.mouseClick(grid, LEFT, pos=origin)
        self.assertEqual(self.s.dialog.entry.source_id, self.q.id)
        self.s.dialog.reject()
        external = QuestService(JsonManager(self.data_path))
        with patch.object(self.storage, "save") as save:
            QTest.mousePress(grid, LEFT, pos=origin)
            target = grid.cells[MON + 4 * DAY].center()
            QTest.mouseMove(grid, target)
            external.reschedule_quest(self.q.id, deadline=str(MON + 2 * DAY))
            QTest.mouseRelease(grid, LEFT, pos=target)
            save.assert_not_called()
        self.assertEqual(self.s.entries[0].deadline, MON + 2 * DAY)
        self.s.select("Day")
        self.s.act("Complete", self.s.entries[0])
        self.assertEqual(self.s.entries[0].completed, date.today())
        self.app.navigate("statistics")
        self.assertEqual(self.app.screens["statistics"].kpi_values["TOTAL XP"], digits(25))
        self.app.navigate("quests", tab="history")
        self.assertEqual(len(self.app.screens["quests"].rendered_cards), 1)
        self.assertIn(digits(25), self.app.sidebar.xp_label.text())
        self.app.navigate("timeline")
        self.s.select("Gantt")
        self.qapp.processEvents()
        c = self.s.chart
        start = c.bars[0][0].center()
        with patch.object(self.storage, "save") as save:
            QTest.mousePress(c, LEFT, pos=start)
            QTest.mouseMove(c, start + QPoint(130, 0))
            self.assertFalse(c.proposal)
            QTest.mouseRelease(c, LEFT, pos=start + QPoint(130, 0))
            save.assert_not_called()
        QTest.mouseClick(c, LEFT, pos=start)
        self.assertTrue(self.s.dialog.entry.completed)

    def test_day_heading_overflow_double_click_and_calendar_cancel(self) -> None:
        self.seed()
        for i in range(4):
            self.quest_service.create_quest(str(i), "Other", "Easy", deadline=str(MON))
        self.app.refresh_current_screen()
        self.qapp.processEvents()
        grid = self.s.grid
        empty_day = MON + 2 * DAY
        QTest.mouseDClick(grid, LEFT, pos=grid.cells[empty_day].center())
        self.assertEqual(self.s.dialog.start.text(), str(empty_day))
        self.assertEqual(self.s.dialog.deadline.text(), str(empty_day))
        self.s.dialog.reject()
        box = grid.cells[MON]
        top = box.topLeft() + QPoint(10, 10)
        with patch.object(self.storage, "save") as save:
            QTest.mousePress(grid, LEFT, pos=grid.bars[0][0].center())
            QTest.mouseMove(grid, top)
            QTest.keyClick(grid, Qt.Key.Key_Escape)
            QTest.mouseRelease(grid, LEFT, pos=top)
            self.assertEqual(self.s.view, "Month")
            save.assert_not_called()
        QTest.mouseClick(grid, LEFT, pos=box.bottomLeft() + QPoint(10, -10))
        self.assertEqual((self.s.view, self.s.count), ("Day", 5))
        self.s.select("Week")
        self.qapp.processEvents()
        grid = self.s.grid
        QTest.mouseClick(grid, LEFT, pos=grid.cells[empty_day].topLeft() + QPoint(4, 4))
        self.assertEqual((self.s.view, self.s.selected), ("Day", empty_day))

    def test_dashboard_urgency_details_and_external_delete(self) -> None:
        today = date.today()
        day = today - ((today.weekday() - 5) % 7 + 7) * DAY
        self.seed("Month", day + 2 * DAY, day + 3 * DAY, day)
        grid = self.s.grid
        start = QPoint(grid.cells[day + 2 * DAY].center().x(), grid.bars[0][0].center().y())
        self.drag(grid, start, grid.cells[day].center(), (day, day + DAY), grabbed=day + 2 * DAY)
        self.app.navigate("dashboard")
        card = self.app.screens["dashboard"].active_quest_cards[0]
        self.assertIn(label("Overdue"), [badge.text for badge in card.findChildren(NeoBadge)])
        self.app.navigate("quest_details", quest_id=self.q.id, quest_type="Normal")
        details = self.app.screens["quest_details"]
        labels = [label.text() for label in details.findChildren(QLabel)]
        self.assertIn(format_editorial_date(str(day + DAY)), labels)
        self.app.confirm_handler = lambda *_: True
        details._delete_normal(self.q.id, self.q.title)
        self.app.navigate("timeline")
        self.assertFalse(self.s.entries)

    def test_two_day_bar_second_day_grab_preserves_offset(self) -> None:
        self.seed()
        grid = self.s.grid
        start = QPoint(grid.cells[MON + DAY].center().x(), grid.bars[0][0].center().y())
        target = MON + 4 * DAY
        self.drag(grid, start, grid.cells[target].center(), (target - DAY, target), grabbed=MON + DAY)
