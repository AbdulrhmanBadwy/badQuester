"""Screen 01 — Dashboard (Phase 6 navigation shell; full interactive view in Phase 7)."""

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
from src.ui.theme import CARD_BG, INK, MAIN_BG, MUTED_INK, ThemeFonts

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class DashboardScreen(tk.Frame):
    """Main Dashboard screen frame hosted inside BadQuesterApp."""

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
            eyebrow="MISSION BRIEFING",
            title_prefix="READY FOR YOUR",
            accent_word="NEXT QUEST?",
            subtitle="Turn your goals into missions. Turn your missions into progress.",
            cta_text="+ CREATE NEW QUEST",
            cta_command=lambda: self.app.navigate("quest_form"),
        ).pack(fill="x", pady=(0, 22))

        card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        card.pack(fill="x")
        SectionEyebrow(card.body, text="COMMAND CENTER NAVIGATION", bg=CARD_BG).pack(
            anchor="w", pady=(0, 10)
        )
        tk.Label(
            card.body,
            text="Main UI shell and Stitch Neo-Brutalist navigation active. Dashboard widgets arrive in Phase 7.",
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        actions = tk.Frame(card.body, bg=CARD_BG)
        actions.pack(anchor="w")
        BrutalistButton(
            actions,
            text="OPEN QUESTS ->",
            command=lambda: self.app.navigate("quests"),
            variant="primary",
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 10))
        BrutalistButton(
            actions,
            text="VIEW TELEMETRY ->",
            command=lambda: self.app.navigate("statistics"),
            variant="secondary",
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 10))
        BrutalistButton(
            actions,
            text="SETTINGS ->",
            command=lambda: self.app.navigate("settings"),
            variant="secondary",
            parent_bg=CARD_BG,
        ).pack(side="left")

    def on_show(self, **_context: object) -> None:
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        pass
