"""TopHeader — persistent top bar with dateline, greeting, status badge, and profile chip."""

from __future__ import annotations

from typing import Callable

from src.ui_shared.palette import ThemePalette
from src.ui_qt.theme.manager import ThemeManager
from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.formatting import format_header_dateline, greeting_for_time, player_initials
from src.ui_shared import i18n
from src.ui_shared.layout import show_header_online_badge
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CONTROL_SHADOW_OFFSET,
    ERROR_BG,
    ERROR_RED,
    INK,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_GREEN,
)


class _OnlineStatusBadge(QWidget):
    """2px-bordered status chip showing `SYSTEM ONLINE` or `STREAK AT RISK (ND)`."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bg = SECONDARY_BG
        self._dot_color = SUCCESS_GREEN
        self._text = i18n.core.SHELL['system_online']

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10 + BORDER_WIDTH, 7 + BORDER_WIDTH, 10 + BORDER_WIDTH, 7 + BORDER_WIDTH)
        layout.setSpacing(6)

        self._dot = QWidget(self)
        self._dot.setFixedSize(9, 9)
        ThemeManager.instance().changed.connect(self._sync_dot)
        self._sync_dot()
        layout.addWidget(self._dot)

        self.label = QLabel(self._text, self)
        self.label.setFont(QtFonts.content("mono_sm"))
        layout.addWidget(self.label)

        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def _sync_dot(self) -> None:
        color = ThemePalette.surface(self._dot_color)
        self._dot.setStyleSheet(f"background: {color}; border: 1px solid {ThemePalette.colors().border};")

    def set_status(self, *, streak_at_risk: bool, current_streak: int) -> None:
        if streak_at_risk:
            self._bg = ERROR_BG
            self._dot_color = ERROR_RED
            self._text = i18n.core.SHELL['streak_risk'].format(days=i18n.core.number(current_streak))
        else:
            self._bg = SECONDARY_BG
            self._dot_color = SUCCESS_GREEN
            self._text = i18n.core.SHELL['system_online']
        self.label.setText(self._text)
        self._sync_dot()
        self.updateGeometry()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        paint_neo_box(painter, self.rect(), self._bg, shadow=0, border_width=BORDER_WIDTH)
        painter.end()


class _ProfileChip(QWidget):
    """Clickable top-right operator chip with 2px hard shadow and yellow hover snap."""

    def __init__(
        self,
        on_click: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_click = on_click
        self._hovered = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        off = CONTROL_SHADOW_OFFSET
        layout = QHBoxLayout(self)
        layout.setContentsMargins(
            10 + BORDER_WIDTH + off,
            5 + BORDER_WIDTH,
            10 + BORDER_WIDTH,
            5 + BORDER_WIDTH + off,
        )
        layout.setSpacing(8)

        self.avatar_label = QLabel(i18n.core.SHELL['monogram'], self)
        self.avatar_label.setFont(QtFonts.content("mono_sm"))
        self.avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar_label.setFixedSize(32, 32)
        self.avatar_label.setStyleSheet(f"background-color: {INK}; color: {PRIMARY_YELLOW};")
        layout.addWidget(self.avatar_label)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 2, 0)
        text_col.setSpacing(0)

        self.name_label = QLabel(i18n.core.SHELL['player'], self)
        self.name_label.setTextFormat(Qt.TextFormat.PlainText)
        self.name_label.setFont(QtFonts.content("label_md"))
        text_col.addWidget(self.name_label)

        self.level_label = QLabel(i18n.core.SHELL['operator_level'].format(level=i18n.core.number(1)), self)
        self.level_label.setFont(QtFonts.content("mono_sm"))
        text_col.addWidget(self.level_label)

        layout.addLayout(text_col)
        ThemeManager.instance().changed.connect(self._sync_text_colors)

    def update_profile(self, *, name: str, level: int) -> None:
        self.avatar_label.setText(player_initials(name))
        self.name_label.setText(name)
        self.level_label.setText(i18n.core.SHELL['operator_level'].format(level=i18n.core.number(level)))
        self.updateGeometry()
        self.update()

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = True
        self._sync_text_colors()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = False
        self._sync_text_colors()
        self.update()
        super().leaveEvent(event)

    def _sync_text_colors(self) -> None:
        fg = ON_PRIMARY_YELLOW if self._hovered else ThemePalette.colors().ink
        self.name_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.level_label.setStyleSheet(f"color: {fg}; background: transparent;")

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            play_ui_sound("click")
            self._on_click()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        bg = PRIMARY_YELLOW if self._hovered else CARD_BG
        paint_neo_box(
            painter,
            self.rect(),
            bg,
            shadow=CONTROL_SHADOW_OFFSET,
            border_width=BORDER_WIDTH,
        )
        painter.end()


class TopHeader(QWidget):
    """Persistent top shell header with crisp 2px bottom ink rule."""

    def __init__(
        self,
        on_profile_click: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setProperty("role", "header")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 12, 24, 12 + BORDER_WIDTH)
        layout.setSpacing(12)

        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(2)

        self.dateline_label = QLabel(format_header_dateline(), self)
        self.dateline_label.setFont(QtFonts.content("mono_sm"))
        left.addWidget(self.dateline_label)

        self.greeting_label = QLabel(greeting_for_time(i18n.core.SHELL['player']), self)
        self.greeting_label.setTextFormat(Qt.TextFormat.PlainText)
        self.greeting_label.setFont(QtFonts.content("headline_sm"))
        left.addWidget(self.greeting_label)

        layout.addLayout(left, 1)

        self.online_badge = _OnlineStatusBadge(self)
        layout.addWidget(self.online_badge, 0, Qt.AlignmentFlag.AlignVCenter)

        self.profile_chip = _ProfileChip(on_click=on_profile_click, parent=self)
        layout.addWidget(self.profile_chip, 0, Qt.AlignmentFlag.AlignVCenter)

    @property
    def avatar_label(self) -> QLabel:
        return self.profile_chip.avatar_label

    @property
    def chip_name_label(self) -> QLabel:
        return self.profile_chip.name_label

    @property
    def chip_level_label(self) -> QLabel:
        return self.profile_chip.level_label

    def update_status(
        self,
        *,
        player_name: str,
        level: int,
        streak_at_risk: bool,
        current_streak: int,
    ) -> None:
        self.dateline_label.setText(format_header_dateline())
        self.greeting_label.setText(greeting_for_time(player_name))
        self.profile_chip.update_profile(name=player_name, level=level)
        self.online_badge.set_status(
            streak_at_risk=streak_at_risk,
            current_streak=current_streak,
        )

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.online_badge.setVisible(show_header_online_badge(self.width()))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), QColor(ThemePalette.colors().card))
        painter.fillRect(
            QRect(0, self.height() - BORDER_WIDTH, self.width(), BORDER_WIDTH),
            QColor(ThemePalette.colors().border),
        )
        painter.end()
