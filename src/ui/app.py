"""Main Tkinter application window and centralized screen router for badQuester."""

from __future__ import annotations

import ctypes
from pathlib import Path
from typing import Callable
import tkinter as tk
from tkinter import messagebox, ttk

from src.services import (
    QuestService,
    QuestServiceError,
    StatisticsService,
    StreakService,
    XPService,
)
from src.ui.components import Sidebar
from src.ui.screens import (
    DashboardScreen,
    QuestDetailsScreen,
    QuestFormScreen,
    QuestsScreen,
    SettingsScreen,
    StatisticsScreen,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    CONTROL_SHADOW_OFFSET,
    ERROR_BG,
    INK,
    MAIN_BG,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    format_header_dateline,
    greeting_for_time,
    player_initials,
)


class BadQuesterApp(tk.Tk):
    """Single-window Neo-Brutalist shell with persistent sidebar, top header, and 6 screens."""

    SCREEN_NAMES: tuple[str, ...] = (
        "dashboard",
        "quests",
        "quest_form",
        "quest_details",
        "statistics",
        "settings",
    )

    def __init__(
        self,
        quest_service: QuestService | None = None,
        xp_service: XPService | None = None,
        streak_service: StreakService | None = None,
        statistics_service: StatisticsService | None = None,
        confirm_handler: Callable[[str, str], bool] | None = None,
    ) -> None:
        super().__init__()
        ThemeFonts.init_for_root(self)

        self.quest_service = quest_service if quest_service is not None else QuestService()
        self.xp_service = xp_service if xp_service is not None else XPService()
        self.streak_service = streak_service if streak_service is not None else StreakService()
        self.statistics_service = (
            statistics_service if statistics_service is not None else StatisticsService()
        )
        self.confirm_handler: Callable[[str, str], bool] | None = confirm_handler

        self.title("badQuester")
        self.geometry("1280x800")
        self.minsize(820, 600)
        self.configure(bg=MAIN_BG)
        self._window_icon_photo: tk.PhotoImage | None = None
        self._apply_window_icon()
        self._configure_ttk_theme()

        self.current_screen_name: str = ""
        self._toast_after_id: str | None = None
        self.screens: dict[str, tk.Frame] = {}

        self._build_layout()
        self.refresh_shell_status()
        self.navigate("dashboard")

    # ------------------------------------------------------------------
    # Shell Layout (Persistent Left Sidebar + Top Header + Screen Host)
    # ------------------------------------------------------------------

    def _apply_window_icon(self) -> None:
        """Apply badQuester desktop icon (.ico + .png) to title bar and Windows taskbar."""
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("badquester.desktop.v1")
        except Exception:
            pass

        icons_dir = Path(__file__).resolve().parents[2] / "assets" / "icons"
        ico_path = icons_dir / "badquester.ico"
        png_path = icons_dir / "badquester.png"

        if ico_path.exists():
            try:
                self.iconbitmap(default=str(ico_path))
            except tk.TclError:
                pass

        if png_path.exists():
            try:
                self._window_icon_photo = tk.PhotoImage(file=str(png_path))
                self.iconphoto(True, self._window_icon_photo)
            except tk.TclError:
                self._window_icon_photo = None

    def _configure_ttk_theme(self) -> None:
        """Apply crisp Neo-Brutalist styling to ttk.Combobox dropdown controls."""
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "TCombobox",
            fieldbackground=MAIN_BG,
            background=PRIMARY_YELLOW,
            foreground=INK,
            bordercolor=INK,
            darkcolor=INK,
            lightcolor=INK,
            arrowcolor=INK,
            selectbackground=PRIMARY_YELLOW,
            selectforeground=INK,
            padding=4,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", MAIN_BG)],
            foreground=[("readonly", INK)],
            selectbackground=[("readonly", PRIMARY_YELLOW)],
            selectforeground=[("readonly", INK)],
        )

    def _build_layout(self) -> None:
        self.sidebar = Sidebar(self, on_navigate=lambda key: self.navigate(key))
        self.sidebar.pack(side="left", fill="y")

        right_shell = tk.Frame(self, bg=MAIN_BG)
        right_shell.pack(side="left", fill="both", expand=True)

        self._build_top_header(right_shell)

        # Inline Neo-Brutalist notification banner (hidden until show_toast is called)
        self._toast_frame = tk.Frame(
            right_shell,
            bg=SUCCESS_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=16,
            pady=8,
        )
        self._toast_label = tk.Label(
            self._toast_frame,
            text="",
            font=ThemeFonts.label_md(),
            bg=SUCCESS_BG,
            fg=ON_SUCCESS_BG,
            anchor="w",
        )
        self._toast_label.pack(side="left", fill="x", expand=True)

        self._toast_close = tk.Label(
            self._toast_frame,
            text="[DISMISS]",
            font=ThemeFonts.mono_sm(),
            bg=SUCCESS_BG,
            fg=INK,
            cursor="hand2",
        )
        self._toast_close.pack(side="right", padx=(12, 0))
        self._toast_close.bind("<Button-1>", lambda _e: self.hide_toast())

        # Centralized screen container hosting all 6 screen frames
        self.screen_container = tk.Frame(right_shell, bg=MAIN_BG)
        self.screen_container.pack(fill="both", expand=True)
        self.screen_container.grid_rowconfigure(0, weight=1)
        self.screen_container.grid_columnconfigure(0, weight=1)

        screen_classes = {
            "dashboard": DashboardScreen,
            "quests": QuestsScreen,
            "quest_form": QuestFormScreen,
            "quest_details": QuestDetailsScreen,
            "statistics": StatisticsScreen,
            "settings": SettingsScreen,
        }
        for name, screen_cls in screen_classes.items():
            frame = screen_cls(self.screen_container, self)
            frame.grid(row=0, column=0, sticky="nsew")
            self.screens[name] = frame

    def _build_top_header(self, parent: tk.Frame) -> None:
        header_wrap = tk.Frame(parent, bg=CARD_BG)
        header_wrap.pack(fill="x")

        header_inner = tk.Frame(header_wrap, bg=CARD_BG, padx=24, pady=12)
        header_inner.pack(fill="x")

        # Right: [● SYSTEM ONLINE] + Operator Profile Chip (-> Settings)
        # Packed first so right controls never clip when shrinking the window.
        right_box = tk.Frame(header_inner, bg=CARD_BG)
        right_box.pack(side="right", anchor="e")

        # Left: Dateline + Tactical Greeting
        left_box = tk.Frame(header_inner, bg=CARD_BG)
        left_box.pack(side="left", anchor="w", fill="x", expand=True)

        self.dateline_label = tk.Label(
            left_box,
            text=format_header_dateline(),
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        )
        self.dateline_label.pack(anchor="w")

        self.greeting_label = tk.Label(
            left_box,
            text="GOOD DAY, PLAYER",
            font=ThemeFonts.headline_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        )
        self.greeting_label.pack(anchor="w", pady=(2, 0))

        offset = CONTROL_SHADOW_OFFSET
        chip_wrap = tk.Frame(right_box, bg=CARD_BG)
        chip_wrap.pack(side="right")

        chip_shadow = tk.Frame(chip_wrap, bg=INK)
        chip_shadow.place(
            x=offset,
            y=offset,
            relwidth=1.0,
            relheight=1.0,
            width=-offset,
            height=-offset,
        )

        self.profile_chip = tk.Frame(
            chip_wrap,
            bg=CARD_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=10,
            pady=5,
            cursor="hand2",
        )
        self.profile_chip.pack(padx=(0, offset), pady=(0, offset))
        self.profile_chip.lift()

        self.avatar_label = tk.Label(
            self.profile_chip,
            text="PL",
            font=ThemeFonts.mono_sm(),
            bg=INK,
            fg=PRIMARY_YELLOW,
            width=3,
            pady=3,
            cursor="hand2",
        )
        self.avatar_label.pack(side="left")

        chip_text = tk.Frame(self.profile_chip, bg=CARD_BG, cursor="hand2")
        chip_text.pack(side="left", padx=(8, 2))

        self.chip_name_label = tk.Label(
            chip_text,
            text="Player",
            font=ThemeFonts.label_md(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            cursor="hand2",
        )
        self.chip_name_label.pack(anchor="w")

        self.chip_level_label = tk.Label(
            chip_text,
            text="LVL 1",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            cursor="hand2",
        )
        self.chip_level_label.pack(anchor="w")

        chip_widgets = (
            self.profile_chip,
            self.avatar_label,
            chip_text,
            self.chip_name_label,
            self.chip_level_label,
        )
        for widget in chip_widgets:
            widget.bind("<Button-1>", lambda _e: self.navigate("settings"))
            widget.bind("<Enter>", lambda _e: self._set_chip_hover(True, chip_text))
            widget.bind("<Leave>", lambda _e: self._set_chip_hover(False, chip_text))

        online_badge = tk.Frame(
            right_box,
            bg=SECONDARY_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=10,
            pady=7,
        )
        online_badge.pack(side="right", padx=(0, 12))

        dot = tk.Frame(
            online_badge,
            width=9,
            height=9,
            bg=SUCCESS_GREEN,
            highlightbackground=INK,
            highlightthickness=1,
        )
        dot.pack_propagate(False)
        dot.pack(side="left", padx=(0, 6))

        tk.Label(
            online_badge,
            text="SYSTEM ONLINE",
            font=ThemeFonts.mono_sm(),
            bg=SECONDARY_BG,
            fg=INK,
        ).pack(side="left")

        self._online_badge_visible = True

        def _adapt_header(event: tk.Event) -> None:  # type: ignore[type-arg]
            should_show = int(event.width) >= 680
            if should_show != self._online_badge_visible:
                self._online_badge_visible = should_show
                if should_show:
                    online_badge.pack(side="right", padx=(0, 12))
                else:
                    online_badge.pack_forget()

        header_inner.bind("<Configure>", _adapt_header)

        bottom_border = tk.Frame(header_wrap, bg=INK, height=BORDER_WIDTH)
        bottom_border.pack(fill="x")

    def _set_chip_hover(self, hovered: bool, chip_text: tk.Frame) -> None:
        bg = PRIMARY_YELLOW if hovered else CARD_BG
        fg = ON_PRIMARY_YELLOW if hovered else INK
        self.profile_chip.configure(bg=bg)
        chip_text.configure(bg=bg)
        self.chip_name_label.configure(bg=bg, fg=fg)
        self.chip_level_label.configure(bg=bg, fg=fg)

    # ------------------------------------------------------------------
    # Navigation, Shared Quest Actions, Confirmations, and Toasts
    # ------------------------------------------------------------------

    def navigate(self, screen_name: str, **context: object) -> None:
        """Switch the active screen inside the single root window and refresh status."""
        if screen_name not in self.screens:
            raise ValueError(f"Unknown screen {screen_name!r}.")

        self.current_screen_name = screen_name
        self.refresh_shell_status()
        self.sidebar.set_active_screen(screen_name)

        target_screen = self.screens[screen_name]
        on_show = getattr(target_screen, "on_show", None)
        if callable(on_show):
            on_show(**context)
        target_screen.tkraise()

    def refresh_current_screen(self) -> None:
        """Refresh shell header/sidebar and re-render the currently visible screen."""
        self.refresh_shell_status()
        current = self.screens.get(self.current_screen_name)
        if current is not None:
            refresh_fn = getattr(current, "refresh", None)
            if callable(refresh_fn):
                refresh_fn()

    def refresh_shell_status(self) -> None:
        """Synchronize top header and sidebar operator card with stored data."""
        player = self.quest_service.get_player()
        progress = self.xp_service.get_level_progress()
        streak = self.streak_service.get_streak_info()

        self.dateline_label.configure(text=format_header_dateline())
        self.greeting_label.configure(text=greeting_for_time(player.name))
        self.avatar_label.configure(text=player_initials(player.name))
        self.chip_name_label.configure(text=player.name)
        self.chip_level_label.configure(text=f"LVL {progress.current_level}")

        self.sidebar.update_operator_status(
            level=progress.current_level,
            progress_percentage=progress.progress_percentage,
            total_xp=progress.total_xp,
            current_streak=streak.current_streak,
        )

    def confirm_action(self, title: str, message: str) -> bool:
        """Prompt user confirmation before destructive operations."""
        if self.confirm_handler is not None:
            return bool(self.confirm_handler(title, message))
        return bool(messagebox.askyesno(title, message, parent=self))

    def complete_normal_quest_action(self, quest_id: str) -> bool:
        """Complete a normal quest, display XP / level-up feedback, and refresh shell."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            record = self.quest_service.complete_quest(quest_id)
            transition = self.xp_service.calculate_level_transition(prev_xp, record.xp_awarded)
            self.refresh_shell_status()
            if transition.leveled_up:
                self.show_toast(
                    f"Quest '{record.title}' completed! +{record.xp_awarded} XP — "
                    f"Reached LEVEL {transition.new_level}!",
                    kind="level_up",
                )
            else:
                self.show_toast(
                    f"Quest '{record.title}' completed! +{record.xp_awarded} XP awarded.",
                    kind="success",
                )
            return True
        except QuestServiceError as exc:
            self.show_toast(str(exc), kind="error")
            return False

    def complete_daily_quest_action(self, daily_quest_id: str) -> bool:
        """Complete a daily quest for today, display XP / level-up feedback, and refresh."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            dq = self.quest_service.get_daily_quest(daily_quest_id)
            record = self.quest_service.complete_daily_quest(daily_quest_id)
            transition = self.xp_service.calculate_level_transition(prev_xp, record.xp_awarded)
            self.refresh_shell_status()
            if transition.leveled_up:
                self.show_toast(
                    f"Daily quest '{dq.title}' completed! +{record.xp_awarded} XP — "
                    f"Reached LEVEL {transition.new_level}!",
                    kind="level_up",
                )
            else:
                self.show_toast(
                    f"Daily quest '{dq.title}' completed for today! +{record.xp_awarded} XP awarded.",
                    kind="success",
                )
            return True
        except QuestServiceError as exc:
            self.show_toast(str(exc), kind="error")
            return False

    def show_toast(
        self,
        message: str,
        kind: str = "success",
        duration_ms: int = 4500,
    ) -> None:
        """Display an inline Neo-Brutalist feedback banner without modal interruption."""
        if self._toast_after_id is not None:
            try:
                self.after_cancel(self._toast_after_id)
            except tk.TclError:
                pass
            self._toast_after_id = None

        if kind == "error":
            bg, fg = ERROR_BG, ON_ERROR_BG
            prefix = "ERROR // "
        elif kind == "level_up":
            bg, fg = PRIMARY_YELLOW, ON_PRIMARY_YELLOW
            prefix = "LEVEL UP // "
        else:
            bg, fg = SUCCESS_BG, ON_SUCCESS_BG
            prefix = "OK // "

        self._toast_frame.configure(bg=bg)
        self._toast_label.configure(text=f"{prefix}{message}", bg=bg, fg=fg)
        self._toast_close.configure(bg=bg, fg=fg)
        self._toast_frame.pack(fill="x", before=self.screen_container, padx=24, pady=(14, 0))

        if duration_ms > 0:
            self._toast_after_id = self.after(duration_ms, self.hide_toast)

    def hide_toast(self) -> None:
        """Hide the inline feedback banner."""
        if self._toast_after_id is not None:
            try:
                self.after_cancel(self._toast_after_id)
            except tk.TclError:
                pass
            self._toast_after_id = None
        self._toast_frame.pack_forget()

    def run(self) -> None:
        """Start the Tkinter main event loop."""
        self.mainloop()
