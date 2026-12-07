"""Screen 03 — Create/Edit Quest (Phase 6 navigation shell; full form in Phase 7)."""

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


class QuestFormScreen(tk.Frame):
    """Shared Create/Edit Quest form screen hosted inside BadQuesterApp."""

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
            eyebrow="MISSION CONFIGURATION",
            title_prefix="CREATE / EDIT",
            accent_word="QUEST",
            subtitle="Configure quest parameters, category, and fixed difficulty XP.",
        ).pack(fill="x", pady=(0, 22))

        card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        card.pack(fill="x")
        SectionEyebrow(card.body, text="QUEST FORM", bg=CARD_BG).pack(
            anchor="w", pady=(0, 10)
        )
        tk.Label(
            card.body,
            text="Validated Normal and Daily Quest creation/editing form arrives in Phase 7.",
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
