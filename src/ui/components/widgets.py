"""Reusable Neo-Brutalist Tkinter widgets modeled after Google Stitch QUEST tokens."""

from __future__ import annotations

from typing import Callable
import tkinter as tk

from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    CARD_SHADOW_OFFSET,
    CONTROL_SHADOW_OFFSET,
    ERROR_BG,
    ERROR_RED,
    INK,
    MAIN_BG,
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
        # variant: (default_bg, default_fg, hover_bg, hover_fg)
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
    ) -> None:
        resolved_parent_bg = parent_bg if parent_bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_parent_bg, bd=0, highlightthickness=0)

        self._command = command
        self._variant = variant if variant in self.VARIANTS else "primary"
        self._enabled = enabled
        self._shadow_offset = shadow_offset
        self._pressed = False
        self._hovered = False

        self._shadow = tk.Frame(self, bg=INK, bd=0, highlightthickness=0)
        self._surface = tk.Frame(
            self,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self._label = tk.Label(
            self._surface,
            text=text.upper(),
            font=font if font is not None else ThemeFonts.label_md(),
            padx=padx,
            pady=pady,
        )
        self._label.pack(fill="both", expand=True)

        for widget in (self._surface, self._label):
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)
            widget.bind("<ButtonPress-1>", self._on_press)
            widget.bind("<ButtonRelease-1>", self._on_release)

        self._apply_visual_state()

    def set_text(self, text: str) -> None:
        """Update button label text (displayed uppercase per Stitch guidelines)."""
        self._label.configure(text=text.upper())

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable button interaction and shadow elevation."""
        self._enabled = enabled
        self._pressed = False
        self._hovered = False
        self._apply_visual_state()

    def set_variant(self, variant: str) -> None:
        """Switch button color variant dynamically."""
        if variant in self.VARIANTS:
            self._variant = variant
            self._apply_visual_state()

    def invoke(self) -> None:
        """Programmatically trigger the button action if enabled."""
        if self._enabled and self._command is not None:
            self._command()

    def _apply_visual_state(self) -> None:
        offset = self._shadow_offset
        if not self._enabled:
            self._shadow.place_forget()
            self._surface.pack_forget()
            self._surface.pack(
                fill="both",
                expand=True,
                padx=(0, offset),
                pady=(0, offset),
            )
            self._surface.configure(bg=SECONDARY_BG, cursor="arrow")
            self._label.configure(bg=SECONDARY_BG, fg=MUTED_INK, cursor="arrow")
            return

        default_bg, default_fg, hover_bg, hover_fg = self.VARIANTS[self._variant]
        bg = hover_bg if self._hovered else default_bg
        fg = hover_fg if self._hovered else default_fg

        self._surface.configure(bg=bg, cursor="hand2")
        self._label.configure(bg=bg, fg=fg, cursor="hand2")

        self._surface.pack_forget()
        if self._pressed or offset <= 0:
            self._shadow.place_forget()
            self._surface.pack(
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
            self._surface.pack(
                fill="both",
                expand=True,
                padx=(0, offset),
                pady=(0, offset),
            )
            self._surface.lift()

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
            self._command()


class BrutalistBadge(tk.Frame):
    """Sharp 2px-bordered status or numeric XP tag."""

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
            bg=bg,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self._label = tk.Label(
            self,
            text=text.upper(),
            font=ThemeFonts.mono_sm(),
            bg=bg,
            fg=fg,
            padx=padx,
            pady=pady,
        )
        self._label.pack()

    def set_badge(self, text: str, variant: str | None = None) -> None:
        """Update badge text and optionally switch variant."""
        if variant is not None and variant in self.BADGE_STYLES:
            bg, fg = self.BADGE_STYLES[variant]
            self.configure(bg=bg)
            self._label.configure(bg=bg, fg=fg)
        self._label.configure(text=text.upper())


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
        """Update percentage (0..100) and redraw."""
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


class SectionEyebrow(tk.Frame):
    """Stitch section header eyebrow: 12x12 yellow 2px-bordered square + uppercase label."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        bg: str | None = None,
    ) -> None:
        resolved_bg = bg if bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_bg, bd=0, highlightthickness=0)

        marker = tk.Frame(
            self,
            width=12,
            height=12,
            bg=PRIMARY_YELLOW,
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
    """Stitch hero/page title block with eyebrow, yellow-underlined headline, and CTA slot."""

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
        bg: str = MAIN_BG,
    ) -> None:
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)

        top_row = tk.Frame(self, bg=bg)
        top_row.pack(fill="x")

        # Pack right-side CTA / badge BEFORE left text so controls never clip on narrow windows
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
                parent_bg=bg,
            )
            self.cta_button.pack(side="right", anchor="s", padx=(16, 0))

        self.right_badge: BrutalistCard | None = None
        if right_badge_text:
            self.right_badge = BrutalistCard(
                top_row,
                bg=CARD_BG,
                parent_bg=bg,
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

        left = tk.Frame(top_row, bg=bg)
        left.pack(side="left", fill="x", expand=True, anchor="w")

        self.eyebrow_widget = SectionEyebrow(left, text=eyebrow, bg=bg)
        self.eyebrow_widget.pack(anchor="w", pady=(0, 6))

        headline_row = tk.Frame(left, bg=bg)
        headline_row.pack(anchor="w")

        if title_prefix.strip():
            self.prefix_label = tk.Label(
                headline_row,
                text=f"{title_prefix.strip().upper()} ",
                font=ThemeFonts.display_lg(),
                bg=bg,
                fg=INK,
            )
            self.prefix_label.pack(side="left", anchor="s")
        else:
            self.prefix_label = None

        accent_box = tk.Frame(headline_row, bg=bg)
        accent_box.pack(side="left", anchor="s")

        self.accent_label = tk.Label(
            accent_box,
            text=accent_word.strip().upper(),
            font=ThemeFonts.display_lg(),
            bg=bg,
            fg=INK,
        )
        self.accent_label.pack(anchor="w")

        self.underline = tk.Frame(accent_box, bg=PRIMARY_YELLOW, height=5)
        self.underline.pack(fill="x", pady=(0, 2))

        self.subtitle_label: tk.Label | None = None
        if subtitle:
            self.subtitle_label = tk.Label(
                left,
                text=subtitle,
                font=ThemeFonts.body_lg(),
                bg=bg,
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
        tabs: list[tuple[str, str]],
        on_select: Callable[[str], None],
        initial_key: str | None = None,
        parent_bg: str | None = None,
    ) -> None:
        resolved_parent_bg = parent_bg if parent_bg is not None else _widget_bg(parent)
        super().__init__(parent, bg=resolved_parent_bg, bd=0, highlightthickness=0)

        self._on_select = on_select
        self._active_key = initial_key if initial_key is not None else (tabs[0][0] if tabs else "")
        self._tab_labels: dict[str, tk.Label] = {}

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

        for idx, (key, title) in enumerate(tabs):
            lbl = tk.Label(
                strip,
                text=title.upper(),
                font=ThemeFonts.label_md(),
                padx=14,
                pady=8,
                cursor="hand2",
            )
            right_gap = BORDER_WIDTH if idx < len(tabs) - 1 else 0
            lbl.pack(side="left", padx=(0, right_gap))
            lbl.bind("<Button-1>", lambda _e, k=key: self.select(k))
            lbl.bind("<Enter>", lambda _e, k=key: self._on_hover(k, True))
            lbl.bind("<Leave>", lambda _e, k=key: self._on_hover(k, False))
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
            self._on_select(key)

    def update_label(self, key: str, text: str) -> None:
        if key in self._tab_labels:
            self._tab_labels[key].configure(text=text.upper())

    def _on_hover(self, key: str, entering: bool) -> None:
        if key == self._active_key:
            return
        lbl = self._tab_labels.get(key)
        if lbl is not None:
            lbl.configure(bg=SECONDARY_BG if entering else CARD_BG)

    def _refresh_styles(self) -> None:
        for key, lbl in self._tab_labels.items():
            if key == self._active_key:
                lbl.configure(bg=PRIMARY_YELLOW, fg=ON_PRIMARY_YELLOW)
            else:
                lbl.configure(bg=CARD_BG, fg=INK)


class ScrollableFrame(tk.Frame):
    """Vertical scrollable container styled with Stitch MAIN_BG and responsive resize hooks."""

    def __init__(self, parent: tk.Widget, bg: str = MAIN_BG, padding: int = 28) -> None:
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)

        self._base_padding = padding
        self._last_width: int = 0
        self._resize_after_id: str | None = None
        self._resize_callback: Callable[[int], None] | None = None

        self.canvas = tk.Canvas(self, bg=bg, bd=0, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.content = tk.Frame(self.canvas, bg=bg, padx=padding, pady=padding)
        self._window_id = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        self.content.bind("<Configure>", self._on_content_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._ensure_root_wheel_binding()

    def set_resize_callback(self, callback: Callable[[int], None] | None) -> None:
        """Register a debounced callback invoked with viewport width when resized."""
        self._resize_callback = callback

    def viewport_width(self, default: int = 1000) -> int:
        """Return current inner viewport width in pixels, falling back before first layout."""
        w = self.canvas.winfo_width()
        if w > 10:
            return w
        if self._last_width > 10:
            return self._last_width
        root = self.winfo_toplevel()
        rw = root.winfo_width()
        if rw > 300:
            return max(400, rw - 270)
        return default

    def scroll_to_top(self) -> None:
        self.canvas.yview_moveto(0.0)

    def _on_content_configure(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: tk.Event) -> None:  # type: ignore[type-arg]
        width = max(1, int(event.width))
        self.canvas.itemconfigure(self._window_id, width=width)

        # Tighten horizontal padding slightly on compact windows to maximize content room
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
        return MAIN_BG
