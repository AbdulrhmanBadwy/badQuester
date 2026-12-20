"""NeoBadge — single painted 2px-bordered status or numeric XP tag."""

from __future__ import annotations

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.painting.text import draw_text, text_height
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.tokens import BADGE_STYLES, BORDER_WIDTH


class NeoBadge(QWidget):
    """Sharp 0px-radius 2px-bordered Neo-Brutalist tag widget."""

    BADGE_STYLES = BADGE_STYLES

    def __init__(
        self,
        text: str,
        parent: QWidget | None = None,
        *,
        variant: str = "yellow",
        padx: int = 8,
        pady: int = 3,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._variant = variant if variant in self.BADGE_STYLES else "neutral"
        self._padx = int(padx)
        self._pady = int(pady)

        self.setFont(QtFonts.mono_sm())
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    @property
    def text(self) -> str:
        return self._text

    @property
    def variant(self) -> str:
        return self._variant

    def set_badge(self, text: str, variant: str | None = None) -> None:
        self._text = text
        if variant is not None and variant in self.BADGE_STYLES:
            self._variant = variant
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        w = fm.horizontalAdvance(self._text) + 2 * self._padx + 2 * BORDER_WIDTH + 2
        h = text_height(self.font(), self._text) + 2 * self._pady + 2 * BORDER_WIDTH
        return QSize(max(24, w), max(20, h))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        bg, fg = ThemePalette.badge(self._variant)
        painter = QPainter(self)
        inner = paint_neo_box(
            painter,
            self.rect(),
            QColor(bg),
            shadow=0,
            border_width=BORDER_WIDTH,
        )
        painter.setFont(self.font())
        painter.setPen(QColor(fg))
        draw_text(painter, inner, Qt.AlignmentFlag.AlignCenter, self._text)
        painter.end()
