"""Screen 06 — Achievements modeled after Google Stitch `06-achievements.html`."""

from __future__ import annotations

from typing import TYPE_CHECKING
import tkinter as tk

from src.services.achievement_service import AchievementStatus
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistProgressBar,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
    draw_achievement_icon,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MUTED_INK,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    ThemeFonts,
    format_editorial_date,
    format_xp,
    get_main_bg,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class AchievementsScreen(tk.Frame):
    """Displays unlocked milestone badges, bonus XP earned, and locked target progress."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app
        self._cols: int = 3
        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)

    @staticmethod
    def _compute_cols(width: int) -> int:
        if width >= 1040:
            return 3
        if width >= 700:
            return 2
        return 1

    def _on_viewport_resize(self, width: int) -> None:
        new_cols = self._compute_cols(width)
        if new_cols != self._cols and self.app.current_screen_name == "achievements":
            self._cols = new_cols
            self.refresh()

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (self._compute_cols(self.scroll.viewport_width()),)

    def on_show(self, **_context: object) -> None:
        self._cols = self._compute_cols(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        bg = get_main_bg()
        self.set_theme_bg(bg)
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        cols = self._compute_cols(self.scroll.viewport_width())
        self._cols = cols

        ach = self.app.achievement_service.get_achievement_summary()

        # 1. Stitch Header Banner + Top-Right UNLOCKED & BONUS XP Stat Chips
        PageHeaderBanner(
            container,
            eyebrow="MILESTONE ARCHIVE",
            title_prefix="YOUR",
            accent_word="ACHIEVEMENTS",
            subtitle=(
                "Unlock tactical badges for streak discipline, deadline execution, "
                "hard missions, and total XP milestones."
            ),
            right_stats=[
                ("UNLOCKED", f"{ach.unlocked_count} / {ach.total_count}", CARD_BG),
                ("BONUS XP", format_xp(ach.bonus_xp_earned, signed=True), PRIMARY_YELLOW),
            ],
            bg=bg,
        ).pack(fill="x", pady=(0, 24))

        # 2. Section 1: UNLOCKED BADGES
        u_hdr = tk.Frame(container, bg=bg)
        u_hdr.pack(fill="x", pady=(0, 12))
        SectionEyebrow(
            u_hdr,
            text=f"UNLOCKED BADGES ({len(ach.unlocked_badges)} SHOWN)",
            bg=bg,
        ).pack(side="left")

        if not ach.unlocked_badges:
            empty_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
            empty_card.pack(fill="x", pady=(0, 26))
            tk.Label(
                empty_card.body,
                text="NO BADGES UNLOCKED YET",
                font=ThemeFonts.headline_sm(),
                bg=CARD_BG,
                fg=INK,
                anchor="w",
            ).pack(fill="x")
            empty_desc = tk.Label(
                empty_card.body,
                text=(
                    "Complete missions, check off subtasks, hit your deadlines, and maintain "
                    "consecutive streak days to claim your first milestone badge and bonus XP."
                ),
                font=ThemeFonts.body_md(),
                bg=CARD_BG,
                fg=MUTED_INK,
                anchor="w",
                justify="left",
            )
            empty_desc.pack(fill="x", pady=(6, 14))
            bind_dynamic_wrap(empty_desc, empty_card.body, margin=44, min_wrap=180)
            BrutalistButton(
                empty_card.body,
                text="OPEN MY QUESTS ->",
                command=lambda: self.app.navigate("quests"),
                variant="primary",
                parent_bg=CARD_BG,
            ).pack(anchor="w")
        else:
            unlocked_grid = tk.Frame(container, bg=bg)
            unlocked_grid.pack(fill="x", pady=(0, 26))
            for col in range(cols):
                unlocked_grid.columnconfigure(col, weight=1, uniform="ach_u")
            for idx, status in enumerate(ach.unlocked_badges):
                r, c = divmod(idx, cols)
                card = self._build_unlocked_card(unlocked_grid, status, parent_bg=bg)
                pad_l = 0 if c == 0 else 7
                pad_r = 0 if c == cols - 1 else 7
                card.grid(row=r, column=c, sticky="nsew", padx=(pad_l, pad_r), pady=(0, 14))

        # 3. Section 2: LOCKED TARGETS (IN PROGRESS)
        l_hdr = tk.Frame(container, bg=bg)
        l_hdr.pack(fill="x", pady=(0, 12))
        SectionEyebrow(
            l_hdr,
            text=f"LOCKED TARGETS ({len(ach.locked_targets)} IN PROGRESS)",
            bg=bg,
            square_color=SECONDARY_BG,
        ).pack(side="left")

        if not ach.locked_targets:
            all_done = BrutalistCard(container, bg=PRIMARY_YELLOW, parent_bg=bg, padding=22)
            all_done.pack(fill="x")
            tk.Label(
                all_done.body,
                text="ALL 12 MILESTONE BADGES UNLOCKED — MAXIMUM COMMAND RANK ACHIEVED.",
                font=ThemeFonts.headline_sm(),
                bg=PRIMARY_YELLOW,
                fg=INK,
                anchor="w",
            ).pack(fill="x")
        else:
            locked_grid = tk.Frame(container, bg=bg)
            locked_grid.pack(fill="x")
            for col in range(cols):
                locked_grid.columnconfigure(col, weight=1, uniform="ach_l")
            for idx, status in enumerate(ach.locked_targets):
                r, c = divmod(idx, cols)
                card = self._build_locked_card(locked_grid, status, parent_bg=bg)
                pad_l = 0 if c == 0 else 7
                pad_r = 0 if c == cols - 1 else 7
                card.grid(row=r, column=c, sticky="nsew", padx=(pad_l, pad_r), pady=(0, 14))
        self.app.mark_screen_clean("achievements")

    @staticmethod
    def _build_unlocked_card(
        parent: tk.Widget,
        status: AchievementStatus,
        parent_bg: str,
    ) -> BrutalistCard:
        defn = status.definition
        card = BrutalistCard(parent, bg=CARD_BG, parent_bg=parent_bg, padding=18)

        top = tk.Frame(card.body, bg=CARD_BG)
        top.pack(side="top", fill="x")

        hdr = tk.Frame(top, bg=CARD_BG)
        hdr.pack(fill="x", pady=(0, 12))

        icon_box = tk.Frame(
            hdr,
            bg=PRIMARY_YELLOW,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=6,
            pady=6,
        )
        icon_box.pack(side="left")
        cv = tk.Canvas(
            icon_box,
            width=24,
            height=24,
            bg=PRIMARY_YELLOW,
            bd=0,
            highlightthickness=0,
        )
        cv.pack()
        draw_achievement_icon(cv, defn.icon_kind, INK)

        BrutalistBadge(hdr, text="UNLOCKED", variant="success").pack(side="right", anchor="n")

        tk.Label(
            top,
            text=defn.title,
            font=ThemeFonts.headline_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")

        desc_lbl = tk.Label(
            top,
            text=defn.description,
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        desc_lbl.pack(fill="x", pady=(5, 0))
        bind_dynamic_wrap(desc_lbl, card.body, margin=36, min_wrap=160)

        bottom = tk.Frame(card.body, bg=CARD_BG)
        bottom.pack(side="bottom", fill="x", pady=(14, 0))
        tk.Frame(bottom, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(0, 10))

        foot = tk.Frame(bottom, bg=CARD_BG)
        foot.pack(fill="x")
        tk.Label(
            foot,
            text=format_editorial_date(status.unlocked_at),
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        BrutalistBadge(
            foot,
            text=format_xp(status.xp_awarded, signed=True),
            variant="yellow",
        ).pack(side="right")

        return card

    @staticmethod
    def _build_locked_card(
        parent: tk.Widget,
        status: AchievementStatus,
        parent_bg: str,
    ) -> BrutalistCard:
        defn = status.definition
        surface = SECONDARY_BG
        card = BrutalistCard(parent, bg=surface, parent_bg=parent_bg, padding=18)

        top = tk.Frame(card.body, bg=surface)
        top.pack(side="top", fill="x")

        hdr = tk.Frame(top, bg=surface)
        hdr.pack(fill="x", pady=(0, 12))

        icon_box = tk.Frame(
            hdr,
            bg=CARD_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=6,
            pady=6,
        )
        icon_box.pack(side="left")
        cv = tk.Canvas(
            icon_box,
            width=24,
            height=24,
            bg=CARD_BG,
            bd=0,
            highlightthickness=0,
        )
        cv.pack()
        draw_achievement_icon(cv, defn.icon_kind, MUTED_INK)

        BrutalistBadge(hdr, text="LOCKED", variant="white").pack(side="right", anchor="n")

        tk.Label(
            top,
            text=defn.title,
            font=ThemeFonts.headline_sm(),
            bg=surface,
            fg=INK,
            anchor="w",
        ).pack(fill="x")

        req_lbl = tk.Label(
            top,
            text=f"Requirement: {defn.requirement_text}",
            font=ThemeFonts.body_md(),
            bg=surface,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        req_lbl.pack(fill="x", pady=(5, 0))
        bind_dynamic_wrap(req_lbl, card.body, margin=36, min_wrap=160)

        bottom = tk.Frame(card.body, bg=surface)
        bottom.pack(side="bottom", fill="x", pady=(14, 0))

        meta = tk.Frame(bottom, bg=surface)
        meta.pack(fill="x", pady=(0, 4))
        tk.Label(
            meta,
            text=f"{status.current_value:,} / {status.target_value:,} {defn.unit_label}",
            font=ThemeFonts.mono_sm(),
            bg=surface,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            meta,
            text=f"{int(round(status.progress_percentage))}%",
            font=ThemeFonts.mono_sm(),
            bg=surface,
            fg=MUTED_INK,
        ).pack(side="right")

        BrutalistProgressBar(
            bottom,
            percentage=status.progress_percentage,
            height=10,
            fill_color=PRIMARY_YELLOW,
            track_color=CARD_BG,
        ).pack(fill="x", pady=(0, 10))

        tk.Frame(bottom, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(0, 10))
        foot = tk.Frame(bottom, bg=surface)
        foot.pack(fill="x")
        tk.Label(
            foot,
            text="TARGET REWARD",
            font=ThemeFonts.mono_sm(),
            bg=surface,
            fg=MUTED_INK,
        ).pack(side="left")
        BrutalistBadge(
            foot,
            text=format_xp(status.xp_awarded, signed=True),
            variant="white",
        ).pack(side="right")

        return card
