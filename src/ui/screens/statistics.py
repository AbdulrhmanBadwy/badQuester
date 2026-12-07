"""Screen 05 — Statistics & Progress modeled after Google Stitch `StatisticsProgress.html`."""

from __future__ import annotations

from typing import TYPE_CHECKING
import tkinter as tk

from src.ui.components import (
    BrutalistBadge,
    BrutalistCard,
    BrutalistProgressBar,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_RED,
    INK,
    MAIN_BG,
    MUTED_INK,
    PRIMARY_YELLOW,
    SECONDARY_BLUE,
    SUCCESS_GREEN,
    ThemeFonts,
    format_editorial_date,
    format_xp,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class StatisticsScreen(tk.Frame):
    """Displays calculated XP, quest counts, streaks, category/difficulty bars, and timeline."""

    CATEGORY_BAR_COLORS: tuple[str, ...] = (
        PRIMARY_YELLOW,
        SECONDARY_BLUE,
        SUCCESS_GREEN,
        PRIMARY_YELLOW,
        SECONDARY_BLUE,
        INK,
    )

    DIFFICULTY_BAR_COLORS: dict[str, str] = {
        "Easy": SUCCESS_GREEN,
        "Medium": PRIMARY_YELLOW,
        "Hard": ERROR_RED,
    }

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app
        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)

    def on_show(self, **_context: object) -> None:
        """Rebuild telemetry view with latest calculated statistics."""
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        summary = self.app.statistics_service.get_statistics_summary(recent_limit=10)
        lp = summary.level_progress
        st = summary.streak

        # 1. Stitch Header Banner
        header = PageHeaderBanner(
            container,
            eyebrow="PERFORMANCE TELEMETRY",
            title_prefix="STATISTICS &",
            accent_word="PROGRESS",
            subtitle="Historical XP, streak consistency, and completion distributions.",
        )
        header.pack(fill="x", pady=(0, 22))

        # 2. 6 Core Metric Cards (Stitch 6-column KPI strip)
        metrics_grid = tk.Frame(container, bg=MAIN_BG)
        metrics_grid.pack(fill="x", pady=(0, 22))
        for col in range(6):
            metrics_grid.columnconfigure(col, weight=1, uniform="kpi")

        kpis = [
            ("TOTAL XP", f"{lp.total_xp:,}", f"{lp.xp_to_next_level} TO NEXT", CARD_BG),
            (
                "LEVEL",
                f"LVL {lp.current_level}",
                f"{int(round(lp.progress_percentage))}% TO {lp.current_level + 1}",
                PRIMARY_YELLOW,
            ),
            ("NORMAL DONE", str(summary.completed_normal_quests), "QUESTS", CARD_BG),
            ("DAILY DONE", str(summary.daily_completions_count), "CHECK-INS", CARD_BG),
            ("STREAK", f"{st.current_streak}D", "CURRENT", CARD_BG),
            ("BEST STREAK", f"{st.longest_streak}D", "ALL-TIME", CARD_BG),
        ]
        for idx, (eyebrow, value, sub, card_color) in enumerate(kpis):
            card = BrutalistCard(
                metrics_grid,
                bg=card_color,
                parent_bg=MAIN_BG,
                padding=14,
            )
            card.grid(
                row=0,
                column=idx,
                sticky="nsew",
                padx=(0 if idx == 0 else 6, 0 if idx == 5 else 6),
            )
            tk.Label(
                card.body,
                text=eyebrow,
                font=ThemeFonts.label_eyebrow(),
                bg=card_color,
                fg=INK,
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                card.body,
                text=value,
                font=ThemeFonts.mono_lg(),
                bg=card_color,
                fg=INK,
                anchor="w",
            ).pack(fill="x", pady=(6, 4))
            tk.Label(
                card.body,
                text=sub,
                font=ThemeFonts.mono_sm(),
                bg=card_color,
                fg=INK,
                anchor="w",
            ).pack(fill="x")

        # 3. XP Level Overview Card
        xp_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        xp_card.pack(fill="x", pady=(0, 22))

        xp_header = tk.Frame(xp_card.body, bg=CARD_BG)
        xp_header.pack(fill="x", pady=(0, 10))
        SectionEyebrow(xp_header, text="XP & LEVEL PROGRESSION", bg=CARD_BG).pack(side="left")
        BrutalistBadge(
            xp_header,
            text=f"TOTAL COMPLETIONS: {summary.total_completions}",
            variant="yellow",
        ).pack(side="right")

        xp_meta = tk.Frame(xp_card.body, bg=CARD_BG)
        xp_meta.pack(fill="x", pady=(0, 6))
        tk.Label(
            xp_meta,
            text=(
                f"LEVEL {lp.current_level}  ·  {format_xp(lp.total_xp)} TOTAL  "
                f"({format_xp(lp.normal_quest_xp)} NORMAL + {format_xp(lp.daily_quest_xp)} DAILY)"
            ),
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            xp_meta,
            text=(
                f"{lp.xp_in_current_level} / 100 XP  "
                f"({int(round(lp.progress_percentage))}%)  ·  "
                f"{lp.xp_to_next_level} XP TO LVL {lp.current_level + 1}"
            ),
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="right")

        BrutalistProgressBar(
            xp_card.body,
            percentage=lp.progress_percentage,
            height=16,
            fill_color=PRIMARY_YELLOW,
        ).pack(fill="x")

        # 4. Two-Column Distribution Row: Category Distribution + Difficulty Distribution
        dist_grid = tk.Frame(container, bg=MAIN_BG)
        dist_grid.pack(fill="x", pady=(0, 22))
        dist_grid.columnconfigure(0, weight=1, uniform="dist")
        dist_grid.columnconfigure(1, weight=1, uniform="dist")

        total = summary.total_completions

        # Left: Category Distribution
        cat_card = BrutalistCard(dist_grid, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        cat_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self._build_section_card_header(
            cat_card.body,
            "CATEGORY DISTRIBUTION",
            f"{total} COMPLETED",
        )
        for idx, (category, count) in enumerate(summary.completions_by_category.items()):
            pct = (count / total * 100.0) if total > 0 else 0.0
            color = self.CATEGORY_BAR_COLORS[idx % len(self.CATEGORY_BAR_COLORS)]
            self._build_distribution_row(
                cat_card.body,
                label=f"{category.upper()} ({count})",
                pct=pct,
                bar_color=color,
            )

        # Right: Difficulty Distribution
        diff_card = BrutalistCard(dist_grid, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        diff_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        self._build_section_card_header(
            diff_card.body,
            "DIFFICULTY DISTRIBUTION",
            "HISTORICAL AWARDS",
        )
        for difficulty, count in summary.completions_by_difficulty.items():
            pct = (count / total * 100.0) if total > 0 else 0.0
            color = self.DIFFICULTY_BAR_COLORS.get(difficulty, PRIMARY_YELLOW)
            self._build_distribution_row(
                diff_card.body,
                label=f"{difficulty.upper()} ({count})",
                pct=pct,
                bar_color=color,
            )

        # Streak Sub-summary inside Difficulty card bottom space
        streak_divider = tk.Frame(diff_card.body, bg=INK, height=BORDER_WIDTH)
        streak_divider.pack(fill="x", pady=(14, 12))
        streak_status = "COMPLETED TODAY" if st.completed_today else (
            "ACTIVE FROM YESTERDAY" if st.is_active else "INACTIVE"
        )
        streak_variant = "success" if st.is_active else "neutral"
        s_row = tk.Frame(diff_card.body, bg=CARD_BG)
        s_row.pack(fill="x")
        tk.Label(
            s_row,
            text=f"ACTIVE DAYS LOGGED: {st.total_streak_days}",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        BrutalistBadge(s_row, text=streak_status, variant=streak_variant).pack(side="right")

        # 5. Recent Completion Activity Timeline
        activity_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        activity_card.pack(fill="x")
        self._build_section_card_header(
            activity_card.body,
            "RECENT COMPLETION ACTIVITY",
            f"LATEST {len(summary.recent_activity)}",
        )

        if not summary.recent_activity:
            tk.Label(
                activity_card.body,
                text="No quests have been completed yet. Complete your first quest to populate telemetry.",
                font=ThemeFonts.body_md(),
                bg=CARD_BG,
                fg=MUTED_INK,
                anchor="w",
            ).pack(fill="x", pady=(8, 4))
        else:
            for item in summary.recent_activity:
                row = tk.Frame(
                    activity_card.body,
                    bg=CARD_BG,
                    highlightbackground=INK,
                    highlightthickness=1,
                    padx=12,
                    pady=8,
                )
                row.pack(fill="x", pady=(0, 8))

                type_variant = "ink" if item.quest_type == "Daily" else "blue"
                BrutalistBadge(row, text=item.quest_type, variant=type_variant).pack(
                    side="left", padx=(0, 10)
                )
                tk.Label(
                    row,
                    text=item.title,
                    font=ThemeFonts.label_md(),
                    bg=CARD_BG,
                    fg=INK,
                    anchor="w",
                ).pack(side="left", fill="x", expand=True)

                tk.Label(
                    row,
                    text=f"{item.category.upper()} · {format_editorial_date(item.completed_at)}",
                    font=ThemeFonts.mono_sm(),
                    bg=CARD_BG,
                    fg=MUTED_INK,
                ).pack(side="right", padx=(10, 0))

                BrutalistBadge(
                    row,
                    text=format_xp(item.xp_awarded, signed=True),
                    variant="success",
                ).pack(side="right")

    @staticmethod
    def _build_section_card_header(parent: tk.Frame, title: str, right_meta: str) -> None:
        hdr = tk.Frame(parent, bg=CARD_BG)
        hdr.pack(fill="x")
        SectionEyebrow(hdr, text=title, bg=CARD_BG).pack(side="left")
        tk.Label(
            hdr,
            text=right_meta.upper(),
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="right")
        tk.Frame(parent, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 14))

    @staticmethod
    def _build_distribution_row(
        parent: tk.Frame,
        label: str,
        pct: float,
        bar_color: str,
    ) -> None:
        wrap = tk.Frame(parent, bg=CARD_BG)
        wrap.pack(fill="x", pady=(0, 10))
        top = tk.Frame(wrap, bg=CARD_BG)
        top.pack(fill="x", pady=(0, 4))
        tk.Label(
            top,
            text=label,
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="left")
        tk.Label(
            top,
            text=f"{int(round(pct))}%",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
        ).pack(side="right")
        BrutalistProgressBar(
            wrap,
            percentage=pct,
            height=12,
            fill_color=bar_color,
        ).pack(fill="x")
