"""Painted schedule surfaces with shared span hit boxes."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QPen, QMouseEvent, QPainter, QPaintEvent, QResizeEvent, QRegion
from PySide6.QtWidgets import QApplication, QWidget

from src.services.timeline_service import DAY, Span, TimelineEntry, TimelineService
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.painting.text import draw_text
from src.ui_qt.theme import QtFonts
from src.ui_shared import i18n
from src.ui_shared.tokens import (
    CARD_BG, ERROR_RED, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG,
    SECONDARY_BLUE, SUCCESS_BG,
)

COLORS = {"Active": SECONDARY_BLUE, "Overdue": ERROR_RED, "Completed": SUCCESS_BG}
CENTER = Qt.AlignmentFlag.AlignCenter


def cell_bounds(left: int, width: int, index: int, count: int, rtl: bool) -> tuple[int, int]:
    """Half-open bounds shared by painting, dragging and hit testing."""
    column = count - index - 1 if rtl else index
    return left + width * column // count, left + width * (column + 1) // count


def caption(p: QPainter, rect: QRect, text: str, color: str | None = None, left: bool = False) -> None:
    p.setPen(QColor(color or ThemePalette.colors().ink))
    leading = Qt.AlignmentFlag.AlignRight if p.layoutDirection() == Qt.LayoutDirection.RightToLeft else Qt.AlignmentFlag.AlignLeft
    draw_text(p, rect, (leading | Qt.AlignmentFlag.AlignVCenter) if left else CENTER,
               p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, rect.width()))


def draw_check(p: QPainter, x: int, y: int, color: str) -> None:
    p.setPen(QPen(QColor(color), 2))
    p.drawLine(x - 4, y, x - 1, y + 3)
    p.drawLine(x - 1, y + 3, x + 4, y - 3)


Dates = tuple[date | None, date | None]


@dataclass
class Gesture:
    origin: QPoint
    rect: QRect
    span: Span
    mode: str
    grabbed: date
    dragging: bool = False


class ScheduleCanvas(QWidget):
    SECTION = 46
    HEADER: int
    reschedule = Signal(object, object)
    gesture: Gesture | None = None
    proposal: Dates | None = None
    preview = Signal(object)

    def __init__(self, first: date, today: date) -> None:
        super().__init__()
        self.first = first
        self.today = today
        self.bars: list[tuple[QRect, Span]] = []
        self._hover: QRect | None = None
        self._preview_bars: list[QRect] = []
        self._badge = QRect()
        self._label = ""
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        font = QtFonts.content("label_md")
        font.setPixelSize(12)
        self.setFont(font)

    def layout_bars(self) -> None:
        raise NotImplementedError

    def resizeEvent(self, event: QResizeEvent) -> None:
        self._set_hover(None)
        self.cancel_drag()
        self.layout_bars()

    def hit(self, point: QPoint) -> tuple[QRect, Span] | None:
        return next((item for item in self.bars if item[0].contains(point)), None)

    def operation(self, point: QPoint, rect: QRect, span: Span) -> str:
        if span.entry.completed:
            return "preview"
        handle = min(8, rect.width() // 3)
        start, end = point.x() - rect.left(), rect.right() - point.x()
        if self.isRightToLeft():
            start, end = end, start
        if not span.continues_left and start < handle:
            return "left"
        if not span.continues_right and end < handle:
            return "right"
        return "move"

    def day_at(self, point: QPoint) -> date | None:
        raise NotImplementedError

    def propose(self, state: Gesture, point: QPoint) -> Dates | None:
        day = self.day_at(point)
        if day is None:
            return None
        delta = (day - state.grabbed).days
        entry = state.span.entry
        if not delta:
            return entry.start, entry.deadline
        if state.mode == "move":
            return entry.shifted(delta)
        return entry.resized(state.mode, delta)

    def feedback(self, first: date, last: date) -> list[QRect]:
        raise NotImplementedError

    def date_strip(self, bar: QRect) -> QRect:
        return QRect(bar.x(), self.HEADER - 6, bar.width(), 4)

    def cancel_drag(self) -> None:
        if self.gesture:
            if self.gesture.dragging:
                self._update_source()
                self._set_proposal(None, self.gesture.origin)
            self.gesture = None
            self.unsetCursor()

    def _update_source(self) -> None:
        for rect, span in self.bars:
            if span.entry == self.gesture.span.entry:
                self.update(rect)

    def _set_hover(self, rect: QRect | None) -> None:
        if self._hover != rect:
            if self._hover:
                self.update(self._hover)
            self._hover = rect
            if rect:
                self.update(rect)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.LayoutDirectionChange and hasattr(self, "bars"):
            self.cancel_drag()
            self._set_hover(None)
            self.layout_bars()
            self.update()
        if event.type() == QEvent.Type.Leave:
            self._set_hover(None)
            if not self.gesture:
                self.unsetCursor()
        if event.type() in (QEvent.Type.UngrabMouse, QEvent.Type.Hide, QEvent.Type.WindowDeactivate):
            self.cancel_drag()
        return super().event(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape and self.gesture:
            self.cancel_drag()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        item = self.hit(point)
        if item and event.button() == Qt.MouseButton.LeftButton:
            day = self.day_at(point)
            if day is None:
                return
            self.setFocus()
            self._set_hover(None)
            self.setToolTip("")
            self.gesture = Gesture(point, *item, self.operation(point, *item), day)

    def _drag(self, point: QPoint) -> None:
        state = self.gesture
        if not state or state.mode == "preview":
            return
        if not state.dragging and (point - state.origin).manhattanLength() < QApplication.startDragDistance():
            return
        starting = not state.dragging
        if starting:
            state.dragging = True
            self._update_source()
        try:
            dates = self.propose(state, point)
        except OverflowError:
            dates = None
        if starting or bool(dates) != bool(self.proposal):
            cursor = Qt.CursorShape.ClosedHandCursor if state.mode == "move" else Qt.CursorShape.SizeHorCursor
            self.setCursor(cursor if dates else Qt.CursorShape.ForbiddenCursor)
        self._set_proposal(dates, point)

    def _update_preview(self) -> None:
        for bar in self._preview_bars:
            self.update(bar)
            self.update(self.date_strip(bar))
        if self._badge.isValid():
            self.update(self._badge)

    def _set_proposal(self, dates: Dates | None, point: QPoint) -> None:
        if self.proposal == dates:
            return
        self._update_preview()
        self.proposal = dates
        self._preview_bars = []
        self._badge = QRect()
        if not dates:
            return
        start, deadline = dates
        first, last = start or deadline, deadline or start
        self._preview_bars = self.feedback(first, last)
        if not self._preview_bars:
            return
        days = (last - first).days + 1
        self._label = f"{i18n.timeline.date_range(first, last)} / {i18n.timeline.duration(days)}"
        width = min(self.width() - 8, self.fontMetrics().horizontalAdvance(self._label) + 22)
        anchor = min(self._preview_bars, key=lambda bar: abs(bar.center().y() - point.y()))
        anchor_x = anchor.right() + 1 - width if self.isRightToLeft() else anchor.left()
        x = max(4, min(anchor_x, self.width() - width - 4))
        y = anchor.top() - 28
        if y <= self.date_strip(anchor).bottom():
            y = anchor.bottom() + 3 if anchor.bottom() + 30 < self.height() - 6 else self.SECTION + 4
        self._badge = QRect(x, y, width, 26)
        self._update_preview()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        if self.gesture:
            self._drag(point)
            return
        item = self.hit(point)
        self._set_hover(item[0] if item and not item[1].entry.completed else None)
        if item:
            e = item[1].entry
            self.setToolTip(f"{e.title} • {i18n.timeline.date_range(e.first, e.last)} • {i18n.timeline.progress(e.progress)} • {i18n.timeline.xp(e.xp)}")
            mode = self.operation(point, *item)
            self.setCursor({"move": Qt.CursorShape.OpenHandCursor,
                            "preview": Qt.CursorShape.PointingHandCursor}.get(mode, Qt.CursorShape.SizeHorCursor))
        else:
            self.setToolTip("")
            self.unsetCursor()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        state = self.gesture
        if not state or event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.position().toPoint()
        self._drag(point)
        dates = self.proposal
        self.cancel_drag()
        e = state.span.entry
        if state.dragging:
            if dates and dates != (e.start, e.deadline):
                self.reschedule.emit(e, dates)
        elif state.rect.contains(point) and (point - state.origin).manhattanLength() < QApplication.startDragDistance():
            self.preview.emit(e)

    def _paint_feedback(self, p: QPainter) -> None:
        fill = QColor(PRIMARY_YELLOW)
        fill.setAlpha(160)
        for box in self._preview_bars:
            p.fillRect(self.date_strip(box), QColor(PRIMARY_YELLOW))
            # Leave the interior transparent to the underlying schedule.
            inner = box.adjusted(2, 2, -2, -2)
            p.save()
            p.setClipRegion(QRegion(box) - QRegion(inner))
            p.fillRect(box, QColor(ThemePalette.colors().border))
            p.restore()
            p.fillRect(inner, fill)
        if self._badge.isValid():
            inner = paint_neo_box(p, self._badge, PRIMARY_YELLOW)
            caption(p, inner, self._label, INK)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            paint_neo_box(p, self.rect(), CARD_BG, shadow=4)
            self.paint_grid(p, event.rect())
            region = event.region()
            source = self.gesture.span.entry if self.gesture and self.gesture.dragging else None
            for rect, span in self.bars:
                if not region.intersects(rect):
                    continue
                if source == span.entry:
                    p.setOpacity(0.4)
                self.paint_bar(p, rect, span)
                if source == span.entry:
                    p.setOpacity(1.0)
                if rect == self._hover:
                    grip = QColor(PRIMARY_YELLOW)
                    start, end = rect.left() + 3, rect.right() - 7
                    if self.isRightToLeft():
                        start, end = end, start
                    if not span.continues_left:
                        p.fillRect(start, rect.top() + 6, 3, rect.height() - 14, grip)
                    if not span.continues_right:
                        p.fillRect(end, rect.top() + 6, 3, rect.height() - 14, grip)
            if self.proposal:
                self._paint_feedback(p)

    def section_header(self, p: QPainter, title: str, note: str, *, badge: bool = False) -> None:
        p.save()
        paint_neo_box(p, QRect(self.width() - 32 if self.isRightToLeft() else 20, 18, 12, 12), PRIMARY_YELLOW)
        p.setFont(QtFonts.content("mono_sm"))
        width = min(self.width() // 2, p.fontMetrics().horizontalAdvance(note) + 20)
        box = QRect(16 if self.isRightToLeft() else self.width() - 16 - width, 11, width, 26)
        if badge:
            paint_neo_box(p, box, PRIMARY_YELLOW)
        caption(p, box, note, INK if badge else None)
        p.setFont(QtFonts.label_eyebrow())
        x = box.right() + 8 if self.isRightToLeft() else 40
        caption(p, QRect(x, 2, max(1, self.width() - width - 64), self.SECTION - 2), title, left=True)
        p.fillRect(2, self.SECTION, self.width() - 8, 2, QColor(ThemePalette.colors().border))
        p.restore()

    def paint_grid(self, p: QPainter, dirty: QRect) -> None:
        raise NotImplementedError

    def completion_bounds(self, day: date, span: Span, inner: QRect) -> tuple[int, int]:
        raise NotImplementedError

    def paint_bar(self, p: QPainter, rect: QRect, span: Span) -> None:
        e = span.entry
        inner = paint_neo_box(p, rect, COLORS[e.status], shadow=2)
        if e.completed and span.first <= e.completed <= span.last:
            x, end = self.completion_bounds(e.completed, span, inner)
            p.fillRect(x, inner.bottom() - 2, end - x, 3, QColor(ThemePalette.colors().border))
        if span.marker:
            draw_check(p, inner.right() - 9 if self.isRightToLeft() else inner.left() + 9, inner.center().y(), ThemePalette.colors().ink)
            if self.isRightToLeft():
                inner.adjust(0, 0, -15, 0)
            else:
                inner.adjust(15, 0, 0, 0)
        text = e.title
        reward = f"  {i18n.timeline.xp(e.xp)}"
        if p.fontMetrics().horizontalAdvance(text + reward) < inner.width() - 12:
            text = f"\u2068{text}\u2069{reward}"
        fg = ThemePalette.colors().ink if e.completed else ThemePalette.colors().on_blue
        left, right = span.continues_left, span.continues_right
        if self.isRightToLeft():
            left, right = right, left
        if right:
            caption(p, QRect(inner.right() - 9, inner.top(), 10, inner.height()), ">", fg)
            inner.adjust(0, 0, -10, 0)
        if left:
            caption(p, QRect(inner.left(), inner.top(), 10, inner.height()), "<", fg)
            inner.adjust(10, 0, 0, 0)
        caption(p, inner.adjusted(4, 0, -4, 0), text, fg, True)


class CalendarGrid(ScheduleCanvas):
    day_opened = Signal(object)
    schedule = Signal(object)
    HEADER = ScheduleCanvas.SECTION + 36
    _pressed_day: date | None = None

    def __init__(self, entries: list[TimelineEntry], first: date, last: date,
                 selected: date, today: date) -> None:
        super().__init__(first, today)
        self.selected = selected
        self.rows = ((last - first).days + 1) // 7
        self.lanes = []
        self.overflow = {}
        self.cells = {}
        # Keep each strip in one lane until the end of its week.
        for row in range(self.rows):
            week_start = first + row * 7 * DAY
            ends = []
            for span in TimelineService.spans(entries, week_start, week_start + 6 * DAY):
                lane = next((i for i, end in enumerate(ends) if end < span.first), len(ends))
                if lane == len(ends):
                    ends.append(span.last)
                else:
                    ends[lane] = span.last
                if self.rows == 1 or lane < 3:
                    self.lanes.append((lane, span))
                else:
                    for i in range((span.last - span.first).days + 1):
                        day = span.first + i * DAY
                        self.overflow[day] = self.overflow.get(day, 0) + 1
        self.row_height = 140 if self.rows > 1 else max(254, 54 + len(ends) * 29)
        self.setFixedHeight(self.HEADER + self.rows * self.row_height + 6)

    def layout_bars(self) -> None:
        self.bars.clear()
        self.cells.clear()
        for i in range(7 * self.rows):
            row, col = divmod(i, 7)
            x, right = cell_bounds(6 if self.isRightToLeft() else 2, self.width() - 8, col, 7, self.isRightToLeft())
            self.cells[self.first + i * DAY] = QRect(
                x, self.HEADER + row * self.row_height, right - x, self.row_height,
            )
        for lane, span in self.lanes:
            box = self.cells[span.first].united(self.cells[span.last])
            self.bars.append((QRect(box.x() + 5, box.y() + 30 + lane * 29,
                                    box.width() - 12, 26), span))

    def feedback(self, first: date, last: date) -> list[QRect]:
        # Keep the grabbed lane and wrap the preview at each week boundary.
        offset = (self.gesture.rect.y() - self.HEADER) % self.row_height
        bars = []
        for row in range(self.rows):
            week = self.first + row * 7 * DAY
            left, right = max(first, week), min(last, week + 6 * DAY)
            if left <= right:
                box = self.cells[left].united(self.cells[right])
                bars.append(QRect(box.x() + 5, box.y() + offset, box.width() - 12, 26))
        return bars

    def date_strip(self, bar: QRect) -> QRect:
        row = (bar.y() - self.HEADER) // self.row_height
        return QRect(bar.x(), self.HEADER + row * self.row_height + 26, bar.width(), 4)

    def completion_bounds(self, day: date, span: Span, inner: QRect) -> tuple[int, int]:
        cell = self.cells[day]
        return max(cell.left(), inner.left()), min(cell.right() + 1, inner.right() + 1)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        super().mousePressEvent(event)
        self._pressed_day = None
        if not self.gesture and event.button() == Qt.MouseButton.LeftButton:
            self._pressed_day = self.day_at(event.position().toPoint())

    def day_at(self, point: QPoint) -> date | None:
        return next((d for d, cell in self.cells.items() if cell.contains(point)), None)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        day = self.day_at(point)
        pressed, self._pressed_day = self._pressed_day, None
        if day and day == pressed and event.button() == Qt.MouseButton.LeftButton:
            y = point.y() - self.cells[day].top()
            if y < 26 or (day in self.overflow and y >= self.row_height - 22):
                self.day_opened.emit(day)
                return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        day = self.day_at(point)
        if day and not self.hit(point) and event.button() == Qt.MouseButton.LeftButton:
            self.schedule.emit(day)

    def paint_grid(self, p: QPainter, dirty: QRect) -> None:
        if self.rows == 1:
            title = i18n.timeline.week_title(self.first)
        else:
            title = i18n.timeline.month_title(self.selected)
        self.section_header(p, title, i18n.timeline.today_title(self.today), badge=True)
        p.setFont(QtFonts.label_eyebrow())
        leftmost = 6 if self.isRightToLeft() else 0
        for i, (day, box) in enumerate(self.cells.items()):
            if i == 7:
                break
            header = QRect(box.x(), self.SECTION + 2, box.width(), self.HEADER - self.SECTION - 2)
            p.fillRect(header, QColor(ThemePalette.colors().border))
            p.fillRect(header.adjusted(0 if i == leftmost else 2, 0, 0, -2), QColor(ThemePalette.colors().secondary))
            caption(p, header, i18n.timeline.WEEKDAYS[day.weekday()])
        p.setFont(QtFonts.content("mono_sm"))
        for i, (day, box) in enumerate(self.cells.items()):
            if not box.intersects(dirty):
                continue
            muted = self.rows > 1 and day.month != self.selected.month
            p.fillRect(box, QColor(ThemePalette.colors().border))
            inner = box.adjusted(0 if i % 7 == leftmost else 2, 0, 0,
                                 -2 if box.bottom() < self.height() - 7 else 0)
            p.fillRect(inner, QColor(ThemePalette.colors().secondary if muted else ThemePalette.colors().card))
            head = QRect(box.x() + 6, box.y() + 4, inner.width() - 12, 22)
            label = i18n.timeline.date_text(day, year=False) if muted or self.rows == 1 else i18n.core.digits(day.day)
            if day == self.today:
                label = f"{i18n.core.digits(day.day)} {i18n.timeline.text('today')}"
                paint_neo_box(p, head, PRIMARY_YELLOW)
            elif day == self.selected:
                paint_neo_box(p, head, INK)
            colors = ThemePalette.colors()
            fg = INK if day == self.today else colors.card if day == self.selected else colors.muted if muted else colors.ink
            caption(p, head, label, fg, day not in (self.selected, self.today))
            if day in self.overflow:
                caption(p, QRect(box.x(), box.bottom() - 23, box.width(), 20),
                        i18n.timeline.more(self.overflow[day]), colors.yellow if ThemePalette.mode() == "dark" else colors.blue)
        p.setFont(self.font())
