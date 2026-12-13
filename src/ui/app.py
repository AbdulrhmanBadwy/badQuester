"""Main Tkinter application window and centralized 7-screen router for badQuester."""

from __future__ import annotations

import ctypes
from datetime import date, datetime
from typing import Callable
import tkinter as tk
from tkinter import ttk

from src.models import ACHIEVEMENT_BY_ID
from src.services import (
    AchievementService,
    QuestService,
    QuestServiceError,
    StatisticsService,
    StreakService,
    XPService,
)
from src.ui.components import BrutalistModal, Sidebar, install_input_clipboard_support
from src.ui.sound import SoundManager, set_active_sound_manager
from src.ui.screens import (
    AchievementsScreen,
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
    ERROR_RED,
    INK,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    ThemePalette,
    format_header_dateline,
    get_input_bg,
    get_main_bg,
    greeting_for_time,
    player_initials,
    resolve_asset_path,
)


class BadQuesterApp(tk.Tk):
    """Single-window Neo-Brutalist shell with persistent sidebar, top header, and 7 screens."""

    SCREEN_NAMES: tuple[str, ...] = (
        "dashboard",
        "quests",
        "quest_form",
        "quest_details",
        "statistics",
        "achievements",
        "settings",
    )

    def __init__(
        self,
        quest_service: QuestService | None = None,
        xp_service: XPService | None = None,
        streak_service: StreakService | None = None,
        statistics_service: StatisticsService | None = None,
        achievement_service: AchievementService | None = None,
        confirm_handler: Callable[[str, str], bool] | None = None,
    ) -> None:
        super().__init__()
        ThemeFonts.init_for_root(self)
        install_input_clipboard_support(self)

        self.quest_service = quest_service if quest_service is not None else QuestService()
        shared_storage = self.quest_service._storage
        self.xp_service = xp_service if xp_service is not None else XPService(shared_storage)
        self.streak_service = (
            streak_service if streak_service is not None else StreakService(shared_storage)
        )
        self.statistics_service = (
            statistics_service
            if statistics_service is not None
            else StatisticsService(shared_storage)
        )
        self.achievement_service = (
            achievement_service
            if achievement_service is not None
            else AchievementService(shared_storage)
        )
        self.confirm_handler: Callable[[str, str], bool] | None = confirm_handler

        sound_pref = True
        try:
            initial_player = self.quest_service.get_player()
            ThemePalette.set_mode(initial_player.theme_preference)
            sound_pref = initial_player.sound_enabled
        except QuestServiceError:
            ThemePalette.set_mode("cream")

        self.sound_manager = SoundManager(enabled=sound_pref, audible=False)
        set_active_sound_manager(self.sound_manager)

        bg = get_main_bg()
        self.title("badQuester")
        self.geometry("1280x800")
        self.minsize(820, 600)
        self.configure(bg=bg)
        self._window_icon_photo: tk.PhotoImage | None = None
        self._apply_window_icon()
        self._configure_ttk_theme()

        self.current_screen_name: str = ""
        self._toast_after_id: str | None = None
        self._last_shell_token: tuple[object, ...] | None = None
        self._screen_cache_tokens: dict[str, tuple[object, ...]] = {}
        self.screens: dict[str, tk.Frame] = {}

        self._build_layout()
        self.modal = BrutalistModal(self)
        self.bind("<Escape>", self._on_escape_key)

        self.refresh_shell_status()
        self.navigate("dashboard")

    # ------------------------------------------------------------------
    # Shell Layout (Persistent Left Sidebar + Top Header + Screen Host)
    # ------------------------------------------------------------------

    def _apply_window_icon(self) -> None:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("badquester.desktop.v2")
        except Exception:
            pass

        icons_dir = resolve_asset_path("icons")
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
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        field_bg = get_input_bg()
        style.configure(
            "TCombobox",
            fieldbackground=field_bg,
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
            fieldbackground=[("readonly", field_bg)],
            foreground=[("readonly", INK)],
            selectbackground=[("readonly", PRIMARY_YELLOW)],
            selectforeground=[("readonly", INK)],
        )

    def _build_layout(self) -> None:
        bg = get_main_bg()
        self.sidebar = Sidebar(self, on_navigate=lambda key: self.navigate(key))
        self.sidebar.pack(side="left", fill="y")

        self._right_shell = tk.Frame(self, bg=bg)
        self._right_shell.pack(side="left", fill="both", expand=True)

        self._build_top_header(self._right_shell)

        # Inline Neo-Brutalist notification banner (hidden until show_toast is called)
        self._toast_frame = tk.Frame(
            self._right_shell,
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
        self._toast_close.bind("<Button-1>", self._on_toast_dismiss)

        # Centralized screen container hosting all 7 screen frames
        self.screen_container = tk.Frame(self._right_shell, bg=bg)
        self.screen_container.pack(fill="both", expand=True)
        self.screen_container.grid_rowconfigure(0, weight=1)
        self.screen_container.grid_columnconfigure(0, weight=1)

        screen_classes = {
            "dashboard": DashboardScreen,
            "quests": QuestsScreen,
            "quest_form": QuestFormScreen,
            "quest_details": QuestDetailsScreen,
            "statistics": StatisticsScreen,
            "achievements": AchievementsScreen,
            "settings": SettingsScreen,
        }
        for name, screen_cls in screen_classes.items():
            frame = screen_cls(self.screen_container, self)
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_remove()
            self.screens[name] = frame

    def _build_top_header(self, parent: tk.Frame) -> None:
        header_wrap = tk.Frame(parent, bg=CARD_BG)
        header_wrap.pack(fill="x")

        header_inner = tk.Frame(header_wrap, bg=CARD_BG, padx=24, pady=12)
        header_inner.pack(fill="x")

        right_box = tk.Frame(header_inner, bg=CARD_BG)
        right_box.pack(side="right", anchor="e")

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
            widget.bind("<Button-1>", self._on_profile_chip_click)
            widget.bind("<Enter>", lambda _e: self._set_chip_hover(True, chip_text))
            widget.bind("<Leave>", lambda _e: self._set_chip_hover(False, chip_text))

        self._online_badge = tk.Frame(
            right_box,
            bg=SECONDARY_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=10,
            pady=7,
        )
        self._online_badge.pack(side="right", padx=(0, 12))

        self._online_dot = tk.Frame(
            self._online_badge,
            width=9,
            height=9,
            bg=SUCCESS_GREEN,
            highlightbackground=INK,
            highlightthickness=1,
        )
        self._online_dot.pack_propagate(False)
        self._online_dot.pack(side="left", padx=(0, 6))

        self._online_label = tk.Label(
            self._online_badge,
            text="SYSTEM ONLINE",
            font=ThemeFonts.mono_sm(),
            bg=SECONDARY_BG,
            fg=INK,
        )
        self._online_label.pack(side="left")

        self._online_badge_visible = True

        def _adapt_header(event: tk.Event) -> None:  # type: ignore[type-arg]
            should_show = int(event.width) >= 680
            if should_show != self._online_badge_visible:
                self._online_badge_visible = should_show
                if should_show:
                    self._online_badge.pack(side="right", padx=(0, 12))
                else:
                    self._online_badge.pack_forget()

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

    def _on_escape_key(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        if self.modal.is_open:
            self.modal.cancel()

    # ------------------------------------------------------------------
    # Live Theme Preference Application
    # ------------------------------------------------------------------

    def apply_theme_preference(self, mode: str) -> None:
        """Apply 'cream' (#FAF7F0) or 'paper' (#FFFFFF) theme across shell and screens."""
        ThemePalette.set_mode(mode)
        self._last_shell_token = None
        self._screen_cache_tokens.clear()
        bg = get_main_bg()
        self.configure(bg=bg)
        self._right_shell.configure(bg=bg)
        self.screen_container.configure(bg=bg)
        self.sidebar.set_canvas_bg(bg)
        self._configure_ttk_theme()

        for screen in self.screens.values():
            setter = getattr(screen, "set_theme_bg", None)
            if callable(setter):
                setter(bg)
            else:
                screen.configure(bg=bg)
                scroll = getattr(screen, "scroll", None)
                if scroll is not None and hasattr(scroll, "set_bg"):
                    scroll.set_bg(bg)

        self.refresh_current_screen()

    # ------------------------------------------------------------------
    # Navigation, Shared Quest Actions, Confirmations, and Toasts
    # ------------------------------------------------------------------

    def _current_shell_token(self) -> tuple[object, ...]:
        now = datetime.now()
        return (
            self.quest_service.get_state_token(),
            ThemePalette.mode,
            now.date().isoformat(),
            now.hour >= 21,
        )

    def _compute_screen_cache_token(
        self,
        screen_name: str,
        context: dict[str, object],
    ) -> tuple[object, ...] | None:
        if screen_name == "quest_form":
            return None
        screen = self.screens.get(screen_name)
        if screen is None:
            return None
        key_fn = getattr(screen, "cache_key", None)
        if callable(key_fn):
            extra = key_fn(**context)
            if extra is None:
                return None
        else:
            scroll = getattr(screen, "scroll", None)
            vp_bucket = (scroll.viewport_width() // 40) if scroll is not None else 0
            extra = (vp_bucket,)
        return (
            self.quest_service.get_state_token(),
            ThemePalette.mode,
            date.today().isoformat(),
            extra,
        )

    def mark_screen_clean(self, screen_name: str) -> None:
        """Record that `screen_name` just finished rendering the current application state."""
        tok = self._compute_screen_cache_token(screen_name, {})
        if tok is not None:
            self._screen_cache_tokens[screen_name] = tok

    def navigate(self, screen_name: str, **context: object) -> None:
        if screen_name not in self.screens:
            raise ValueError(f"Unknown screen {screen_name!r}.")

        prev_name = self.current_screen_name
        prev_screen = self.screens.get(prev_name) if prev_name else None
        target_screen = self.screens[screen_name]

        self.current_screen_name = screen_name
        if self._current_shell_token() != self._last_shell_token:
            self.refresh_shell_status()
        self.sidebar.set_active_screen(screen_name)

        target_token = self._compute_screen_cache_token(screen_name, context)
        is_cache_hit = (
            target_token is not None
            and self._screen_cache_tokens.get(screen_name) == target_token
        )

        if is_cache_hit:
            if prev_screen is not None and prev_screen is not target_screen:
                prev_screen.grid_remove()
            target_screen.grid()
            target_screen.tkraise()
            if context:
                scroll = getattr(target_screen, "scroll", None)
                if scroll is not None and hasattr(scroll, "scroll_to_top"):
                    scroll.scroll_to_top()
            return

        if prev_screen is not target_screen:
            target_screen.grid_remove()

        on_show = getattr(target_screen, "on_show", None)
        if callable(on_show):
            on_show(**context)

        if prev_screen is not None and prev_screen is not target_screen:
            prev_screen.grid_remove()
        target_screen.grid()
        target_screen.tkraise()
        self.mark_screen_clean(screen_name)

    def refresh_current_screen(self) -> None:
        self._last_shell_token = None
        self._screen_cache_tokens.pop(self.current_screen_name, None)
        self.refresh_shell_status()
        current = self.screens.get(self.current_screen_name)
        if current is not None:
            refresh_fn = getattr(current, "refresh", None)
            if callable(refresh_fn):
                refresh_fn()
                self.mark_screen_clean(self.current_screen_name)

    def refresh_shell_status(self) -> None:
        player = self.quest_service.get_player()
        progress = self.xp_service.get_level_progress()
        streak = self.streak_service.get_streak_info()

        self.dateline_label.configure(text=format_header_dateline())
        self.greeting_label.configure(text=greeting_for_time(player.name))
        self.avatar_label.configure(text=player_initials(player.name))
        self.chip_name_label.configure(text=player.name)
        self.chip_level_label.configure(text=f"LVL {progress.current_level}")

        # Streak Expiration Alert indicator (Stitch Settings 03.2)
        now_hour = datetime.now().hour
        streak_at_risk = (
            player.notify_streak_alert
            and streak.is_active
            and not streak.completed_today
            and now_hour >= 21
        )
        if streak_at_risk:
            self._online_badge.configure(bg=ERROR_BG)
            self._online_dot.configure(bg=ERROR_RED)
            self._online_label.configure(
                text=f"STREAK AT RISK ({streak.current_streak}D)",
                bg=ERROR_BG,
            )
        else:
            self._online_badge.configure(bg=SECONDARY_BG)
            self._online_dot.configure(bg=SUCCESS_GREEN)
            self._online_label.configure(text="SYSTEM ONLINE", bg=SECONDARY_BG)

        self.sidebar.update_operator_status(
            level=progress.current_level,
            progress_percentage=progress.progress_percentage,
            total_xp=progress.total_xp,
            current_streak=streak.current_streak,
        )
        self._last_shell_token = self._current_shell_token()

    def confirm_action(
        self,
        title: str,
        message: str,
        *,
        confirm_text: str = "CONFIRM",
        variant: str = "destructive",
        eyebrow: str = "CONFIRMATION REQUIRED",
    ) -> bool:
        """Prompt user confirmation using in-window Neo-Brutalist modal (or test handler)."""
        if self.confirm_handler is not None:
            return bool(self.confirm_handler(title, message))

        self.modal.show(
            title=title,
            message=message,
            confirm_text=confirm_text,
            variant=variant,
            eyebrow=eyebrow,
        )
        self.wait_variable(self.modal.result_var)
        return bool(self.modal.result)

    def _emit_completion_feedback(
        self,
        base_msg: str,
        prev_xp: int,
        new_unlock_ids: list[str],
        default_sound: str = "quest_complete",
    ) -> None:
        player = self.quest_service.get_player()
        new_total_xp = self.xp_service.get_total_xp()
        added_xp = max(0, new_total_xp - prev_xp)
        transition = self.xp_service.calculate_level_transition(prev_xp, added_xp)

        if new_unlock_ids:
            self.sound_manager.play("achievement_unlock")
        elif transition.leveled_up:
            self.sound_manager.play("level_up")
        else:
            self.sound_manager.play(default_sound)

        unlock_suffix = ""
        if new_unlock_ids and player.notify_xp_milestone:
            titles = [
                ACHIEVEMENT_BY_ID[aid].title
                for aid in new_unlock_ids
                if aid in ACHIEVEMENT_BY_ID
            ]
            if titles:
                unlock_suffix = f" · BADGE UNLOCKED: {', '.join(titles)}!"

        if transition.leveled_up and player.notify_xp_milestone:
            self.show_toast(
                f"{base_msg} — Reached LEVEL {transition.new_level}!{unlock_suffix}",
                kind="level_up",
            )
        elif unlock_suffix:
            self.show_toast(f"{base_msg}{unlock_suffix}", kind="level_up")
        else:
            self.show_toast(base_msg, kind="success")

    def complete_normal_quest_action(self, quest_id: str) -> bool:
        """Complete a normal quest, evaluate achievements, and refresh shell."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            quest_before = self.quest_service.get_quest(quest_id)
            net_quest_xp = quest_before.remaining_xp
            record = self.quest_service.complete_quest(quest_id)
            new_unlocks = self.achievement_service.evaluate_and_unlock()
            self.refresh_shell_status()
            xp_display = net_quest_xp if quest_before.subtasks else record.xp_awarded
            self._emit_completion_feedback(
                base_msg=f"Quest '{record.title}' completed! +{xp_display} XP awarded",
                prev_xp=prev_xp,
                new_unlock_ids=[u.achievement_id for u in new_unlocks],
            )
            return True
        except QuestServiceError as exc:
            self.show_toast(str(exc), kind="error")
            return False

    def toggle_subtask_action(self, quest_id: str, subtask_id: str) -> bool:
        """Toggle a subtask on an active quest, award/revoke split XP, and check achievements."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            quest, st, delta = self.quest_service.toggle_subtask(quest_id, subtask_id)
            auto_completed = bool(quest.subtasks) and all(
                item.is_completed for item in quest.subtasks
            )
            new_unlocks = self.achievement_service.evaluate_and_unlock() if delta > 0 else []
            self.refresh_shell_status()
            st_toast_title = " / ".join(
                part.strip() for part in st.title.splitlines() if part.strip()
            ) or st.title.strip()
            if delta >= 0 and st.is_completed:
                if auto_completed:
                    self._emit_completion_feedback(
                        base_msg=(
                            f"All subtasks complete — Quest '{quest.title}' completed! "
                            f"+{delta} XP (+{quest.xp_reward} XP total)"
                        ),
                        prev_xp=prev_xp,
                        new_unlock_ids=[u.achievement_id for u in new_unlocks],
                        default_sound="quest_complete",
                    )
                else:
                    self._emit_completion_feedback(
                        base_msg=f"Subtask '{st_toast_title}' checked off! +{delta} XP",
                        prev_xp=prev_xp,
                        new_unlock_ids=[u.achievement_id for u in new_unlocks],
                        default_sound="subtask_complete",
                    )
            else:
                self.sound_manager.play("click")
                self.show_toast(
                    f"Subtask '{st_toast_title}' marked pending ({delta} XP).",
                    kind="success",
                )
            return True
        except QuestServiceError as exc:
            self.show_toast(str(exc), kind="error")
            return False

    def complete_daily_quest_action(self, daily_quest_id: str) -> bool:
        """Complete a daily quest for today, evaluate achievements, and refresh."""
        try:
            prev_xp = self.xp_service.get_total_xp()
            dq = self.quest_service.get_daily_quest(daily_quest_id)
            record = self.quest_service.complete_daily_quest(daily_quest_id)
            new_unlocks = self.achievement_service.evaluate_and_unlock()
            self.refresh_shell_status()
            self._emit_completion_feedback(
                base_msg=f"Daily quest '{dq.title}' completed for today! +{record.xp_awarded} XP awarded",
                prev_xp=prev_xp,
                new_unlock_ids=[u.achievement_id for u in new_unlocks],
            )
            return True
        except QuestServiceError as exc:
            self.show_toast(str(exc), kind="error")
            return False

    def check_startup_notifications(self) -> None:
        """Show optional Daily Mission Briefing banner on interactive app launch."""
        try:
            player = self.quest_service.get_player()
            if not player.notify_daily_briefing:
                return
            summary = self.statistics_service.get_statistics_summary(recent_limit=1)
            active_total = summary.active_normal_quests_count
            overdue = summary.overdue_quests_count
            due_soon = summary.due_soon_quests_count
            if overdue > 0:
                self.show_toast(
                    f"DAILY BRIEFING: {active_total} active quest(s) · {overdue} OVERDUE!",
                    kind="error",
                    duration_ms=6500,
                )
            elif due_soon > 0:
                self.show_toast(
                    f"DAILY BRIEFING: {active_total} active quest(s) · {due_soon} due within 24h.",
                    kind="level_up",
                    duration_ms=6000,
                )
        except QuestServiceError:
            pass

    def show_toast(
        self,
        message: str,
        kind: str = "success",
        duration_ms: int = 4500,
    ) -> None:
        if self._toast_after_id is not None:
            try:
                self.after_cancel(self._toast_after_id)
            except tk.TclError:
                pass
            self._toast_after_id = None

        if kind == "error":
            self.sound_manager.play("error")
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
        if self._toast_after_id is not None:
            try:
                self.after_cancel(self._toast_after_id)
            except tk.TclError:
                pass
            self._toast_after_id = None
        self._toast_frame.pack_forget()

    def _on_toast_dismiss(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        self.sound_manager.play("click")
        self.hide_toast()

    def _on_profile_chip_click(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        self.sound_manager.play("click")
        self.navigate("settings")

    def destroy(self) -> None:
        if self._toast_after_id is not None:
            try:
                self.after_cancel(self._toast_after_id)
            except tk.TclError:
                pass
            self._toast_after_id = None
        self.sound_manager.close()
        super().destroy()

    def run(self) -> None:
        self.sound_manager.set_audible(True)
        self.after(250, self.check_startup_notifications)
        self.mainloop()
