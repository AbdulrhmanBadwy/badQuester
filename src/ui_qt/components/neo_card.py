"""NeoCard — 0px-radius Neo-Brutalist card with 2px ink border and hard offset shadow."""

from __future__ import annotations

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QFrame, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_shared.tokens import BORDER_WIDTH, CARD_BG, CARD_SHADOW_OFFSET, INK


class NeoCard(QFrame):
    """Single-widget Neo-Brutalist card painting its own border and 4px hard offset shadow."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        bg: str = CARD_BG,
        graph_grid: bool = False,
        padding: int | tuple[int, int] = 18,
        shadow_offset: int = CARD_SHADOW_OFFSET,
        border_width: int = BORDER_WIDTH,
        border_color: str = INK,
        dark_bg: str | None = None,
        dark_border: str | None = None,
    ) -> None:
        super().__init__(parent)
        self._graph_grid = graph_grid
        self._dark_bg = dark_bg
        self._dark_border = dark_border
        self._surface_bg = bg
        self._border_color = None if border_color == INK else border_color
        self._shadow_offset = max(0, int(shadow_offset))
        self._border_width = max(0, int(border_width))

        if isinstance(padding, tuple):
            pad_x, pad_y = padding
        else:
            pad_x = pad_y = int(padding)

        self._pad_x = pad_x
        self._pad_y = pad_y

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setAutoFillBackground(False)
        self._sync_margins()

    def _sync_margins(self) -> None:
        bw = self._border_width
        off = self._shadow_offset
        self.setContentsMargins(
            bw + self._pad_x + (off if self.isRightToLeft() else 0),
            bw + self._pad_y,
            bw + self._pad_x + (0 if self.isRightToLeft() else off),
            bw + self._pad_y + off,
        )

    @property
    def shadow_offset(self) -> int:
        return self._shadow_offset

    @property
    def border_width(self) -> int:
        return self._border_width

    @property
    def surface_bg(self) -> str:
        if self._dark_bg and ThemePalette.mode() == "dark":
            return self._dark_bg
        return ThemePalette.surface(self._surface_bg).upper()

    def set_surface_bg(self, color: str) -> None:
        """Update the card's inner fill color and repaint."""
        self._surface_bg = color
        self.update()

    def set_shadow_offset(self, offset: int) -> None:
        self._shadow_offset = max(0, int(offset))
        self._sync_margins()
        self.update()

    def event(self, ev: QEvent) -> bool:
        handled = super().event(ev)
        if ev.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange, QEvent.Type.LayoutDirectionChange):
            self._sync_margins()
        return handled

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        inner = paint_neo_box(
            painter,
            self.rect(),
            QColor(self.surface_bg),
            shadow=self._shadow_offset,
            border_width=self._border_width,
            border_color=(self._dark_border or self._border_color) if ThemePalette.mode() == "dark" else self._border_color,
        )
        if self._graph_grid:
            grid = QColor(ThemePalette.colors().border)
            grid.setAlpha(15)
            for x in range(inner.left() + 24, inner.right(), 24):
                painter.fillRect(x, inner.top(), 1, inner.height(), grid)
            for y in range(inner.top() + 24, inner.bottom(), 24):
                painter.fillRect(inner.left(), y, inner.width(), 1, grid)
        painter.end()
