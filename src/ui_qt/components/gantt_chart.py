"""Rolling 15-day schedule with one full column per inclusive day."""
from datetime import date

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QPainter

from src.services.timeline_service import DAY, Span, TimelineEntry, TimelineService
from src.ui_qt.components.calendar_grid import COLORS, ScheduleCanvas, caption
from src.ui_qt.painting import paint_neo_box
from src.ui_shared.tokens import (
    CARD_BG, GRAPH_GRID_COLOR, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG, SUCCESS_GREEN,
)


class GanttChart(ScheduleCanvas):
    HEADER = 38
    ROW = 54

    def __init__(self, entries: list[TimelineEntry], first: date, today: date) -> None:
        super().__init__(first, today)
        self.spans = TimelineService.spans(entries, first, first + 14 * DAY)
        self.setFixedHeight(self.HEADER + max(1, len(self.spans)) * self.ROW + 6)

    def x_for(self, index: int) -> int:
        width = min(self.width() // 3, 266)
        return width + (self.width() - width - 6) * index // 15

    def bar_rect(self, row: int, first: date, last: date) -> QRect:
        x = self.x_for((first - self.first).days)
        end = self.x_for((last - self.first).days + 1)
        return QRect(x, self.HEADER + row * self.ROW + 12, end - x, 30)

    def layout_bars(self) -> None:
        self.bars = [(self.bar_rect(i, s.first, s.last), s) for i, s in enumerate(self.spans)]

    def paint_grid(self, p: QPainter) -> None:
        p.fillRect(2, 2, self.width() - 8, self.HEADER - 2, QColor(INK))
        caption(p, QRect(12, 0, self.x_for(0) - 16, self.HEADER), "QUEST / REWARD", CARD_BG, True)
        for i in range(15):
            day = self.first + i * DAY
            x = self.x_for(i)
            w = self.x_for(i + 1) - x
            if day == self.today:
                p.fillRect(x, 2, w, self.height() - 8, QColor(PRIMARY_YELLOW))
            p.fillRect(x, self.HEADER, 1, self.height() - self.HEADER - 6, QColor(GRAPH_GRID_COLOR))
            label = day.strftime("%a %d" if w >= 50 else "%d").upper()
            caption(p, QRect(x, 0, w, self.HEADER), label, INK if day == self.today else CARD_BG)
        for i, span in enumerate(self.spans):
            e = span.entry
            y = self.HEADER + i * self.ROW
            p.fillRect(2, y, self.x_for(0) - 2, self.ROW, QColor(SECONDARY_BG))
            p.fillRect(2, y, self.width() - 8, 1, QColor(INK))
            caption(p, QRect(11, y + 5, self.x_for(0) - 19, 21), e.title, left=True)
            caption(p, QRect(11, y + 26, self.x_for(0) - 19, 21),
                    f"{e.difficulty.upper()}  +{e.xp} XP  ·  {e.progress}%", MUTED_INK, True)
        if not self.spans:
            caption(p, QRect(2, self.HEADER, self.width() - 8, self.ROW), "NO QUESTS IN THIS WINDOW")

    def paint_bar(self, p: QPainter, rect: QRect, span: Span) -> None:
        e = span.entry
        inside = paint_neo_box(p, rect, COLORS[e.status])
        if e.progress:
            p.fillRect(inside.x(), inside.y(), inside.width() * e.progress // 100,
                       inside.height() if e.completed else 5, QColor(SUCCESS_GREEN))
        if e.completed and span.first <= e.completed <= span.last:
            x = self.x_for((e.completed - self.first).days)
            p.fillRect(x + 2, inside.bottom() - 2, self.x_for(1) - self.x_for(0) - 4, 3, QColor(INK))
        label = f"{e.progress}%" if inside.width() >= 54 else "✓" if e.completed else ""
        caption(p, inside, ("< " if span.continues_left else "") + label +
                (" >" if span.continues_right else ""), CARD_BG)
