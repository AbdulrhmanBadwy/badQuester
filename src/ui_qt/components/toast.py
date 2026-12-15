"""NeoToast — inline Neo-Brutalist notification banner with auto-dismiss timer."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    ERROR_BG,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SUCCESS_BG,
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
    """Inline 2px-bordered Neo-Brutalist toast bar matching Tk's notification banner."""

    dismissed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bg_color = QColor(SUCCESS_BG)
        self._fg_color = ON_SUCCESS_BG

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide_toast)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16 + BORDER_WIDTH, 8 + BORDER_WIDTH, 16 + BORDER_WIDTH, 8 + BORDER_WIDTH)
        layout.setSpacing(12)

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

    def show_toast(
        self,
        message: str,
        *,
        kind: str = "success",
        duration_ms: int = 4500,
    ) -> None:
        self._timer.stop()

        if kind == "error":
            bg, fg, prefix = ERROR_BG, ON_ERROR_BG, "ERROR // "
        elif kind == "level_up":
            bg, fg, prefix = PRIMARY_YELLOW, ON_PRIMARY_YELLOW, "LEVEL UP // "
        else:
            bg, fg, prefix = SUCCESS_BG, ON_SUCCESS_BG, "OK // "

        self._bg_color = QColor(bg)
        self._fg_color = fg
        self.message_label.setText(f"{prefix}{message}")
        self.message_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.dismiss_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.setVisible(True)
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
            shadow=0,
            border_width=BORDER_WIDTH,
        )
        painter.end()
