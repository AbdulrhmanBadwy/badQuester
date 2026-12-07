"""Screen 01 — Dashboard modeled after Google Stitch `Dashboard.html`."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING
import tkinter as tk

from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistProgressBar,
    PageHeaderBanner,
    QuestCard,
    ScrollableFrame,
    SectionEyebrow,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MAIN_BG,
    MUTED_INK,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    format_editorial_date,
    format_xp,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class DashboardScreen(tk.Frame):
    """Main Dashboard displaying player progress, streaks, active/daily summaries, and activity."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app
        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)

    def on_show(self, **_context: object) -> None:
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        player = self.app.quest_service.get_player()
        summary = self.app.statistics_service.get_statistics_summary(recent_limit=5)
        active_quests = self.app.quest_service.get_active_quests()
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
        ).pack(fill="x", pady=(0, 22))

        # ------------------------------------------------------------------
        # B & C. YOUR PROGRESS Section (Level Card, Streak Card, Summary Card)
        # ------------------------------------------------------------------
        prog_hdr = tk.Frame(container, bg=MAIN_BG)
        prog_hdr.pack(fill="x", pady=(0, 10))
        SectionEyebrow(prog_hdr, text="YOUR PROGRESS", bg=MAIN_BG).pack(side="left")

        telemetry_link = tk.Label(
            prog_hdr,
            text="VIEW FULL TELEMETRY ->",
            font=ThemeFonts.mono_sm(),
            bg=MAIN_BG,
            fg=INK,
            cursor="hand2",
            padx=4,
            pady=2,
        )
        telemetry_link.pack(side="right")
        telemetry_link.bind("<Button-1>", lambda _e: self.app.navigate("statistics"))
        telemetry_link.bind("<Enter>", lambda _e: telemetry_link.configure(bg=PRIMARY_YELLOW))
        telemetry_link.bind("<Leave>", lambda _e: telemetry_link.configure(bg=MAIN_BG))

        cards_row = tk.Frame(container, bg=MAIN_BG)
        cards_row.pack(fill="x", pady=(0, 24))
        for col in range(3):
            cards_row.columnconfigure(col, weight=1, uniform="prog")

        # Card 1: Current Level & XP Progress
        lvl_card = BrutalistCard(cards_row, bg=CARD_BG, parent_bg=MAIN_BG, padding=18)
        lvl_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        lvl_top = tk.Frame(lvl_card.body, bg=CARD_BG)
        lvl_top.pack(fill="x", pady=(0, 10))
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

        tk.Label(
            lvl_card.body,
            text=format_xp(lp.total_xp),
            font=ThemeFonts.mono_lg(),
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
        streak_card = BrutalistCard(cards_row, bg=CARD_BG, parent_bg=MAIN_BG, padding=18)
        streak_card.grid(row=0, column=1, sticky="nsew", padx=8)

        st_top = tk.Frame(streak_card.body, bg=CARD_BG)
        st_top.pack(fill="x", pady=(0, 10))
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
        today_date = date.today()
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

        # Card 3: Total XP & Quest Completion Summary
        tot_card = BrutalistCard(cards_row, bg=CARD_BG, parent_bg=MAIN_BG, padding=18)
        tot_card.grid(row=0, column=2, sticky="nsew", padx=(8, 0))

        tot_top = tk.Frame(tot_card.body, bg=CARD_BG)
        tot_top.pack(fill="x", pady=(0, 10))
        tk.Label(
            tot_top,
            text="QUEST SUMMARY",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        BrutalistBadge(
            tot_top,
            text=f"{summary.total_completions} COMPLETED",
            variant="blue",
        ).pack(side="right")

        tk.Label(
            tot_card.body,
            text=f"{summary.completed_normal_quests} NORMAL · {summary.daily_completions_count} DAILY",
            font=ThemeFonts.headline_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(2, 2))
        tk.Label(
            tot_card.body,
            text=(
                f"{summary.active_normal_quests_count} active normal quests · "
                f"{summary.active_daily_quests_count} active daily quests"
            ),
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(2, 14))

        tk.Frame(tot_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(0, 8))
        tot_foot = tk.Frame(tot_card.body, bg=CARD_BG)
        tot_foot.pack(fill="x")
        tk.Label(
            tot_foot,
            text=f"NORMAL XP: {lp.normal_quest_xp:,}",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            tot_foot,
            text=f"DAILY XP: {lp.daily_quest_xp:,}",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="right")

        # ------------------------------------------------------------------
        # D, E, F. Workspace Grid: Active Quests (Left) + Daily & Activity (Right)
        # ------------------------------------------------------------------
        main_grid = tk.Frame(container, bg=MAIN_BG)
        main_grid.pack(fill="x")
        main_grid.columnconfigure(0, weight=3)
        main_grid.columnconfigure(1, weight=2)

        # Left Column: Active Normal Quests Summary
        left_col = tk.Frame(main_grid, bg=MAIN_BG)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        aq_hdr = tk.Frame(left_col, bg=MAIN_BG)
        aq_hdr.pack(fill="x", pady=(0, 10))
        SectionEyebrow(
            aq_hdr,
            text=f"ACTIVE QUESTS ({len(active_quests)})",
            bg=MAIN_BG,
        ).pack(side="left")

        all_quests_link = tk.Label(
            aq_hdr,
            text="VIEW ALL QUESTS ->",
            font=ThemeFonts.mono_sm(),
            bg=MAIN_BG,
            fg=INK,
            cursor="hand2",
            padx=4,
            pady=2,
        )
        all_quests_link.pack(side="right")
        all_quests_link.bind(
            "<Button-1>", lambda _e: self.app.navigate("quests", tab="all")
        )
        all_quests_link.bind("<Enter>", lambda _e: all_quests_link.configure(bg=PRIMARY_YELLOW))
        all_quests_link.bind("<Leave>", lambda _e: all_quests_link.configure(bg=MAIN_BG))

        if not active_quests:
            empty_aq = BrutalistCard(left_col, bg=CARD_BG, parent_bg=MAIN_BG, padding=24)
            empty_aq.pack(fill="x")
            tk.Label(
                empty_aq.body,
                text="NO ACTIVE NORMAL QUESTS YET",
                font=ThemeFonts.headline_sm(),
                bg=CARD_BG,
                fg=INK,
                anchor="w",
            ).pack(fill="x")
            tk.Label(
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
                wraplength=500,
            ).pack(fill="x", pady=(6, 14))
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
            aq_grid = tk.Frame(left_col, bg=MAIN_BG)
            aq_grid.pack(fill="x")
            aq_grid.columnconfigure(0, weight=1, uniform="dash_aq")
            aq_grid.columnconfigure(1, weight=1, uniform="dash_aq")

            for idx, quest in enumerate(active_quests[:4]):
                qid = quest.id
                row_i = idx // 2
                col_i = idx % 2
                card = QuestCard(
                    aq_grid,
                    title=quest.title,
                    category=quest.category,
                    difficulty=quest.difficulty,
                    xp_value=quest.xp_reward,
                    status_label="ACTIVE",
                    status_variant="blue",
                    description=quest.description,
                    meta_text=QuestCard.created_meta(quest.created_at),
                    progress_percentage=0.0,
                    progress_label="ACTIVE MISSION",
                    wraplength=240,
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
                    parent_bg=MAIN_BG,
                )
                card.grid(
                    row=row_i,
                    column=col_i,
                    sticky="nsew",
                    padx=(0 if col_i == 0 else 6, 0 if col_i == 1 else 6),
                    pady=(0, 12),
                )

            if len(active_quests) > 4:
                BrutalistButton(
                    left_col,
                    text=f"VIEW ALL {len(active_quests)} ACTIVE QUESTS ->",
                    command=lambda: self.app.navigate("quests", tab="all"),
                    variant="secondary",
                    parent_bg=MAIN_BG,
                ).pack(anchor="w", pady=(4, 0))

        # Right Column: Daily Quests Summary + Recent Activity
        right_col = tk.Frame(main_grid, bg=MAIN_BG)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        # E. Daily Quests Summary Card
        daily_card = BrutalistCard(right_col, bg=CARD_BG, parent_bg=MAIN_BG, padding=18)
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
            fill_color=SUCCESS_GREEN if (total_daily > 0 and done_daily == total_daily) else PRIMARY_YELLOW,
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
                    lambda _e, d_id=dq_id: self.app.navigate(
                        "quest_details",
                        quest_type="Daily",
                        quest_id=d_id,
                        return_to="dashboard",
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

        # F. Recent Activity Card
        act_card = BrutalistCard(right_col, bg=CARD_BG, parent_bg=MAIN_BG, padding=18)
        act_card.pack(fill="x")

        act_hdr = tk.Frame(act_card.body, bg=CARD_BG)
        act_hdr.pack(fill="x")
        SectionEyebrow(act_hdr, text="RECENT ACTIVITY", bg=CARD_BG).pack(side="left")

        act_all = tk.Label(
            act_hdr,
            text="ALL ->",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
            cursor="hand2",
            padx=3,
        )
        act_all.pack(side="right")
        act_all.bind("<Button-1>", lambda _e: self.app.navigate("statistics"))
        act_all.bind("<Enter>", lambda _e: act_all.configure(bg=PRIMARY_YELLOW))
        act_all.bind("<Leave>", lambda _e: act_all.configure(bg=CARD_BG))

        tk.Frame(act_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 12))

        if not summary.recent_activity:
            tk.Label(
                act_card.body,
                text="No quests have been completed yet.",
                font=ThemeFonts.body_sm(),
                bg=CARD_BG,
                fg=MUTED_INK,
                anchor="w",
            ).pack(fill="x")
        else:
            for item in summary.recent_activity:
                item_row = tk.Frame(
                    act_card.body,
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

    def _complete_normal(self, quest_id: str) -> None:
        if self.app.complete_normal_quest_action(quest_id):
            self.refresh()

    def _complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()
