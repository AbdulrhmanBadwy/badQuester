"""NeoToggle — sharp 0px mechanical ON/OFF switch for Stitch Settings preferences."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QStyle, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_shared.tokens import BORDER_WIDTH, CARD_BG, INK, PRIMARY_YELLOW, SECONDARY_BG


class NeoToggle(QAbstractButton):
    """Sharp 0px-radius mechanical ON/OFF toggle painted via QPainter."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        value: bool = False,
        on_change: Callable[[bool], None] | None = None,
        width: int = 48,
        height: int = 24,
    ) -> None:
        super().__init__(parent)
        self._w = max(36, int(width))
        self._h = max(20, int(height))
        self._on_change = on_change
        self.setCheckable(True)
        self.setChecked(bool(value))
        self.setFixedSize(self._w, self._h)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggled.connect(self._handle_toggled)

    def _handle_toggled(self, checked: bool) -> None:
        self.update()
        if self._on_change is not None:
            self._on_change(bool(checked))

    @property
    def value(self) -> bool:
        return self.isChecked()

    def set_value(self, value: bool, notify: bool = False) -> None:
        if not notify:
            self.blockSignals(True)
            self.setChecked(bool(value))
            self.blockSignals(False)
            self.update()
        else:
            self.setChecked(bool(value))

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._w, self._h)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        track_bg = PRIMARY_YELLOW if self.isChecked() else SECONDARY_BG
        inner = paint_neo_box(
            painter,
            self.rect(),
            track_bg,
            shadow=0,
            border_width=BORDER_WIDTH,
        )
        knob_size = max(10, inner.height() - 4)
        knob_y = inner.y() + (inner.height() - knob_size) // 2
        if self.isChecked():
            knob_x = inner.right() - knob_size - 1
            knob_bg = QColor(INK)
        else:
            knob_x = inner.x() + 2
            knob_bg = CARD_BG
        paint_neo_box(
            painter,
            QStyle.visualRect(self.layoutDirection(), inner, QRect(knob_x, knob_y, knob_size, knob_size)),
            knob_bg,
            shadow=0,
            border_width=BORDER_WIDTH,
        )
        painter.end()
