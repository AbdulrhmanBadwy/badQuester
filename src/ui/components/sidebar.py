"""Persistent left navigation sidebar modeled after Google Stitch QUEST layout."""

from __future__ import annotations

from typing import Callable
import tkinter as tk

from src.ui.components.widgets import BrutalistCard, BrutalistProgressBar
from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    CONTROL_SHADOW_OFFSET,
    INK,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SIDEBAR_WIDTH,
    ThemeFonts,
    format_xp,
    get_main_bg,
    resolve_asset_path,
)


class _NavButton(tk.Frame):
    """Single sidebar navigation item with 2px vector icon and active shadow highlight."""

    def __init__(
        self,
        parent: tk.Widget,
        key: str,
        label: str,
        icon_kind: str,
        on_click: Callable[[str], None],
    ) -> None:
        super().__init__(parent, bg=CARD_BG, bd=0, highlightthickness=0)
        self.key = key
        self._icon_kind = icon_kind
        self._on_click = on_click
        self._active = False
        self._hovered = False

        offset = CONTROL_SHADOW_OFFSET
        self._offset = offset
        self._shadow = tk.Frame(self, bg=INK, bd=0, highlightthickness=0)

        self._surface = tk.Frame(
            self,
            bg=CARD_BG,
            bd=0,
            highlightbackground=CARD_BG,
            highlightthickness=BORDER_WIDTH,
            padx=12,
            pady=9,
            cursor="hand2",
        )
        self._surface.pack(fill="x", padx=(0, offset), pady=(0, offset))

        self._icon = tk.Canvas(
            self._surface,
            width=18,
            height=18,
            bg=CARD_BG,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self._icon.pack(side="left")

        self._label = tk.Label(
            self._surface,
            text=label.upper(),
            font=ThemeFonts.label_md(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            cursor="hand2",
        )
        self._label.pack(side="left", padx=(10, 0), fill="x", expand=True)

        for widget in (self._surface, self._icon, self._label):
            widget.bind("<Button-1>", self._handle_click)
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)

        self._draw_icon(INK)

    def _handle_click(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        play_ui_sound("click")
        self._on_click(self.key)

    def set_active(self, active: bool) -> None:
        if self._active == active:
            return
        self._active = active
        self._refresh()

    def _on_enter(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if not self._hovered:
            self._hovered = True
            self._refresh()

    def _on_leave(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._hovered:
            self._hovered = False
            self._refresh()

    def _refresh(self) -> None:
        offset = self._offset
        if self._active:
            bg = PRIMARY_YELLOW
            fg = ON_PRIMARY_YELLOW
            border = INK
            self._shadow.place(
                x=offset,
                y=offset,
                relwidth=1.0,
                relheight=1.0,
                width=-offset,
                height=-offset,
            )
            self._surface.lift()
        elif self._hovered:
            bg = SECONDARY_BG
            fg = INK
            border = INK
            self._shadow.place_forget()
        else:
            bg = CARD_BG
            fg = INK
            border = CARD_BG
            self._shadow.place_forget()

        self._surface.configure(bg=bg, highlightbackground=border, highlightcolor=border)
        self._icon.configure(bg=bg)
        self._label.configure(bg=bg, fg=fg)
        self._draw_icon(fg)

    def _draw_icon(self, stroke: str) -> None:
        """Draw crisp 2px geometric Lucide-style outline icon (no emojis)."""
        c = self._icon
        c.delete("all")
        kind = self._icon_kind
        if kind == "dashboard":
            c.create_rectangle(2, 2, 8, 9, outline=stroke, width=2)
            c.create_rectangle(11, 2, 16, 6, outline=stroke, width=2)
            c.create_rectangle(11, 9, 16, 16, outline=stroke, width=2)
            c.create_rectangle(2, 12, 8, 16, outline=stroke, width=2)
        elif kind == "quests":
            c.create_oval(3, 3, 15, 15, outline=stroke, width=2)
            c.create_line(9, 1, 9, 5, fill=stroke, width=2)
            c.create_line(9, 13, 9, 17, fill=stroke, width=2)
            c.create_line(1, 9, 5, 9, fill=stroke, width=2)
            c.create_line(13, 9, 17, 9, fill=stroke, width=2)
        elif kind == "statistics":
            c.create_line(4, 16, 4, 10, fill=stroke, width=2)
            c.create_line(9, 16, 9, 3, fill=stroke, width=2)
            c.create_line(14, 16, 14, 7, fill=stroke, width=2)
            c.create_line(2, 16, 16, 16, fill=stroke, width=2)
        elif kind == "achievements":
            c.create_rectangle(5, 2, 13, 9, outline=stroke, width=2)
            c.create_line(2, 4, 5, 4, 5, 7, 2, 7, 2, 4, fill=stroke, width=2)
            c.create_line(13, 4, 16, 4, 16, 7, 13, 7, fill=stroke, width=2)
            c.create_line(9, 9, 9, 14, fill=stroke, width=2)
            c.create_line(5, 15, 13, 15, fill=stroke, width=2)
        elif kind == "settings":
            c.create_line(2, 5, 16, 5, fill=stroke, width=2)
            c.create_rectangle(5, 3, 8, 7, fill=stroke, outline=stroke)
            c.create_line(2, 13, 16, 13, fill=stroke, width=2)
            c.create_rectangle(11, 11, 14, 15, fill=stroke, outline=stroke)


class Sidebar(tk.Frame):
    """Persistent left navigation sidebar with Brand Logo, 5 Nav Links, and Operator Status."""

    NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
        ("dashboard", "Dashboard", "dashboard"),
        ("quests", "My Quests", "quests"),
        ("statistics", "Statistics", "statistics"),
        ("achievements", "Achievements", "achievements"),
        ("settings", "Settings", "settings"),
    )

    SCREEN_TO_NAV_KEY: dict[str, str] = {
        "dashboard": "dashboard",
        "quests": "quests",
        "quest_form": "quests",
        "quest_details": "quests",
        "statistics": "statistics",
        "achievements": "achievements",
        "settings": "settings",
    }

    def __init__(
        self,
        parent: tk.Widget,
        on_navigate: Callable[[str], None],
    ) -> None:
        super().__init__(
            parent,
            width=SIDEBAR_WIDTH,
            bg=CARD_BG,
            bd=0,
            highlightthickness=0,
        )
        self.pack_propagate(False)
        self._on_navigate = on_navigate
        self._nav_buttons: dict[str, _NavButton] = {}

        inner = tk.Frame(self, bg=CARD_BG)
        inner.pack(side="left", fill="both", expand=True)

        right_border = tk.Frame(self, bg=INK, width=BORDER_WIDTH)
        right_border.pack(side="right", fill="y")

        self._build_brand_header(inner)
        self._build_navigation(inner)
        self._build_operator_status(inner)

    def _build_brand_header(self, parent: tk.Frame) -> None:
        brand_wrap = tk.Frame(parent, bg=CARD_BG, padx=18, pady=18)
        brand_wrap.pack(fill="x")

        self._logo_photo: tk.PhotoImage | None = None
        png_path = resolve_asset_path("icons", "badquester.png")
        logo_widget: tk.Widget

        if png_path.exists():
            try:
                raw_logo = tk.PhotoImage(file=str(png_path))
                factor = max(1, raw_logo.width() // 42)
                self._logo_photo = raw_logo.subsample(factor, factor)
            except tk.TclError:
                self._logo_photo = None

        if self._logo_photo is not None:
            logo_widget = tk.Label(
                brand_wrap,
                image=self._logo_photo,
                bg=CARD_BG,
                bd=0,
                cursor="hand2",
            )
            logo_widget.pack(side="left")
        else:
            logo_holder = tk.Frame(brand_wrap, bg=CARD_BG, width=42, height=42)
            logo_holder.pack(side="left")
            logo_holder.pack_propagate(False)

            logo_widget = tk.Canvas(
                logo_holder,
                width=42,
                height=42,
                bg=CARD_BG,
                bd=0,
                highlightthickness=0,
                cursor="hand2",
            )
            logo_widget.pack()
            logo_widget.create_rectangle(3, 3, 41, 41, fill=PRIMARY_YELLOW, outline="")
            logo_widget.create_rectangle(1, 1, 39, 39, fill=INK, outline=INK, width=2)
            logo_widget.create_polygon(
                20, 6, 34, 20, 20, 34, 6, 20,
                outline=PRIMARY_YELLOW,
                fill="",
                width=2,
            )
            logo_widget.create_rectangle(16, 16, 24, 24, fill=PRIMARY_YELLOW, outline="")

        text_box = tk.Frame(brand_wrap, bg=CARD_BG, cursor="hand2")
        text_box.pack(side="left", padx=(12, 0))

        title = tk.Label(
            text_box,
            text="badQuester",
            font=ThemeFonts.headline_md(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            cursor="hand2",
        )
        title.pack(anchor="w")

        version = tk.Label(
            text_box,
            text="QUEST CMD v2.2",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            cursor="hand2",
        )
        version.pack(anchor="w")

        for widget in (logo_widget, text_box, title, version):
            widget.bind("<Button-1>", self._handle_brand_click)

        divider = tk.Frame(parent, bg=INK, height=BORDER_WIDTH)
        divider.pack(fill="x")

    def _handle_brand_click(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        play_ui_sound("click")
        self._on_navigate("dashboard")

    def _build_navigation(self, parent: tk.Frame) -> None:
        nav_frame = tk.Frame(parent, bg=CARD_BG, padx=14, pady=14)
        nav_frame.pack(fill="x")

        for key, label, icon_kind in self.NAV_ITEMS:
            btn = _NavButton(
                nav_frame,
                key=key,
                label=label,
                icon_kind=icon_kind,
                on_click=self._on_navigate,
            )
            btn.pack(fill="x", pady=(0, 6))
            self._nav_buttons[key] = btn

    def _build_operator_status(self, parent: tk.Frame) -> None:
        footer_bg = get_main_bg()
        self._footer_wrap = tk.Frame(parent, bg=footer_bg)
        self._footer_wrap.pack(side="bottom", fill="x")

        top_border = tk.Frame(self._footer_wrap, bg=INK, height=BORDER_WIDTH)
        top_border.pack(fill="x")

        self._pad_frame = tk.Frame(self._footer_wrap, bg=footer_bg, padx=14, pady=14)
        self._pad_frame.pack(fill="x")

        self._status_card = BrutalistCard(
            self._pad_frame,
            bg=CARD_BG,
            parent_bg=footer_bg,
            padding=10,
            shadow_offset=CONTROL_SHADOW_OFFSET,
        )
        self._status_card.pack(fill="x")

        top_row = tk.Frame(self._status_card.body, bg=CARD_BG)
        top_row.pack(fill="x", pady=(0, 6))

        self.level_label = tk.Label(
            top_row,
            text="OPERATOR LVL 1",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        )
        self.level_label.pack(side="left")

        self.pct_label = tk.Label(
            top_row,
            text="0%",
            font=ThemeFonts.mono_sm(),
            bg=PRIMARY_YELLOW,
            fg=ON_PRIMARY_YELLOW,
            padx=5,
            pady=1,
            highlightbackground=INK,
            highlightthickness=1,
        )
        self.pct_label.pack(side="right")

        self.progress_bar = BrutalistProgressBar(
            self._status_card.body,
            percentage=0.0,
            height=10,
        )
        self.progress_bar.pack(fill="x", pady=(0, 6))

        bottom_row = tk.Frame(self._status_card.body, bg=CARD_BG)
        bottom_row.pack(fill="x")

        self.xp_label = tk.Label(
            bottom_row,
            text="0 XP",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        )
        self.xp_label.pack(side="left")

        self.streak_label = tk.Label(
            bottom_row,
            text="0D STREAK",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        )
        self.streak_label.pack(side="right")

    def set_canvas_bg(self, bg: str) -> None:
        """Update footer surface background when switching Cream vs Paper theme."""
        self._footer_wrap.configure(bg=bg)
        self._pad_frame.configure(bg=bg)
        self._status_card.configure(bg=bg)

    def set_active_screen(self, screen_name: str) -> None:
        target_nav = self.SCREEN_TO_NAV_KEY.get(screen_name, "")
        for key, btn in self._nav_buttons.items():
            btn.set_active(key == target_nav)

    def update_operator_status(
        self,
        level: int,
        progress_percentage: float,
        total_xp: int,
        current_streak: int,
    ) -> None:
        self.level_label.configure(text=f"OPERATOR LVL {level}")
        self.pct_label.configure(text=f"{int(round(progress_percentage))}%")
        self.progress_bar.set_progress(progress_percentage)
        self.xp_label.configure(text=format_xp(total_xp))
        self.streak_label.configure(text=f"{current_streak}D STREAK")
