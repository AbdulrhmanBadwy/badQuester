"""Reusable Neo-Brutalist quest card component modeled after Google Stitch `card-action`."""

from __future__ import annotations

from typing import Callable
import tkinter as tk

from src.ui.components.widgets import BrutalistBadge, BrutalistButton, BrutalistCard
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MAIN_BG,
    MUTED_INK,
    SUCCESS_BG,
    ThemeFonts,
    difficulty_badge_variant,
    format_editorial_date,
    format_xp,
)


class QuestCard(BrutalistCard):
    """Tactical Neo-Brutalist card for normal quests, daily quests, and history items."""

    def __init__(
        self,
        parent: tk.Widget,
        title: str,
        category: str,
        difficulty: str,
        xp_value: int,
        status_label: str = "ACTIVE",
        status_variant: str = "blue",
        quest_type_label: str | None = None,
        description: str = "",
        meta_text: str = "",
        completed_surface: bool = False,
        actions: list[tuple[str, str, Callable[[], None], bool]] | None = None,
        on_open: Callable[[], None] | None = None,
        parent_bg: str = MAIN_BG,
    ) -> None:
        """Initialize a QuestCard.

        `actions` is a list of `(button_text, variant, callback, enabled)` tuples.
        """
        surface_bg = SUCCESS_BG if completed_surface else CARD_BG
        super().__init__(
            parent,
            bg=surface_bg,
            parent_bg=parent_bg,
            padding=16,
        )
        self._surface_bg = surface_bg
        self._on_open = on_open

        # 1. Top Badge Row: [DIFFICULTY] [CATEGORY] [OPTIONAL TYPE] ... [+XX XP]
        top_row = tk.Frame(self.body, bg=surface_bg)
        top_row.pack(fill="x", pady=(0, 8))

        tags_left = tk.Frame(top_row, bg=surface_bg)
        tags_left.pack(side="left", fill="x", expand=True)

        diff_variant = "white" if completed_surface else difficulty_badge_variant(difficulty)
        BrutalistBadge(tags_left, text=difficulty, variant=diff_variant).pack(
            side="left", padx=(0, 6)
        )
        cat_variant = "white" if completed_surface else "neutral"
        BrutalistBadge(tags_left, text=category, variant=cat_variant).pack(
            side="left", padx=(0, 6)
        )
        if quest_type_label:
            BrutalistBadge(tags_left, text=quest_type_label, variant="ink").pack(
                side="left", padx=(0, 6)
            )

        xp_variant = "white" if completed_surface else "yellow"
        BrutalistBadge(top_row, text=format_xp(xp_value, signed=True), variant=xp_variant).pack(
            side="right"
        )

        # 2. Title & Optional Description
        title_cursor = "hand2" if on_open is not None else "arrow"
        self.title_label = tk.Label(
            self.body,
            text=title,
            font=ThemeFonts.headline_sm(),
            bg=surface_bg,
            fg=INK,
            anchor="w",
            justify="left",
            wraplength=520,
            cursor=title_cursor,
        )
        self.title_label.pack(fill="x", anchor="w")
        if on_open is not None:
            self.title_label.bind("<Button-1>", lambda _e: on_open())

        if description and description.strip():
            desc_text = description.strip()
            if len(desc_text) > 160:
                desc_text = desc_text[:157] + "..."
            desc_label = tk.Label(
                self.body,
                text=desc_text,
                font=ThemeFonts.body_md(),
                bg=surface_bg,
                fg=MUTED_INK,
                anchor="w",
                justify="left",
                wraplength=520,
            )
            desc_label.pack(fill="x", anchor="w", pady=(4, 0))

        # 3. Footer Divider + Status/Date + Action Buttons
        divider = tk.Frame(self.body, bg=INK, height=BORDER_WIDTH)
        divider.pack(fill="x", pady=(12, 10))

        footer = tk.Frame(self.body, bg=surface_bg)
        footer.pack(fill="x")

        status_box = tk.Frame(footer, bg=surface_bg)
        status_box.pack(side="left", anchor="w")

        BrutalistBadge(status_box, text=status_label, variant=status_variant).pack(
            side="left", padx=(0, 8)
        )
        if meta_text:
            tk.Label(
                status_box,
                text=meta_text.upper(),
                font=ThemeFonts.mono_sm(),
                bg=surface_bg,
                fg=INK,
            ).pack(side="left")

        if actions:
            btn_row = tk.Frame(footer, bg=surface_bg)
            btn_row.pack(side="right")
            for idx, (btn_text, btn_variant, callback, is_enabled) in enumerate(actions):
                left_pad = 6 if idx > 0 else 0
                BrutalistButton(
                    btn_row,
                    text=btn_text,
                    command=callback,
                    variant=btn_variant,
                    padx=10,
                    pady=4,
                    enabled=is_enabled,
                    parent_bg=surface_bg,
                ).pack(side="left", padx=(left_pad, 0))

    @staticmethod
    def created_meta(created_at: str) -> str:
        """Format creation date metadata for card footer."""
        return f"CREATED {format_editorial_date(created_at)}"

    @staticmethod
    def completed_meta(completed_at: str) -> str:
        """Format completion date metadata for card footer."""
        return f"DONE {format_editorial_date(completed_at)}"
