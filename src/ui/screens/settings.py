"""Screen 07 — Settings modeled after Google Stitch `07-settings.html`."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Callable
import tkinter as tk
from tkinter import filedialog, ttk

from src.services import QuestServiceError
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistToggle,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
)
from src.ui.sound import SOUND_FILES, play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    CREAM_BG,
    ERROR_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
    PAPER_BG,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    ThemeFonts,
    format_editorial_date,
    format_xp,
    get_input_bg,
    get_main_bg,
    resolve_asset_path,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class SettingsScreen(tk.Frame):
    """Operator profile, live Cream/Paper theme switch, notifications, data & About."""

    PREVIEW_SOUND_OPTIONS: tuple[tuple[str, str], ...] = (
        ("Quest Complete", "quest_complete"),
        ("Create Task / Quest", "create_task"),
        ("UI Click", "click"),
        ("Subtask Complete", "subtask_complete"),
        ("Level Up", "level_up"),
        ("New Achievement", "achievement_unlock"),
        ("Delete / Reset", "delete"),
        ("Validation / Error", "error"),
    )

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app

        self.player_name_var = tk.StringVar(value="")
        self.handle_var = tk.StringVar(value="")
        self.role_title_var = tk.StringVar(value="")
        self.email_var = tk.StringVar(value="")
        self.test_sound_label_var = tk.StringVar(value=self.PREVIEW_SOUND_OPTIONS[0][0])
        self.export_path_provider: Callable[[], str | Path | None] | None = None
        self._cached_about_logo_photo: tk.PhotoImage | None = None
        self._about_logo_loaded: bool = False

        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._compact: bool = False
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = width < 780
        if new_compact != self._compact and self.app.current_screen_name == "settings":
            self._compact = new_compact
            self.refresh()

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (self.scroll.viewport_width() < 780,)

    def _get_about_logo_photo(self) -> tk.PhotoImage | None:
        if not self._about_logo_loaded:
            self._about_logo_loaded = True
            about_png = resolve_asset_path("icons", "badquester.png")
            if about_png.exists():
                try:
                    raw = tk.PhotoImage(file=str(about_png))
                    factor = max(1, raw.width() // 48)
                    self._cached_about_logo_photo = raw.subsample(factor, factor)
                except tk.TclError:
                    self._cached_about_logo_photo = None
        return self._cached_about_logo_photo

    def on_show(self, **_context: object) -> None:
        self._compact = self.scroll.viewport_width() < 780
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        bg = get_main_bg()
        in_bg = get_input_bg()
        self.set_theme_bg(bg)

        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        compact = self.scroll.viewport_width() < 780
        self._compact = compact

        player = self.app.quest_service.get_player()
        summary = self.app.statistics_service.get_statistics_summary()
        lp = summary.level_progress
        st = summary.streak

        self.player_name_var.set(player.name)
        self.handle_var.set(player.handle)
        self.role_title_var.set(player.role_title)
        self.email_var.set(player.email)

        # ------------------------------------------------------------------
        # Page Header Banner
        # ------------------------------------------------------------------
        PageHeaderBanner(
            container,
            eyebrow="SYSTEM CONFIGURATION",
            title_prefix="OPERATOR",
            accent_word="SETTINGS",
            subtitle=(
                "Manage your operator dossier, canvas theme, notification alerts, "
                "and JSON workspace data."
            ),
            bg=bg,
        ).pack(fill="x", pady=(0, 22))

        # ------------------------------------------------------------------
        # Section 01: User Profile (4 Stitch fields + Account Created)
        # ------------------------------------------------------------------
        prof_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        prof_card.pack(fill="x", pady=(0, 22))

        prof_hdr = tk.Frame(prof_card.body, bg=CARD_BG)
        prof_hdr.pack(fill="x")
        SectionEyebrow(prof_hdr, text="01 · USER PROFILE", bg=CARD_BG).pack(side="left")
        BrutalistBadge(prof_hdr, text=f"LVL {lp.current_level}", variant="yellow").pack(
            side="right"
        )
        tk.Frame(prof_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        prof_grid = tk.Frame(prof_card.body, bg=CARD_BG)
        prof_grid.pack(fill="x", pady=(0, 14))
        if compact:
            prof_grid.columnconfigure(0, weight=1)
        else:
            prof_grid.columnconfigure(0, weight=1, uniform="prof")
            prof_grid.columnconfigure(1, weight=1, uniform="prof")

        profile_fields = [
            ("DISPLAY NAME *", self.player_name_var),
            ("OPERATOR HANDLE", self.handle_var),
            ("ROLE / RANK TITLE", self.role_title_var),
            ("EMAIL", self.email_var),
        ]
        for idx, (lbl_txt, var) in enumerate(profile_fields):
            r = idx if compact else idx // 2
            c = 0 if compact else idx % 2
            pad_x = (0, 0) if compact else ((0, 10) if c == 0 else (10, 0))
            cell = tk.Frame(prof_grid, bg=CARD_BG)
            cell.grid(row=r, column=c, sticky="nsew", padx=pad_x, pady=(0, 12))
            tk.Label(
                cell,
                text=lbl_txt,
                font=ThemeFonts.label_eyebrow(),
                bg=CARD_BG,
                fg=INK,
                anchor="w",
            ).pack(fill="x", pady=(0, 6))
            ent = tk.Entry(
                cell,
                textvariable=var,
                font=ThemeFonts.body_lg(),
                bg=in_bg,
                fg=INK,
                relief="flat",
                highlightbackground=INK,
                highlightcolor=INK,
                highlightthickness=BORDER_WIDTH,
            )
            ent.pack(fill="x", ipady=6)
            ent.bind("<Return>", lambda _e: self._handle_save_profile())

        created_row = tk.Frame(
            prof_card.body,
            bg=SECONDARY_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=12,
            pady=7,
        )
        created_row.pack(fill="x", pady=(0, 14))
        tk.Label(
            created_row,
            text=f"ACCOUNT CREATED: {format_editorial_date(player.created_at)}  ({player.created_at})",
            font=ThemeFonts.mono_sm(),
            bg=SECONDARY_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")

        prof_footer = tk.Frame(prof_card.body, bg=CARD_BG)
        prof_footer.pack(fill="x")
        save_btn = BrutalistButton(
            prof_footer,
            text="SAVE PROFILE ->",
            command=self._handle_save_profile,
            variant="primary",
            padx=16,
            pady=8,
            parent_bg=CARD_BG,
        )
        reassure_lbl = tk.Label(
            prof_footer,
            text="Updating profile identity does not alter quest history, XP, level, or streaks.",
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        if compact:
            reassure_lbl.pack(fill="x", pady=(0, 10))
            save_btn.pack(anchor="w")
            bind_dynamic_wrap(reassure_lbl, prof_footer, margin=12, min_wrap=180)
        else:
            save_btn.pack(side="right", padx=(12, 0))
            reassure_lbl.pack(side="left", fill="x", expand=True)
            bind_dynamic_wrap(reassure_lbl, prof_footer, margin=180, min_wrap=180)

        # ------------------------------------------------------------------
        # Section 02: Theme Preference (Stitch Cream vs High-Contrast Paper)
        # ------------------------------------------------------------------
        theme_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        theme_card.pack(fill="x", pady=(0, 22))

        SectionEyebrow(theme_card.body, text="02 · THEME PREFERENCE", bg=CARD_BG).pack(anchor="w")
        tk.Frame(theme_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        t_grid = tk.Frame(theme_card.body, bg=CARD_BG)
        t_grid.pack(fill="x")
        if compact:
            t_grid.columnconfigure(0, weight=1)
        else:
            t_grid.columnconfigure(0, weight=1, uniform="thm")
            t_grid.columnconfigure(1, weight=1, uniform="thm")

        theme_specs = [
            (
                "cream",
                "ARCHIVAL CREAM (DEFAULT)",
                "Warm #FAF7F0 editorial canvas with #FFD400 focal accents.",
                CREAM_BG,
            ),
            (
                "paper",
                "HIGH-CONTRAST PAPER",
                "Pure #FFFFFF surfaces with maximum ink separation.",
                PAPER_BG,
            ),
        ]
        for idx, (mode_key, title_txt, desc_txt, swatch_hex) in enumerate(theme_specs):
            is_selected = player.theme_preference == mode_key
            opt_bg = PRIMARY_YELLOW if is_selected else SECONDARY_BG
            r = idx if compact else 0
            c = 0 if compact else idx
            pad_x = (0, 0) if compact else ((0, 8) if c == 0 else (8, 0))
            pad_y = (0, 10 if (compact and idx == 0) else 0)

            opt_frame = tk.Frame(
                t_grid,
                bg=opt_bg,
                highlightbackground=INK,
                highlightthickness=BORDER_WIDTH,
                padx=14,
                pady=12,
                cursor="hand2",
            )
            opt_frame.grid(row=r, column=c, sticky="nsew", padx=pad_x, pady=pad_y)

            top_o = tk.Frame(opt_frame, bg=opt_bg, cursor="hand2")
            top_o.pack(fill="x", pady=(0, 6))

            swatch = tk.Frame(
                top_o,
                width=18,
                height=18,
                bg=swatch_hex,
                highlightbackground=INK,
                highlightthickness=BORDER_WIDTH,
            )
            swatch.pack_propagate(False)
            swatch.pack(side="left", padx=(0, 8))

            t_lbl = tk.Label(
                top_o,
                text=title_txt,
                font=ThemeFonts.label_md(),
                bg=opt_bg,
                fg=INK,
                cursor="hand2",
            )
            t_lbl.pack(side="left")

            BrutalistBadge(
                top_o,
                text="ACTIVE" if is_selected else "SELECT",
                variant="white" if is_selected else "neutral",
            ).pack(side="right")

            d_lbl = tk.Label(
                opt_frame,
                text=desc_txt,
                font=ThemeFonts.body_sm(),
                bg=opt_bg,
                fg=INK,
                anchor="w",
                justify="left",
                cursor="hand2",
            )
            d_lbl.pack(fill="x")
            bind_dynamic_wrap(d_lbl, opt_frame, margin=28, min_wrap=160)

            for w in (opt_frame, top_o, swatch, t_lbl, d_lbl):
                w.bind("<Button-1>", lambda _e, m=mode_key: self._handle_theme_change(m))

        # ------------------------------------------------------------------
        # Section 03: Audio & Notification Preferences
        # ------------------------------------------------------------------
        notif_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        notif_card.pack(fill="x", pady=(0, 22))

        SectionEyebrow(
            notif_card.body,
            text="03 · AUDIO & NOTIFICATION PREFERENCES",
            bg=CARD_BG,
        ).pack(anchor="w")
        tk.Frame(notif_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        # Top row: Tactile Sound Effects toggle + 5-slot preview selector + Test Sound button
        snd_row = tk.Frame(
            notif_card.body,
            bg=SECONDARY_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=14,
            pady=12,
        )
        snd_row.pack(fill="x", pady=(0, 10))

        snd_controls = tk.Frame(snd_row, bg=SECONDARY_BG)

        self.test_sound_combo = ttk.Combobox(
            snd_controls,
            textvariable=self.test_sound_label_var,
            values=[label for label, _slot in self.PREVIEW_SOUND_OPTIONS],
            state="readonly",
            width=16,
            font=ThemeFonts.body_sm(),
        )
        self.test_sound_combo.pack(side="left", padx=(0, 8), ipady=2)
        self.test_sound_combo.bind("<<ComboboxSelected>>", lambda _e: play_ui_sound("click"))

        self.test_sound_button = BrutalistButton(
            snd_controls,
            text="TEST SOUND",
            command=self._handle_test_sound,
            variant="yellow_hover",
            padx=10,
            pady=3,
            parent_bg=SECONDARY_BG,
        )
        self.test_sound_button.pack(side="left", padx=(0, 10))

        self.sound_toggle = BrutalistToggle(
            snd_controls,
            value=player.sound_enabled,
            on_change=self._handle_sound_toggle,
        )
        self.sound_toggle.pack(side="left")

        snd_copy = tk.Frame(snd_row, bg=SECONDARY_BG)
        tk.Label(
            snd_copy,
            text="TACTILE SOUND EFFECTS",
            font=ThemeFonts.label_md(),
            bg=SECONDARY_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        sd = tk.Label(
            snd_copy,
            text=(
                "Play mechanical clicks, subtask latches, completion chimes, and fanfares "
                "from customizable .wav files in assets/sounds/."
            ),
            font=ThemeFonts.body_sm(),
            bg=SECONDARY_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        sd.pack(fill="x", pady=(2, 0))
        if compact:
            snd_copy.pack(fill="x", pady=(0, 10))
            snd_controls.pack(anchor="w")
        else:
            snd_controls.pack(side="right", padx=(14, 0))
            snd_copy.pack(side="left", fill="x", expand=True)
        bind_dynamic_wrap(sd, snd_copy, margin=12, min_wrap=160)

        notif_rows = [
            (
                "notify_daily_briefing",
                "DAILY MISSION BRIEFING",
                "Startup summary of active quests and due or overdue deadlines.",
                player.notify_daily_briefing,
            ),
            (
                "notify_streak_alert",
                "STREAK EXPIRATION ALERT",
                "Highlight header status 3 hours before midnight if no daily task is logged.",
                player.notify_streak_alert,
            ),
            (
                "notify_xp_milestone",
                "XP MILESTONE & LEVEL-UP ALERTS",
                "Show banner notifications when unlocking badges or leveling up.",
                player.notify_xp_milestone,
            ),
        ]
        for idx, (field_key, title_txt, desc_txt, current_val) in enumerate(notif_rows):
            n_row = tk.Frame(
                notif_card.body,
                bg=SECONDARY_BG,
                highlightbackground=INK,
                highlightthickness=BORDER_WIDTH,
                padx=14,
                pady=12,
            )
            n_row.pack(fill="x", pady=(0, 10 if idx < len(notif_rows) - 1 else 0))

            toggle = BrutalistToggle(
                n_row,
                value=current_val,
                on_change=lambda val, k=field_key: self._handle_notification_toggle(k, val),
            )
            toggle.pack(side="right", padx=(14, 0))

            copy_box = tk.Frame(n_row, bg=SECONDARY_BG)
            copy_box.pack(side="left", fill="x", expand=True)
            tk.Label(
                copy_box,
                text=title_txt,
                font=ThemeFonts.label_md(),
                bg=SECONDARY_BG,
                fg=INK,
                anchor="w",
            ).pack(fill="x")
            nd = tk.Label(
                copy_box,
                text=desc_txt,
                font=ThemeFonts.body_sm(),
                bg=SECONDARY_BG,
                fg=MUTED_INK,
                anchor="w",
                justify="left",
            )
            nd.pack(fill="x", pady=(2, 0))
            bind_dynamic_wrap(nd, copy_box, margin=12, min_wrap=160)

        # ------------------------------------------------------------------
        # Section 04: Data Management (Export JSON + BrutalistModal Reset)
        # ------------------------------------------------------------------
        data_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        data_card.pack(fill="x", pady=(0, 22))

        data_hdr = tk.Frame(data_card.body, bg=CARD_BG)
        data_hdr.pack(fill="x")
        SectionEyebrow(
            data_hdr,
            text="04 · DATA MANAGEMENT",
            bg=CARD_BG,
            square_color=ERROR_RED,
        ).pack(side="left")
        BrutalistBadge(data_hdr, text="JSON SCHEMA v2", variant="neutral").pack(side="right")
        tk.Frame(data_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        export_box = tk.Frame(
            data_card.body,
            bg=SECONDARY_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=16,
            pady=14,
        )
        export_box.pack(fill="x", pady=(0, 14))

        export_btn = BrutalistButton(
            export_box,
            text="EXPORT DATA",
            command=self._handle_export_data,
            variant="yellow_hover",
            padx=16,
            pady=8,
            parent_bg=SECONDARY_BG,
        )
        export_text = tk.Frame(export_box, bg=SECONDARY_BG)
        tk.Label(
            export_text,
            text="EXPORT WORKSPACE DATA",
            font=ThemeFonts.label_md(),
            bg=SECONDARY_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        export_desc = tk.Label(
            export_text,
            text=(
                "Download a validated JSON backup of all quests, subtasks, XP logs, "
                "streaks, and achievement history."
            ),
            font=ThemeFonts.body_sm(),
            bg=SECONDARY_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        export_desc.pack(fill="x", pady=(3, 0))
        if compact:
            export_text.pack(fill="x", pady=(0, 10))
            export_btn.pack(anchor="w")
        else:
            export_btn.pack(side="right", padx=(14, 0))
            export_text.pack(side="left", fill="x", expand=True)
        bind_dynamic_wrap(export_desc, export_text, margin=8, min_wrap=180)

        reset_box = tk.Frame(
            data_card.body,
            bg=ERROR_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=16,
            pady=14,
        )
        reset_box.pack(fill="x")

        reset_btn = BrutalistButton(
            reset_box,
            text="RESET PROGRESS",
            command=self._handle_reset_progress,
            variant="destructive",
            padx=16,
            pady=8,
            parent_bg=ERROR_BG,
        )
        reset_text = tk.Frame(reset_box, bg=ERROR_BG)
        tk.Label(
            reset_text,
            text="RESET ALL PROGRESS",
            font=ThemeFonts.label_md(),
            bg=ERROR_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        reset_desc = tk.Label(
            reset_text,
            text=(
                f"Permanently erase {format_xp(lp.total_xp)}, your {st.current_streak}-day streak, "
                "achievements, and all active/completed quests. Cannot be undone."
            ),
            font=ThemeFonts.body_sm(),
            bg=ERROR_BG,
            fg=INK,
            anchor="w",
            justify="left",
        )
        reset_desc.pack(fill="x", pady=(3, 0))
        if compact:
            reset_text.pack(fill="x", pady=(0, 10))
            reset_btn.pack(anchor="w")
        else:
            reset_btn.pack(side="right", padx=(14, 0))
            reset_text.pack(side="left", fill="x", expand=True)
        bind_dynamic_wrap(reset_desc, reset_text, margin=8, min_wrap=180)

        # ------------------------------------------------------------------
        # Section 05: About badQuester
        # ------------------------------------------------------------------
        about_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        about_card.pack(fill="x")

        about_hdr = tk.Frame(about_card.body, bg=CARD_BG)
        about_hdr.pack(fill="x")
        SectionEyebrow(about_hdr, text="05 · ABOUT APPLICATION", bg=CARD_BG).pack(side="left")
        BrutalistBadge(about_hdr, text="VERSION 2.1", variant="yellow").pack(side="right")
        tk.Frame(about_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 14))

        about_title_row = tk.Frame(about_card.body, bg=CARD_BG)
        about_title_row.pack(fill="x")

        self._about_logo_photo: tk.PhotoImage | None = self._get_about_logo_photo()
        if self._about_logo_photo is not None:
            tk.Label(
                about_title_row,
                image=self._about_logo_photo,
                bg=CARD_BG,
                bd=0,
            ).pack(side="left", padx=(0, 12))

        about_copy_box = tk.Frame(about_title_row, bg=CARD_BG)
        about_copy_box.pack(side="left", fill="x", expand=True)

        tk.Label(
            about_copy_box,
            text="badQuester",
            font=ThemeFonts.headline_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")

        about_desc = tk.Label(
            about_copy_box,
            text=(
                "badQuester turns everyday tasks and long-term goals into structured quests "
                "with split-XP subtasks, deadlines, milestone achievements, linear 100-XP leveling, "
                "and local calendar streaks — built with Python, Tkinter, and JSON persistence."
            ),
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        about_desc.pack(fill="x", pady=(4, 12))
        bind_dynamic_wrap(about_desc, about_copy_box, margin=12, min_wrap=180)

        meta_row = tk.Frame(about_card.body, bg=CARD_BG)
        meta_row.pack(fill="x")
        for tag in ("PYTHON + TKINTER", "JSON STORAGE v2", "STITCH PARITY", "RELEASE v2.1"):
            BrutalistBadge(meta_row, text=tag, variant="neutral").pack(
                side="left", padx=(0, 8)
            )
        self.app.mark_screen_clean("settings")

    # ------------------------------------------------------------------
    # Action Handlers
    # ------------------------------------------------------------------

    def _handle_save_profile(self) -> None:
        try:
            updated = self.app.quest_service.update_player_profile(
                name=self.player_name_var.get(),
                handle=self.handle_var.get(),
                role_title=self.role_title_var.get(),
                email=self.email_var.get(),
            )
            self.app.refresh_shell_status()
            self.app.show_toast(
                f"Operator profile updated for '{updated.name}'.",
                kind="success",
            )
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    # Legacy alias kept for existing unit tests
    def _handle_save_name(self) -> None:
        self._handle_save_profile()

    def _handle_theme_change(self, mode: str) -> None:
        play_ui_sound("click")
        try:
            self.app.quest_service.update_preferences(theme_preference=mode)
            self.app.apply_theme_preference(mode)
            label = "High-Contrast Paper" if mode == "paper" else "Archival Cream"
            self.app.show_toast(f"Theme switched to {label}.", kind="success")
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_sound_toggle(self, value: bool) -> None:
        try:
            self.app.quest_service.update_preferences(sound_enabled=value)
            self.app.sound_manager.set_enabled(value)
            if value:
                self.app.sound_manager.play("subtask_complete")
            state_txt = "ENABLED" if value else "MUTED"
            self.app.show_toast(
                f"Tactile sound effects {state_txt}.",
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _selected_preview_sound(self) -> tuple[str, str]:
        chosen_label = self.test_sound_label_var.get()
        for label, slot_key in self.PREVIEW_SOUND_OPTIONS:
            if label == chosen_label:
                return label, slot_key
        return self.PREVIEW_SOUND_OPTIONS[0]

    def _handle_test_sound(self) -> None:
        if not self.app.sound_manager.enabled:
            self.app.show_toast(
                "Sound effects are currently muted — enable the toggle to preview audio.",
                kind="level_up",
            )
            return
        slot_label, slot_key = self._selected_preview_sound()
        if not (
            slot_key == "click"
            and self.app.sound_manager.was_just_played("click", within_seconds=0.05)
        ):
            self.app.sound_manager.reset_priority_lock()
            self.app.sound_manager.play(slot_key)
        wav_name = SOUND_FILES.get(slot_key, f"{slot_key}.wav")
        self.app.show_toast(
            f"Playing preview ({slot_label} · assets/sounds/{wav_name}).",
            kind="success",
        )

    def _handle_notification_toggle(self, field_key: str, value: bool) -> None:
        try:
            kwargs = {field_key: value}
            self.app.quest_service.update_preferences(**kwargs)  # type: ignore[arg-type]
            self.app.refresh_shell_status()
            state_txt = "ENABLED" if value else "DISABLED"
            self.app.show_toast(
                f"Notification preference updated ({state_txt}).",
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_export_data(self) -> None:
        if self.export_path_provider is not None:
            chosen = self.export_path_provider()
        else:
            default_name = f"badQuester_backup_{date.today().isoformat()}.json"
            chosen = filedialog.asksaveasfilename(
                parent=self.app,
                title="Export badQuester Data Backup",
                defaultextension=".json",
                initialfile=default_name,
                filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
            )

        if not chosen:
            return

        try:
            dest = self.app.quest_service.export_data(chosen)
            self.app.show_toast(
                f"Data exported successfully to '{dest.name}'.",
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(f"Export failed: {exc}", kind="error")

    def _handle_reset_progress(self) -> None:
        summary = self.app.statistics_service.get_statistics_summary()
        lp = summary.level_progress
        st = summary.streak
        active_total = summary.active_normal_quests_count + summary.active_daily_quests_count
        ach_count = (
            summary.achievement_summary.unlocked_count
            if summary.achievement_summary is not None
            else 0
        )

        warning = (
            "WARNING: This action will permanently erase all badQuester progress!\n\n"
            f"• {format_xp(lp.total_xp)} (Level {lp.current_level})\n"
            f"• Current Streak: {st.current_streak} day(s) / Longest Streak: {st.longest_streak} day(s)\n"
            f"• {active_total} active quest(s), {summary.total_completions} completion(s), "
            f"and {ach_count} unlocked badge(s)\n\n"
            "Export a backup first if you want to keep your records.\n"
            "Are you sure you want to reset all progress?"
        )
        confirmed = self.app.confirm_action(
            "Reset all QUEST progress?",
            warning,
            confirm_text="CONFIRM RESET",
            variant="destructive",
            eyebrow="PERMANENT DATA WIPE",
        )
        if not confirmed:
            return

        try:
            self.app.quest_service.reset_progress(player_name="Player")
            self.app.sound_manager.set_enabled(True)
            play_ui_sound("delete")
            self.app.apply_theme_preference("cream")
            self.app.refresh_shell_status()
            self.app.show_toast(
                "All progress reset. Initial application state restored.",
                kind="success",
            )
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(f"Reset failed: {exc}", kind="error")
