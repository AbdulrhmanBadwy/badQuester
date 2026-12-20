"""Rolling 15-day schedule with one full column per inclusive day."""
from datetime import date

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QColor, QPainter

from src.services.timeline_service import DAY, Span, TimelineEntry, TimelineService
from src.ui_qt.components.calendar_grid import COLORS, ScheduleCanvas, caption, draw_check
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.theme import QtFonts
from src.ui_shared import i18n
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
        """Physical boundary before chronological index (decreasing in RTL)."""
        width = self.width() - self.label_width - 6
        if self.isRightToLeft():
            return 2 + width * (15 - index) // 15
        return 2 + self.label_width + width * index // 15

    @property
    def label_x(self) -> int:
        return self.x_for(0) if self.isRightToLeft() else 2

    @property
    def label_width(self) -> int:
        return min(self.width() // 3, 266)

    def column_bounds(self, index: int) -> tuple[int, int]:
        start, end = self.x_for(index), self.x_for(index + 1)
        return min(start, end), max(start, end)

    def bar_rect(self, row: int, first: date, last: date) -> QRect:
        x, end = sorted((self.x_for((first - self.first).days), self.x_for((last - self.first).days + 1)))
        return QRect(x, self.HEADER + row * self.ROW + 16, end - x, 32)

    def layout_bars(self) -> None:
        self.bars = [(self.bar_rect(self.row_index[s.entry], s.first, s.last), s)
                     for s in self.spans]

    def day_at(self, point: QPoint) -> date | None:
        left, right = sorted((self.x_for(0), self.x_for(15)))
        if not (left <= point.x() < right and
                self.HEADER <= point.y() < self.height() - 6):
            return None
        # Use the actual painted boundaries, including partial-pixel rounding.
        column = next(i for i in range(15) if self.column_bounds(i)[0] <= point.x() < self.column_bounds(i)[1])
        return self.first + column * DAY

    def feedback(self, first: date, last: date) -> list[QRect]:
        row = (self.gesture.rect.y() - self.HEADER) // self.ROW
        first, last = max(self.first, first), min(last, self.first + 14 * DAY)
        return [self.bar_rect(row, first, last)] if first <= last else []

    def paint_grid(self, p: QPainter, dirty: QRect) -> None:
        title = i18n.timeline.window_title(self.first, self.first + 14 * DAY)
        self.section_header(p, title, i18n.timeline.text("window"))
        top = self.SECTION + 2
        height = self.HEADER - top
        p.setFont(QtFonts.label_eyebrow())
        caption(p, QRect(self.label_x + 8, top, self.label_width - 18, height), i18n.timeline.text("quest_reward"), left=True)
        p.setFont(QtFonts.content("mono_sm"))
        for i in range(15):
            day = self.first + i * DAY
            x, end = self.column_bounds(i)
            w = end - x
            if day == self.today:
                p.fillRect(x, top, w, self.height() - top - 6, QColor(PRIMARY_YELLOW))
            p.fillRect(x, self.HEADER, 1, self.height() - self.HEADER - 6, QColor(ThemePalette.colors().grid))
            day_label = f"{i18n.timeline.WEEKDAYS[day.weekday()]} {i18n.core.digits(day.day)}" if w >= 70 else i18n.core.digits(day.day)
            caption(p, QRect(x, top, w, height), day_label, INK if day == self.today else None)
        p.fillRect(2, self.HEADER - 2, self.width() - 8, 2, QColor(ThemePalette.colors().border))
        start = max(0, (dirty.top() - self.HEADER) // self.ROW)
        stop = min(len(self.rows), (dirty.bottom() - self.HEADER) // self.ROW + 1)
        for i in range(start, stop):
            e = self.rows[i]
            y = self.HEADER + i * self.ROW
            label_x = self.label_x
            p.fillRect(label_x, y, self.label_width, self.ROW, QColor(ThemePalette.colors().secondary))
            if i:
                p.fillRect(2, y, self.width() - 8, 2, QColor(ThemePalette.colors().border))
            p.setFont(QtFonts.content("label_md"))
            caption(p, QRect(label_x + 8, y + 9, self.label_width - 18, 21), e.title, left=True)
            p.setFont(QtFonts.content("mono_sm"))
            meta = f"{i18n.core.label(e.difficulty)} {i18n.timeline.xp(e.xp)} · {i18n.timeline.percent(e.progress)}"
            full = f"{i18n.core.label(e.category)} · {meta}"
            bounds = QRect(label_x + 8, y + 32, self.label_width - 18, 21)
            if p.fontMetrics().horizontalAdvance(full) <= bounds.width():
                meta = full
            caption(p, bounds, meta, ThemePalette.colors().muted, True)
        p.setFont(self.font())
        if not self.spans:
            caption(p, QRect(2, self.HEADER, self.width() - 8, self.ROW), i18n.timeline.text("empty_window"))

    def paint_bar(self, p: QPainter, rect: QRect, span: Span) -> None:
        e = span.entry
        inside = paint_neo_box(p, rect, COLORS[e.status], shadow=2)
        if e.progress:
            width = inside.width() * e.progress // 100
            p.fillRect(inside.right() - width + 1 if self.isRightToLeft() else inside.left(), inside.y(), width,
                       inside.height() if e.completed else 5, QColor(ThemePalette.colors().green))
        if e.completed and span.first <= e.completed <= span.last:
            x, end = self.column_bounds((e.completed - self.first).days)
            p.fillRect(x + 2, inside.bottom() - 2, max(1, end - x - 4), 3, QColor(INK))
            center = (x + end) // 2
            draw_check(p, center, inside.center().y(), INK)
        bar_label = i18n.timeline.percent(e.progress) if inside.width() >= 54 and not e.completed else ""
        foreground = INK if e.completed else ThemePalette.colors().on_blue
        caption(p, inside, bar_label, foreground)
        left, right = span.continues_left, span.continues_right
        if self.isRightToLeft():
            left, right = right, left
        if right:
            caption(p, QRect(inside.right() - 9, inside.top(), 10, inside.height()), ">", foreground)
        if left:
            caption(p, QRect(inside.left(), inside.top(), 10, inside.height()), "<", foreground)
