"""NeoModal — in-window Neo-Brutalist confirmation overlay with safe QEventLoop shutdown."""

from __future__ import annotations

from typing import Callable

from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QEventLoop, QObject, Qt
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPaintEvent, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.ui_qt.components.button import NeoButton
from src.ui_qt.components.card_dialog import FocusOverlay
from src.ui_qt.components.eyebrow import NeoEyebrow
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared import i18n
from src.ui_shared.tokens import BORDER_WIDTH, CARD_BG, CARD_SHADOW_OFFSET, ERROR_RED, INK


class NeoModal(FocusOverlay):
    """In-window Neo-Brutalist confirmation modal matching Stitch Delete/Reset overlays."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._is_open: bool = False
        self._copy = None
        self._result: bool = False
        self._loop: QEventLoop | None = None

        self.setVisible(False)
        self.setAutoFillBackground(False)
        parent.installEventFilter(self)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(32, 32, 32, 32)
        outer_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.card = NeoCard(
            self,
            bg=CARD_BG,
            padding=24,
            shadow_offset=CARD_SHADOW_OFFSET,
        )
        self.card.setMinimumWidth(420)
        self.card.setMaximumWidth(520)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(12)

        header = QHBoxLayout()
        self.eyebrow = NeoEyebrow(i18n.core.SHELL['confirmation_required'], self.card, square_color=ERROR_RED)
        header.addWidget(self.eyebrow)
        header.addStretch(1)
        self.close_btn = NeoButton(
            "[X]", self.card, command=self.cancel, variant="secondary", padx=6, pady=4
        )
        self.close_btn.setAccessibleName(i18n.core.SHELL['close'])
        header.addWidget(self.close_btn)
        card_layout.addLayout(header)

        divider = QWidget(self.card)
        divider.setFixedHeight(BORDER_WIDTH)
        ThemeStyle(divider, lambda c: f"background-color: {c.border};")
        card_layout.addWidget(divider)

        self.title_label = QLabel("", self.card)
        self.title_label.setTextFormat(Qt.TextFormat.PlainText)
        self.title_label.setFont(QtFonts.content("headline_md"))
        self.title_label.setWordWrap(True)
        card_layout.addWidget(self.title_label)

        self.message_label = QLabel("", self.card)
        self.message_label.setTextFormat(Qt.TextFormat.PlainText)
        self.message_label.setFont(QtFonts.body_md())
        self.message_label.setWordWrap(True)
        card_layout.addWidget(self.message_label)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 8, 0, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch(1)

        self.cancel_btn = NeoButton(
            i18n.core.SHELL['cancel'],
            self.card,
            command=self.cancel,
            variant="secondary",
            padx=16,
            pady=8,
        )
        self.confirm_btn = NeoButton(
            i18n.core.SHELL['confirm'],
            self.card,
            command=self.confirm,
            click_sound=None,
            variant="destructive",
            padx=18,
            pady=8,
        )
        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.confirm_btn)
        card_layout.addLayout(btn_row)

        outer_layout.addWidget(self.card)

        self._esc_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self._esc_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._esc_shortcut.activated.connect(self.cancel)

    @property
    def is_open(self) -> bool:
        return self._is_open

    @property
    def result(self) -> bool:
        return self._result

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if watched is self.parent() and event.type() == QEvent.Type.Resize and self.isVisible():
            parent_widget = self.parentWidget()
            if parent_widget is not None:
                self.setGeometry(parent_widget.rect())
        return super().eventFilter(watched, event)

    def show_modal(
        self,
        title: str | Callable[[], str],
        message: str | Callable[[], str],
        *,
        confirm_text: str | Callable[[], str] | None = None,
        variant: str = "destructive",
        eyebrow: str | Callable[[], str] | None = None,
    ) -> None:
        """Display the in-window modal overlay without blocking."""
        self._result = False
        self._is_open = True
        self._copy = title, message, confirm_text, eyebrow
        self.retranslate()
        self.confirm_btn.set_variant(variant)

        parent_widget = self.parentWidget()
        if parent_widget is not None:
            self.setGeometry(parent_widget.rect())
        self.setVisible(True)
        self.raise_()
        self.cancel_btn.setFocus()

    def retranslate(self) -> None:
        self.cancel_btn.set_text(i18n.core.SHELL["cancel"])
        self.close_btn.setAccessibleName(i18n.core.SHELL["close"])
        self.eyebrow.setFont(QtFonts.label_eyebrow())
        self.title_label.setFont(QtFonts.content("headline_md"))
        self.message_label.setFont(QtFonts.body_md())
        for button in (self.confirm_btn, self.cancel_btn, self.close_btn):
            button.setFont(QtFonts.content("label_md"))
        if self._copy is not None:
            title, message, confirm, eyebrow = (v() if callable(v) else v for v in self._copy)
            self.eyebrow.set_text(eyebrow or i18n.core.SHELL["confirmation_required"])
            self.title_label.setText(title)
            self.message_label.setText(message)
            self.confirm_btn.set_text(confirm or i18n.core.SHELL["confirm"])

    def exec_modal(
        self,
        title: str | Callable[[], str],
        message: str | Callable[[], str],
        *,
        confirm_text: str | Callable[[], str] | None = None,
        variant: str = "destructive",
        eyebrow: str | Callable[[], str] | None = None,
    ) -> bool:
        """Display the modal and synchronously wait for confirm/cancel via a local QEventLoop."""
        self.show_modal(
            title=title,
            message=message,
            confirm_text=confirm_text,
            variant=variant,
            eyebrow=eyebrow,
        )
        loop = QEventLoop(self)
        self._loop = loop
        try:
            loop.exec()
            return self._result
        finally:
            if self._loop is loop:
                self._loop = None
            loop.deleteLater()

    def confirm(self) -> None:
        self._resolve(True)

    def cancel(self) -> None:
        self._resolve(False)

    def _resolve(self, accepted: bool) -> None:
        self._copy = None
        self._result = bool(accepted)
        self._is_open = False
        self.setVisible(False)
        if self._loop is not None and self._loop.isRunning():
            self._loop.quit()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        backdrop = QColor(ThemePalette.colors().shadow)
        backdrop.setAlphaF(0.5)
        painter.fillRect(self.rect(), backdrop)
        painter.end()
