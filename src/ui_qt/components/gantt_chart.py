"""Rolling 15-day schedule with one full column per inclusive day."""
from datetime import date

from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QColor, QPainter

from src.services.timeline_service import DAY, Span, TimelineEntry, TimelineService
from src.ui_qt.components.calendar_grid import COLORS, Dates, Gesture, ScheduleCanvas, caption, draw_check
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.theme import QtFonts
from src.ui_shared.tokens import (
    CARD_BG, GRAPH_GRID_COLOR, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG, SUCCESS_GREEN,
)


class GanttChart(ScheduleCanvas):
    HEADER = ScheduleCanvas.SECTION + 38
    ROW = 64

    def __init__(self, entries: list[TimelineEntry], first: date, today: date) -> None:
        super().__init__(first, today)
        self.spans = TimelineService.spans(entries, first, first + 14 * DAY)
        self.rows = list(dict.fromkeys(span.entry for span in self.spans))
        self.row_index = {entry: i for i, entry in enumerate(self.rows)}
        self.setFixedHeight(self.HEADER + max(1, len(self.rows)) * self.ROW + 6)

    def x_for(self, index: int) -> int:
        width = min(self.width() // 3, 266)
        return width + (self.width() - width - 6) * index // 15

    def bar_rect(self, row: int, first: date, last: date) -> QRect:
        x = self.x_for((first - self.first).days)
        end = self.x_for((last - self.first).days + 1)
        return QRect(x, self.HEADER + row * self.ROW + 16, end - x, 32)

    def layout_bars(self) -> None:
        self.bars = [(self.bar_rect(self.row_index[s.entry], s.first, s.last), s)
                     for s in self.spans]

    def operation(self, point: QPoint, rect: QRect, span: Span) -> str:
        if span.entry.completed:
            return "preview"
        handle = min(8, rect.width() // 3)
        if not span.continues_left and point.x() - rect.left() < handle:
            return "left"
        if not span.continues_right and rect.right() - point.x() < handle:
            return "right"
        return "move"

    def propose(self, state: Gesture, point: QPoint) -> Dates | None:
        if not (self.x_for(0) <= point.x() < self.x_for(15) and
                self.HEADER <= point.y() < self.height() - 6):
            return None
        delta = round((point.x() - state.origin.x()) * 15 / (self.x_for(15) - self.x_for(0)))
        e = state.span.entry
        if not delta:
            return e.start, e.deadline
        if state.mode == "move":
            return e.shifted(delta)
        return e.resized(state.mode, delta)

    def feedback(self, first: date, last: date) -> list[QRect]:
        row = (self.gesture.rect.y() - self.HEADER) // self.ROW
        return [self.bar_rect(row, max(self.first, first), min(last, self.first + 14 * DAY))]

    def paint_grid(self, p: QPainter, dirty: QRect) -> None:
        title = f"Upcoming timeline  ({self.first:%b %d} – {self.first + 14 * DAY:%b %d})"
        self.section_header(p, title.upper(), "15-DAY SPRINT WINDOW")
        top = self.SECTION + 2
        height = self.HEADER - top
        p.setFont(QtFonts.label_eyebrow())
        caption(p, QRect(14, top, self.x_for(0) - 20, height), "QUEST / REWARD", left=True)
        p.setFont(QtFonts.mono_sm())
        for i in range(15):
            day = self.first + i * DAY
            x = self.x_for(i)
            w = self.x_for(i + 1) - x
            if day == self.today:
                p.fillRect(x, top, w, self.height() - top - 6, QColor(PRIMARY_YELLOW))
            p.fillRect(x, self.HEADER, 1, self.height() - self.HEADER - 6, QColor(GRAPH_GRID_COLOR))
            label = day.strftime("%a %d" if w >= 50 else "%d").upper()
            caption(p, QRect(x, top, w, height), label)
        p.fillRect(2, self.HEADER - 2, self.width() - 8, 2, QColor(INK))
        start = max(0, (dirty.top() - self.HEADER) // self.ROW)
        stop = min(len(self.rows), (dirty.bottom() - self.HEADER) // self.ROW + 1)
        for i in range(start, stop):
            e = self.rows[i]
            y = self.HEADER + i * self.ROW
            p.fillRect(2, y, self.x_for(0) - 2, self.ROW, QColor(SECONDARY_BG))
            if i:
                p.fillRect(2, y, self.width() - 8, 2, QColor(INK))
            p.setFont(QtFonts.label_md())
            caption(p, QRect(14, y + 9, self.x_for(0) - 23, 21), e.title, left=True)
            p.setFont(QtFonts.mono_sm())
            meta = f"{e.difficulty.upper()} +{e.xp} XP · {e.progress}%"
            full = f"{e.category.upper()} · {meta}"
            bounds = QRect(14, y + 32, self.x_for(0) - 23, 21)
            if p.fontMetrics().horizontalAdvance(full) <= bounds.width():
                meta = full
            caption(p, bounds, meta, MUTED_INK, True)
        p.setFont(self.font())
        if not self.spans:
            caption(p, QRect(2, self.HEADER, self.width() - 8, self.ROW), "NO QUESTS IN THIS WINDOW")

    def paint_bar(self, p: QPainter, rect: QRect, span: Span) -> None:
        e = span.entry
        inside = paint_neo_box(p, rect, COLORS[e.status], shadow=2)
        if e.progress:
            p.fillRect(inside.x(), inside.y(), inside.width() * e.progress // 100,
                       inside.height() if e.completed else 5, QColor(SUCCESS_GREEN))
        if e.completed and span.first <= e.completed <= span.last:
            x = self.x_for((e.completed - self.first).days)
            p.fillRect(x + 2, inside.bottom() - 2, self.x_for(1) - self.x_for(0) - 4, 3, QColor(INK))
            center = (x + self.x_for((e.completed - self.first).days + 1)) // 2
            draw_check(p, center, inside.center().y(), CARD_BG)
        label = f"{e.progress}%" if inside.width() >= 54 and not e.completed else ""
        caption(p, inside, ("< " if span.continues_left else "") + label +
                (" >" if span.continues_right else ""), CARD_BG)
