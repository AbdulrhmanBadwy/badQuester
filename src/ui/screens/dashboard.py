"""Screen 01 — Dashboard modeled after Google Stitch `01-dashboard.html`."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING
import tkinter as tk

from src.models import Quest
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistProgressBar,
    PageHeaderBanner,
    QuestCard,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
    draw_achievement_icon,
)
from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    format_deadline_caption,
    format_editorial_date,
    format_xp,
    get_main_bg,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class DashboardScreen(tk.Frame):
    """Main Dashboard displaying progress, rank, streaks, active/daily quests, and achievements."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app
        self._layout_mode: tuple[int, int, int] = (3, 2, 2)
        self._feed_mode: str = "achievements"  # "achievements" or "activity"
        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)

    @staticmethod
    def _compute_layout_mode(width: int) -> tuple[int, int, int]:
        if width >= 1240:
            return (3, 2, 2)
        if width >= 820:
            return (3, 2, 1)
        return (1, 1, 1)

    def _on_viewport_resize(self, width: int) -> None:
        new_mode = self._compute_layout_mode(width)
        if new_mode != self._layout_mode and self.app.current_screen_name == "dashboard":
            self._layout_mode = new_mode
            self.refresh()

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (
            self._compute_layout_mode(self.scroll.viewport_width()),
            self._feed_mode,
        )

    def on_show(self, **_context: object) -> None:
        self._layout_mode = self._compute_layout_mode(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    @staticmethod
    def _quest_urgency_sort_key(quest: Quest, today: date) -> tuple[int, str, str]:
        urg = quest.urgency_state(today)
        urg_rank = {"overdue": 0, "due_soon": 1, "scheduled": 2, "none": 3}.get(urg, 3)
        due_str = quest.deadline if quest.deadline else "9999-12-31"
        return (urg_rank, due_str, quest.created_at)

    def refresh(self) -> None:
        bg = get_main_bg()
        self.set_theme_bg(bg)
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        prog_cols, ws_cols, aq_cols = self._compute_layout_mode(self.scroll.viewport_width())
        self._layout_mode = (prog_cols, ws_cols, aq_cols)

        today_date = date.today()
        player = self.app.quest_service.get_player()
        summary = self.app.statistics_service.get_statistics_summary(recent_limit=5)
        ach_summary = (
            summary.achievement_summary
            if summary.achievement_summary is not None
            else self.app.achievement_service.get_achievement_summary()
        )
        active_quests = sorted(
            self.app.quest_service.get_active_quests(),
            key=lambda q: self._quest_urgency_sort_key(q, today_date),
        )
        active_daily_quests = self.app.quest_service.get_daily_quests(include_inactive=False)
        completed_daily_ids = self.app.quest_service.get_completed_daily_quest_ids()
        completion_dates_set = set(self.app.streak_service.get_unique_completion_dates())

        lp = summary.level_progress
        st = summary.streak

        # ------------------------------------------------------------------
        # A. Welcome / Hero Command Banner
        # ------------------------------------------------------------------
        PageHeaderBanner(
            container,
            eyebrow=f"MISSION BRIEFING · {format_editorial_date()}",
            title_prefix="READY FOR YOUR",
            accent_word="NEXT QUEST?",
            subtitle=(
                f"Welcome back, {player.name}. Turn your goals into missions. "
                "Turn your missions into progress."
            ),
            cta_text="+ CREATE NEW QUEST",
            cta_command=lambda: self.app.navigate(
                "quest_form", mode="create", quest_type="Normal", return_to="dashboard"
            ),
            bg=bg,
        ).pack(fill="x", pady=(0, 22))

        # ------------------------------------------------------------------
        # B & C. YOUR PROGRESS Section (Level Card, Streak Card, Total XP Card)
        # ------------------------------------------------------------------
        prog_hdr = tk.Frame(container, bg=bg)
        prog_hdr.pack(fill="x", pady=(0, 10))
        SectionEyebrow(prog_hdr, text="YOUR PROGRESS", bg=bg).pack(side="left")

        telemetry_link = tk.Label(
            prog_hdr,
            text="VIEW FULL TELEMETRY ->",
            font=ThemeFonts.mono_sm(),
            bg=bg,
            fg=INK,
            cursor="hand2",
            padx=4,
            pady=2,
        )
        telemetry_link.pack(side="right")
        telemetry_link.bind(
            "<Button-1>",
            lambda _e: (play_ui_sound("click"), self.app.navigate("statistics")),
        )
        telemetry_link.bind("<Enter>", lambda _e: telemetry_link.configure(bg=PRIMARY_YELLOW))
        telemetry_link.bind("<Leave>", lambda _e: telemetry_link.configure(bg=bg))

        cards_row = tk.Frame(container, bg=bg)
        cards_row.pack(fill="x", pady=(0, 24))
        for col in range(prog_cols):
            cards_row.columnconfigure(col, weight=1, uniform="prog")

        # Card 1: Current Level, Role Title & XP Progress
        lvl_card = BrutalistCard(cards_row, bg=CARD_BG, parent_bg=bg, padding=18)
        if prog_cols == 3:
            lvl_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        else:
            lvl_card.grid(row=0, column=0, sticky="nsew", pady=(0, 12))

        lvl_top = tk.Frame(lvl_card.body, bg=CARD_BG)
        lvl_top.pack(fill="x", pady=(0, 8))
        tk.Label(
            lvl_top,
            text="CURRENT LEVEL",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        BrutalistBadge(lvl_top, text=f"LVL {lp.current_level}", variant="yellow").pack(
            side="right"
        )

        role_display = (player.role_title or "OPERATOR").upper()
        tk.Label(
            lvl_card.body,
            text=role_display,
            font=ThemeFonts.headline_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            lvl_card.body,
            text=f"{lp.xp_to_next_level} XP TO LEVEL {lp.current_level + 1}",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        lvl_bar_meta = tk.Frame(lvl_card.body, bg=CARD_BG)
        lvl_bar_meta.pack(fill="x", pady=(0, 4))
        tk.Label(
            lvl_bar_meta,
            text=f"{lp.total_xp:,} / {lp.next_level_xp:,} XP",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            lvl_bar_meta,
            text=f"{int(round(lp.progress_percentage))}%",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="right")

        BrutalistProgressBar(
            lvl_card.body,
            percentage=lp.progress_percentage,
            height=13,
            fill_color=PRIMARY_YELLOW,
        ).pack(fill="x")

        # Card 2: Current & Longest Streak + Last 7 Days Strip
        streak_card = BrutalistCard(cards_row, bg=CARD_BG, parent_bg=bg, padding=18)
        if prog_cols == 3:
            streak_card.grid(row=0, column=1, sticky="nsew", padx=8)
        else:
            streak_card.grid(row=1, column=0, sticky="nsew", pady=(0, 12))

        st_top = tk.Frame(streak_card.body, bg=CARD_BG)
        st_top.pack(fill="x", pady=(0, 8))
        tk.Label(
            st_top,
            text="DAILY STREAK",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        if st.completed_today:
            st_badge_txt, st_badge_var = "ACTIVE TODAY", "success"
        elif st.is_active:
            st_badge_txt, st_badge_var = "ACTIVE", "yellow"
        else:
            st_badge_txt, st_badge_var = "INACTIVE", "neutral"
        BrutalistBadge(st_top, text=st_badge_txt, variant=st_badge_var).pack(side="right")

        st_mid = tk.Frame(streak_card.body, bg=CARD_BG)
        st_mid.pack(fill="x")
        day_word = "DAY" if st.current_streak == 1 else "DAYS"
        tk.Label(
            st_mid,
            text=f"{st.current_streak} {day_word}",
            font=ThemeFonts.mono_lg(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            st_mid,
            text=f"BEST: {st.longest_streak}D",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
        ).pack(side="right", pady=(8, 0))

        tk.Label(
            streak_card.body,
            text="LAST 7 DAYS",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(10, 4))

        days_strip = tk.Frame(streak_card.body, bg=CARD_BG)
        days_strip.pack(fill="x")
        for offset in range(6, -1, -1):
            days_strip.columnconfigure(6 - offset, weight=1, uniform="day7")
            d = today_date - timedelta(days=offset)
            done = d in completion_dates_set
            is_today = d == today_date
            if done and is_today:
                box_bg, box_fg = INK, PRIMARY_YELLOW
            elif done:
                box_bg, box_fg = PRIMARY_YELLOW, ON_PRIMARY_YELLOW
            else:
                box_bg, box_fg = SECONDARY_BG, MUTED_INK

            cell = tk.Label(
                days_strip,
                text=d.strftime("%a")[0].upper(),
                font=ThemeFonts.mono_sm(),
                bg=box_bg,
                fg=box_fg,
                pady=3,
                highlightbackground=INK,
                highlightthickness=BORDER_WIDTH,
            )
            cell.grid(
                row=0,
                column=6 - offset,
                sticky="ew",
                padx=(0 if offset == 6 else 2, 0 if offset == 0 else 2),
            )

        # Card 3: Total XP Earned (Stitch `01-dashboard.html` layout)
        tot_card = BrutalistCard(cards_row, bg=CARD_BG, parent_bg=bg, padding=18)
        if prog_cols == 3:
            tot_card.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        else:
            tot_card.grid(row=2, column=0, sticky="nsew")

        tot_top = tk.Frame(tot_card.body, bg=CARD_BG)
        tot_top.pack(fill="x", pady=(0, 8))
        tk.Label(
            tot_top,
            text="TOTAL XP EARNED",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        BrutalistBadge(
            tot_top,
            text=f"+{summary.xp_last_7_days:,} WK",
            variant="success",
        ).pack(side="right")

        tk.Label(
            tot_card.body,
            text=format_xp(lp.total_xp),
            font=ThemeFonts.mono_lg(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            tot_card.body,
            text=(
                f"{summary.total_completions} quests completed · "
                f"{int(round(summary.completion_rate))}% rate"
            ),
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        tk.Frame(tot_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(0, 8))
        tot_foot = tk.Frame(tot_card.body, bg=CARD_BG)
        tot_foot.pack(fill="x")
        mission_xp = lp.normal_quest_xp + lp.daily_quest_xp + lp.active_subtask_xp
        tk.Label(
            tot_foot,
            text=f"MISSIONS: {mission_xp:,} XP",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            tot_foot,
            text=f"BADGES: +{lp.achievement_xp:,} XP",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="right")

        # ------------------------------------------------------------------
        # D, E, F. Workspace Grid: Active Quests (Left) + Daily & Achievements (Right)
        # ------------------------------------------------------------------
        main_grid = tk.Frame(container, bg=bg)
        main_grid.pack(fill="x")
        if ws_cols == 2:
            main_grid.columnconfigure(0, weight=3)
            main_grid.columnconfigure(1, weight=2)
        else:
            main_grid.columnconfigure(0, weight=1)

        # Left Column: Active Normal Quests Summary
        left_col = tk.Frame(main_grid, bg=bg)
        if ws_cols == 2:
            left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        else:
            left_col.grid(row=0, column=0, sticky="nsew", pady=(0, 20))

        aq_hdr = tk.Frame(left_col, bg=bg)
        aq_hdr.pack(fill="x", pady=(0, 10))
        SectionEyebrow(
            aq_hdr,
            text=f"ACTIVE QUESTS ({len(active_quests)})",
            bg=bg,
        ).pack(side="left")

        all_quests_link = tk.Label(
            aq_hdr,
            text="ALL QUESTS ->",
            font=ThemeFonts.mono_sm(),
            bg=bg,
            fg=INK,
            cursor="hand2",
            padx=4,
            pady=2,
        )
        all_quests_link.pack(side="right")
        all_quests_link.bind(
            "<Button-1>",
            lambda _e: (play_ui_sound("click"), self.app.navigate("quests", tab="all")),
        )
        all_quests_link.bind("<Enter>", lambda _e: all_quests_link.configure(bg=PRIMARY_YELLOW))
        all_quests_link.bind("<Leave>", lambda _e: all_quests_link.configure(bg=bg))

        if not active_quests:
            empty_aq = BrutalistCard(left_col, bg=CARD_BG, parent_bg=bg, padding=24)
            empty_aq.pack(fill="x")
            tk.Label(
                empty_aq.body,
                text="NO ACTIVE NORMAL QUESTS YET",
                font=ThemeFonts.headline_sm(),
                bg=CARD_BG,
                fg=INK,
                anchor="w",
            ).pack(fill="x")
            empty_desc = tk.Label(
                empty_aq.body,
                text=(
                    "Every great achievement starts with a single quest. "
                    "Create your first normal quest and claim your XP reward."
                ),
                font=ThemeFonts.body_md(),
                bg=CARD_BG,
                fg=MUTED_INK,
                anchor="w",
                justify="left",
            )
            empty_desc.pack(fill="x", pady=(6, 14))
            bind_dynamic_wrap(empty_desc, empty_aq.body, margin=48, min_wrap=180)
            BrutalistButton(
                empty_aq.body,
                text="+ CREATE FIRST QUEST",
                command=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Normal", return_to="dashboard"
                ),
                variant="primary",
                parent_bg=CARD_BG,
            ).pack(anchor="w")
        else:
            aq_grid = tk.Frame(left_col, bg=bg)
            aq_grid.pack(fill="x")
            eff_aq_cols = 1 if len(active_quests) == 1 else aq_cols
            for c_i in range(eff_aq_cols):
                aq_grid.columnconfigure(c_i, weight=1, uniform="dash_aq")

            vp_w = self.scroll.viewport_width()
            pad = 16 if vp_w < 720 else 28
            inner_w = max(320, vp_w - 2 * pad)
            left_w = int(inner_w * 0.58) if ws_cols == 2 else inner_w
            est_card_w = left_w if eff_aq_cols == 1 else max(240, (left_w - 12) // 2)

            for idx, quest in enumerate(active_quests[:4]):
                qid = quest.id
                row_i = idx // eff_aq_cols
                col_i = idx % eff_aq_cols

                due_caption, urgency = format_deadline_caption(quest.deadline, today_date)
                is_urgent = urgency in ("overdue", "due_soon")
                if urgency == "overdue":
                    st_lbl, st_var = "OVERDUE", "error"
                elif urgency == "due_soon":
                    st_lbl, st_var = "DUE SOON", "yellow"
                else:
                    st_lbl, st_var = "ACTIVE", "blue"

                meta_str = due_caption if due_caption else QuestCard.created_meta(quest.created_at)
                if quest.subtasks:
                    prog_pct = quest.progress_percentage
                    prog_lbl = f"PROGRESS: {int(round(prog_pct))}%"
                    sub_str = f"{quest.completed_subtasks_count}/{quest.total_subtasks_count} SUBTASKS"
                    fill_col = ERROR_RED if urgency == "overdue" else PRIMARY_YELLOW
                elif quest.deadline is not None:
                    prog_pct = quest.timeline_elapsed_percentage(today_date) or 0.0
                    prog_lbl = "TIME WINDOW"
                    sub_str = ""
                    fill_col = ERROR_RED if is_urgent else PRIMARY_YELLOW
                else:
                    prog_pct = 0.0
                    prog_lbl = "ACTIVE MISSION"
                    sub_str = ""
                    fill_col = PRIMARY_YELLOW

                card = QuestCard(
                    aq_grid,
                    title=quest.title,
                    category=quest.category,
                    difficulty=quest.difficulty,
                    xp_value=quest.xp_reward,
                    status_label=st_lbl,
                    status_variant=st_var,
                    description=quest.description,
                    meta_text=meta_str,
                    meta_urgent=is_urgent,
                    subtask_summary=sub_str,
                    progress_percentage=prog_pct,
                    progress_label=prog_lbl,
                    progress_fill_color=fill_col,
                    wraplength=240,
                    estimated_width=est_card_w,
                    on_open=lambda q_id=qid: self.app.navigate(
                        "quest_details",
                        quest_type="Normal",
                        quest_id=q_id,
                        return_to="dashboard",
                    ),
                    actions=[
                        (
                            "COMPLETE",
                            "success",
                            lambda q_id=qid: self._complete_normal(q_id),
                            True,
                        ),
                        (
                            "INSPECT ->",
                            "primary",
                            lambda q_id=qid: self.app.navigate(
                                "quest_details",
                                quest_type="Normal",
                                quest_id=q_id,
                                return_to="dashboard",
                            ),
                            True,
                        ),
                    ],
                    parent_bg=bg,
                )
                pad_l = 0 if col_i == 0 else 6
                pad_r = 0 if col_i == eff_aq_cols - 1 else 6
                card.grid(
                    row=row_i,
                    column=col_i,
                    sticky="nsew",
                    padx=(pad_l, pad_r),
                    pady=(0, 12),
                )

            if len(active_quests) > 4:
                BrutalistButton(
                    left_col,
                    text=f"VIEW ALL {len(active_quests)} ACTIVE QUESTS ->",
                    command=lambda: self.app.navigate("quests", tab="all"),
                    variant="secondary",
                    parent_bg=bg,
                ).pack(anchor="w", pady=(4, 0))

        # Right Column: Daily Quests Summary + Recent Achievements / Activity
        right_col = tk.Frame(main_grid, bg=bg)
        if ws_cols == 2:
            right_col.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        else:
            right_col.grid(row=1, column=0, sticky="nsew")

        # E. Daily Quests Summary Card
        daily_card = BrutalistCard(right_col, bg=CARD_BG, parent_bg=bg, padding=18)
        daily_card.pack(fill="x", pady=(0, 18))

        total_daily = summary.active_daily_quests_count
        done_daily = summary.active_daily_completed_today
        daily_pct = (done_daily / total_daily * 100.0) if total_daily > 0 else 0.0

        dq_hdr = tk.Frame(daily_card.body, bg=CARD_BG)
        dq_hdr.pack(fill="x")
        SectionEyebrow(dq_hdr, text="DAILY PROGRESS", bg=CARD_BG).pack(side="left")
        BrutalistBadge(
            dq_hdr,
            text=f"{done_daily} / {total_daily} DONE",
            variant="success" if (total_daily > 0 and done_daily == total_daily) else "yellow",
        ).pack(side="right")

        tk.Frame(daily_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 12))

        BrutalistProgressBar(
            daily_card.body,
            percentage=daily_pct,
            height=12,
            fill_color=(
                SUCCESS_GREEN if (total_daily > 0 and done_daily == total_daily) else PRIMARY_YELLOW
            ),
        ).pack(fill="x", pady=(0, 12))

        if not active_daily_quests:
            tk.Label(
                daily_card.body,
                text="No active daily quests yet. Add a recurring daily quest to build consistent habits.",
                font=ThemeFonts.body_sm(),
                bg=CARD_BG,
                fg=MUTED_INK,
                anchor="w",
                justify="left",
                wraplength=340,
            ).pack(fill="x", pady=(0, 10))
            BrutalistButton(
                daily_card.body,
                text="+ ADD DAILY QUEST",
                command=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Daily", return_to="dashboard"
                ),
                variant="primary",
                padx=12,
                pady=5,
                parent_bg=CARD_BG,
            ).pack(anchor="w")
        else:
            for dq in active_daily_quests[:6]:
                dq_id = dq.id
                is_done = dq_id in completed_daily_ids
                row_bg = SUCCESS_BG if is_done else CARD_BG
                row = tk.Frame(
                    daily_card.body,
                    bg=row_bg,
                    highlightbackground=INK,
                    highlightthickness=BORDER_WIDTH,
                    padx=10,
                    pady=8,
                )
                row.pack(fill="x", pady=(0, 8))

                title_font = ThemeFonts.body_sm_strike() if is_done else ThemeFonts.label_md()
                t_lbl = tk.Label(
                    row,
                    text=dq.title,
                    font=title_font,
                    bg=row_bg,
                    fg=INK,
                    anchor="w",
                    cursor="hand2",
                )
                t_lbl.pack(side="left", fill="x", expand=True)
                t_lbl.bind(
                    "<Button-1>",
                    lambda _e, d_id=dq_id: (
                        play_ui_sound("click"),
                        self.app.navigate(
                            "quest_details",
                            quest_type="Daily",
                            quest_id=d_id,
                            return_to="dashboard",
                        ),
                    ),
                )

                if is_done:
                    BrutalistBadge(
                        row,
                        text=f"DONE · +{dq.xp_reward} XP",
                        variant="white",
                    ).pack(side="right", padx=(6, 0))
                else:
                    BrutalistButton(
                        row,
                        text=f"COMPLETE +{dq.xp_reward}",
                        command=lambda d_id=dq_id: self._complete_daily(d_id),
                        variant="primary",
                        padx=8,
                        pady=3,
                        parent_bg=row_bg,
                    ).pack(side="right", padx=(6, 0))

            manage_dq_row = tk.Frame(daily_card.body, bg=CARD_BG)
            manage_dq_row.pack(fill="x", pady=(4, 0))
            BrutalistButton(
                manage_dq_row,
                text="MANAGE DAILY QUESTS ->",
                command=lambda: self.app.navigate("quests", tab="daily"),
                variant="secondary",
                padx=10,
                pady=4,
                parent_bg=CARD_BG,
            ).pack(anchor="e")

        # F. Recent Achievements / Activity Card (Stitch `01-dashboard.html`)
        ach_card = BrutalistCard(right_col, bg=CARD_BG, parent_bg=bg, padding=18)
        ach_card.pack(fill="x")

        ach_hdr = tk.Frame(ach_card.body, bg=CARD_BG)
        ach_hdr.pack(fill="x")
        header_title = (
            "RECENT ACHIEVEMENTS"
            if self._feed_mode == "achievements"
            else "RECENT ACTIVITY"
        )
        SectionEyebrow(ach_hdr, text=header_title, bg=CARD_BG).pack(side="left")

        right_links = tk.Frame(ach_hdr, bg=CARD_BG)
        right_links.pack(side="right")

        toggle_txt = "[ACTIVITY]" if self._feed_mode == "achievements" else "[BADGES]"
        toggle_lbl = tk.Label(
            right_links,
            text=toggle_txt,
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            cursor="hand2",
            padx=3,
        )
        toggle_lbl.pack(side="left", padx=(0, 6))
        toggle_lbl.bind("<Button-1>", lambda _e: self._toggle_feed_mode())

        target_screen = "achievements" if self._feed_mode == "achievements" else "statistics"
        all_lbl = tk.Label(
            right_links,
            text="ALL ->",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
            cursor="hand2",
            padx=3,
        )
        all_lbl.pack(side="left")
        all_lbl.bind(
            "<Button-1>",
            lambda _e, scr=target_screen: (play_ui_sound("click"), self.app.navigate(scr)),
        )
        all_lbl.bind("<Enter>", lambda _e: all_lbl.configure(bg=PRIMARY_YELLOW))
        all_lbl.bind("<Leave>", lambda _e: all_lbl.configure(bg=CARD_BG))

        tk.Frame(ach_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 12))

        if self._feed_mode == "achievements":
            if ach_summary.unlocked_badges:
                for badge in ach_summary.unlocked_badges[:4]:
                    defn = badge.definition
                    b_row = tk.Frame(
                        ach_card.body,
                        bg=CARD_BG,
                        highlightbackground=INK,
                        highlightthickness=BORDER_WIDTH,
                        padx=10,
                        pady=8,
                    )
                    b_row.pack(fill="x", pady=(0, 8))

                    ic_wrap = tk.Frame(
                        b_row,
                        bg=PRIMARY_YELLOW,
                        highlightbackground=INK,
                        highlightthickness=1,
                        padx=3,
                        pady=3,
                    )
                    ic_wrap.pack(side="left", padx=(0, 8))
                    ic_cv = tk.Canvas(
                        ic_wrap,
                        width=18,
                        height=18,
                        bg=PRIMARY_YELLOW,
                        bd=0,
                        highlightthickness=0,
                    )
                    ic_cv.pack()
                    draw_achievement_icon(ic_cv, defn.icon_kind, INK)

                    info = tk.Frame(b_row, bg=CARD_BG)
                    info.pack(side="left", fill="x", expand=True)
                    tk.Label(
                        info,
                        text=defn.title,
                        font=ThemeFonts.label_md(),
                        bg=CARD_BG,
                        fg=INK,
                        anchor="w",
                    ).pack(fill="x")
                    tk.Label(
                        info,
                        text=format_editorial_date(badge.unlocked_at),
                        font=ThemeFonts.mono_sm(),
                        bg=CARD_BG,
                        fg=MUTED_INK,
                        anchor="w",
                    ).pack(fill="x")

                    BrutalistBadge(
                        b_row,
                        text=format_xp(badge.xp_awarded, signed=True),
                        variant="yellow",
                    ).pack(side="right", padx=(6, 0))
            else:
                tk.Label(
                    ach_card.body,
                    text="NEXT MILESTONE TARGETS",
                    font=ThemeFonts.mono_sm(),
                    bg=CARD_BG,
                    fg=MUTED_INK,
                    anchor="w",
                ).pack(fill="x", pady=(0, 8))
                for target in ach_summary.locked_targets[:3]:
                    defn = target.definition
                    t_row = tk.Frame(
                        ach_card.body,
                        bg=SECONDARY_BG,
                        highlightbackground=INK,
                        highlightthickness=1,
                        padx=10,
                        pady=7,
                    )
                    t_row.pack(fill="x", pady=(0, 6))
                    top_t = tk.Frame(t_row, bg=SECONDARY_BG)
                    top_t.pack(fill="x", pady=(0, 4))
                    tk.Label(
                        top_t,
                        text=defn.title,
                        font=ThemeFonts.label_md(),
                        bg=SECONDARY_BG,
                        fg=INK,
                    ).pack(side="left")
                    tk.Label(
                        top_t,
                        text=f"{target.current_value}/{target.target_value} {defn.unit_label}",
                        font=ThemeFonts.mono_sm(),
                        bg=SECONDARY_BG,
                        fg=MUTED_INK,
                    ).pack(side="right")
                    BrutalistProgressBar(
                        t_row,
                        percentage=target.progress_percentage,
                        height=7,
                        fill_color=PRIMARY_YELLOW,
                        track_color=CARD_BG,
                    ).pack(fill="x")
        else:
            if not summary.recent_activity:
                tk.Label(
                    ach_card.body,
                    text="No quests have been completed yet.",
                    font=ThemeFonts.body_sm(),
                    bg=CARD_BG,
                    fg=MUTED_INK,
                    anchor="w",
                ).pack(fill="x")
            else:
                for item in summary.recent_activity:
                    item_row = tk.Frame(
                        ach_card.body,
                        bg=CARD_BG,
                        highlightbackground=INK,
                        highlightthickness=1,
                        padx=10,
                        pady=7,
                    )
                    item_row.pack(fill="x", pady=(0, 6))

                    left_info = tk.Frame(item_row, bg=CARD_BG)
                    left_info.pack(side="left", fill="x", expand=True)
                    tk.Label(
                        left_info,
                        text=item.title,
                        font=ThemeFonts.label_md(),
                        bg=CARD_BG,
                        fg=INK,
                        anchor="w",
                    ).pack(fill="x")
                    tk.Label(
                        left_info,
                        text=f"{item.quest_type.upper()} · {format_editorial_date(item.completed_at)}",
                        font=ThemeFonts.mono_sm(),
                        bg=CARD_BG,
                        fg=MUTED_INK,
                        anchor="w",
                    ).pack(fill="x")

                    BrutalistBadge(
                        item_row,
                        text=format_xp(item.xp_awarded, signed=True),
                        variant="success",
                    ).pack(side="right", padx=(8, 0))

        self._toggle_feed_sync()

    def _toggle_feed_sync(self) -> None:
        self.app.mark_screen_clean("dashboard")

    def _toggle_feed_mode(self) -> None:
        play_ui_sound("click")
        self._feed_mode = "activity" if self._feed_mode == "achievements" else "achievements"
        self.refresh()

    def _complete_normal(self, quest_id: str) -> None:
        if self.app.complete_normal_quest_action(quest_id):
            self.refresh()

    def _complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()
