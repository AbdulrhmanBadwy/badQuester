"""Temporary placeholder screen for not-yet-ported screens during parallel migration."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from src.ui_qt.components.badge import NeoBadge
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.components.page_header import NeoPageHeader
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.tokens import CARD_BG, CARD_SHADOW_OFFSET

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


class PlaceholderScreen(BaseScreen):
    """Interim screen shown during parallel migration until a screen is ported to Qt."""

    def __init__(
        self,
        screen_key: str,
        title: str,
        app: QtBadQuesterApp,
        parent: QWidget | None = None,
    ) -> None:
        self.SCREEN_KEY = screen_key
        self._display_title = title
        super().__init__(app, parent)

    def refresh(self) -> None:
        self.scroll.clear_content()
        container = self.scroll.content
        layout = self.scroll.content_layout

        layout.addWidget(
            NeoPageHeader(
                eyebrow="PARALLEL MIGRATION",
                title_prefix=self._display_title,
                accent_word="QT",
                parent=container,
                right_badge_text="NOT YET PORTED",
            )
        )

        card = NeoCard(container, bg=CARD_BG, padding=22, shadow_offset=CARD_SHADOW_OFFSET)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(10)

        card_layout.addWidget(
            NeoBadge(f"SCREEN: {self.SCREEN_KEY}", card, variant="yellow"),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        body = QLabel(
            f"The '{self._display_title}' screen is not yet ported to PySide6.\n"
            "Run `python main.py --ui tk` to use the legacy Tkinter implementation.",
            card,
        )
        body.setFont(QtFonts.body_md())
        body.setWordWrap(True)
        card_layout.addWidget(body)

        layout.addWidget(card)
