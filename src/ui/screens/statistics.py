"""Screen 05 — Statistics & Progress modeled after Google Stitch `05-statistics-progress.html`."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING
import tkinter as tk

from src.ui.components import (
    BrutalistCard,
    BrutalistProgressBar,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
)
from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MUTED_INK,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SECONDARY_BLUE,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    get_main_bg,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


GRAPH_GRID_COLOR = "#EBEBEB"
GRAPH_GRID_STEP = 24


@dataclass(frozen=True)
class _BarSpec:
    """Visual specification for a single vertical bar in a Brutalist bar chart."""

    label: str
    value: int
    value_text: str
    fill_color: str
    emphasize_label: bool = False


class _BrutalistBarChart(tk.Canvas):
    """Neo-Brutalist vertical bar chart with 24px `.graph-grid` background and 2px ink borders."""

    def __init__(
        self,
        parent: tk.Widget,
        bars: list[_BarSpec],
        height: int = 236,
    ) -> None:
        super().__init__(
            parent,
            height=height,
            bg=CARD_BG,
            bd=0,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self._bars = bars
        self.bind("<Configure>", self._redraw)

    def _redraw(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        self.delete("all")
        width = max(0, self.winfo_width())
        height = max(0, self.winfo_height())
        if width <= 4 or height <= 4:
            return

        for x in range(GRAPH_GRID_STEP, width, GRAPH_GRID_STEP):
            self.create_line(x, 0, x, height, fill=GRAPH_GRID_COLOR, width=1)
        for y in range(GRAPH_GRID_STEP, height, GRAPH_GRID_STEP):
            self.create_line(0, y, width, y, fill=GRAPH_GRID_COLOR, width=1)

        if not self._bars:
            return

        pad_x = 18
        pad_top = 18
        pad_bottom = 14
        value_label_h = 18
        axis_label_h = 20
        gap = 12 if len(self._bars) >= 7 else 16

        count = len(self._bars)
        usable_w = max(1, width - 2 * pad_x)
        bar_w = max(12, int((usable_w - gap * (count - 1)) / count))
        total_bars_w = bar_w * count + gap * (count - 1)
        start_x = (width - total_bars_w) // 2

        baseline_y = height - pad_bottom - axis_label_h
        max_bar_h = max(20, baseline_y - (pad_top + value_label_h))
        max_val = max((b.value for b in self._bars), default=0)

        mono_font = ThemeFonts.mono_sm()
        emphasis_font = (ThemeFonts.mono_family, 9, "bold")

        for idx, bar in enumerate(self._bars):
            x0 = start_x + idx * (bar_w + gap)
            x1 = x0 + bar_w
            cx = (x0 + x1) // 2

            if max_val > 0 and bar.value > 0:
                bar_h = max(8, int(round((bar.value / max_val) * (max_bar_h * 0.92))))
            else:
                bar_h = 4

            y1 = baseline_y
            y0 = baseline_y - bar_h

            self.create_text(
                cx,
                y0 - 8,
                text=bar.value_text,
                font=mono_font,
                fill=INK,
                anchor="s",
            )

            fill = bar.fill_color if bar.value > 0 else SECONDARY_BG
            self.create_rectangle(
                x0,
                y0,
                x1,
                y1,
                fill=fill,
                outline=INK,
                width=BORDER_WIDTH,
            )

            self.create_text(
                cx,
                baseline_y + 12,
                text=bar.label,
                font=emphasis_font if bar.emphasize_label else mono_font,
                fill=INK,
                anchor="n",
            )


class StatisticsScreen(tk.Frame):
    """Displays Stitch telemetry: 6 KPIs, Weekly & 6-Week XP charts, Category bars, Achievement Timeline."""

    CATEGORY_BAR_COLORS: tuple[str, ...] = (
        PRIMARY_YELLOW,
        SECONDARY_BLUE,
        SUCCESS_GREEN,
        INK,
        PRIMARY_YELLOW,
        SECONDARY_BLUE,
    )

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app
        self._layout_mode: tuple[int, int] = (6, 2)
        self._timeline_mode: str = "achievements"  # "achievements" or "quests"
        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)

    @staticmethod
    def _compute_layout_mode(width: int) -> tuple[int, int]:
        if width >= 1020:
            return (6, 2)
        if width >= 760:
            return (3, 2)
        return (2, 1)

    def _on_viewport_resize(self, width: int) -> None:
        new_mode = self._compute_layout_mode(width)
        if new_mode != self._layout_mode and self.app.current_screen_name == "statistics":
            self._layout_mode = new_mode
            self.refresh()

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (
            self._compute_layout_mode(self.scroll.viewport_width()),
            self._timeline_mode,
        )

    def on_show(self, **_context: object) -> None:
        self._layout_mode = self._compute_layout_mode(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        bg = get_main_bg()
        self.set_theme_bg(bg)
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        kpi_cols, split_cols = self._compute_layout_mode(self.scroll.viewport_width())
        self._layout_mode = (kpi_cols, split_cols)

        summary = self.app.statistics_service.get_statistics_summary(recent_limit=5)
        ach_summary = (
            summary.achievement_summary
            if summary.achievement_summary is not None
            else self.app.achievement_service.get_achievement_summary()
        )
        lp = summary.level_progress
        st = summary.streak

        # 1. Stitch Page Title + Right Window Badge
        PageHeaderBanner(
            container,
            eyebrow="PERFORMANCE TELEMETRY",
            title_prefix="STATISTICS &",
            accent_word="PROGRESS",
            right_badge_text="WINDOW: LAST 30 DAYS",
            bg=bg,
        ).pack(fill="x", pady=(0, 24))

        # 2. 6 Core Metric Cards
        metrics_grid = tk.Frame(container, bg=bg)
        metrics_grid.pack(fill="x", pady=(0, 24))
        for col in range(kpi_cols):
            metrics_grid.columnconfigure(col, weight=1, uniform="kpi")

        kpis: list[tuple[str, str, str, str, bool]] = [
            (
                "TOTAL XP",
                f"{lp.total_xp:,}",
                f"+{summary.xp_last_7_days:,} WK",
                CARD_BG,
                True,
            ),
            (
                "LEVEL",
                f"LVL {lp.current_level}",
                f"{int(round(lp.progress_percentage))}% TO {lp.current_level + 1}",
                PRIMARY_YELLOW,
                False,
            ),
            (
                "COMPLETED",
                str(summary.total_completions),
                "QUESTS",
                CARD_BG,
                False,
            ),
            (
                "COMPLETION",
                f"{int(round(summary.completion_rate))}%",
                f"+{summary.completions_last_30_days} IN 30D",
                CARD_BG,
                True,
            ),
            (
                "STREAK",
                f"{st.current_streak}D",
                "CURRENT",
                CARD_BG,
                False,
            ),
            (
                "BEST STREAK",
                f"{st.longest_streak}D",
                summary.best_streak_label,
                CARD_BG,
                False,
            ),
        ]
        total_rows = (len(kpis) + kpi_cols - 1) // kpi_cols
        for idx, (eyebrow, value, sub, card_color, is_pill) in enumerate(kpis):
            r = idx // kpi_cols
            c = idx % kpi_cols
            card = BrutalistCard(
                metrics_grid,
                bg=card_color,
                parent_bg=bg,
                padding=14,
            )
            card.grid(
                row=r,
                column=c,
                sticky="nsew",
                padx=(0 if c == 0 else 6, 0 if c == kpi_cols - 1 else 6),
                pady=(0, 0 if r == total_rows - 1 else 12),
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
            ).pack(fill="x", pady=(8, 8))

            if is_pill:
                pill = tk.Frame(
                    card.body,
                    bg=SUCCESS_BG,
                    highlightbackground=INK,
                    highlightthickness=1,
                    padx=6,
                    pady=2,
                )
                pill.pack(anchor="w")
                tk.Label(
                    pill,
                    text=sub,
                    font=ThemeFonts.mono_sm(),
                    bg=SUCCESS_BG,
                    fg=ON_SUCCESS_BG,
                ).pack()
            else:
                tk.Label(
                    card.body,
                    text=sub,
                    font=ThemeFonts.mono_sm(),
                    bg=card_color,
                    fg=INK,
                    anchor="w",
                ).pack(fill="x")

        # 3. Charts Row: Weekly Activity + XP History
        charts_grid = tk.Frame(container, bg=bg)
        charts_grid.pack(fill="x", pady=(0, 24))
        for col in range(split_cols):
            charts_grid.columnconfigure(col, weight=1, uniform="charts")

        weekly_card = BrutalistCard(charts_grid, bg=CARD_BG, parent_bg=bg, padding=20)
        if split_cols == 2:
            weekly_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        else:
            weekly_card.grid(row=0, column=0, sticky="nsew", pady=(0, 18))
        self._build_section_card_header(
            weekly_card.body,
            "WEEKLY ACTIVITY (TASKS / DAY)",
            f"AVG: {summary.weekly_activity_avg:.1f} / DAY",
        )
        weekly_bars: list[_BarSpec] = []
        for point in summary.weekly_activity:
            if point.is_today:
                bar_color = INK
            elif point.is_weekend:
                bar_color = SECONDARY_BG
            else:
                bar_color = PRIMARY_YELLOW
            weekly_bars.append(
                _BarSpec(
                    label=point.day_label,
                    value=point.count,
                    value_text=str(point.count),
                    fill_color=bar_color,
                    emphasize_label=point.is_today,
                )
            )
        _BrutalistBarChart(weekly_card.body, bars=weekly_bars, height=236).pack(fill="x")

        xp_card = BrutalistCard(charts_grid, bg=CARD_BG, parent_bg=bg, padding=20)
        if split_cols == 2:
            xp_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        else:
            xp_card.grid(row=1, column=0, sticky="nsew")
        self._build_section_card_header(
            xp_card.body,
            "XP HISTORY (6 WEEKS)",
            f"PEAK: {summary.xp_history_peak:,} XP",
        )
        xp_bars: list[_BarSpec] = []
        for point in summary.xp_history_6_weeks:
            if point.is_current_week:
                bar_color = INK
            elif point.is_peak:
                bar_color = PRIMARY_YELLOW
            else:
                bar_color = SECONDARY_BLUE
            xp_bars.append(
                _BarSpec(
                    label=point.week_label,
                    value=point.xp,
                    value_text=f"{point.xp:,}",
                    fill_color=bar_color,
                    emphasize_label=point.is_current_week,
                )
            )
        _BrutalistBarChart(xp_card.body, bars=xp_bars, height=236).pack(fill="x")

        # 4. Bottom Row: Category Distribution + Achievement/Activity Timeline
        bottom_grid = tk.Frame(container, bg=bg)
        bottom_grid.pack(fill="x")
        for col in range(split_cols):
            bottom_grid.columnconfigure(col, weight=1, uniform="bottom")

        total = summary.total_completions

        cat_card = BrutalistCard(bottom_grid, bg=CARD_BG, parent_bg=bg, padding=20)
        if split_cols == 2:
            cat_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        else:
            cat_card.grid(row=0, column=0, sticky="nsew", pady=(0, 18))
        self._build_section_card_header(
            cat_card.body,
            "CATEGORY DISTRIBUTION",
            f"{total} QUESTS",
        )
        sorted_categories = sorted(
            summary.completions_by_category.items(),
            key=lambda kv: kv[1],
            reverse=True,
        )
        for idx, (category, count) in enumerate(sorted_categories):
            pct = (count / total * 100.0) if total > 0 else 0.0
            color = self.CATEGORY_BAR_COLORS[idx % len(self.CATEGORY_BAR_COLORS)]
            self._build_distribution_row(
                cat_card.body,
                label=f"{category.upper()} ({count})",
                pct=pct,
                bar_color=color,
            )

        # Right: Achievement / Activity Timeline (Stitch `05-statistics-progress.html`)
        timeline_card = BrutalistCard(bottom_grid, bg=CARD_BG, parent_bg=bg, padding=20)
        if split_cols == 2:
            timeline_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        else:
            timeline_card.grid(row=1, column=0, sticky="nsew")
        self._build_timeline_header(timeline_card.body)

        if self._timeline_mode == "achievements":
            if ach_summary.unlocked_badges:
                timeline_list = tk.Frame(timeline_card.body, bg=CARD_BG)
                timeline_list.pack(fill="both", expand=True)
                shown = ach_summary.unlocked_badges[:5]
                for idx, badge in enumerate(shown):
                    self._build_timeline_item(
                        timeline_list,
                        title=badge.definition.title,
                        completed_at=badge.unlocked_at or "",
                        xp_awarded=badge.xp_awarded,
                        description=badge.definition.description,
                        is_latest=(idx == 0),
                        is_last=(idx == len(shown) - 1),
                    )
            elif summary.recent_activity:
                hint = tk.Label(
                    timeline_card.body,
                    text="No badges unlocked yet — showing latest quest completions:",
                    font=ThemeFonts.mono_sm(),
                    bg=CARD_BG,
                    fg=MUTED_INK,
                    anchor="w",
                )
                hint.pack(fill="x", pady=(0, 10))
                timeline_list = tk.Frame(timeline_card.body, bg=CARD_BG)
                timeline_list.pack(fill="both", expand=True)
                for idx, item in enumerate(summary.recent_activity):
                    self._build_timeline_item(
                        timeline_list,
                        title=item.title,
                        completed_at=item.completed_at,
                        xp_awarded=item.xp_awarded,
                        description=(
                            f"Completed {item.difficulty.lower()} {item.quest_type.lower()} "
                            f"quest in {item.category}."
                        ),
                        is_latest=(idx == 0),
                        is_last=(idx == len(summary.recent_activity) - 1),
                    )
            else:
                empty_lbl = tk.Label(
                    timeline_card.body,
                    text="Unlock milestone badges or complete quests to populate your timeline.",
                    font=ThemeFonts.body_md(),
                    bg=CARD_BG,
                    fg=MUTED_INK,
                    anchor="w",
                    justify="left",
                )
                empty_lbl.pack(fill="x", pady=(8, 4))
                bind_dynamic_wrap(empty_lbl, timeline_card.body, margin=40, min_wrap=160)
        else:
            if not summary.recent_activity:
                empty_lbl = tk.Label(
                    timeline_card.body,
                    text="No quests completed yet. Complete a quest to populate your timeline.",
                    font=ThemeFonts.body_md(),
                    bg=CARD_BG,
                    fg=MUTED_INK,
                    anchor="w",
                    justify="left",
                )
                empty_lbl.pack(fill="x", pady=(8, 4))
                bind_dynamic_wrap(empty_lbl, timeline_card.body, margin=40, min_wrap=160)
            else:
                timeline_list = tk.Frame(timeline_card.body, bg=CARD_BG)
                timeline_list.pack(fill="both", expand=True)
                for idx, item in enumerate(summary.recent_activity):
                    self._build_timeline_item(
                        timeline_list,
                        title=item.title,
                        completed_at=item.completed_at,
                        xp_awarded=item.xp_awarded,
                        description=(
                            f"Completed {item.difficulty.lower()} {item.quest_type.lower()} "
                            f"quest in {item.category}."
                        ),
                        is_latest=(idx == 0),
                        is_last=(idx == len(summary.recent_activity) - 1),
                    )
        self.app.mark_screen_clean("statistics")

    def _toggle_timeline_mode(self) -> None:
        play_ui_sound("click")
        self._timeline_mode = (
            "quests" if self._timeline_mode == "achievements" else "achievements"
        )
        self.refresh()
        self.app.mark_screen_clean("statistics")

    def _build_timeline_header(self, parent: tk.Frame) -> None:
        hdr = tk.Frame(parent, bg=CARD_BG)
        hdr.pack(fill="x")
        title_txt = (
            "ACHIEVEMENT TIMELINE"
            if self._timeline_mode == "achievements"
            else "ACTIVITY TIMELINE"
        )
        SectionEyebrow(hdr, text=title_txt, bg=CARD_BG).pack(side="left")

        right_wrap = tk.Frame(hdr, bg=CARD_BG)
        right_wrap.pack(side="right")

        switch_txt = "[QUEST LOG]" if self._timeline_mode == "achievements" else "[BADGES]"
        switch_lbl = tk.Label(
            right_wrap,
            text=switch_txt,
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            cursor="hand2",
            padx=4,
        )
        switch_lbl.pack(side="left", padx=(0, 6))
        switch_lbl.bind("<Button-1>", lambda _e: self._toggle_timeline_mode())

        link_wrap = tk.Frame(right_wrap, bg=CARD_BG, cursor="hand2")
        link_wrap.pack(side="left")
        link_lbl = tk.Label(
            link_wrap,
            text="VIEW ALL ->",
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=INK,
            padx=4,
            pady=1,
            cursor="hand2",
        )
        link_lbl.pack()
        underline = tk.Frame(link_wrap, bg=INK, height=BORDER_WIDTH)
        underline.pack(fill="x")

        def _on_click(_event: tk.Event) -> None:  # type: ignore[type-arg]
            play_ui_sound("click")
            if self._timeline_mode == "achievements":
                self.app.navigate("achievements")
            else:
                self.app.navigate("quests", tab="history")

        def _on_enter(_event: tk.Event) -> None:  # type: ignore[type-arg]
            link_lbl.configure(bg=PRIMARY_YELLOW)

        def _on_leave(_event: tk.Event) -> None:  # type: ignore[type-arg]
            link_lbl.configure(bg=CARD_BG)

        for widget in (link_wrap, link_lbl, underline):
            widget.bind("<Button-1>", _on_click)
            widget.bind("<Enter>", _on_enter)
            widget.bind("<Leave>", _on_leave)

        tk.Frame(parent, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

    @staticmethod
    def _build_timeline_item(
        parent: tk.Frame,
        title: str,
        completed_at: str,
        xp_awarded: int,
        description: str,
        is_latest: bool,
        is_last: bool,
    ) -> None:
        row = tk.Frame(parent, bg=CARD_BG)
        row.pack(fill="x")

        rail_col = tk.Frame(row, bg=CARD_BG, width=24)
        rail_col.pack(side="left", fill="y", padx=(0, 12))
        rail_col.pack_propagate(False)

        rail_line = tk.Frame(rail_col, bg=INK, width=BORDER_WIDTH)
        rail_line.place(x=11, y=0, relheight=1.0)

        node_color = PRIMARY_YELLOW if is_latest else INK
        node = tk.Frame(
            rail_col,
            width=12,
            height=12,
            bg=node_color,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
        )
        node.place(x=6, y=4)

        content = tk.Frame(row, bg=CARD_BG)
        content.pack(side="left", fill="x", expand=True, pady=(0, 0 if is_last else 16))

        top = tk.Frame(content, bg=CARD_BG)
        top.pack(fill="x")

        pill = tk.Frame(
            top,
            bg=SUCCESS_BG,
            highlightbackground=INK,
            highlightthickness=1,
            padx=7,
            pady=2,
        )
        pill.pack(side="right", padx=(8, 0))
        tk.Label(
            pill,
            text=f"{_format_short_month_day(completed_at)} · +{xp_awarded:,} XP",
            font=ThemeFonts.mono_sm(),
            bg=SUCCESS_BG,
            fg=ON_SUCCESS_BG,
        ).pack()

        tk.Label(
            top,
            text=title.upper(),
            font=ThemeFonts.label_md(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        desc_lbl = tk.Label(
            content,
            text=description,
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            justify="left",
        )
        desc_lbl.pack(fill="x", pady=(4, 0))
        bind_dynamic_wrap(desc_lbl, content, margin=8, min_wrap=140)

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
        tk.Frame(parent, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

    @staticmethod
    def _build_distribution_row(
        parent: tk.Frame,
        label: str,
        pct: float,
        bar_color: str,
    ) -> None:
        wrap = tk.Frame(parent, bg=CARD_BG)
        wrap.pack(fill="x", pady=(0, 12))
        top = tk.Frame(wrap, bg=CARD_BG)
        top.pack(fill="x", pady=(0, 5))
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
            height=16,
            fill_color=bar_color,
        ).pack(fill="x")


def _format_short_month_day(iso_timestamp: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_timestamp)
        return dt.strftime("%b %d").upper()
    except ValueError:
        return iso_timestamp.upper()
