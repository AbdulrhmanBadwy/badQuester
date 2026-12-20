"""NeoBarChart — Neo-Brutalist vertical bar chart with 24px graph grid and 2px ink bars."""

from __future__ import annotations

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QStyle, QToolTip, QWidget

from src.ui_qt.painting import paint_neo_box
from src.ui_qt.painting.text import draw_text
from src.ui_qt.theme import QtFonts
from src.ui_shared.charts import BarSpec
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    GRAPH_GRID_COLOR,
    GRAPH_GRID_STEP,
    INK,
    SECONDARY_BG,
)


class NeoBarChart(QWidget):
    """Vertical bar chart painted directly via QPainter with 24px grid & 2px ink borders."""

    def __init__(
        self,
        bars: list[BarSpec],
        parent: QWidget | None = None,
        *,
        height: int = 236,
    ) -> None:
        super().__init__(parent)
        self._bars: list[BarSpec] = list(bars)
        self._chart_height = max(120, int(height))
        self.last_bar_rects: list[QRect] = []

        self.setFixedHeight(self._chart_height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self._update_description()
        self._rebuild_paint_resources()

    def _update_description(self) -> None:
        self.setAccessibleDescription(' · '.join(f'{bar.label}: {bar.value_text}' for bar in self._bars))

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        for bar, rect in zip(self._bars, self.last_bar_rects):
            if rect.contains(event.position().toPoint()):
                QToolTip.showText(event.globalPosition().toPoint(), f'{bar.label}: {bar.value_text}', self)
                break
        else:
            QToolTip.hideText()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        QToolTip.hideText()
        super().leaveEvent(event)

    def _rebuild_paint_resources(self) -> None:
        self._mono_font = QtFonts.mono_sm()
        self._emphasis_font = QFont(self._mono_font)
        # The verified Palestine face is Regular only: never synthesize bold.
        self._emphasis_font.setWeight(QFont.Weight.Normal if QtFonts.language == "ar" else QFont.Weight.Bold)


    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._rebuild_paint_resources()

    @property
    def bars(self) -> list[BarSpec]:
        return list(self._bars)

    def set_bars(self, bars: list[BarSpec]) -> None:
        self._bars = list(bars)
        self._update_description()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(360, self._chart_height)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        self.last_bar_rects = []
        w = self.width()
        h = self.height()
        if w <= 4 or h <= 4:
            return

        painter = QPainter(self)
        inner = paint_neo_box(painter, self.rect(), CARD_BG, shadow=0, border_width=BORDER_WIDTH)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # 24px `.graph-grid` background lines
        painter.setPen(QColor(ThemePalette.colors().grid))
        for x in range(inner.left() + GRAPH_GRID_STEP, inner.right(), GRAPH_GRID_STEP):
            painter.drawLine(x, inner.top(), x, inner.bottom())
        for y in range(inner.top() + GRAPH_GRID_STEP, inner.bottom(), GRAPH_GRID_STEP):
            painter.drawLine(inner.left(), y, inner.right(), y)

        if not self._bars:
            painter.end()
            return

        pad_x = 18
        pad_top = 14
        pad_bottom = 12
        value_label_h = 18
        axis_label_h = 20
        gap = 12 if len(self._bars) >= 7 else 16

        count = len(self._bars)
        usable_w = max(1, inner.width() - 2 * pad_x)
        bar_w = max(12, int((usable_w - gap * (count - 1)) / count))
        total_bars_w = bar_w * count + gap * (count - 1)
        start_x = inner.left() + (inner.width() - total_bars_w) // 2

        baseline_y = inner.bottom() - pad_bottom - axis_label_h
        max_bar_h = max(20, baseline_y - (inner.top() + pad_top + value_label_h))
        max_val = max((b.value for b in self._bars), default=0)

        for idx, bar in enumerate(self._bars):
            x0 = start_x + idx * (bar_w + gap)
            x0 = QStyle.visualRect(self.layoutDirection(), self.rect(), QRect(x0, 0, bar_w, 1)).x()
            if max_val > 0 and bar.value > 0:
                bar_h = max(8, int(round((bar.value / max_val) * (max_bar_h * 0.92))))
            else:
                bar_h = 4
            y0 = baseline_y - bar_h
            bar_rect = QRect(x0, y0, bar_w, bar_h)
            self.last_bar_rects.append(bar_rect)

            # Value label above bar
            painter.setFont(self._mono_font)
            painter.setPen(QColor(ThemePalette.colors().ink))
            val_rect = QRect(x0 - 8, y0 - value_label_h - 4, bar_w + 16, value_label_h)
            draw_text(painter,
                val_rect,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                bar.value_text,
            )

            # Crisp 2px ink-bordered vertical bar
            fill = bar.fill_color if bar.value > 0 else SECONDARY_BG
            paint_neo_box(painter, bar_rect, fill, shadow=0, border_width=BORDER_WIDTH)

            # Axis label below baseline
            painter.setFont(self._emphasis_font if bar.emphasize_label else self._mono_font)
            painter.setPen(QColor(ThemePalette.colors().ink))
            axis_rect = QRect(x0 - 8, baseline_y + 6, bar_w + 16, axis_label_h)
            draw_text(painter,
                axis_rect,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                bar.label,
            )

        painter.end()
