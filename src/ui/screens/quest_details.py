"""Screen 04 — Quest Details (Phase 6 navigation shell; full inspection view in Phase 7)."""

from __future__ import annotations

from typing import TYPE_CHECKING
import tkinter as tk

from src.ui.components import (
    BrutalistButton,
    BrutalistCard,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
)
from src.ui.theme import CARD_BG, MAIN_BG, MUTED_INK, ThemeFonts

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestDetailsScreen(tk.Frame):
    """Contextual quest inspection screen hosted inside BadQuesterApp."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app
        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._build_shell()

    def _build_shell(self) -> None:
        container = self.scroll.content
        PageHeaderBanner(
            container,
            eyebrow="MISSION DOSSIER",
            title_prefix="QUEST",
            accent_word="DETAILS",
            subtitle="Inspect full quest attributes and execute contextual actions.",
        ).pack(fill="x", pady=(0, 22))

        card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        card.pack(fill="x")
        SectionEyebrow(card.body, text="QUEST INSPECTION", bg=CARD_BG).pack(
            anchor="w", pady=(0, 10)
        )
        tk.Label(
            card.body,
            text="Detailed Normal and Daily Quest inspection view arrives in Phase 7.",
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        BrutalistButton(
            card.body,
            text="<- BACK TO QUESTS",
            command=lambda: self.app.navigate("quests"),
            variant="secondary",
            parent_bg=CARD_BG,
        ).pack(anchor="w")

    def on_show(self, **_context: object) -> None:
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        pass
