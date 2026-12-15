"""Painted schedule surfaces with shared span hit boxes."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from PySide6.QtCore import QEvent, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QPen, QMouseEvent, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QApplication, QWidget

from src.services.timeline_service import DAY, Span, TimelineEntry, TimelineService
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.theme import QtFonts
from src.ui_shared.tokens import (
    CARD_BG, ERROR_RED, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG,
    SECONDARY_BLUE, SUCCESS_BG,
)

COLORS = {"Active": SECONDARY_BLUE, "Overdue": ERROR_RED, "Completed": SUCCESS_BG}
CENTER = Qt.AlignmentFlag.AlignCenter
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


def caption(p: QPainter, rect: QRect, text: str, color: str = INK, left: bool = False) -> None:
    p.setPen(QColor(color))
    p.drawText(rect, LEFT if left else CENTER,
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
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        font = QtFonts.label_md()
        font.setPixelSize(12)
        self.setFont(font)

    def layout_bars(self) -> None:
        raise NotImplementedError

    def resizeEvent(self, event: QResizeEvent) -> None:
        self.cancel_drag()
        self.layout_bars()

    def hit(self, point: QPoint) -> tuple[QRect, Span] | None:
        return next((item for item in self.bars if item[0].contains(point)), None)

    def operation(self, point: QPoint, rect: QRect, span: Span) -> str:
        return "preview" if span.entry.completed else "move"

    def propose(self, state: Gesture, point: QPoint) -> Dates | None:
        raise NotImplementedError

    def feedback(self, first: date, last: date) -> list[QRect]:
        raise NotImplementedError

    def cancel_drag(self) -> None:
        if self.gesture:
            self.gesture = self.proposal = None
            self.unsetCursor()
            self.update()

    def event(self, event: QEvent) -> bool:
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
            self.setFocus()
            self.gesture = Gesture(point, *item, self.operation(point, *item))

    def _drag(self, point: QPoint) -> None:
        state = self.gesture
        if not state or state.mode == "preview":
            return
        if not state.dragging and (point - state.origin).manhattanLength() < QApplication.startDragDistance():
            return
        state.dragging = True
        self.setCursor(Qt.CursorShape.ClosedHandCursor if state.mode == "move" else Qt.CursorShape.SizeHorCursor)
        try:
            dates = self.propose(state, point)
        except OverflowError:
            dates = None
        if dates != self.proposal:
            # Invalidate the previous and new rows, including the floating duration label.
            for proposal in (self.proposal, dates):
                if proposal:
                    start, end = proposal
                    for box in self.feedback(start or end, end or start):
                        top = 0 if box.y() - 28 < self.HEADER else box.y() - 28
                        self.update(0, top, self.width(), box.bottom() - top + 1)
            self.proposal = dates

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        if self.gesture:
            self._drag(point)
            return
        item = self.hit(point)
        if item:
            e = item[1].entry
            self.setToolTip(f"{e.title}  •  {e.first} – {e.last}  •  {e.progress}%  •  {e.xp} XP")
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
        start, deadline = self.proposal
        first, last = start or deadline, deadline or start
        boxes = self.feedback(first, last)
        if not boxes:
            return
        fill = QColor(PRIMARY_YELLOW)
        fill.setAlpha(128)
        p.setPen(QPen(QColor(INK), 2, Qt.PenStyle.DashLine))
        for box in boxes:
            p.fillRect(box, fill)
            p.drawRect(box.adjusted(1, 1, -2, -2))
        if len(boxes) > 1:
            p.fillRect(boxes[0].adjusted(2, 2, -2, 24 - boxes[0].height()), QColor(PRIMARY_YELLOW))
            caption(p, QRect(boxes[0].x(), boxes[0].y(), boxes[0].width(), 24), f"{first:%d %b}".upper())
        days = (last - first).days + 1
        label = f"{first}  –  {last}    /    {days} DAY{'S' if days != 1 else ''}"
        width = p.fontMetrics().horizontalAdvance(label) + 22
        x = max(2, min(boxes[0].left(), self.width() - width - 6))
        y = boxes[0].top() - 28
        if y < self.HEADER:
            y = (self.SECTION - 26) // 2
            p.fillRect(2, 2, self.width() - 8, self.SECTION - 2, QColor(INK))
        tip = QRect(x, y, width, 26)
        p.fillRect(tip, QColor(INK))
        caption(p, tip, label, PRIMARY_YELLOW)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            paint_neo_box(p, self.rect(), CARD_BG, shadow=4)
            self.paint_grid(p, event.rect())
            for rect, span in self.bars:
                if event.rect().intersects(rect):
                    self.paint_bar(p, rect, span)
            if self.proposal:
                self._paint_feedback(p)

    def section_header(self, p: QPainter, title: str, note: str, *, badge: bool = False) -> None:
        p.save()
        paint_neo_box(p, QRect(16, 18, 12, 12), PRIMARY_YELLOW)
        p.setFont(QtFonts.mono_sm())
        width = p.fontMetrics().horizontalAdvance(note) + 20
        box = QRect(self.width() - width - 20, 11, width, 26)
        if badge:
            paint_neo_box(p, box, PRIMARY_YELLOW)
        caption(p, box, note)
        p.setFont(QtFonts.label_eyebrow())
        caption(p, QRect(36, 2, box.left() - 42, self.SECTION - 2), title, left=True)
        p.fillRect(2, self.SECTION, self.width() - 8, 2, QColor(INK))
        p.restore()

    def paint_grid(self, p: QPainter, dirty: QRect) -> None:
        raise NotImplementedError

    def paint_bar(self, p: QPainter, rect: QRect, span: Span) -> None:
        e = span.entry
        inner = paint_neo_box(p, rect, COLORS[e.status], shadow=2)
        if e.completed and span.first <= e.completed <= span.last:
            days = (span.last - span.first).days + 1
            column = (e.completed - span.first).days
            x = inner.x() + inner.width() * column // days
            p.fillRect(x, inner.bottom() - 2, inner.width() // days, 3, QColor(INK))
        if span.marker:
            draw_check(p, inner.left() + 9, inner.center().y(), INK)
            inner.adjust(15, 0, 0, 0)
        text = e.title
        reward = f"  +{e.xp} XP"
        if p.fontMetrics().horizontalAdvance(text + reward) < inner.width() - 12:
            text += reward
        fg = INK if e.completed else CARD_BG
        if span.continues_left:
            caption(p, QRect(inner.left(), inner.top(), 10, inner.height()), "<", fg)
            inner.adjust(10, 0, 0, 0)
        if span.continues_right:
            caption(p, QRect(inner.right() - 9, inner.top(), 10, inner.height()), ">", fg)
            inner.adjust(0, 0, -10, 0)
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
        for i in range(7 * self.rows):
            row, col = divmod(i, 7)
            x = (self.width() - 8) * col // 7
            right = (self.width() - 8) * (col + 1) // 7
            self.cells[self.first + i * DAY] = QRect(
                x + 2, self.HEADER + row * self.row_height, right - x, self.row_height,
            )
        for lane, span in self.lanes:
            box = self.cells[span.first].united(self.cells[span.last])
            self.bars.append((QRect(box.x() + 5, box.y() + 30 + lane * 29,
                                    box.width() - 12, 26), span))

    def propose(self, state: Gesture, point: QPoint) -> Dates | None:
        day = self.day_at(point)
        e = state.span.entry
        return e.shifted((day - e.first).days) if day else None

    def feedback(self, first: date, last: date) -> list[QRect]:
        return [cell for day, cell in self.cells.items() if first <= day <= last]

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
            title = f"WEEK OF {self.first:%d %b %Y}"
        else:
            title = f"{self.selected:%B %Y} OPERATIONS GRID"
        self.section_header(p, title.upper(), f"TODAY  {self.today:%a %b %d}".upper(), badge=True)
        p.setFont(QtFonts.label_eyebrow())
        for i, (day, box) in enumerate(self.cells.items()):
            if i == 7:
                break
            header = QRect(box.x(), self.SECTION + 2, box.width(), self.HEADER - self.SECTION - 2)
            p.fillRect(header, QColor(INK))
            p.fillRect(header.adjusted(0, 0, -2 if i < 6 else 0, -2), QColor(SECONDARY_BG))
            caption(p, header, day.strftime("%a").upper())
        p.setFont(QtFonts.mono_sm())
        for i, (day, box) in enumerate(self.cells.items()):
            if not box.intersects(dirty):
                continue
            muted = self.rows > 1 and day.month != self.selected.month
            p.fillRect(box, QColor(INK))
            inner = box.adjusted(0, 0, -2 if i % 7 < 6 else 0,
                                 -2 if box.bottom() < self.height() - 7 else 0)
            p.fillRect(inner, QColor(SECONDARY_BG if muted else CARD_BG))
            head = QRect(box.x() + 6, box.y() + 4, inner.width() - 12, 22)
            label = day.strftime("%b %d" if muted or self.rows == 1 else "%d").upper()
            if day == self.today:
                label = f"{day.day:02} TODAY"
                paint_neo_box(p, head, PRIMARY_YELLOW)
            elif day == self.selected:
                paint_neo_box(p, head, INK)
            fg = CARD_BG if day == self.selected and day != self.today else MUTED_INK if muted else INK
            caption(p, head, label, fg, day not in (self.selected, self.today))
            if day in self.overflow:
                caption(p, QRect(box.x(), box.bottom() - 23, box.width(), 20),
                        f"+{self.overflow[day]} MORE", SECONDARY_BLUE)
        p.setFont(self.font())
