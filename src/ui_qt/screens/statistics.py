"""Screen 05 — Statistics & Progress (PySide6) matching Google Stitch `05-statistics-progress.html`."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.services.achievement_service import AchievementSummary
from src.services.statistics_service import StatisticsSummary
from src.ui_qt.components import (
    NeoBadge,
    NeoBarChart,
    NeoCard,
    NeoEyebrow,
    NeoPageHeader,
    NeoProgressBar,
)
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.charts import build_weekly_activity_bars, build_xp_history_bars
from src.ui_shared.formatting import format_short_month_day
from src.ui_shared.layout import statistics_layout_mode
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CATEGORY_BAR_COLORS,
    INK,
    MUTED_INK,
    ON_SUCCESS_BG,
    PRIMARY_YELLOW,
    SUCCESS_BG,
)

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


class _InkRule(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(BORDER_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(INK))
        painter.end()


class _ClickableMonoLink(QLabel):
    """Clickable uppercase monospace link with optional yellow hover underline."""

    def __init__(
        self,
        text: str,
        on_click: Callable[[], None],
        parent: QWidget | None = None,
        *,
        underlined: bool = False,
        muted: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._on_click = on_click
        self._underlined = underlined
        self._muted = muted
        self._hovered = False
        self.setFont(QtFonts.mono_sm())
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setContentsMargins(4, 1, 4, 3 if underlined else 1)
        if muted:
            self.setProperty("role", "muted")

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        if self._hovered and self._underlined:
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor(PRIMARY_YELLOW))
            painter.end()
        super().paintEvent(event)
        if self._underlined:
            painter = QPainter(self)
            painter.fillRect(
                QRect(0, self.height() - BORDER_WIDTH, self.width(), BORDER_WIDTH),
                QColor(INK),
            )
            painter.end()


class _TimelineRail(QWidget):
    """Vertical 2px ink rail with crisp 12x12 square node (yellow for latest, ink for older)."""

    def __init__(self, *, is_latest: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._is_latest = is_latest
        self.setFixedWidth(24)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(QRect(11, 0, BORDER_WIDTH, self.height()), QColor(INK))
        node_bg = PRIMARY_YELLOW if self._is_latest else INK
        paint_neo_box(painter, QRect(6, 4, 12, 12), node_bg, shadow=0, border_width=BORDER_WIDTH)
        painter.end()


class StatisticsScreen(BaseScreen):
    """Displays Stitch telemetry: 6 KPIs, Weekly & 6-Week XP charts, Category bars, Timeline."""

    SCREEN_KEY: str = "statistics"
    CATEGORY_BAR_COLORS: tuple[str, ...] = CATEGORY_BAR_COLORS

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self._layout_mode: tuple[int, int] = (6, 2)
        self._timeline_mode: str = "achievements"  # "achievements" | "quests"

        self.kpi_values: dict[str, str] = {}
        self.weekly_chart: NeoBarChart | None = None
        self.xp_chart: NeoBarChart | None = None
        self.timeline_card: NeoCard | None = None
        self._timeline_card_layout: QVBoxLayout | None = None
        self._timeline_switch_link: _ClickableMonoLink | None = None
        self._last_summary: StatisticsSummary | None = None
        self._last_ach_summary: AchievementSummary | None = None

    @property
    def timeline_mode(self) -> str:
        return self._timeline_mode

    def _on_viewport_resize(self, width: int) -> None:
        new_mode = statistics_layout_mode(width)
        if new_mode != self._layout_mode:
            self._layout_mode = new_mode
            self.refresh(viewport_width=width)
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (
            statistics_layout_mode(self.scroll.viewport_width()),
            self._timeline_mode,
        )

    def on_show(self, **_context: object) -> None:
        self._layout_mode = statistics_layout_mode(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self, *, viewport_width: int | None = None) -> None:
        self.scroll.clear_content()
        self.kpi_values.clear()

        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(24)

        effective_width = (
            viewport_width if viewport_width is not None else self.scroll.viewport_width()
        )
        kpi_cols, split_cols = statistics_layout_mode(effective_width)
        self._layout_mode = (kpi_cols, split_cols)

        summary = self.app.statistics_service.get_statistics_summary(recent_limit=5)
        ach_summary = (
            summary.achievement_summary
            if summary.achievement_summary is not None
            else self.app.achievement_service.get_achievement_summary()
        )
        self._last_summary = summary
        self._last_ach_summary = ach_summary
        lp = summary.level_progress
        st = summary.streak

        # 1. Stitch Page Header + Right Window Badge
        layout.addWidget(
            NeoPageHeader(
                eyebrow="PERFORMANCE TELEMETRY",
                title_prefix="STATISTICS &",
                accent_word="PROGRESS",
                right_badge_text="WINDOW: LAST 30 DAYS",
                parent=container,
            )
        )

        # 2. 6 Core Metric KPI Cards
        metrics_grid = QGridLayout()
        metrics_grid.setContentsMargins(0, 0, 0, 0)
        metrics_grid.setHorizontalSpacing(12)
        metrics_grid.setVerticalSpacing(12)
        for col in range(kpi_cols):
            metrics_grid.setColumnStretch(col, 1)

        kpis: list[tuple[str, str, str, str, bool]] = [
            ("TOTAL XP", f"{lp.total_xp:,}", f"+{summary.xp_last_7_days:,} WK", CARD_BG, True),
            (
                "LEVEL",
                f"LVL {lp.current_level}",
                f"{int(round(lp.progress_percentage))}% TO {lp.current_level + 1}",
                PRIMARY_YELLOW,
                False,
            ),
            ("COMPLETED", str(summary.total_completions), "QUESTS", CARD_BG, False),
            (
                "COMPLETION",
                f"{int(round(summary.completion_rate))}%",
                f"+{summary.completions_last_30_days} IN 30D",
                CARD_BG,
                True,
            ),
            ("STREAK", f"{st.current_streak}D", "CURRENT", CARD_BG, False),
            ("BEST STREAK", f"{st.longest_streak}D", summary.best_streak_label, CARD_BG, False),
        ]
        for idx, (eyebrow, value, sub, card_color, is_pill) in enumerate(kpis):
            self.kpi_values[eyebrow] = value
            r, c = divmod(idx, kpi_cols)
            card = NeoCard(container, bg=card_color, padding=14)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(6)

            eb_lbl = QLabel(eyebrow, card)
            eb_lbl.setFont(QtFonts.label_eyebrow())
            cl.addWidget(eb_lbl)

            val_lbl = QLabel(value, card)
            val_lbl.setFont(QtFonts.mono_lg())
            cl.addWidget(val_lbl)

            if is_pill:
                pill = NeoBadge(sub, card, variant="success", padx=6, pady=2)
                cl.addWidget(pill, 0, Qt.AlignmentFlag.AlignLeft)
            else:
                sub_lbl = QLabel(sub, card)
                sub_lbl.setFont(QtFonts.mono_sm())
                cl.addWidget(sub_lbl)

            metrics_grid.addWidget(card, r, c)
        layout.addLayout(metrics_grid)

        # 3. Charts Row: Weekly Activity + 6-Week XP History
        charts_grid = QGridLayout()
        charts_grid.setContentsMargins(0, 0, 0, 0)
        charts_grid.setHorizontalSpacing(20)
        charts_grid.setVerticalSpacing(18)
        for col in range(split_cols):
            charts_grid.setColumnStretch(col, 1)

        weekly_card = NeoCard(container, bg=CARD_BG, padding=20)
        wl = QVBoxLayout(weekly_card)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(12)
        self._add_section_card_header(
            weekly_card,
            wl,
            "WEEKLY ACTIVITY (TASKS / DAY)",
            f"AVG: {summary.weekly_activity_avg:.1f} / DAY",
        )
        self.weekly_chart = NeoBarChart(build_weekly_activity_bars(summary), weekly_card, height=236)
        wl.addWidget(self.weekly_chart)
        charts_grid.addWidget(weekly_card, 0, 0)

        xp_card = NeoCard(container, bg=CARD_BG, padding=20)
        xl = QVBoxLayout(xp_card)
        xl.setContentsMargins(0, 0, 0, 0)
        xl.setSpacing(12)
        self._add_section_card_header(
            xp_card,
            xl,
            "XP HISTORY (6 WEEKS)",
            f"PEAK: {summary.xp_history_peak:,} XP",
        )
        self.xp_chart = NeoBarChart(build_xp_history_bars(summary), xp_card, height=236)
        xl.addWidget(self.xp_chart)
        if split_cols == 2:
            charts_grid.addWidget(xp_card, 0, 1)
        else:
            charts_grid.addWidget(xp_card, 1, 0)
        layout.addLayout(charts_grid)

        # 4. Bottom Row: Category Distribution + Achievement/Activity Timeline
        bottom_grid = QGridLayout()
        bottom_grid.setContentsMargins(0, 0, 0, 0)
        bottom_grid.setHorizontalSpacing(20)
        bottom_grid.setVerticalSpacing(18)
        for col in range(split_cols):
            bottom_grid.setColumnStretch(col, 1)

        total = summary.total_completions

        cat_card = NeoCard(container, bg=CARD_BG, padding=20)
        cat_l = QVBoxLayout(cat_card)
        cat_l.setContentsMargins(0, 0, 0, 0)
        cat_l.setSpacing(12)
        self._add_section_card_header(cat_card, cat_l, "CATEGORY DISTRIBUTION", f"{total} QUESTS")

        sorted_categories = sorted(
            summary.completions_by_category.items(),
            key=lambda kv: kv[1],
            reverse=True,
        )
        for idx, (category, count) in enumerate(sorted_categories):
            pct = (count / total * 100.0) if total > 0 else 0.0
            color = self.CATEGORY_BAR_COLORS[idx % len(self.CATEGORY_BAR_COLORS)]
            self._add_distribution_row(cat_card, cat_l, f"{category.upper()} ({count})", pct, color)
        cat_l.addStretch(1)
        bottom_grid.addWidget(cat_card, 0, 0)

        self.timeline_card = NeoCard(container, bg=CARD_BG, padding=20)
        self._timeline_card_layout = QVBoxLayout(self.timeline_card)
        self._timeline_card_layout.setContentsMargins(0, 0, 0, 0)
        self._timeline_card_layout.setSpacing(12)
        self._populate_timeline_card()

        if split_cols == 2:
            bottom_grid.addWidget(self.timeline_card, 0, 1)
        else:
            bottom_grid.addWidget(self.timeline_card, 1, 0)
        layout.addLayout(bottom_grid)
        layout.addStretch(1)

        self.app.mark_screen_clean(self.SCREEN_KEY)

    # ------------------------------------------------------------------
    # Timeline Card (re-renders ONLY the timeline card on mode toggle)
    # ------------------------------------------------------------------

    def _toggle_timeline_mode(self) -> None:
        play_ui_sound("click")
        self._timeline_mode = (
            "quests" if self._timeline_mode == "achievements" else "achievements"
        )
        if self.timeline_card is not None and self._timeline_card_layout is not None:
            self._populate_timeline_card()
        else:
            self.refresh()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _clear_timeline_card(self) -> None:
        if self._timeline_card_layout is None:
            return
        while self._timeline_card_layout.count():
            item = self._timeline_card_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
            else:
                sub = item.layout()
                if sub is not None:
                    self.scroll._clear_layout(sub)

    def _populate_timeline_card(self) -> None:
        if self.timeline_card is None or self._timeline_card_layout is None:
            return
        self._clear_timeline_card()
        card = self.timeline_card
        cl = self._timeline_card_layout

        summary = self._last_summary or self.app.statistics_service.get_statistics_summary(recent_limit=5)
        ach_summary = self._last_ach_summary or (
            summary.achievement_summary
            if summary.achievement_summary is not None
            else self.app.achievement_service.get_achievement_summary()
        )

        # Header row
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        title_txt = (
            "ACHIEVEMENT TIMELINE"
            if self._timeline_mode == "achievements"
            else "ACTIVITY TIMELINE"
        )
        hdr.addWidget(NeoEyebrow(title_txt, card))
        hdr.addStretch(1)

        switch_txt = "[QUEST LOG]" if self._timeline_mode == "achievements" else "[BADGES]"
        self._timeline_switch_link = _ClickableMonoLink(
            switch_txt,
            self._toggle_timeline_mode,
            card,
            muted=True,
        )
        hdr.addWidget(self._timeline_switch_link)

        def _view_all() -> None:
            play_ui_sound("click")
            if self._timeline_mode == "achievements":
                self.app.navigate("achievements")
            else:
                self.app.navigate("quests", tab="history")

        hdr.addWidget(_ClickableMonoLink("VIEW ALL ->", _view_all, card, underlined=True))
        cl.addLayout(hdr)
        cl.addWidget(_InkRule(card))

        if self._timeline_mode == "achievements":
            if ach_summary.unlocked_badges:
                shown = ach_summary.unlocked_badges[:5]
                for idx, badge in enumerate(shown):
                    self._add_timeline_item(
                        card,
                        cl,
                        title=badge.definition.title,
                        completed_at=badge.unlocked_at or "",
                        xp_awarded=badge.xp_awarded,
                        description=badge.definition.description,
                        is_latest=(idx == 0),
                    )
            elif summary.recent_activity:
                hint = QLabel(
                    "No badges unlocked yet — showing latest quest completions:",
                    card,
                )
                hint.setFont(QtFonts.mono_sm())
                hint.setProperty("role", "muted")
                hint.setWordWrap(True)
                cl.addWidget(hint)
                for idx, item in enumerate(summary.recent_activity):
                    self._add_timeline_item(
                        card,
                        cl,
                        title=item.title,
                        completed_at=item.completed_at,
                        xp_awarded=item.xp_awarded,
                        description=(
                            f"Completed {item.difficulty.lower()} {item.quest_type.lower()} "
                            f"quest in {item.category}."
                        ),
                        is_latest=(idx == 0),
                    )
            else:
                empty = QLabel(
                    "Unlock milestone badges or complete quests to populate your timeline.",
                    card,
                )
                empty.setFont(QtFonts.body_md())
                empty.setProperty("role", "muted")
                empty.setWordWrap(True)
                cl.addWidget(empty)
        else:
            if not summary.recent_activity:
                empty = QLabel(
                    "No quests completed yet. Complete a quest to populate your timeline.",
                    card,
                )
                empty.setFont(QtFonts.body_md())
                empty.setProperty("role", "muted")
                empty.setWordWrap(True)
                cl.addWidget(empty)
            else:
                for idx, item in enumerate(summary.recent_activity):
                    self._add_timeline_item(
                        card,
                        cl,
                        title=item.title,
                        completed_at=item.completed_at,
                        xp_awarded=item.xp_awarded,
                        description=(
                            f"Completed {item.difficulty.lower()} {item.quest_type.lower()} "
                            f"quest in {item.category}."
                        ),
                        is_latest=(idx == 0),
                    )

        cl.addStretch(1)

    @staticmethod
    def _add_section_card_header(
        card: QWidget,
        layout: QVBoxLayout,
        title: str,
        right_meta: str,
    ) -> None:
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.addWidget(NeoEyebrow(title, card))
        hdr.addStretch(1)
        meta = QLabel(right_meta.upper(), card)
        meta.setFont(QtFonts.mono_sm())
        hdr.addWidget(meta)
        layout.addLayout(hdr)
        layout.addWidget(_InkRule(card))

    @staticmethod
    def _add_distribution_row(
        card: QWidget,
        layout: QVBoxLayout,
        label: str,
        pct: float,
        bar_color: str,
    ) -> None:
        row_col = QVBoxLayout()
        row_col.setContentsMargins(0, 0, 0, 0)
        row_col.setSpacing(5)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel(label, card)
        lbl.setFont(QtFonts.mono_sm())
        pct_lbl = QLabel(f"{int(round(pct))}%", card)
        pct_lbl.setFont(QtFonts.mono_sm())
        top.addWidget(lbl)
        top.addStretch(1)
        top.addWidget(pct_lbl)
        row_col.addLayout(top)

        row_col.addWidget(NeoProgressBar(card, percentage=pct, height=16, fill_color=bar_color))
        layout.addLayout(row_col)

    @staticmethod
    def _add_timeline_item(
        card: QWidget,
        layout: QVBoxLayout,
        *,
        title: str,
        completed_at: str,
        xp_awarded: int,
        description: str,
        is_latest: bool,
    ) -> None:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)

        row.addWidget(_TimelineRail(is_latest=is_latest, parent=card))

        content = QVBoxLayout()
        content.setContentsMargins(0, 0, 0, 6)
        content.setSpacing(3)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(8)
        t_lbl = QLabel(title.upper(), card)
        t_lbl.setFont(QtFonts.label_md())
        t_lbl.setWordWrap(True)
        top.addWidget(t_lbl, 1)

        pill = NeoBadge(
            f"{format_short_month_day(completed_at)} · +{xp_awarded:,} XP",
            card,
            variant="success",
            padx=7,
            pady=2,
        )
        top.addWidget(pill, 0, Qt.AlignmentFlag.AlignTop)
        content.addLayout(top)

        d_lbl = QLabel(description, card)
        d_lbl.setFont(QtFonts.body_sm())
        d_lbl.setWordWrap(True)
        content.addWidget(d_lbl)

        row.addLayout(content, 1)
        layout.addLayout(row)
