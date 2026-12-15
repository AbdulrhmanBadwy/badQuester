"""Painted schedule surfaces with shared span hit boxes."""
from __future__ import annotations

from datetime import date

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QWidget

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


class ScheduleCanvas(QWidget):
    preview = Signal(object)

    def __init__(self, first: date, today: date) -> None:
        super().__init__()
        self.first = first
        self.today = today
        self.bars: list[tuple[QRect, Span]] = []
        self.setMouseTracking(True)
        font = QtFonts.label_md()
        font.setPixelSize(12)
        self.setFont(font)

    def layout_bars(self) -> None:
        raise NotImplementedError

    def resizeEvent(self, event: QResizeEvent) -> None:
        self.layout_bars()

    def hit(self, point: QPoint) -> tuple[QRect, Span] | None:
        return next((item for item in self.bars if item[0].contains(point)), None)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        item = self.hit(event.position().toPoint())
        if item:
            e = item[1].entry
            self.setToolTip(f"{e.title}  •  {e.first} – {e.last}  •  {e.progress}%  •  {e.xp} XP")
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.setToolTip("")
            self.unsetCursor()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        item = self.hit(event.position().toPoint())
        if item and event.button() == Qt.MouseButton.LeftButton:
            self.preview.emit(item[1].entry)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            paint_neo_box(p, self.rect(), CARD_BG, shadow=4)
            self.paint_grid(p)
            for rect, span in self.bars:
                if event.rect().intersects(rect):
                    self.paint_bar(p, rect, span)

    def paint_grid(self, p: QPainter) -> None:
        raise NotImplementedError

    def paint_bar(self, p: QPainter, rect: QRect, span: Span) -> None:
        e = span.entry
        inner = paint_neo_box(p, rect, COLORS[e.status], border_width=1)
        if e.completed and span.first <= e.completed <= span.last:
            days = (span.last - span.first).days + 1
            column = (e.completed - span.first).days
            x = inner.x() + inner.width() * column // days
            p.fillRect(x, inner.bottom() - 2, inner.width() // days, 3, QColor(INK))
        text = ("✓ " if span.marker else "") + e.title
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
    HEADER = 32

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
            monday = first + row * 7 * DAY
            ends = []
            for span in TimelineService.spans(entries, monday, monday + 6 * DAY):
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
        self.row_height = 124 if self.rows > 1 else max(254, 54 + len(ends) * 25)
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
            self.bars.append((QRect(box.x() + 3, box.y() + 27 + lane * 25,
                                    box.width() - 6, 22), span))

    def day_at(self, point: QPoint) -> date | None:
        return next((d for d, cell in self.cells.items() if cell.contains(point)), None)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        point = event.position().toPoint()
        day = self.day_at(point)
        if day and event.button() == Qt.MouseButton.LeftButton:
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

    def paint_grid(self, p: QPainter) -> None:
        p.fillRect(2, 2, self.width() - 8, self.HEADER - 2, QColor(INK))
        for i, (day, box) in enumerate(self.cells.items()):
            if i < 7:
                caption(p, QRect(box.x(), 1, box.width(), self.HEADER), day.strftime("%a").upper(), CARD_BG)
            muted = self.rows > 1 and day.month != self.selected.month
            p.fillRect(box, QColor(INK))
            inner = box.adjusted(0, 0, -1, -1)
            p.fillRect(inner, QColor(SECONDARY_BG if muted else CARD_BG))
            head = QRect(box.x(), box.y(), box.width() - 1, 24)
            if day == self.selected:
                p.fillRect(head, QColor(PRIMARY_YELLOW))
            if day == self.today:
                p.fillRect(head, QColor(INK))
            label = day.strftime("%d %b" if muted or self.rows == 1 else "%d").upper()
            if day == self.today:
                label = f"{day.day:02} TODAY"
            caption(p, head, label, PRIMARY_YELLOW if day == self.today else MUTED_INK if muted else INK)
            if day in self.overflow:
                caption(p, QRect(box.x(), box.bottom() - 21, box.width(), 20),
                        f"+{self.overflow[day]} MORE", SECONDARY_BLUE)
