"""NeoToast — floating Neo-Brutalist notification with auto-dismiss timer."""

from __future__ import annotations

from html import escape
import re

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen, QPolygon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH, CARD_BG, CARD_SHADOW_OFFSET, ERROR_BG, ERROR_RED, INK,
    PRIMARY_YELLOW, SECONDARY_BLUE, SUCCESS_BG, SUCCESS_GREEN,
)


class NeoToast(QWidget):
    """Floating action summary with a keyboard-accessible dismiss button."""

    dismissed = Signal()
    STYLES = {
        "success": ("Done", SUCCESS_BG, SUCCESS_GREEN),
        "error": ("Something went wrong", ERROR_BG, ERROR_RED),
        "level_up": ("Level up", PRIMARY_YELLOW, INK),
        "info": ("Update", CARD_BG, SECONDARY_BLUE),
    }

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.kind = "success"
        self._message = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide_toast)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(66, 14, 12 + CARD_SHADOW_OFFSET, 14 + CARD_SHADOW_OFFSET)
        layout.setSpacing(12)
        self.copy_layout = QVBoxLayout()
        self.copy_layout.setSpacing(3)
        self.title_label = QLabel(self)
        self.title_label.setFont(QtFonts.label_md())
        self.message_label = QLabel(self)
        self.message_label.setFont(QtFonts.body_md())
        for label in (self.title_label, self.message_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            policy = label.sizePolicy()
            policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
            label.setSizePolicy(policy)
            self.copy_layout.addWidget(label)
        layout.addLayout(self.copy_layout, 1)

        self.dismiss_label = QPushButton("×", self)
        self.dismiss_label.setAccessibleName("Dismiss notification")
        self.dismiss_label.setToolTip("Dismiss notification")
        self.dismiss_label.setFixedSize(28, 28)
        self.dismiss_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dismiss_label.setStyleSheet(
            f"QPushButton {{ background: {CARD_BG}; color: {INK}; border: 2px solid {INK};"
            " border-radius: 0px; font: bold 18px 'Segoe UI'; padding: 0; }"
            f"QPushButton:hover, QPushButton:focus {{ background: {INK}; color: {CARD_BG}; }}"
        )
        self.dismiss_label.clicked.connect(self._dismiss)
        layout.addWidget(self.dismiss_label, 0, Qt.AlignmentFlag.AlignTop)
        self.hide()

    def _dismiss(self) -> None:
        play_ui_sound("click")
        self.hide_toast()

    @property
    def text(self) -> str:
        return f"{self.title_label.text()}\n{self._message}"

    def position_overlay(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        margin = 24
        width = min(440, parent.width() - 2 * margin)
        layout = self.layout()
        margins = layout.contentsMargins()
        available = width - margins.left() - margins.right() - layout.spacing() - self.dismiss_label.width()
        # QLabel wraps at spaces. Keep long filenames and unbroken titles inside the card.
        metrics = self.message_label.fontMetrics()
        detail = re.sub(
            r"\S+", lambda match: metrics.elidedText(match[0], Qt.TextElideMode.ElideMiddle, available - 4),
            self._message,
        )
        self.message_label.setText(detail)
        if self.message_label.heightForWidth(available) > parent.height() // 2:
            detail = metrics.elidedText(" ".join(detail.split()), Qt.TextElideMode.ElideMiddle, available * 4)
            self.message_label.setText(detail)
        self.message_label.setToolTip(f"<p>{escape(self._message)}</p>" if detail != self._message else "")
        height = margins.top() + margins.bottom() + self.copy_layout.spacing()
        height += sum(label.heightForWidth(available) for label in (self.title_label, self.message_label))
        height = max(68, height)
        self.setGeometry(parent.width() - width - margin, parent.height() - height - margin, width, height)

    def show_toast(
        self,
        message: str,
        *,
        kind: str = "success",
        duration_ms: int = 4500,
        title: str | None = None,
    ) -> None:
        self._timer.stop()
        self.kind = kind if kind in self.STYLES else "success"
        self.title_label.setText((title or self.STYLES[self.kind][0]).upper())
        self._message = message
        self.setAccessibleName(self.text)
        self.show()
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
        _, background, accent = self.STYLES[self.kind]
        with QPainter(self) as painter:
            paint_neo_box(painter, self.rect(), background, shadow=CARD_SHADOW_OFFSET)
            icon = QRect(14, 14, 38, 38)
            paint_neo_box(painter, icon, accent, border_width=BORDER_WIDTH)
            painter.translate(icon.center())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            color = QColor(PRIMARY_YELLOW if self.kind == "level_up" else CARD_BG)
            painter.setPen(QPen(color, 3))
            if self.kind == "success":
                painter.drawPolyline(QPolygon([QPoint(-8, 0), QPoint(-2, 6), QPoint(9, -6)]))
            elif self.kind == "level_up":
                for y in (-2, 6):
                    painter.drawPolyline(QPolygon([QPoint(-7, y), QPoint(0, y - 5), QPoint(7, y)]))
            else:
                if self.kind == "info":
                    painter.rotate(180)
                painter.fillRect(-2, -9, 4, 12, color)
                painter.fillRect(-2, 6, 4, 4, color)
