"""Screen 06 — Settings modeled after Google Stitch `Settings.html`."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Callable
import tkinter as tk
from tkinter import filedialog

from src.services import QuestServiceError
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_BG,
    ERROR_RED,
    INK,
    MAIN_BG,
    MUTED_INK,
    SECONDARY_BG,
    ThemeFonts,
    format_editorial_date,
    format_xp,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class SettingsScreen(tk.Frame):
    """Operator profile editing, JSON backup export, progress reset, and About info."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app

        self.player_name_var = tk.StringVar(value="")
        self.export_path_provider: Callable[[], str | Path | None] | None = None

        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._compact: bool = False
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = width < 780
        if new_compact != self._compact and self.app.current_screen_name == "settings":
            self._compact = new_compact
            self.refresh()

    def on_show(self, **_context: object) -> None:
        self._compact = self.scroll.viewport_width() < 780
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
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

        # ------------------------------------------------------------------
        # Page Header Banner
        # ------------------------------------------------------------------
        PageHeaderBanner(
            container,
            eyebrow="SYSTEM CONFIGURATION",
            title_prefix="OPERATOR",
            accent_word="SETTINGS",
            subtitle="Manage your player profile, export JSON backups, or reset progress.",
        ).pack(fill="x", pady=(0, 22))

        # ------------------------------------------------------------------
        # Section 01: Player Profile
        # ------------------------------------------------------------------
        prof_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=22)
        prof_card.pack(fill="x", pady=(0, 22))

        prof_hdr = tk.Frame(prof_card.body, bg=CARD_BG)
        prof_hdr.pack(fill="x")
        SectionEyebrow(prof_hdr, text="01 · PLAYER PROFILE", bg=CARD_BG).pack(side="left")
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

        # Display Name Input
        name_col = tk.Frame(prof_grid, bg=CARD_BG)
        if compact:
            name_col.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        else:
            name_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(
            name_col,
            text="PLAYER DISPLAY NAME *",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        name_entry = tk.Entry(
            name_col,
            textvariable=self.player_name_var,
            font=ThemeFonts.body_lg(),
            bg=MAIN_BG,
            fg=INK,
            relief="flat",
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        name_entry.pack(fill="x", ipady=6)
        name_entry.bind("<Return>", lambda _e: self._handle_save_name())

        # Account Creation Date (Read-Only)
        created_col = tk.Frame(prof_grid, bg=CARD_BG)
        if compact:
            created_col.grid(row=1, column=0, sticky="nsew")
        else:
            created_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        tk.Label(
            created_col,
            text="ACCOUNT CREATED",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        created_box = tk.Frame(
            created_col,
            bg=SECONDARY_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=12,
            pady=7,
        )
        created_box.pack(fill="x")
        tk.Label(
            created_box,
            text=f"{format_editorial_date(player.created_at)}  ({player.created_at})",
            font=ThemeFonts.mono_sm(),
            bg=SECONDARY_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")

        # Reassurance & Save Profile Row
        prof_footer = tk.Frame(prof_card.body, bg=CARD_BG)
        prof_footer.pack(fill="x")
        save_btn = BrutalistButton(
            prof_footer,
            text="SAVE PROFILE ->",
            command=self._handle_save_name,
            variant="primary",
            padx=16,
            pady=8,
            parent_bg=CARD_BG,
        )
        reassure_lbl = tk.Label(
            prof_footer,
            text="Changing your player name does not affect quest history, XP, level, or streak.",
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
        # Section 02: Data Management (Export JSON + Confirmation-Guarded Reset)
        # ------------------------------------------------------------------
        data_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=22)
        data_card.pack(fill="x", pady=(0, 22))

        data_hdr = tk.Frame(data_card.body, bg=CARD_BG)
        data_hdr.pack(fill="x")
        red_marker = tk.Frame(
            data_hdr,
            width=12,
            height=12,
            bg=ERROR_RED,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
        )
        red_marker.pack_propagate(False)
        red_marker.pack(side="left", pady=1)
        tk.Label(
            data_hdr,
            text="02 · DATA MANAGEMENT",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left", padx=(8, 0))
        BrutalistBadge(data_hdr, text="JSON SCHEMA v1", variant="neutral").pack(side="right")
        tk.Frame(data_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        # Box A: Export Data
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
            text="Save a validated copy of your current JSON data file (quests, history, XP, and streaks) to a chosen location.",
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

        # Box B: Reset Progress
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
                f"and all active/completed quests. Restores initial application state."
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
        # Section 03: About badQuester
        # ------------------------------------------------------------------
        about_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=22)
        about_card.pack(fill="x")

        about_hdr = tk.Frame(about_card.body, bg=CARD_BG)
        about_hdr.pack(fill="x")
        SectionEyebrow(about_hdr, text="03 · ABOUT APPLICATION", bg=CARD_BG).pack(side="left")
        BrutalistBadge(about_hdr, text="VERSION 1.0", variant="yellow").pack(side="right")
        tk.Frame(about_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 14))

        about_title_row = tk.Frame(about_card.body, bg=CARD_BG)
        about_title_row.pack(fill="x")

        self._about_logo_photo: tk.PhotoImage | None = None
        about_png = Path(__file__).resolve().parents[3] / "assets" / "icons" / "badquester.png"
        if about_png.exists():
            try:
                raw = tk.PhotoImage(file=str(about_png))
                factor = max(1, raw.width() // 48)
                self._about_logo_photo = raw.subsample(factor, factor)
                tk.Label(
                    about_title_row,
                    image=self._about_logo_photo,
                    bg=CARD_BG,
                    bd=0,
                ).pack(side="left", padx=(0, 12))
            except tk.TclError:
                self._about_logo_photo = None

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
                "with deterministic difficulty-based XP rewards, linear 100-XP leveling, and "
                "local calendar streaks — built with Python, Tkinter, and local JSON persistence."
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
        for tag in ("PYTHON + TKINTER", "JSON STORAGE", "LOCAL DATA", "RELEASE v1.0"):
            BrutalistBadge(meta_row, text=tag, variant="neutral").pack(
                side="left", padx=(0, 8)
            )

    # ------------------------------------------------------------------
    # Action Handlers
    # ------------------------------------------------------------------

    def _handle_save_name(self) -> None:
        entered = self.player_name_var.get()
        try:
            updated = self.app.quest_service.update_player_name(entered)
            self.app.refresh_shell_status()
            self.app.show_toast(
                f"Player name updated to '{updated.name}'.",
                kind="success",
            )
            self.refresh()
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

        warning = (
            "WARNING: This action will permanently erase all badQuester progress!\n\n"
            f"• {format_xp(lp.total_xp)} (Level {lp.current_level})\n"
            f"• Current Streak: {st.current_streak} day(s) / Longest Streak: {st.longest_streak} day(s)\n"
            f"• {active_total} active quest(s) and {summary.total_completions} completion record(s)\n\n"
            "Export a backup first if you want to keep your records.\n"
            "Are you sure you want to reset all progress?"
        )
        if not self.app.confirm_action("Reset All Progress", warning):
            return

        try:
            self.app.quest_service.reset_progress(player_name="Player")
            self.app.refresh_shell_status()
            self.app.show_toast(
                "All progress reset. Initial application state restored.",
                kind="success",
            )
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(f"Reset failed: {exc}", kind="error")
