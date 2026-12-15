"""NeoCheckBox — 20x20 sharp 0px-radius Neo-Brutalist checkbox with 2px miter checkmark."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen, QPolygonF
from PySide6.QtWidgets import QAbstractButton, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_shared.tokens import BORDER_WIDTH, CARD_BG, INK, PRIMARY_YELLOW, SECONDARY_BG


class NeoCheckBox(QAbstractButton):
    """Sharp 0px-radius Neo-Brutalist checkbox painted with QPainter."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        checked: bool = False,
        on_toggle: Callable[[bool], None] | None = None,
        size: int = 20,
        enabled: bool = True,
    ) -> None:
        super().__init__(parent)
        self._box_size = max(16, int(size))
        self.setCheckable(True)
        self.setChecked(bool(checked))
        self.setEnabled(bool(enabled))
        self.setFixedSize(self._box_size, self._box_size)
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
        )
        if on_toggle is not None:
            self.toggled.connect(on_toggle)

    @property
    def checked(self) -> bool:
        return self.isChecked()

    def set_checked(self, checked: bool) -> None:
        self.blockSignals(True)
        self.setChecked(bool(checked))
        self.blockSignals(False)
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._box_size, self._box_size)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        if not self.isEnabled():
            surface = SECONDARY_BG
        elif self.isChecked():
            surface = PRIMARY_YELLOW
        else:
            surface = CARD_BG

        paint_neo_box(painter, self.rect(), surface, shadow=0, border_width=BORDER_WIDTH)

        if self.isChecked():
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            pen = QPen(QColor(INK))
            pen.setWidthF(2.2)
            pen.setCapStyle(Qt.PenCapStyle.SquareCap)
            pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            painter.setPen(pen)
            s = float(self._box_size)
            poly = QPolygonF(
                [
                    QPointF(s * 0.24, s * 0.52),
                    QPointF(s * 0.43, s * 0.72),
                    QPointF(s * 0.78, s * 0.30),
                ]
            )
            painter.drawPolyline(poly)
        painter.end()
