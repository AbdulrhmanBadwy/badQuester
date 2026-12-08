"""Reusable quest card component modeled after Google Stitch `QuestManagement.html`."""

from __future__ import annotations

from typing import Callable
import tkinter as tk

from src.ui.components.widgets import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistProgressBar,
    bind_dynamic_wrap,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MAIN_BG,
    MUTED_INK,
    PRIMARY_YELLOW,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    difficulty_badge_variant,
    format_editorial_date,
    format_xp,
)


class QuestCard(BrutalistCard):
    """Equal-height tactical quest card matching the Stitch MCP grid card layout."""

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
        progress_percentage: float | None = None,
        progress_label: str = "",
        completed_surface: bool = False,
        actions: list[tuple[str, str, Callable[[], None], bool]] | None = None,
        on_open: Callable[[], None] | None = None,
        wraplength: int = 380,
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

        # Top Section (packed at top so bottom footer stays aligned across grid rows)
        top_section = tk.Frame(self.body, bg=surface_bg)
        top_section.pack(side="top", fill="x")

        # 1. Top Badge Row: [DIFFICULTY] [CATEGORY] [OPTIONAL TYPE] ... [+XX XP]
        top_row = tk.Frame(top_section, bg=surface_bg)
        top_row.pack(fill="x", pady=(0, 10))

        xp_variant = "white" if completed_surface else "yellow"
        BrutalistBadge(top_row, text=format_xp(xp_value, signed=True), variant=xp_variant).pack(
            side="right", padx=(6, 0)
        )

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
            type_var = "ink" if quest_type_label.upper() == "DAILY" else "white"
            BrutalistBadge(tags_left, text=quest_type_label, variant=type_var).pack(
                side="left", padx=(0, 6)
            )

        # 2. Title & Optional Description (dynamically wrapped to card width)
        title_cursor = "hand2" if on_open is not None else "arrow"
        self.title_label = tk.Label(
            top_section,
            text=title,
            font=ThemeFonts.headline_sm(),
            bg=surface_bg,
            fg=INK,
            anchor="w",
            justify="left",
            wraplength=wraplength,
            cursor=title_cursor,
        )
        self.title_label.pack(fill="x", anchor="w")
        bind_dynamic_wrap(self.title_label, self.body, margin=36, min_wrap=160)
        if on_open is not None:
            self.title_label.bind("<Button-1>", lambda _e: on_open())

        desc_copy = description.strip() if description and description.strip() else ""
        if desc_copy:
            if len(desc_copy) > 130:
                desc_copy = desc_copy[:127] + "..."
            desc_label = tk.Label(
                top_section,
                text=desc_copy,
                font=ThemeFonts.body_md(),
                bg=surface_bg,
                fg=MUTED_INK,
                anchor="w",
                justify="left",
                wraplength=wraplength,
            )
            desc_label.pack(fill="x", anchor="w", pady=(5, 0))
            bind_dynamic_wrap(desc_label, self.body, margin=36, min_wrap=160)

        # Bottom Section (Progress Bar + Footer Divider + Status & Actions)
        bottom_section = tk.Frame(self.body, bg=surface_bg)
        bottom_section.pack(side="bottom", fill="x", pady=(12, 0))

        # 3. Stitch Progress / Date Strip
        if progress_percentage is not None or meta_text:
            prog_meta = tk.Frame(bottom_section, bg=surface_bg)
            prog_meta.pack(fill="x", pady=(0, 5))

            left_caption = progress_label.upper() if progress_label else (
                f"{int(round(progress_percentage))}% COMPLETE"
                if progress_percentage is not None
                else ""
            )
            if left_caption:
                tk.Label(
                    prog_meta,
                    text=left_caption,
                    font=ThemeFonts.mono_sm(),
                    bg=surface_bg,
                    fg=INK,
                ).pack(side="left")

            if meta_text:
                tk.Label(
                    prog_meta,
                    text=meta_text.upper(),
                    font=ThemeFonts.mono_sm(),
                    bg=surface_bg,
                    fg=MUTED_INK,
                ).pack(side="right")

            if progress_percentage is not None:
                bar_fill = SUCCESS_GREEN if completed_surface else PRIMARY_YELLOW
                track_bg = CARD_BG if completed_surface else MAIN_BG
                BrutalistProgressBar(
                    bottom_section,
                    percentage=progress_percentage,
                    height=10,
                    fill_color=bar_fill,
                    track_color=track_bg,
                ).pack(fill="x", pady=(0, 10))

        # 4. Footer Divider + Status Badge + Action Buttons
        divider = tk.Frame(bottom_section, bg=INK, height=BORDER_WIDTH)
        divider.pack(fill="x", pady=(0, 10))

        footer = tk.Frame(bottom_section, bg=surface_bg)
        footer.pack(fill="x")

        BrutalistBadge(footer, text=status_label, variant=status_variant).pack(
            side="left", anchor="w"
        )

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
                    padx=9,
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
