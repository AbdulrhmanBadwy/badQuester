"""NeoTabs — connected horizontal Neo-Brutalist tab strip matching Stitch tabs."""

from __future__ import annotations

from typing import Callable

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QSizePolicy, QStyle, QWidget

from src.ui_qt.painting.icons import draw_tab_icon
from src.ui_qt.painting.neo import paint_tab_segment
from src.ui_qt.painting.text import draw_text, text_height
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CONTROL_SHADOW_OFFSET,
    INK,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
)


class _NeoTabButton(QAbstractButton):
    def __init__(
        self,
        key: str,
        label: str,
        parent: QWidget | None = None,
        *,
        first: bool,
        icon_kind: str | None = None,
        padx: int = 12,
        pady: int = 6,
    ) -> None:
        super().__init__(parent)
        self.key = key
        self._first = first
        self._icon_kind = icon_kind
        self._padx = padx
        self._pady = pady
        self._min_pad = 4
        self._compact = False
        self._hovered = False
        self._normal_font = QtFonts.label_md()
        self._compact_font = QFont(self._normal_font)
        self._compact_font.setPixelSize(10)
        self._compact_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.0)
        self.setCheckable(True)
        self.setText(label)
        self.setFont(self._normal_font)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def set_padx(self, padx: int) -> None:
        new_pad = max(2, int(padx))
        if new_pad != self._padx:
            self._padx = new_pad
            self.updateGeometry()
            self.update()

    def set_compact(self, compact: bool) -> None:
        if compact != self._compact:
            self._compact = compact
            self._min_pad = 2 if compact else 4
            self.setFont(self._compact_font if compact else self._normal_font)
            self.updateGeometry()
            self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return self._size_for_padding(self._padx)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self._size_for_padding(min(self._padx, self._min_pad))

    def _size_for_padding(self, pad: int) -> QSize:
        fm = QFontMetrics(self.font())
        icon_w = 18 if self._icon_kind else 0
        edges = 2 if self._first else 1
        w = icon_w + fm.horizontalAdvance(self.text()) + 2 * pad + edges * BORDER_WIDTH + 2
        h = max(16, text_height(self.font(), self.text())) + 2 * self._pady + 2 * BORDER_WIDTH
        return QSize(w, h)

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            play_ui_sound("click")
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        if self.isChecked():
            bg, fg = PRIMARY_YELLOW, ON_PRIMARY_YELLOW
        elif self._hovered:
            bg, fg = SECONDARY_BG, ThemePalette.colors().ink
        else:
            bg, fg = CARD_BG, ThemePalette.colors().ink

        painter = QPainter(self)
        inner = paint_tab_segment(painter, self.rect(), bg, first=self._first)

        text_rect = QRect(inner)
        if self._icon_kind:
            icon_rect = QRect(inner.x() + self._padx - 2, inner.y() + (inner.height() - 14) // 2, 14, 14)
            text_rect.setLeft(icon_rect.right() + 6)
            icon_rect = QStyle.visualRect(self.layoutDirection(), inner, icon_rect)
            text_rect = QStyle.visualRect(self.layoutDirection(), inner, text_rect)
            draw_tab_icon(painter, icon_rect, self._icon_kind, fg)

        painter.setFont(self.font())
        painter.setPen(QColor(fg))
        align = Qt.AlignmentFlag.AlignVCenter | (
            (Qt.AlignmentFlag.AlignRight if self.isRightToLeft() else Qt.AlignmentFlag.AlignLeft)
            if self._icon_kind else Qt.AlignmentFlag.AlignCenter
        )
        draw_text(painter, text_rect, align, self.text())
        painter.end()


class NeoTabs(QWidget):
    """Horizontal connected tab strip with 2px ink borders and hard 2px bottom-right shadow."""

    def __init__(
        self,
        tabs: list[tuple[str, str]] | list[tuple[str, str, str | None]],
        on_select: Callable[[str], None] | None = None,
        parent: QWidget | None = None,
        *,
        initial_key: str | None = None,
        padx: int = 12,
        pady: int = 6,
    ) -> None:
        super().__init__(parent)
        self._on_select = on_select
        self._buttons: dict[str, _NeoTabButton] = {}
        self._active_key: str = ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(CONTROL_SHADOW_OFFSET if self.isRightToLeft() else 0, 0,
                                  0 if self.isRightToLeft() else CONTROL_SHADOW_OFFSET, CONTROL_SHADOW_OFFSET)
        layout.setSpacing(0)

        for item in tabs:
            if len(item) == 3:
                key, label, icon_kind = item  # type: ignore[misc]
            else:
                key, label = item  # type: ignore[misc]
                icon_kind = None
            btn = _NeoTabButton(
                key, label, self, first=not self._buttons, icon_kind=icon_kind, padx=padx, pady=pady
            )
            btn.clicked.connect(lambda _checked=False, k=key: self.select(k, notify=True))
            self._buttons[key] = btn
            layout.addWidget(btn)

        first_key = initial_key if initial_key in self._buttons else next(iter(self._buttons), "")
        if first_key:
            self.select(first_key, notify=False)

        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

    def set_horizontal_padding(self, padx: int) -> None:
        for btn in self._buttons.values():
            btn.set_padx(padx)
        self.updateGeometry()
        self.update()

    def set_compact_mode(self, compact: bool) -> None:
        for btn in self._buttons.values():
            btn.set_compact(compact)
        self.updateGeometry()
        self.update()

    @property
    def active_key(self) -> str:
        return self._active_key

    def select(self, key: str, *, notify: bool = True) -> None:
        if key not in self._buttons:
            return
        self._active_key = key
        for k, btn in self._buttons.items():
            btn.setChecked(k == key)
            btn.update()
        if notify and self._on_select is not None:
            self._on_select(key)

    def update_label(self, key: str, text: str) -> None:
        btn = self._buttons.get(key)
        if btn is not None:
            btn.setText(text)
            btn.updateGeometry()
            btn.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        off = CONTROL_SHADOW_OFFSET
        if self.width() > off and self.height() > off:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            painter.fillRect(
                QRect(0 if self.isRightToLeft() else off, off, self.width() - off, self.height() - off),
                QColor(ThemePalette.colors().border),
            )
            painter.end()
