"""NeoButton — single painted QAbstractButton with mechanical press shift & zero-lag sound."""

from __future__ import annotations

from typing import Callable

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.painting.text import draw_text, text_height
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    BUTTON_VARIANTS,
    CONTROL_SHADOW_OFFSET,
    MUTED_INK,
    SECONDARY_BG,
)


class NeoButton(QAbstractButton):
    """Tactile Neo-Brutalist button with 2px border, 2px hard shadow, and mechanical click."""

    VARIANTS = BUTTON_VARIANTS

    def __init__(
        self,
        text: str,
        parent: QWidget | None = None,
        *,
        command: Callable[[], None] | None = None,
        variant: str = "primary",
        padx: int = 14,
        pady: int = 7,
        enabled: bool = True,
        shadow_offset: int = CONTROL_SHADOW_OFFSET,
        font: QFont | None = None,
        click_sound: str | None = "click",
    ) -> None:
        super().__init__(parent)
        self._variant = variant if variant in self.VARIANTS else "primary"
        self._padx = int(padx)
        self._pady = int(pady)
        self._shadow_offset = max(0, int(shadow_offset))
        self._click_sound = click_sound
        self._hovered = False
        self._press_sound_played = False

        self.setText(text)
        self.setFont(font if font is not None else QtFonts.label_md())
        self.setEnabled(bool(enabled))
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
        )
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        if command is not None:
            # QAbstractButton.clicked emits a bool (`checked=False`); swallow it so
            # lambdas with default-arg captures (e.g. `lambda q_id=qid: ...`) never
            # have their first parameter overwritten with False.
            self.clicked.connect(lambda _checked=False, cb=command: cb())

    @property
    def variant(self) -> str:
        return self._variant

    @property
    def shadow_offset(self) -> int:
        return self._shadow_offset

    def set_text(self, text: str) -> None:
        self.setText(text)
        self.updateGeometry()
        self.update()

    def set_enabled(self, enabled: bool) -> None:
        self.setEnabled(bool(enabled))
        self._hovered = False
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
        )
        self.update()

    def set_variant(self, variant: str) -> None:
        if variant in self.VARIANTS:
            self._variant = variant
            self.update()

    def invoke(self) -> None:
        """Programmatically trigger the button action if enabled."""
        if not self.isEnabled():
            return
        if self._click_sound is not None:
            play_ui_sound(self._click_sound)
        self.click()

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        text_w = fm.horizontalAdvance(self.text())
        text_h = text_height(self.font(), self.text())
        w = text_w + 2 * self._padx + 2 * BORDER_WIDTH + self._shadow_offset + 2
        h = text_h + 2 * self._pady + 2 * BORDER_WIDTH + self._shadow_offset
        return QSize(max(44, w), max(30, h))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        if self.isEnabled():
            self._hovered = True
            self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        if self._hovered:
            self._hovered = False
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            self._press_sound_played = False
            if self._click_sound == "click":
                play_ui_sound("click")
                self._press_sound_played = True
        super().mousePressEvent(event)
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        was_down = self.isDown()
        inside = self.rect().contains(event.position().toPoint())
        if (
            self.isEnabled()
            and event.button() == Qt.MouseButton.LeftButton
            and was_down
            and inside
            and not self._press_sound_played
            and self._click_sound not in (None, "click")
        ):
            play_ui_sound(self._click_sound)
        self._press_sound_played = False
        super().mouseReleaseEvent(event)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        off = self._shadow_offset

        if not self.isEnabled():
            disabled_rect = QRect(off if self.isRightToLeft() else 0, 0, max(0, self.width() - off), max(0, self.height() - off))
            inner = paint_neo_box(
                painter,
                disabled_rect,
                SECONDARY_BG,
                shadow=0,
                border_width=BORDER_WIDTH,
            )
            fg = QColor(ThemePalette.colors().muted)
        else:
            default_bg, default_fg, hover_bg, hover_fg = (
                ThemePalette.button(self._variant) if self._variant in BUTTON_VARIANTS
                else self.VARIANTS[self._variant]
            )
            bg = hover_bg if self._hovered else default_bg
            fg = QColor(hover_fg if self._hovered else default_fg)
            inner = paint_neo_box(
                painter,
                self.rect(),
                QColor(bg),
                shadow=off,
                border_width=BORDER_WIDTH,
                pressed=self.isDown(),
            )

        painter.setFont(self.font())
        painter.setPen(fg)
        draw_text(painter, inner, Qt.AlignmentFlag.AlignCenter, self.text())
        painter.end()
