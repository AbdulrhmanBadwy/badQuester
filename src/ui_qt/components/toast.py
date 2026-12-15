"""NeoToast — floating Neo-Brutalist notification with auto-dismiss timer."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_SHADOW_OFFSET,
    ERROR_BG,
    ERROR_RED,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SECONDARY_BLUE,
    SUCCESS_BG,
    SUCCESS_GREEN,
)


class _DismissLabel(QLabel):
    def __init__(self, on_dismiss, parent: QWidget | None = None) -> None:
        super().__init__("[DISMISS]", parent)
        self._on_dismiss = on_dismiss
        self.setFont(QtFonts.mono_sm())
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            play_ui_sound("click")
            self._on_dismiss()
            return
        super().mousePressEvent(event)


class NeoToast(QWidget):
    """Bottom-right notification overlay with a clickable dismiss action."""

    dismissed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bg_color = QColor(SUCCESS_BG)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide_toast)

        layout = QHBoxLayout(self)
        x, y = 16 + BORDER_WIDTH, 8 + BORDER_WIDTH
        layout.setContentsMargins(x, y, x + CARD_SHADOW_OFFSET, y + CARD_SHADOW_OFFSET)
        layout.setSpacing(12)

        self.status_square = QWidget(self)
        self.status_square.setFixedSize(12, 12)
        layout.addWidget(self.status_square)

        self.message_label = QLabel("", self)
        self.message_label.setFont(QtFonts.label_md())
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label, 1)

        self.dismiss_label = _DismissLabel(self.hide_toast, self)
        layout.addWidget(self.dismiss_label, 0, Qt.AlignmentFlag.AlignRight)

        self.setVisible(False)

    @property
    def text(self) -> str:
        return self.message_label.text()

    def position_overlay(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        margin = 24
        width = min(520, parent.width() - 2 * margin, self.sizeHint().width())
        height = self.heightForWidth(width)
        self.setGeometry(parent.width() - width - margin, parent.height() - height - margin, width, height)

    def show_toast(
        self,
        message: str,
        *,
        kind: str = "success",
        duration_ms: int = 4500,
    ) -> None:
        self._timer.stop()

        if kind == "error":
            bg, fg, status, prefix = ERROR_BG, ON_ERROR_BG, ERROR_RED, "ERROR // "
        elif kind == "level_up":
            bg, fg, status, prefix = PRIMARY_YELLOW, ON_PRIMARY_YELLOW, SECONDARY_BLUE, "LEVEL UP // "
        else:
            bg, fg, status, prefix = SUCCESS_BG, ON_SUCCESS_BG, SUCCESS_GREEN, "OK // "

        self._bg_color = QColor(bg)
        self.status_square.setStyleSheet(f"background-color: {status};")
        self.message_label.setText(f"{prefix}{message}")
        self.message_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.dismiss_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.setVisible(True)
        self.position_overlay()
        self.raise_()
        self.update()

        if duration_ms > 0:
            self._timer.start(int(duration_ms))

    def hide_toast(self) -> None:
        self._timer.stop()
        was_visible = self.isVisible()
        self.setVisible(False)
        if was_visible:
            self.dismissed.emit()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        paint_neo_box(
            painter,
            self.rect(),
            self._bg_color,
            shadow=CARD_SHADOW_OFFSET,
            border_width=BORDER_WIDTH,
        )
        painter.end()
