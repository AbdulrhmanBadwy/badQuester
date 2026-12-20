"""NeoEyebrow — single painted section header eyebrow (12x12 bordered square + label)."""

from __future__ import annotations

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QStyle, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.painting.text import draw_text, text_height
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.tokens import BORDER_WIDTH, INK, PRIMARY_YELLOW


class NeoEyebrow(QWidget):
    """Stitch section eyebrow: crisp 12x12 bordered square + uppercase headline label."""

    SQUARE_SIZE: int = 12
    GAP: int = 8

    def __init__(
        self,
        text: str,
        parent: QWidget | None = None,
        *,
        square_color: str = PRIMARY_YELLOW,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._square_color = square_color
        self.setFont(QtFonts.label_eyebrow())
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    @property
    def text(self) -> str:
        return self._text

    def set_text(self, text: str) -> None:
        self._text = text
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        w = self.SQUARE_SIZE + self.GAP + fm.horizontalAdvance(self._text) + 4
        h = max(self.SQUARE_SIZE, text_height(self.font(), self._text)) + 2
        return QSize(w, h)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        sq_y = (self.height() - self.SQUARE_SIZE) // 2
        paint_neo_box(
            painter,
            QStyle.visualRect(self.layoutDirection(), self.rect(), QRect(0, sq_y, self.SQUARE_SIZE, self.SQUARE_SIZE)),
            self._square_color,
            shadow=0,
            border_width=BORDER_WIDTH,
        )
        painter.setFont(self.font())
        painter.setPen(QColor(ThemePalette.colors().ink))
        text_rect = QRect(
            self.SQUARE_SIZE + self.GAP,
            0,
            max(0, self.width() - self.SQUARE_SIZE - self.GAP),
            self.height(),
        )
        draw_text(painter,
            QStyle.visualRect(self.layoutDirection(), self.rect(), text_rect),
            Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if self.isRightToLeft() else Qt.AlignmentFlag.AlignLeft),
            self._text,
        )
        painter.end()
