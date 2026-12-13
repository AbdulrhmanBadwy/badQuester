"""Reusable quest card component supporting Stitch Grid & List modes, subtasks, and deadlines."""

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
from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    difficulty_badge_variant,
    format_editorial_date,
    format_xp,
    get_main_bg,
)


class QuestCard(BrutalistCard):
    """Tactical quest card matching Stitch Grid and List layouts with subtasks & urgency."""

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
        meta_urgent: bool = False,
        subtask_summary: str = "",
        progress_percentage: float | None = None,
        progress_label: str = "",
        progress_fill_color: str | None = None,
        completed_surface: bool = False,
        archived_surface: bool = False,
        layout_mode: str = "grid",
        actions: list[tuple[str, str, Callable[[], None], bool]] | None = None,
        on_open: Callable[[], None] | None = None,
        wraplength: int = 380,
        estimated_width: int | None = None,
        parent_bg: str | None = None,
    ) -> None:
        resolved_parent_bg = parent_bg if parent_bg is not None else get_main_bg()
        if completed_surface:
            surface_bg = SUCCESS_BG
        elif archived_surface:
            surface_bg = SECONDARY_BG
        else:
            surface_bg = CARD_BG

        pad = (16, 12) if layout_mode == "list" else 16
        super().__init__(
            parent,
            bg=surface_bg,
            parent_bg=resolved_parent_bg,
            padding=pad,
        )
        self._surface_bg = surface_bg
        self._on_open = on_open

        if layout_mode == "list":
            self._build_list_layout(
                title=title,
                category=category,
                difficulty=difficulty,
                xp_value=xp_value,
                status_label=status_label,
                status_variant=status_variant,
                quest_type_label=quest_type_label,
                meta_text=meta_text,
                meta_urgent=meta_urgent,
                subtask_summary=subtask_summary,
                progress_percentage=progress_percentage,
                progress_fill_color=progress_fill_color,
                completed_surface=completed_surface,
                actions=actions,
                on_open=on_open,
            )
        else:
            initial_wrap = (
                max(160, estimated_width - 36) if estimated_width is not None else wraplength
            )
            initial_footer_w = (
                max(220, estimated_width - 36) if estimated_width is not None else 360
            )
            self._build_grid_layout(
                title=title,
                category=category,
                difficulty=difficulty,
                xp_value=xp_value,
                status_label=status_label,
                status_variant=status_variant,
                quest_type_label=quest_type_label,
                description=description,
                meta_text=meta_text,
                meta_urgent=meta_urgent,
                subtask_summary=subtask_summary,
                progress_percentage=progress_percentage,
                progress_label=progress_label,
                progress_fill_color=progress_fill_color,
                completed_surface=completed_surface,
                actions=actions,
                on_open=on_open,
                wraplength=initial_wrap,
                initial_footer_width=initial_footer_w,
            )

    def _build_grid_layout(
        self,
        *,
        title: str,
        category: str,
        difficulty: str,
        xp_value: int,
        status_label: str,
        status_variant: str,
        quest_type_label: str | None,
        description: str,
        meta_text: str,
        meta_urgent: bool,
        subtask_summary: str,
        progress_percentage: float | None,
        progress_label: str,
        progress_fill_color: str | None,
        completed_surface: bool,
        actions: list[tuple[str, str, Callable[[], None], bool]] | None,
        on_open: Callable[[], None] | None,
        wraplength: int,
        initial_footer_width: int = 360,
    ) -> None:
        surface_bg = self._surface_bg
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

        # 2. Title & Optional Description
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
            self.title_label.bind(
                "<Button-1>",
                lambda _e: (play_ui_sound("click"), on_open()),
            )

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

        # Bottom Section
        bottom_section = tk.Frame(self.body, bg=surface_bg)
        bottom_section.pack(side="bottom", fill="x", pady=(12, 0))

        # 3. Stitch Progress / Date Strip
        if progress_percentage is not None or meta_text:
            prog_meta = tk.Frame(bottom_section, bg=surface_bg)
            prog_meta.pack(fill="x", pady=(0, 5))

            left_caption = (
                progress_label.upper()
                if progress_label
                else (
                    f"PROGRESS: {int(round(progress_percentage))}%"
                    if progress_percentage is not None
                    else ""
                )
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
                    fg=ERROR_RED if meta_urgent else MUTED_INK,
                ).pack(side="right")

            if progress_percentage is not None:
                bar_fill = (
                    progress_fill_color
                    if progress_fill_color is not None
                    else (
                        SUCCESS_GREEN
                        if completed_surface
                        else (ERROR_RED if meta_urgent else PRIMARY_YELLOW)
                    )
                )
                track_bg = CARD_BG if completed_surface else SECONDARY_BG
                BrutalistProgressBar(
                    bottom_section,
                    percentage=progress_percentage,
                    height=10,
                    fill_color=bar_fill,
                    track_color=track_bg,
                ).pack(fill="x", pady=(0, 10))

        # 4. Footer Divider + Status/Subtasks + Action Buttons
        divider = tk.Frame(bottom_section, bg=INK, height=BORDER_WIDTH)
        divider.pack(fill="x", pady=(0, 10))

        footer = tk.Frame(bottom_section, bg=surface_bg)
        footer.pack(fill="x")

        left_foot = tk.Frame(footer, bg=surface_bg)
        BrutalistBadge(left_foot, text=status_label, variant=status_variant).pack(
            side="left", anchor="w"
        )
        if subtask_summary:
            tk.Label(
                left_foot,
                text=subtask_summary.upper(),
                font=ThemeFonts.mono_sm(),
                bg=surface_bg,
                fg=INK,
            ).pack(side="left", padx=(8, 0))

        btn_row = tk.Frame(footer, bg=surface_bg)
        action_buttons: list[BrutalistButton] = []
        if actions:
            for btn_text, btn_variant, callback, is_enabled in actions:
                btn = BrutalistButton(
                    btn_row,
                    text=btn_text,
                    command=callback,
                    variant=btn_variant,
                    padx=9,
                    pady=4,
                    enabled=is_enabled,
                    parent_bg=surface_bg,
                )
                action_buttons.append(btn)

        footer_state = {"mode": "", "bucket": -1}

        def _layout_action_buttons(avail_w: int) -> None:
            if not action_buttons:
                return
            eff_w = max(180, avail_w)
            cur_x = 0
            r_idx = 0
            c_idx = 0
            placements: list[tuple[int, int]] = []
            for btn in action_buttons:
                bw = max(56, btn.winfo_reqwidth())
                gap = 6 if c_idx > 0 else 0
                if c_idx > 0 and cur_x + gap + bw > eff_w:
                    r_idx += 1
                    c_idx = 0
                    cur_x = bw
                else:
                    cur_x += gap + bw
                placements.append((r_idx, c_idx))
                c_idx += 1
            for btn, (ri, ci) in zip(action_buttons, placements):
                btn.grid_forget()
                btn.grid(
                    row=ri,
                    column=ci,
                    sticky="w",
                    padx=(6 if ci > 0 else 0, 0),
                    pady=(6 if ri > 0 else 0, 0),
                )

        def _sync_footer(avail_w: int) -> None:
            if not action_buttons:
                if footer_state["mode"] != "only_left":
                    footer_state["mode"] = "only_left"
                    left_foot.pack_forget()
                    left_foot.pack(side="left", anchor="w")
                return

            left_w = max(80, left_foot.winfo_reqwidth())
            btns_total_w = sum(max(56, b.winfo_reqwidth()) for b in action_buttons) + 6 * max(
                0, len(action_buttons) - 1
            )
            inline_fits = avail_w >= (left_w + btns_total_w + 16)
            target_mode = "inline" if inline_fits else "stacked"
            width_bucket = avail_w // 20

            if footer_state["mode"] == target_mode and footer_state["bucket"] == width_bucket:
                return
            footer_state["mode"] = target_mode
            footer_state["bucket"] = width_bucket

            left_foot.pack_forget()
            btn_row.pack_forget()
            if inline_fits:
                _layout_action_buttons(btns_total_w + 20)
                btn_row.pack(side="right", anchor="e")
                left_foot.pack(side="left", anchor="w")
            else:
                left_foot.pack(fill="x", anchor="w", pady=(0, 8))
                _layout_action_buttons(avail_w)
                btn_row.pack(fill="x", anchor="w")

        _sync_footer(initial_footer_width)
        footer.bind("<Configure>", lambda evt: _sync_footer(evt.width))

    def _build_list_layout(
        self,
        *,
        title: str,
        category: str,
        difficulty: str,
        xp_value: int,
        status_label: str,
        status_variant: str,
        quest_type_label: str | None,
        meta_text: str,
        meta_urgent: bool,
        subtask_summary: str,
        progress_percentage: float | None,
        progress_fill_color: str | None,
        completed_surface: bool,
        actions: list[tuple[str, str, Callable[[], None], bool]] | None,
        on_open: Callable[[], None] | None,
    ) -> None:
        surface_bg = self._surface_bg
        row = tk.Frame(self.body, bg=surface_bg)
        row.pack(fill="x")

        # Right: XP + Action buttons packed first so controls never clip
        right = tk.Frame(row, bg=surface_bg)
        right.pack(side="right", padx=(12, 0))

        if actions:
            for idx, (btn_text, btn_variant, callback, is_enabled) in enumerate(actions):
                BrutalistButton(
                    right,
                    text=btn_text,
                    command=callback,
                    variant=btn_variant,
                    padx=8,
                    pady=3,
                    enabled=is_enabled,
                    parent_bg=surface_bg,
                ).pack(side="left", padx=(6 if idx > 0 else 0, 0))

        xp_variant = "white" if completed_surface else "yellow"
        BrutalistBadge(right, text=format_xp(xp_value, signed=True), variant=xp_variant).pack(
            side="left", padx=(10, 0)
        )

        # Left: Badges + Title + Subtask/Due metadata
        left = tk.Frame(row, bg=surface_bg)
        left.pack(side="left", fill="x", expand=True)

        badges = tk.Frame(left, bg=surface_bg)
        badges.pack(anchor="w", pady=(0, 4))
        BrutalistBadge(badges, text=status_label, variant=status_variant).pack(
            side="left", padx=(0, 6)
        )
        diff_variant = "white" if completed_surface else difficulty_badge_variant(difficulty)
        BrutalistBadge(badges, text=difficulty, variant=diff_variant).pack(
            side="left", padx=(0, 6)
        )
        BrutalistBadge(
            badges,
            text=category,
            variant="white" if completed_surface else "neutral",
        ).pack(side="left", padx=(0, 6))
        if quest_type_label:
            BrutalistBadge(
                badges,
                text=quest_type_label,
                variant="ink" if quest_type_label.upper() == "DAILY" else "white",
            ).pack(side="left", padx=(0, 6))

        if subtask_summary:
            tk.Label(
                badges,
                text=subtask_summary.upper(),
                font=ThemeFonts.mono_sm(),
                bg=surface_bg,
                fg=INK,
            ).pack(side="left", padx=(6, 0))

        if meta_text:
            tk.Label(
                badges,
                text=f"· {meta_text.upper()}",
                font=ThemeFonts.mono_sm(),
                bg=surface_bg,
                fg=ERROR_RED if meta_urgent else MUTED_INK,
            ).pack(side="left", padx=(6, 0))

        title_cursor = "hand2" if on_open is not None else "arrow"
        self.title_label = tk.Label(
            left,
            text=title,
            font=ThemeFonts.headline_sm(),
            bg=surface_bg,
            fg=INK,
            anchor="w",
            justify="left",
            cursor=title_cursor,
        )
        self.title_label.pack(fill="x", anchor="w")
        bind_dynamic_wrap(self.title_label, left, margin=16, min_wrap=180)
        if on_open is not None:
            self.title_label.bind(
                "<Button-1>",
                lambda _e: (play_ui_sound("click"), on_open()),
            )

        if progress_percentage is not None:
            bar_fill = (
                progress_fill_color
                if progress_fill_color is not None
                else (
                    SUCCESS_GREEN
                    if completed_surface
                    else (ERROR_RED if meta_urgent else PRIMARY_YELLOW)
                )
            )
            BrutalistProgressBar(
                left,
                percentage=progress_percentage,
                height=8,
                fill_color=bar_fill,
                track_color=CARD_BG if completed_surface else SECONDARY_BG,
            ).pack(fill="x", pady=(6, 0))

    @staticmethod
    def created_meta(created_at: str) -> str:
        """Format creation date metadata for card footer."""
        return f"CREATED {format_editorial_date(created_at)}"

    @staticmethod
    def completed_meta(completed_at: str) -> str:
        """Format completion date metadata for card footer."""
        return f"DONE {format_editorial_date(completed_at)}"
