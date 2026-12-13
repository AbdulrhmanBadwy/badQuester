"""Reusable Neo-Brutalist Tkinter widgets modeled after Google Stitch QUEST tokens."""

from __future__ import annotations

import sys
from typing import Callable
import tkinter as tk
from tkinter import ttk

from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    CARD_SHADOW_OFFSET,
    CONTROL_SHADOW_OFFSET,
    ERROR_BG,
    ERROR_RED,
    INK,
    MODAL_BACKDROP_BG,
    MUTED_INK,
    ON_ERROR_BG,
    ON_ERROR_RED,
    ON_INK,
    ON_PRIMARY_YELLOW,
    ON_SECONDARY_BLUE,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SECONDARY_BLUE,
    SUCCESS_BG,
    ThemeFonts,
    get_main_bg,
)


class BrutalistCard(tk.Frame):
    """Sharp 0px-radius card with 2px ink border and hard 4px offset black shadow."""

    def __init__(
        self,
        parent: tk.Widget,
        bg: str = CARD_BG,
        parent_bg: str | None = None,
        padding: int | tuple[int, int] = 18,
        shadow_offset: int = CARD_SHADOW_OFFSET,
        border_width: int = BORDER_WIDTH,
    ) -> None:
        resolved_parent_bg = parent_bg if parent_bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_parent_bg, bd=0, highlightthickness=0)

        if isinstance(padding, tuple):
            pad_x, pad_y = padding
        else:
            pad_x = pad_y = padding

        self._shadow_offset = shadow_offset
        if shadow_offset > 0:
            self._shadow = tk.Frame(self, bg=INK, bd=0, highlightthickness=0)
            self._shadow.place(
                x=shadow_offset,
                y=shadow_offset,
                relwidth=1.0,
                relheight=1.0,
                width=-shadow_offset,
                height=-shadow_offset,
            )

        self.body = tk.Frame(
            self,
            bg=bg,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=border_width,
            padx=pad_x,
            pady=pad_y,
        )
        self.body.pack(
            fill="both",
            expand=True,
            padx=(0, shadow_offset),
            pady=(0, shadow_offset),
        )
        self.body.lift()

    def set_surface_bg(self, color: str) -> None:
        """Update the card's inner surface background color."""
        self.body.configure(bg=color)


