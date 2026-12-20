"""NeoProgressBar — crisp 2px-bordered Neo-Brutalist progress bar with internal fill divider."""

from __future__ import annotations

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QStyle, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_shared.tokens import BORDER_WIDTH, INK, PRIMARY_YELLOW, SECONDARY_BG


class NeoProgressBar(QWidget):
    """Sharp 0px-radius Neo-Brutalist progress bar painted directly via QPainter."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        percentage: float = 0.0,
        height: int = 16,
        fill_color: str = PRIMARY_YELLOW,
        track_color: str = SECONDARY_BG,
    ) -> None:
        super().__init__(parent)
        self._percentage = max(0.0, min(100.0, float(percentage)))
        self._fill_color = fill_color
        self._track_color = track_color
        self._bar_height = max(8, int(height))

        self.setFixedHeight(self._bar_height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    @property
    def percentage(self) -> float:
        return self._percentage

    def set_progress(self, percentage: float, fill_color: str | None = None) -> None:
        self._percentage = max(0.0, min(100.0, float(percentage)))
        if fill_color is not None:
            self._fill_color = fill_color
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(120, self._bar_height)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        inner = paint_neo_box(
            painter,
            self.rect(),
            self._track_color,
            shadow=0,
            border_width=BORDER_WIDTH,
        )
        if self._percentage > 0.0 and inner.width() > 0 and inner.height() > 0:
            fill_w = int(round(inner.width() * (self._percentage / 100.0)))
            fill_w = max(1, min(inner.width(), fill_w))
            fill_rect = QRect(inner.x(), inner.y(), fill_w, inner.height())
            painter.fillRect(QStyle.visualRect(self.layoutDirection(), inner, fill_rect), QColor(ThemePalette.surface(self._fill_color)))
            if fill_w < inner.width():
                div_w = min(BORDER_WIDTH, inner.width() - fill_w)
                painter.fillRect(
                    QStyle.visualRect(self.layoutDirection(), inner,
                                      QRect(inner.x() + fill_w, inner.y(), div_w, inner.height())),
                    QColor(ThemePalette.colors().border),
                )
        painter.end()
