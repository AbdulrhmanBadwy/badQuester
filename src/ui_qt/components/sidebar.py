"""Sidebar — persistent left navigation shell driven by `ui_shared.screens.SIDEBAR_NAV_SPECS`."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QSizePolicy, QStyle, QVBoxLayout, QWidget

from src.ui_qt.theme.style import ThemeStyle
from src.ui_qt.theme.manager import ThemeManager
from src.ui_qt.assets import brand_emblem
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.components.progress import NeoProgressBar
from src.ui_qt.painting.icons import draw_nav_icon
from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.painting.text import draw_text
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.formatting import format_xp
from src.ui_shared import i18n
from src.ui_shared.palette import ThemePalette
from src.ui_shared.screens import SCREEN_TO_NAV_KEY, SIDEBAR_NAV_SPECS
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CONTROL_SHADOW_OFFSET,
    INK,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SIDEBAR_WIDTH,
)


class NavButton(QAbstractButton):
    """Single painted sidebar navigation item with 2px vector icon & active shadow highlight."""

    def __init__(
        self,
        key: str,
        label: str,
        icon_kind: str,
        on_click: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.key = key
        self._icon_kind = icon_kind
        self._on_click = on_click
        self._hovered = False

        self.setCheckable(True)
        self.setText(label)
        self.setFont(QtFonts.label_md())
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(44)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(SIDEBAR_WIDTH - 36, 44)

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
            self._on_click(self.key)
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        active = self.isChecked()
        if active:
            inner = paint_neo_box(
                painter,
                self.rect(),
                PRIMARY_YELLOW,
                shadow=CONTROL_SHADOW_OFFSET,
                border_width=BORDER_WIDTH,
            )
            fg = ON_PRIMARY_YELLOW
        elif self._hovered:
            box = QRect(0, 0, self.width() - CONTROL_SHADOW_OFFSET, self.height() - CONTROL_SHADOW_OFFSET)
            inner = paint_neo_box(
                painter,
                box,
                SECONDARY_BG,
                shadow=0,
                border_width=BORDER_WIDTH,
            )
            fg = ThemePalette.colors().ink
        else:
            inner = QRect(
                BORDER_WIDTH,
                BORDER_WIDTH,
                self.width() - CONTROL_SHADOW_OFFSET - 2 * BORDER_WIDTH,
                self.height() - CONTROL_SHADOW_OFFSET - 2 * BORDER_WIDTH,
            )
            fg = ThemePalette.colors().ink

        icon_rect = QRect(inner.x() + 12, inner.y() + (inner.height() - 18) // 2, 18, 18)
        text_rect = QRect(icon_rect.right() + 12, inner.y(), max(0, inner.right() - icon_rect.right() - 16), inner.height())
        icon_rect = QStyle.visualRect(self.layoutDirection(), inner, icon_rect)
        text_rect = QStyle.visualRect(self.layoutDirection(), inner, text_rect)
        draw_nav_icon(painter, icon_rect, self._icon_kind, fg)
        painter.setFont(self.font())
        painter.setPen(QColor(fg))
        draw_text(painter,
            text_rect,
            Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if self.isRightToLeft() else Qt.AlignmentFlag.AlignLeft),
            self.text(),
        )
        painter.end()


class _BrandHeader(QWidget):
    def __init__(self, on_click: Callable[[], None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._on_click = on_click
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        layout.addWidget(brand_emblem(self, 42))

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)
        title = QLabel(i18n.core.SHELL["app_name"], self)
        title.setFont(QtFonts.headline_sm())
        sub = QLabel(i18n.core.SHELL['command_center'], self)
        sub.setFont(QtFonts.mono_sm())
        ThemeManager.mute(sub)
        text_col.addWidget(title)
        text_col.addWidget(sub)
        layout.addLayout(text_col, 1)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            play_ui_sound("click")
            self._on_click()
            return
        super().mousePressEvent(event)


class _OperatorTray(QWidget):
    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(ThemePalette.main_bg()))
        painter.fillRect(0, 0, self.width(), BORDER_WIDTH, QColor(ThemePalette.colors().border))
        painter.end()


class Sidebar(QWidget):
    """Persistent left navigation sidebar with Brand Logo, Nav Links, and Operator Status."""

    SCREEN_TO_NAV_KEY = SCREEN_TO_NAV_KEY

    def __init__(
        self,
        on_navigate: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_navigate = on_navigate
        self._nav_buttons: dict[str, NavButton] = {}

        self.setProperty("role", "sidebar")
        self.setFixedWidth(SIDEBAR_WIDTH)

        root = QVBoxLayout(self)
        root.setContentsMargins(BORDER_WIDTH, 0, 0, 0)
        root.setSpacing(0)

        # 1. Brand header
        self.brand_header = _BrandHeader(on_click=lambda: self._on_navigate("dashboard"), parent=self)
        root.addWidget(self.brand_header)

        # 2px horizontal divider
        divider = QWidget(self)
        divider.setFixedHeight(BORDER_WIDTH)
        ThemeStyle(divider, lambda c: f"background: {c.border};")
        root.addWidget(divider)

        # 2. Navigation list generated from ui_shared.screens.SIDEBAR_NAV_SPECS
        nav_wrap = QWidget(self)
        nav_layout = QVBoxLayout(nav_wrap)
        nav_layout.setContentsMargins(14, 16, 14, 16)
        nav_layout.setSpacing(6)
        for spec in SIDEBAR_NAV_SPECS:
            btn = NavButton(
                key=spec.key,
                label=spec.label,
                icon_kind=spec.icon_kind or spec.key,
                on_click=self._on_navigate,
                parent=nav_wrap,
            )
            self._nav_buttons[spec.key] = btn
            nav_layout.addWidget(btn)
        root.addWidget(nav_wrap)

        root.addStretch(1)

        # 3. Operator Status Card at bottom (preserves xp_label, pct_label, streak_label names)
        status_wrap = _OperatorTray(self)
        status_outer = QVBoxLayout(status_wrap)
        status_outer.setContentsMargins(14, 10 + BORDER_WIDTH, 14, 16)

        status_card = NeoCard(
            status_wrap,
            bg=CARD_BG,
            padding=12,
            shadow_offset=CONTROL_SHADOW_OFFSET,
        )
        sc_layout = QVBoxLayout(status_card)
        sc_layout.setContentsMargins(0, 0, 0, 0)
        sc_layout.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        self.level_label = QLabel(i18n.core.SHELL['operator_level'].format(level=i18n.core.number(1)), status_card)
        self.level_label.setFont(QtFonts.label_eyebrow())
        self.pct_label = QLabel(i18n.overview.template("percent", 0), status_card)
        self.pct_label.setFont(QtFonts.mono_sm())
        self.pct_label.setStyleSheet(
            f"background-color: {PRIMARY_YELLOW}; color: {ON_PRIMARY_YELLOW}; "
            f"border: {BORDER_WIDTH}px solid {INK}; padding: 1px 4px;"
        )
        top_row.addWidget(self.level_label)
        top_row.addStretch(1)
        top_row.addWidget(self.pct_label)
        sc_layout.addLayout(top_row)

        self.xp_bar = NeoProgressBar(status_card, percentage=0.0, height=14, fill_color=PRIMARY_YELLOW)
        sc_layout.addWidget(self.xp_bar)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 2, 0, 0)
        self.xp_label = QLabel(format_xp(0), status_card)
        self.xp_label.setFont(QtFonts.mono_sm())
        self.streak_label = QLabel(i18n.core.SHELL['streak'].format(days=i18n.core.number(0)), status_card)
        self.streak_label.setFont(QtFonts.mono_sm())
        bottom_row.addWidget(self.xp_label)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.streak_label)
        sc_layout.addLayout(bottom_row)

        status_outer.addWidget(status_card)
        root.addWidget(status_wrap)

    def set_active_screen(self, screen_name: str) -> None:
        target = self.SCREEN_TO_NAV_KEY.get(screen_name, screen_name)
        for key, btn in self._nav_buttons.items():
            btn.setChecked(key == target)
            btn.update()

    def update_operator_status(
        self,
        *,
        level: int,
        progress_percentage: float,
        total_xp: int,
        current_streak: int,
    ) -> None:
        pct = int(round(progress_percentage))
        self.level_label.setText(i18n.core.SHELL['operator_level'].format(level=i18n.core.number(level)))
        self.pct_label.setText(i18n.overview.template("percent", pct))
        self.xp_bar.set_progress(progress_percentage)
        self.xp_label.setText(format_xp(total_xp))
        self.streak_label.setText(i18n.core.SHELL['streak'].format(days=i18n.core.number(current_streak)))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), QColor(ThemePalette.colors().sidebar))
        painter.fillRect(
            QRect(0 if self.isRightToLeft() else self.width() - BORDER_WIDTH, 0, BORDER_WIDTH, self.height()),
            QColor(ThemePalette.colors().border),
        )
        painter.end()