class BrutalistButton(tk.Frame):
    """Tactile Neo-Brutalist button with 2px border, 2px hard shadow, and mechanical click."""

    VARIANTS: dict[str, tuple[str, str, str, str]] = {
        "primary": (PRIMARY_YELLOW, ON_PRIMARY_YELLOW, INK, PRIMARY_YELLOW),
        "secondary": (CARD_BG, INK, SECONDARY_BG, INK),
        "yellow_hover": (CARD_BG, INK, PRIMARY_YELLOW, ON_PRIMARY_YELLOW),
        "destructive": (ERROR_RED, ON_ERROR_RED, INK, ON_INK),
        "success": (SUCCESS_BG, ON_SUCCESS_BG, INK, PRIMARY_YELLOW),
    }

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None] | None = None,
        variant: str = "primary",
        padx: int = 14,
        pady: int = 7,
        enabled: bool = True,
        parent_bg: str | None = None,
        shadow_offset: int = CONTROL_SHADOW_OFFSET,
        font: tuple | None = None,
        click_sound: str | None = "click",
    ) -> None:
        resolved_parent_bg = parent_bg if parent_bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_parent_bg, bd=0, highlightthickness=0)

        self._command = command
        self._variant = variant if variant in self.VARIANTS else "primary"
        self._enabled = enabled
        self._shadow_offset = shadow_offset
        self._click_sound = click_sound
        self._pressed = False
        self._hovered = False
        self._visual_geometry_state: str = ""

        self._shadow = tk.Frame(self, bg=INK, bd=0, highlightthickness=0)
        self._label = tk.Label(
            self,
            text=text.upper(),
            font=font if font is not None else ThemeFonts.label_md(),
            padx=padx,
            pady=pady,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )

        self._label.bind("<Enter>", self._on_enter)
        self._label.bind("<Leave>", self._on_leave)
        self._label.bind("<ButtonPress-1>", self._on_press)
        self._label.bind("<ButtonRelease-1>", self._on_release)

        self._apply_visual_state()

    def set_text(self, text: str) -> None:
        self._label.configure(text=text.upper())

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._pressed = False
        self._hovered = False
        self._apply_visual_state()

    def set_variant(self, variant: str) -> None:
        if variant in self.VARIANTS:
            self._variant = variant
            self._apply_visual_state()

    def invoke(self) -> None:
        """Programmatically trigger the button action if enabled."""
        if self._enabled and self._command is not None:
            if self._click_sound is not None:
                play_ui_sound(self._click_sound)
            self._command()

    def _apply_visual_state(self) -> None:
        offset = self._shadow_offset
        if not self._enabled:
            self._label.configure(bg=SECONDARY_BG, fg=MUTED_INK, cursor="arrow")
            if self._visual_geometry_state != "disabled":
                self._visual_geometry_state = "disabled"
                self._shadow.place_forget()
                self._label.pack_forget()
                self._label.pack(
                    fill="both",
                    expand=True,
                    padx=(0, offset),
                    pady=(0, offset),
                )
            return

        default_bg, default_fg, hover_bg, hover_fg = self.VARIANTS[self._variant]
        bg = hover_bg if self._hovered else default_bg
        fg = hover_fg if self._hovered else default_fg
        self._label.configure(bg=bg, fg=fg, cursor="hand2")

        target_geom = "pressed" if (self._pressed or offset <= 0) else "raised"
        if self._visual_geometry_state == target_geom:
            return
        self._visual_geometry_state = target_geom

        self._label.pack_forget()
        if target_geom == "pressed":
            self._shadow.place_forget()
            self._label.pack(
                fill="both",
                expand=True,
                padx=(offset, 0),
                pady=(offset, 0),
            )
        else:
            self._shadow.place(
                x=offset,
                y=offset,
                relwidth=1.0,
                relheight=1.0,
                width=-offset,
                height=-offset,
            )
            self._label.pack(
                fill="both",
                expand=True,
                padx=(0, offset),
                pady=(0, offset),
            )
            self._label.lift()

    def _on_enter(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._enabled and not self._hovered:
            self._hovered = True
            self._apply_visual_state()

    def _on_leave(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._enabled and (self._hovered or self._pressed):
            self._hovered = False
            self._pressed = False
            self._apply_visual_state()

    def _on_press(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._enabled:
            self._pressed = True
            self._apply_visual_state()
            if self._click_sound == "click":
                play_ui_sound("click")

    def _on_release(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        if not self._enabled:
            return
        was_pressed = self._pressed
        self._pressed = False
        widget = event.widget
        inside = (
            0 <= event.x <= widget.winfo_width()
            and 0 <= event.y <= widget.winfo_height()
        )
        self._hovered = inside
        self._apply_visual_state()
        if was_pressed and inside and self._command is not None:
            if self._click_sound not in (None, "click"):
                play_ui_sound(self._click_sound)
            self._command()


class BrutalistBadge(tk.Label):
    """Sharp 2px-bordered single-widget status or numeric XP tag."""

    BADGE_STYLES: dict[str, tuple[str, str]] = {
        "yellow": (PRIMARY_YELLOW, ON_PRIMARY_YELLOW),
        "success": (SUCCESS_BG, ON_SUCCESS_BG),
        "error": (ERROR_BG, ON_ERROR_BG),
        "error_solid": (ERROR_RED, ON_ERROR_RED),
        "blue": (SECONDARY_BLUE, ON_SECONDARY_BLUE),
        "neutral": (SECONDARY_BG, INK),
        "white": (CARD_BG, INK),
        "ink": (INK, PRIMARY_YELLOW),
    }

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        variant: str = "yellow",
        padx: int = 7,
        pady: int = 2,
    ) -> None:
        bg, fg = self.BADGE_STYLES.get(variant, self.BADGE_STYLES["neutral"])
        super().__init__(
            parent,
            text=text.upper(),
            font=ThemeFonts.mono_sm(),
            bg=bg,
            fg=fg,
            padx=padx,
            pady=pady,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self._label = self

    def set_badge(self, text: str, variant: str | None = None) -> None:
        if variant is not None and variant in self.BADGE_STYLES:
            bg, fg = self.BADGE_STYLES[variant]
            self.configure(text=text.upper(), bg=bg, fg=fg)
        else:
            self.configure(text=text.upper())


class BrutalistProgressBar(tk.Canvas):
    """Sharp 2px-bordered Neo-Brutalist progress bar with internal 2px fill divider."""

    def __init__(
        self,
        parent: tk.Widget,
        percentage: float = 0.0,
        height: int = 14,
        fill_color: str = PRIMARY_YELLOW,
        track_color: str = SECONDARY_BG,
    ) -> None:
        super().__init__(
            parent,
            height=height,
            bg=track_color,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self._percentage = max(0.0, min(100.0, float(percentage)))
        self._fill_color = fill_color
        self._track_color = track_color
        self.bind("<Configure>", self._redraw)

    def set_progress(self, percentage: float, fill_color: str | None = None) -> None:
        self._percentage = max(0.0, min(100.0, float(percentage)))
        if fill_color is not None:
            self._fill_color = fill_color
        self._redraw()

    def _redraw(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        self.delete("all")
        width = max(0, self.winfo_width())
        height = max(0, self.winfo_height())
        if width <= 0 or height <= 0 or self._percentage <= 0.0:
            return

        fill_w = int(round((self._percentage / 100.0) * width))
        if fill_w <= 0:
            return

        self.create_rectangle(0, 0, fill_w, height, fill=self._fill_color, outline="")
        if 0 < fill_w < width:
            self.create_line(fill_w, 0, fill_w, height, fill=INK, width=BORDER_WIDTH)


class BrutalistCheckbox(tk.Canvas):
    """Sharp 0px-radius 20x20 Neo-Brutalist checkbox with 2px miter checkmark."""

    def __init__(
        self,
        parent: tk.Widget,
        checked: bool = False,
        on_toggle: Callable[[bool], None] | None = None,
        size: int = 20,
        enabled: bool = True,
    ) -> None:
        super().__init__(
            parent,
            width=size,
            height=size,
            bg=PRIMARY_YELLOW if checked else CARD_BG,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
            cursor="hand2" if enabled else "arrow",
        )
        self._checked = bool(checked)
        self._on_toggle = on_toggle
        self._size = size
        self._enabled = enabled
        self.bind("<Button-1>", self._handle_click)
        self.bind("<Configure>", lambda _e: self._redraw())
        self._redraw()

    @property
    def checked(self) -> bool:
        return self._checked

    def set_checked(self, checked: bool) -> None:
        self._checked = bool(checked)
        self._redraw()

    def toggle(self) -> None:
        if not self._enabled:
            return
        self._checked = not self._checked
        self._redraw()
        if self._on_toggle is not None:
            self._on_toggle(self._checked)

    def _handle_click(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        self.toggle()

    def _redraw(self) -> None:
        self.delete("all")
        fill = PRIMARY_YELLOW if self._checked else (CARD_BG if self._enabled else SECONDARY_BG)
        self.configure(bg=fill)
        if self._checked:
            s = self._size
            self.create_line(
                int(s * 0.22),
                int(s * 0.52),
                int(s * 0.44),
                int(s * 0.74),
                int(s * 0.80),
                int(s * 0.26),
                fill=INK,
                width=2,
            )


class BrutalistToggle(tk.Canvas):
    """Sharp 0px mechanical ON/OFF switch for Stitch Notification Preferences."""

    def __init__(
        self,
        parent: tk.Widget,
        value: bool = True,
        on_change: Callable[[bool], None] | None = None,
        width: int = 48,
        height: int = 24,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=PRIMARY_YELLOW if value else SECONDARY_BG,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
            cursor="hand2",
        )
        self._value = bool(value)
        self._on_change = on_change
        self._toggle_w = width
        self._toggle_h = height
        self.bind("<Button-1>", self._on_click)
        self.bind("<Configure>", lambda _e: self._redraw())
        self._redraw()

    @property
    def value(self) -> bool:
        return self._value

    def set_value(self, value: bool, notify: bool = False) -> None:
        self._value = bool(value)
        self._redraw()
        if notify and self._on_change is not None:
            self._on_change(self._value)

    def toggle(self) -> None:
        play_ui_sound("click")
        self.set_value(not self._value, notify=True)

    def _on_click(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        self.toggle()

    def _redraw(self) -> None:
        self.delete("all")
        bg = PRIMARY_YELLOW if self._value else SECONDARY_BG
        self.configure(bg=bg)
        pad = 3
        thumb_w = (self._toggle_w // 2) - pad - 1
        x0 = (self._toggle_w - pad - thumb_w) if self._value else pad
        x1 = x0 + thumb_w
        self.create_rectangle(
            x0,
            pad,
            x1,
            self._toggle_h - pad,
            fill=INK if self._value else CARD_BG,
            outline=INK,
            width=2,
        )


class SectionEyebrow(tk.Frame):
    """Stitch section header eyebrow: 12x12 bordered square + uppercase label."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        bg: str | None = None,
        square_color: str = PRIMARY_YELLOW,
    ) -> None:
        resolved_bg = bg if bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_bg, bd=0, highlightthickness=0)

        marker = tk.Frame(
            self,
            width=12,
            height=12,
            bg=square_color,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
        )
        marker.pack_propagate(False)
        marker.pack(side="left", pady=1)

        self.label = tk.Label(
            self,
            text=text.upper(),
            font=ThemeFonts.label_eyebrow(),
            bg=resolved_bg,
            fg=INK,
        )
        self.label.pack(side="left", padx=(8, 0))

    def set_text(self, text: str) -> None:
        self.label.configure(text=text.upper())


class PageHeaderBanner(tk.Frame):
    """Stitch hero/page title block with eyebrow, yellow-underlined headline, and CTA/stat slots."""

    def __init__(
        self,
        parent: tk.Widget,
        eyebrow: str,
        title_prefix: str,
        accent_word: str,
        subtitle: str = "",
        cta_text: str | None = None,
        cta_command: Callable[[], None] | None = None,
        right_badge_text: str | None = None,
        right_stats: list[tuple[str, str, str]] | None = None,
        bg: str | None = None,
    ) -> None:
        resolved_bg = bg if bg is not None else get_main_bg()
        super().__init__(parent, bg=resolved_bg, bd=0, highlightthickness=0)

        top_row = tk.Frame(self, bg=resolved_bg)
        top_row.pack(fill="x")

        self.cta_button: BrutalistButton | None = None
        if cta_text and cta_command is not None:
            self.cta_button = BrutalistButton(
                top_row,
                text=cta_text,
                command=cta_command,
                variant="primary",
                padx=18,
                pady=10,
                shadow_offset=CARD_SHADOW_OFFSET,
                parent_bg=resolved_bg,
            )
            self.cta_button.pack(side="right", anchor="s", padx=(16, 0))

        self.right_badge: BrutalistCard | None = None
        if right_badge_text:
            self.right_badge = BrutalistCard(
                top_row,
                bg=CARD_BG,
                parent_bg=resolved_bg,
                padding=(12, 6),
                shadow_offset=CONTROL_SHADOW_OFFSET,
            )
            tk.Label(
                self.right_badge.body,
                text=right_badge_text.upper(),
                font=ThemeFonts.mono_sm(),
                bg=CARD_BG,
                fg=INK,
            ).pack()
            self.right_badge.pack(side="right", anchor="s", padx=(16, 0))

        if right_stats:
            stats_wrap = tk.Frame(top_row, bg=resolved_bg)
            stats_wrap.pack(side="right", anchor="s", padx=(16, 0))
            for idx, (stat_lbl, stat_val, stat_bg) in enumerate(right_stats):
                chip = BrutalistCard(
                    stats_wrap,
                    bg=stat_bg,
                    parent_bg=resolved_bg,
                    padding=(14, 8),
                    shadow_offset=CONTROL_SHADOW_OFFSET,
                )
                chip.pack(side="left", padx=(10 if idx > 0 else 0, 0))
                tk.Label(
                    chip.body,
                    text=stat_lbl.upper(),
                    font=ThemeFonts.label_eyebrow(),
                    bg=stat_bg,
                    fg=INK,
                    anchor="w",
                ).pack(anchor="w")
                tk.Label(
                    chip.body,
                    text=stat_val.upper(),
                    font=ThemeFonts.mono_md(),
                    bg=stat_bg,
                    fg=INK,
                    anchor="w",
                ).pack(anchor="w", pady=(2, 0))

        left = tk.Frame(top_row, bg=resolved_bg)
        left.pack(side="left", fill="x", expand=True, anchor="w")

        self.eyebrow_widget = SectionEyebrow(left, text=eyebrow, bg=resolved_bg)
        self.eyebrow_widget.pack(anchor="w", pady=(0, 6))

        headline_row = tk.Frame(left, bg=resolved_bg)
        headline_row.pack(anchor="w")

        if title_prefix.strip():
            self.prefix_label = tk.Label(
                headline_row,
                text=f"{title_prefix.strip().upper()} ",
                font=ThemeFonts.display_lg(),
                bg=resolved_bg,
                fg=INK,
            )
            self.prefix_label.grid(row=0, column=0, sticky="sw")
            accent_col = 1
        else:
            self.prefix_label = None
            accent_col = 0

        self.accent_label = tk.Label(
            headline_row,
            text=accent_word.strip().upper(),
            font=ThemeFonts.display_lg(),
            bg=resolved_bg,
            fg=INK,
        )
        self.accent_label.grid(row=0, column=accent_col, sticky="sw")

        self.underline = tk.Frame(headline_row, bg=PRIMARY_YELLOW, height=5)
        self.underline.grid(row=1, column=accent_col, sticky="ew", pady=(0, 2))

        self.subtitle_label: tk.Label | None = None
        if subtitle:
            self.subtitle_label = tk.Label(
                left,
                text=subtitle,
                font=ThemeFonts.body_lg(),
                bg=resolved_bg,
                fg=INK,
                anchor="w",
                justify="left",
            )
            self.subtitle_label.pack(fill="x", anchor="w", pady=(8, 0))
            bind_dynamic_wrap(self.subtitle_label, left, margin=8, min_wrap=180)

        divider = tk.Frame(self, bg=INK, height=BORDER_WIDTH)
        divider.pack(fill="x", pady=(16, 0))


class BrutalistTabs(tk.Frame):
    """Horizontal connected tab strip matching Stitch `@components/tabs.html`."""

    def __init__(
        self,
        parent: tk.Widget,
        tabs: list[tuple[str, str]] | list[tuple[str, str, str]],
        on_select: Callable[[str], None],
        initial_key: str | None = None,
        parent_bg: str | None = None,
        padx: int = 14,
        pady: int = 8,
    ) -> None:
        resolved_parent_bg = parent_bg if parent_bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_parent_bg, bd=0, highlightthickness=0)

        self._on_select = on_select
        self._active_key = initial_key if initial_key is not None else (tabs[0][0] if tabs else "")
        self._tab_frames: dict[str, tk.Frame] = {}
        self._tab_labels: dict[str, tk.Label] = {}
        self._tab_icons: dict[str, tuple[tk.Canvas, str]] = {}

        offset = CONTROL_SHADOW_OFFSET
        shadow = tk.Frame(self, bg=INK, bd=0, highlightthickness=0)
        shadow.place(
            x=offset,
            y=offset,
            relwidth=1.0,
            relheight=1.0,
            width=-offset,
            height=-offset,
        )

        strip = tk.Frame(
            self,
            bg=INK,
            bd=0,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
        )
        strip.pack(padx=(0, offset), pady=(0, offset))
        strip.lift()

        for idx, item in enumerate(tabs):
            key = item[0]
            title = item[1]
            icon_kind = item[2] if len(item) > 2 else ""

            cell = tk.Frame(strip, bg=CARD_BG, padx=padx, pady=pady, cursor="hand2")
            right_gap = BORDER_WIDTH if idx < len(tabs) - 1 else 0
            cell.pack(side="left", padx=(0, right_gap))

            widgets_to_bind: list[tk.Widget] = [cell]
            if icon_kind:
                icon_cv = tk.Canvas(
                    cell,
                    width=14,
                    height=14,
                    bg=CARD_BG,
                    bd=0,
                    highlightthickness=0,
                    cursor="hand2",
                )
                icon_cv.pack(side="left", padx=(0, 6 if title else 0))
                self._tab_icons[key] = (icon_cv, icon_kind)
                widgets_to_bind.append(icon_cv)

            lbl = tk.Label(
                cell,
                text=title.upper(),
                font=ThemeFonts.label_md(),
                bg=CARD_BG,
                fg=INK,
                cursor="hand2",
            )
            lbl.pack(side="left")
            widgets_to_bind.append(lbl)

            for w in widgets_to_bind:
                w.bind("<Button-1>", lambda _e, k=key: self.select(k))
                w.bind("<Enter>", lambda _e, k=key: self._on_hover(k, True))
                w.bind("<Leave>", lambda _e, k=key: self._on_hover(k, False))

            self._tab_frames[key] = cell
            self._tab_labels[key] = lbl

        self._refresh_styles()

    @property
    def active_key(self) -> str:
        return self._active_key

    def select(self, key: str, notify: bool = True) -> None:
        if key not in self._tab_labels:
            return
        self._active_key = key
        self._refresh_styles()
        if notify:
            play_ui_sound("click")
            self._on_select(key)

    def update_label(self, key: str, text: str) -> None:
        if key in self._tab_labels:
            self._tab_labels[key].configure(text=text.upper())

    def _on_hover(self, key: str, entering: bool) -> None:
        if key == self._active_key:
            return
        bg = SECONDARY_BG if entering else CARD_BG
        cell = self._tab_frames.get(key)
        lbl = self._tab_labels.get(key)
        if cell is not None:
            cell.configure(bg=bg)
        if lbl is not None:
            lbl.configure(bg=bg)
        if key in self._tab_icons:
            cv, kind = self._tab_icons[key]
            cv.configure(bg=bg)
            _draw_tab_icon(cv, kind, INK)

    def _refresh_styles(self) -> None:
        for key, lbl in self._tab_labels.items():
            is_active = key == self._active_key
            bg = PRIMARY_YELLOW if is_active else CARD_BG
            fg = ON_PRIMARY_YELLOW if is_active else INK
            cell = self._tab_frames[key]
            cell.configure(bg=bg)
            lbl.configure(bg=bg, fg=fg)
            if key in self._tab_icons:
                cv, kind = self._tab_icons[key]
                cv.configure(bg=bg)
                _draw_tab_icon(cv, kind, fg)


class BrutalistModal(tk.Frame):
    """In-window Neo-Brutalist confirmation modal matching Stitch Delete/Reset overlays.

    Lives inside the single root `tk.Tk` window without spawning any `tk.Toplevel`.
    """

    def __init__(self, root: tk.Misc) -> None:
        super().__init__(root, bg=MODAL_BACKDROP_BG, bd=0, highlightthickness=0)
        self.is_open: bool = False
        self.result: bool = False
        self.result_var = tk.BooleanVar(master=root, value=False)
        self._on_decision: Callable[[bool], None] | None = None

        self._center_wrap = tk.Frame(self, bg=MODAL_BACKDROP_BG, padx=24, pady=24)
        self._center_wrap.place(relx=0.5, rely=0.5, anchor="center")

        self.card = BrutalistCard(
            self._center_wrap,
            bg=CARD_BG,
            parent_bg=MODAL_BACKDROP_BG,
            padding=24,
            shadow_offset=CARD_SHADOW_OFFSET,
        )
        self.card.pack()

        hdr = tk.Frame(self.card.body, bg=CARD_BG)
        hdr.pack(fill="x", pady=(0, 10))
        self.eyebrow_badge = BrutalistBadge(hdr, text="CONFIRM ACTION", variant="error")
        self.eyebrow_badge.pack(side="left")

        self.title_label = tk.Label(
            self.card.body,
            text="",
            font=ThemeFonts.headline_lg(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            justify="left",
            wraplength=440,
        )
        self.title_label.pack(fill="x", pady=(0, 10))

        tk.Frame(self.card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(0, 12))

        self.message_label = tk.Label(
            self.card.body,
            text="",
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            justify="left",
            wraplength=440,
        )
        self.message_label.pack(fill="x", pady=(0, 20))

        btn_row = tk.Frame(self.card.body, bg=CARD_BG)
        btn_row.pack(fill="x")

        self.confirm_button = BrutalistButton(
            btn_row,
            text="CONFIRM",
            command=self.confirm,
            variant="destructive",
            padx=16,
            pady=9,
            parent_bg=CARD_BG,
        )
        self.confirm_button.pack(side="right")

        self.cancel_button = BrutalistButton(
            btn_row,
            text="CANCEL",
            command=self.cancel,
            variant="secondary",
            padx=16,
            pady=9,
            parent_bg=CARD_BG,
        )
        self.cancel_button.pack(side="right", padx=(0, 12))

    def show(
        self,
        title: str,
        message: str,
        *,
        confirm_text: str = "CONFIRM",
        cancel_text: str = "CANCEL",
        variant: str = "destructive",
        eyebrow: str = "DESTRUCTIVE ACTION",
        on_decision: Callable[[bool], None] | None = None,
    ) -> None:
        self.is_open = True
        self.result = False
        self._on_decision = on_decision

        badge_var = "error" if variant == "destructive" else "yellow"
        self.eyebrow_badge.set_badge(eyebrow, variant=badge_var)
        self.title_label.configure(text=title.upper())
        self.message_label.configure(text=message)
        self.confirm_button.set_text(confirm_text)
        self.confirm_button.set_variant(variant)
        self.cancel_button.set_text(cancel_text)

        self.place(relx=0.0, rely=0.0, relwidth=1.0, relheight=1.0)
        self.lift()

    def hide(self) -> None:
        self.is_open = False
        self.place_forget()

    def confirm(self) -> None:
        self._resolve(True)

    def cancel(self) -> None:
        self._resolve(False)

    def _resolve(self, accepted: bool) -> None:
        if not self.is_open:
            return
        self.result = accepted
        cb = self._on_decision
        self._on_decision = None
        self.hide()
        self.result_var.set(accepted)
        if cb is not None:
            cb(accepted)


class ScrollableFrame(tk.Frame):
    """Vertical scrollable container styled with active theme bg and responsive resize hooks."""

    def __init__(self, parent: tk.Widget, bg: str | None = None, padding: int = 28) -> None:
        resolved_bg = bg if bg is not None else get_main_bg()
        super().__init__(parent, bg=resolved_bg, bd=0, highlightthickness=0)

        self._base_padding = padding
        self._last_width: int = 0
        self._resize_after_id: str | None = None
        self._bbox_after_id: str | None = None
        self._resize_callback: Callable[[int], None] | None = None

        self.canvas = tk.Canvas(self, bg=resolved_bg, bd=0, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.content = tk.Frame(self.canvas, bg=resolved_bg, padx=padding, pady=padding)
        self._window_id = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        self.content.bind("<Configure>", self._on_content_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._ensure_root_wheel_binding()

    def set_bg(self, color: str) -> None:
        """Update scrollable background surface when theme preference changes."""
        self.configure(bg=color)
        self.canvas.configure(bg=color)
        self.content.configure(bg=color)

    def set_resize_callback(self, callback: Callable[[int], None] | None) -> None:
        self._resize_callback = callback

    def viewport_width(self, default: int = 1000) -> int:
        w = self.canvas.winfo_width()
        if w > 10:
            return w
        if self._last_width > 10:
            return self._last_width
        root = self.winfo_toplevel()
        rw = root.winfo_width()
        if rw > 300:
            return max(400, rw - 257)
        return default

    def scroll_to_top(self) -> None:
        self.canvas.yview_moveto(0.0)

    def _on_content_configure(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if self._bbox_after_id is None:
            self._bbox_after_id = self.after_idle(self._flush_scrollregion)

    def _flush_scrollregion(self) -> None:
        self._bbox_after_id = None
        if self.canvas.winfo_exists():
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def destroy(self) -> None:
        for attr in ("_bbox_after_id", "_resize_after_id"):
            after_id = getattr(self, attr, None)
            if after_id is not None:
                try:
                    self.after_cancel(after_id)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        super().destroy()

    def _on_canvas_configure(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        width = max(1, int(event.width))
        self.canvas.itemconfigure(self._window_id, width=width)

        target_pad = 16 if width < 720 else self._base_padding
        if int(self.content.cget("padx")) != target_pad:
            self.content.configure(padx=target_pad, pady=target_pad)

        if width != self._last_width:
            self._last_width = width
            if self._resize_callback is not None:
                if self._resize_after_id is not None:
                    try:
                        self.after_cancel(self._resize_after_id)
                    except tk.TclError:
                        pass
                self._resize_after_id = self.after(
                    50, lambda w=width: self._fire_resize(w)
                )

    def _fire_resize(self, width: int) -> None:
        self._resize_after_id = None
        if not self.winfo_exists() or self._resize_callback is None:
            return
        self._resize_callback(width)

    def _ensure_root_wheel_binding(self) -> None:
        root = self.winfo_toplevel()
        if not getattr(root, "_bq_wheel_bound", False):
            setattr(root, "_bq_wheel_bound", True)
            root.bind_all("<MouseWheel>", self._dispatch_mousewheel, add="+")

    @staticmethod
    def _dispatch_mousewheel(event: tk.Event) -> None:  # type: ignore[type-arg]
        widget = getattr(event, "widget", None)
        if isinstance(widget, tk.Text):
            try:
                if widget.yview() != (0.0, 1.0):
                    return
            except tk.TclError:
                return
        curr: tk.Misc | None = widget
        while curr is not None:
            if isinstance(curr, ScrollableFrame):
                curr._scroll_by_event(event)
                return
            curr = getattr(curr, "master", None)

    def _scroll_by_event(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        if not self.canvas.winfo_exists():
            return
        bbox = self.canvas.bbox("all")
        if not bbox or (bbox[3] - bbox[1]) <= self.canvas.winfo_height():
            return
        delta = int(-1 * (event.delta / 120)) if event.delta else 0
        if delta != 0:
            self.canvas.yview_scroll(delta, "units")


def draw_achievement_icon(canvas: tk.Canvas, kind: str, stroke: str = INK) -> None:
    """Draw crisp 2px geometric Lucide-style badge icons (never emojis)."""
    canvas.delete("all")
    w = int(canvas.cget("width") or 24)
    h = int(canvas.cget("height") or 24)
    cx, cy = w // 2, h // 2

    if kind == "flame":
        canvas.create_polygon(
            cx, 3, w - 5, cy + 1, cx + 3, h - 3, cx - 3, h - 3, 5, cy + 1,
            outline=stroke, fill="", width=2,
        )
        canvas.create_line(cx, cy, cx, h - 4, fill=stroke, width=2)
    elif kind == "shield":
        canvas.create_polygon(
            cx, 3, w - 4, 6, w - 5, cy + 3, cx, h - 3, 5, cy + 3, 4, 6,
            outline=stroke, fill="", width=2,
        )
    elif kind == "crown":
        canvas.create_polygon(
            3, h - 5, 4, 7, cx - 3, cy + 1, cx, 5, cx + 3, cy + 1, w - 4, 7, w - 3, h - 5,
            outline=stroke, fill="", width=2,
        )
    elif kind == "zap":
        canvas.create_polygon(
            cx + 2, 2, 5, cy + 1, cx, cy + 1, cx - 2, h - 2, w - 5, cy - 1, cx, cy - 1,
            outline=stroke, fill="", width=2,
        )
    elif kind == "clock":
        canvas.create_rectangle(4, 4, w - 4, h - 4, outline=stroke, width=2)
        canvas.create_line(cx, 7, cx, cy, cx + 4, cy, fill=stroke, width=2)
    elif kind == "check":
        canvas.create_rectangle(3, 3, w - 3, h - 3, outline=stroke, width=2)
        canvas.create_line(6, cy, cx - 1, h - 6, w - 5, 6, fill=stroke, width=2)
    elif kind == "star":
        canvas.create_polygon(
            cx, 3, cx + 3, cy - 2, w - 3, cy - 2, cx + 4, cy + 2,
            w - 5, h - 3, cx, h - 7, 5, h - 3, cx - 4, cy + 2, 3, cy - 2, cx - 3, cy - 2,
            outline=stroke, fill="", width=2,
        )
    elif kind == "cpu":
        canvas.create_rectangle(6, 6, w - 6, h - 6, outline=stroke, width=2)
        for off in (-3, 3):
            canvas.create_line(cx + off, 2, cx + off, 6, fill=stroke, width=2)
            canvas.create_line(cx + off, h - 6, cx + off, h - 2, fill=stroke, width=2)
            canvas.create_line(2, cy + off, 6, cy + off, fill=stroke, width=2)
            canvas.create_line(w - 6, cy + off, w - 2, cy + off, fill=stroke, width=2)
    else:  # "target" default
        canvas.create_rectangle(4, 4, w - 4, h - 4, outline=stroke, width=2)
        canvas.create_rectangle(cx - 2, cy - 2, cx + 2, cy + 2, fill=stroke, outline=stroke)


def _draw_tab_icon(canvas: tk.Canvas, kind: str, stroke: str) -> None:
    canvas.delete("all")
    if kind == "grid":
        canvas.create_rectangle(1, 1, 6, 6, outline=stroke, width=2)
        canvas.create_rectangle(8, 1, 13, 6, outline=stroke, width=2)
        canvas.create_rectangle(1, 8, 6, 13, outline=stroke, width=2)
        canvas.create_rectangle(8, 8, 13, 13, outline=stroke, width=2)
    elif kind == "list":
        for y in (3, 7, 11):
            canvas.create_line(1, y, 13, y, fill=stroke, width=2)


def bind_dynamic_wrap(
    label: tk.Label,
    container: tk.Widget,
    margin: int = 16,
    min_wrap: int = 140,
) -> None:
    """Keep a tk.Label's wraplength synced to its container width so text never clips."""

    def _update(event: tk.Event) -> None:  # type: ignore[type-arg]
        if not label.winfo_exists():
            return
        target = max(min_wrap, int(event.width) - margin)
        if int(label.cget("wraplength") or 0) != target:
            label.configure(wraplength=target)

    container.bind("<Configure>", _update, add="+")


def _widget_bg(widget: tk.Misc) -> str:
    """Safely inspect a parent widget's background color."""
    try:
        return str(widget.cget("bg"))
    except tk.TclError:
        return get_main_bg()


# ------------------------------------------------------------------
# Project-Wide Input Clipboard & Context Menu Support
# ------------------------------------------------------------------

_WIN_VK_SHORTCUTS: dict[int, str] = {
    65: "a",  # VK_A -> Select All
    67: "c",  # VK_C -> Copy
    86: "v",  # VK_V -> Paste
    88: "x",  # VK_X -> Cut
    89: "y",  # VK_Y -> Redo
    90: "z",  # VK_Z -> Undo
}

_X11_KEYCODE_SHORTCUTS: dict[int, str] = {
    38: "a",
    54: "c",
    55: "v",
    53: "x",
    29: "y",
    52: "z",
}

_INPUT_BIND_CLASSES: tuple[str, ...] = ("Entry", "Text", "TEntry", "TCombobox")


def _is_widget_editable(widget: tk.Misc) -> bool:
    """Return True when an Entry, Text, or Combobox accepts user text edits."""
    try:
        state = str(widget.cget("state"))
    except tk.TclError:
        state = "normal"
    if state in ("disabled", "readonly"):
        return False
    instate = getattr(widget, "instate", None)
    if callable(instate):
        try:
            if instate(("disabled",)) or instate(("readonly",)):
                return False
        except tk.TclError:
            pass
    return True


def _has_selection(widget: tk.Misc) -> bool:
    """Return True if the input widget currently has a non-empty text selection."""
    try:
        if isinstance(widget, tk.Text):
            return bool(widget.tag_ranges("sel"))
        if isinstance(widget, (tk.Entry, ttk.Entry)):
            return bool(widget.selection_present())
    except tk.TclError:
        return False
    return False


def _clipboard_has_text(widget: tk.Misc) -> bool:
    """Return True if the system clipboard currently holds non-empty text."""
    try:
        return bool(widget.clipboard_get())
    except tk.TclError:
        return False


def clipboard_copy(widget: tk.Misc) -> bool:
    """Copy selected text (or current readonly Combobox value) to the clipboard."""
    try:
        if isinstance(widget, tk.Text):
            if widget.tag_ranges("sel"):
                selected = widget.get("sel.first", "sel.last")
                widget.clipboard_clear()
                widget.clipboard_append(selected)
                return True
            return False

        if isinstance(widget, ttk.Combobox):
            if _has_selection(widget):
                selected = widget.selection_get()
                widget.clipboard_clear()
                widget.clipboard_append(selected)
                return True
            val = widget.get()
            if val:
                widget.clipboard_clear()
                widget.clipboard_append(val)
                return True
            return False

        if isinstance(widget, (tk.Entry, ttk.Entry)):
            if str(widget.cget("show") or ""):
                return False
            if _has_selection(widget):
                selected = widget.selection_get()
                widget.clipboard_clear()
                widget.clipboard_append(selected)
                return True
            return False
    except tk.TclError:
        return False
    return False


def _notify_clipboard_edit(widget: tk.Misc) -> None:
    """Invoke any widget-level post-edit hook registered for clipboard Cut/Paste updates."""
    hook = getattr(widget, "_bq_on_clipboard_edit", None)
    if callable(hook):
        hook()


def clipboard_cut(widget: tk.Misc) -> bool:
    """Cut selected text from an editable input widget into the clipboard."""
    if not _is_widget_editable(widget) or not _has_selection(widget):
        return False
    try:
        if isinstance(widget, (tk.Entry, ttk.Entry)) and str(widget.cget("show") or ""):
            return False
        if not clipboard_copy(widget):
            return False
        if isinstance(widget, tk.Text):
            widget.delete("sel.first", "sel.last")
        elif isinstance(widget, (tk.Entry, ttk.Entry)):
            widget.delete("sel.first", "sel.last")
        _notify_clipboard_edit(widget)
        return True
    except tk.TclError:
        return False


def clipboard_paste(widget: tk.Misc) -> bool:
    """Paste clipboard text into an editable input widget."""
    if not _is_widget_editable(widget):
        return False
    try:
        clip_text = widget.clipboard_get()
    except tk.TclError:
        return False
    if not clip_text:
        return False
    try:
        if isinstance(widget, tk.Text):
            widget.tk.call("tk_textPaste", str(widget))
            _notify_clipboard_edit(widget)
            return True
        if isinstance(widget, (tk.Entry, ttk.Entry)):
            if _has_selection(widget):
                widget.delete("sel.first", "sel.last")
            widget.insert("insert", clip_text)
            _notify_clipboard_edit(widget)
            return True
    except tk.TclError:
        return False
    return False


def clipboard_select_all(widget: tk.Misc) -> bool:
    """Select all text inside an Entry or Text widget (excluding synthetic Text trailing newline)."""
    try:
        if isinstance(widget, tk.Text):
            widget.tag_remove("sel", "1.0", "end")
            widget.tag_add("sel", "1.0", "end-1c")
            widget.mark_set("insert", "end-1c")
            widget.see("insert")
            return True
        if isinstance(widget, ttk.Combobox) and not _is_widget_editable(widget):
            return False
        if isinstance(widget, (tk.Entry, ttk.Entry)):
            widget.selection_range(0, "end")
            widget.icursor("end")
            return True
    except tk.TclError:
        return False
    return False


def resolve_ctrl_shortcut_action(keysym: str, keycode: int) -> str | None:
    """Resolve a Ctrl+<Key> event into 'a', 'c', 'v', 'x', 'y', or 'z' across keyboard layouts."""
    if isinstance(keysym, str) and len(keysym) == 1 and keysym.lower() in ("a", "c", "v", "x", "y", "z"):
        return keysym.lower()
    if sys.platform == "win32":
        return _WIN_VK_SHORTCUTS.get(keycode)
    if sys.platform.startswith("linux"):
        return _X11_KEYCODE_SHORTCUTS.get(keycode)
    return None


def handle_input_ctrl_shortcut(event: tk.Event) -> str | None:  # type: ignore[type-arg]
    """Fallback Ctrl+C/V/X/A/Z/Y handler for non-Latin keyboard layouts and Caps Lock."""
    state = int(getattr(event, "state", 0) or 0)
    # Ignore AltGr (Ctrl+Alt) combinations so international character entry is never hijacked.
    if state & 0x20008:
        return None

    widget = getattr(event, "widget", None)
    if not isinstance(widget, tk.Misc):
        return None

    action = resolve_ctrl_shortcut_action(
        str(getattr(event, "keysym", "") or ""),
        int(getattr(event, "keycode", 0) or 0),
    )
    if action == "c":
        clipboard_copy(widget)
        return "break"
    if action == "v":
        clipboard_paste(widget)
        return "break"
    if action == "x":
        clipboard_cut(widget)
        return "break"
    if action == "a":
        clipboard_select_all(widget)
        return "break"
    if action == "z" and isinstance(widget, tk.Text) and _is_widget_editable(widget):
        try:
            widget.edit_undo()
        except tk.TclError:
            pass
        return "break"
    if action == "y" and isinstance(widget, tk.Text) and _is_widget_editable(widget):
        try:
            widget.edit_redo()
        except tk.TclError:
            pass
        return "break"
    return None


def show_input_context_menu(event: tk.Event) -> str:  # type: ignore[type-arg]
    """Display the Neo-Brutalist Cut / Copy / Paste / Select All right-click menu on any input."""
    widget = getattr(event, "widget", None)
    if not isinstance(widget, tk.Misc):
        return "break"

    toplevel = widget.winfo_toplevel()
    try:
        widget.focus_set()
    except tk.TclError:
        pass

    menu: tk.Menu | None = getattr(toplevel, "_bq_input_context_menu", None)
    if menu is None or not menu.winfo_exists():
        menu = tk.Menu(
            toplevel,
            tearoff=0,
            bg=CARD_BG,
            fg=INK,
            activebackground=PRIMARY_YELLOW,
            activeforeground=ON_PRIMARY_YELLOW,
            disabledforeground=MUTED_INK,
            font=ThemeFonts.mono_sm(),
            relief="solid",
            bd=BORDER_WIDTH,
        )
        setattr(toplevel, "_bq_input_context_menu", menu)

    editable = _is_widget_editable(widget)
    has_sel = _has_selection(widget)
    has_clip = _clipboard_has_text(widget)

    can_copy = has_sel or (isinstance(widget, ttk.Combobox) and bool(widget.get()))
    if isinstance(widget, (tk.Entry, ttk.Entry)) and str(widget.cget("show") or ""):
        can_copy = False
    can_cut = editable and has_sel and can_copy
    can_paste = editable and has_clip

    if isinstance(widget, tk.Text):
        has_any_text = bool(widget.get("1.0", "end-1c"))
    elif isinstance(widget, ttk.Combobox):
        has_any_text = editable and bool(widget.get())
    elif isinstance(widget, (tk.Entry, ttk.Entry)):
        has_any_text = bool(widget.get())
    else:
        has_any_text = False

    menu.delete(0, "end")
    menu.add_command(
        label="CUT          CTRL+X",
        state="normal" if can_cut else "disabled",
        command=lambda w=widget: clipboard_cut(w),
    )
    menu.add_command(
        label="COPY         CTRL+C",
        state="normal" if can_copy else "disabled",
        command=lambda w=widget: clipboard_copy(w),
    )
    menu.add_command(
        label="PASTE        CTRL+V",
        state="normal" if can_paste else "disabled",
        command=lambda w=widget: clipboard_paste(w),
    )
    menu.add_separator()
    menu.add_command(
        label="SELECT ALL   CTRL+A",
        state="normal" if has_any_text else "disabled",
        command=lambda w=widget: clipboard_select_all(w),
    )

    try:
        menu.tk_popup(int(event.x_root), int(event.y_root))
    finally:
        menu.grab_release()
    return "break"


def install_input_clipboard_support(root: tk.Misc) -> None:
    """Install right-click clipboard menu and layout-independent Ctrl shortcuts on all inputs."""
    toplevel = root.winfo_toplevel()
    if getattr(toplevel, "_bq_clipboard_installed", False):
        return
    setattr(toplevel, "_bq_clipboard_installed", True)

    for cls_name in _INPUT_BIND_CLASSES:
        toplevel.bind_class(cls_name, "<Control-KeyPress>", handle_input_ctrl_shortcut, add="+")
        toplevel.bind_class(cls_name, "<Button-3>", show_input_context_menu)

    def _on_text_select_all(event: tk.Event) -> str:  # type: ignore[type-arg]
        if isinstance(event.widget, tk.Text):
            clipboard_select_all(event.widget)
        return "break"

    def _on_combobox_copy(event: tk.Event) -> str | None:  # type: ignore[type-arg]
        if isinstance(event.widget, ttk.Combobox) and not _has_selection(event.widget):
            clipboard_copy(event.widget)
            return "break"
        return None

    toplevel.bind_class("Text", "<<SelectAll>>", _on_text_select_all)
    toplevel.bind_class("TCombobox", "<<Copy>>", _on_combobox_copy, add="+")
