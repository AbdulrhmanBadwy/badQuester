"""Daily review and longer-term progress for the Qt Statistics screen."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from src.ui_shared.palette import ThemePalette
from src.ui_qt.theme.manager import ThemeManager
from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import DARK, ThemePalette
from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.services.achievement_service import AchievementSummary
from src.services.progress_review import WEEKDAYS, ProgressReview
from src.services.statistics_service import StatisticsSummary
from src.ui_qt.components import (
    NeoBadge,
    NeoBarChart,
    NeoCard,
    NeoButton,
    NeoEyebrow,
    NeoPageHeader,
    NeoProgressBar,
)
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.charts import BarSpec, build_weekly_activity_bars, build_xp_history_bars
from src.ui_shared.formatting import format_short_month_day, format_editorial_date, format_xp
from src.ui_shared import i18n
from src.ui_shared.layout import statistics_layout_mode
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    SUCCESS_GREEN,
    INK,
    MUTED_INK,
    SECONDARY_BG,
    SECONDARY_BLUE,
    ON_SECONDARY_BLUE,
    GUTTER_MD,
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
        painter.fillRect(self.rect(), QColor(ThemePalette.colors().border))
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
            ThemeManager.mute(self)

    def enterEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = True
        if self._underlined:
            self.setStyleSheet(f"color: {INK};")
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = False
        if self._underlined:
            self.setStyleSheet("")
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
                QColor(ThemePalette.colors().border),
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
        painter.fillRect(QRect(11, 0, BORDER_WIDTH, self.height()), QColor(ThemePalette.colors().border))
        node_bg = PRIMARY_YELLOW if self._is_latest else INK
        paint_neo_box(painter, QRect(6, 4, 12, 12), node_bg, shadow=0, border_width=BORDER_WIDTH)
        painter.end()


class StatisticsScreen(BaseScreen):
    """Show an actionable daily review alongside historical statistics."""

    SCREEN_KEY: str = "statistics"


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
                eyebrow=i18n.overview.text("DAILY REVIEW"),
                title_prefix=i18n.overview.text("STATISTICS &"),
                accent_word=i18n.overview.text("PROGRESS"),
                right_badge_text=format_editorial_date(summary.review.days[-1].day),
                parent=container,
            )
        )

        layout.addWidget(self._focus_card(container, summary, split_cols))
        layout.addWidget(NeoEyebrow(i18n.overview.text("Recent activity"), container))
        review_grid = QGridLayout()
        review_grid.setSpacing(GUTTER_MD)
        review_grid.addWidget(self._activity_calendar(container, summary.review), 0, 0)
        review_grid.addWidget(self._comparison_card(container, summary.review), *divmod(1, split_cols))
        review_grid.addWidget(self._rhythm_card(container, summary.review), *divmod(2, split_cols))
        review_grid.addWidget(self._habits_card(container, summary.review), *divmod(3, split_cols))
        for col in range(split_cols):
            review_grid.setColumnStretch(col, 1)
        layout.addLayout(review_grid)

        layout.addWidget(NeoEyebrow(i18n.overview.text("Normal quests  /  Finished and currently open"), container))
        profiles = QGridLayout()
        profiles.setSpacing(GUTTER_MD)
        profiles.addWidget(self._profile_card(container, summary.review, category=True), 0, 0)
        profiles.addWidget(self._profile_card(container, summary.review, category=False), *divmod(1, split_cols))
        for col in range(split_cols):
            profiles.setColumnStretch(col, 1)
        layout.addLayout(profiles)
        layout.addWidget(self._discipline_card(container, summary.review))

        layout.addWidget(NeoEyebrow(i18n.overview.text("Lifetime totals"), container))
        metrics_grid = QGridLayout()
        metrics_grid.setContentsMargins(0, 0, 0, 0)
        metrics_grid.setHorizontalSpacing(12)
        metrics_grid.setVerticalSpacing(12)
        for col in range(kpi_cols):
            metrics_grid.setColumnStretch(col, 1)

        kpis: list[tuple[str, str, str, str, bool]] = [
            ("TOTAL XP", i18n.core.number(lp.total_xp), i18n.overview.text("ALL TIME"), CARD_BG, True),
            (
                "LEVEL",
                i18n.overview.template('level', lp.current_level),
                i18n.overview.template('to_level', int(round(lp.progress_percentage)), lp.current_level + 1),
                PRIMARY_YELLOW,
                False,
            ),
            ("COMPLETED", i18n.core.number(summary.total_completions), i18n.overview.text("QUESTS"), CARD_BG, False),
            (
                "DAILY WINS",
                i18n.core.number(summary.daily_completions_count),
                i18n.overview.text("CHECK-INS"),
                CARD_BG,
                True,
            ),
            ("STREAK", i18n.overview.days(st.current_streak), i18n.overview.text("CURRENT"), CARD_BG, False),
            ("BEST STREAK", i18n.overview.days(st.longest_streak),
             f"{i18n.core.MONTHS[summary.best_streak_end.month - 1]} {i18n.core.digits(summary.best_streak_end.year)}"
             if summary.best_streak_end else i18n.overview.text("ALL TIME"), CARD_BG, False),
        ]
        for idx, (eyebrow, value, sub, card_color, is_pill) in enumerate(kpis):
            self.kpi_values[eyebrow] = value
            r, c = divmod(idx, kpi_cols)
            card = NeoCard(container, bg=card_color, padding=14)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(6)

            eb_lbl = QLabel(i18n.overview.text(eyebrow), card)
            eb_lbl.setFont(QtFonts.label_eyebrow())
            cl.addWidget(eb_lbl)

            val_lbl = QLabel(value, card)
            val_lbl.setFont(QtFonts.mono_lg())
            cl.addWidget(val_lbl)

            if is_pill:
                pill = NeoBadge(sub, card, variant="success", padx=6, pady=2)
                cl.addWidget(pill, 0, Qt.AlignmentFlag.AlignLeading)
            else:
                sub_lbl = QLabel(sub, card)
                sub_lbl.setFont(QtFonts.mono_sm())
                cl.addWidget(sub_lbl)

            if card_color == PRIMARY_YELLOW:
                for label in card.findChildren(QLabel):
                    label.setStyleSheet(f"color: {INK};")
            metrics_grid.addWidget(card, r, c)
        layout.addLayout(metrics_grid)

        layout.addWidget(NeoEyebrow(i18n.overview.text("Weekly history"), container))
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
            i18n.overview.text("QUESTS THIS WEEK"),
            i18n.overview.template('total', sum(p.count for p in summary.weekly_activity)),
        )
        self.weekly_chart = NeoBarChart(build_weekly_activity_bars(summary), weekly_card, height=176)
        self.weekly_chart.setAccessibleName(i18n.overview.text('QUESTS THIS WEEK'))
        wl.addWidget(self.weekly_chart)
        charts_grid.addWidget(weekly_card, 0, 0)

        xp_card = NeoCard(container, bg=CARD_BG, padding=20)
        xl = QVBoxLayout(xp_card)
        xl.setContentsMargins(0, 0, 0, 0)
        xl.setSpacing(12)
        self._add_section_card_header(
            xp_card,
            xl,
            i18n.overview.text("XP HISTORY (6 WEEKS)"),
            i18n.overview.template('peak_xp', summary.xp_history_peak),
        )
        self.xp_chart = NeoBarChart(build_xp_history_bars(summary), xp_card, height=176)
        self.xp_chart.setAccessibleName(i18n.overview.text('XP HISTORY (6 WEEKS)'))
        xl.addWidget(self.xp_chart)
        if split_cols == 2:
            charts_grid.addWidget(xp_card, 0, 1)
        else:
            charts_grid.addWidget(xp_card, 1, 0)
        layout.addLayout(charts_grid)

        self.timeline_card = NeoCard(container, bg=CARD_BG, padding=20)
        self._timeline_card_layout = QVBoxLayout(self.timeline_card)
        self._timeline_card_layout.setContentsMargins(0, 0, 0, 0)
        self._timeline_card_layout.setSpacing(12)
        self._populate_timeline_card()
        layout.addWidget(self.timeline_card)
        layout.addStretch(1)

        # Clear the previous column layout's size hint before QScrollArea measures it.
        layout.activate()
        container.updateGeometry()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    # ------------------------------------------------------------------
    # Daily review
    # ------------------------------------------------------------------

    def _focus_card(self, parent: QWidget, summary: StatisticsSummary, columns: int) -> NeoCard:
        card = NeoCard(parent, bg=PRIMARY_YELLOW, dark_bg=DARK.card, padding=GUTTER_MD)
        outer = QVBoxLayout(card)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        insights = QHBoxLayout()
        for name, value in (("Top strength", i18n.overview.strength(summary.review)),
                             ("Biggest bottleneck", i18n.overview.bottleneck(summary.review))):
            column = QVBoxLayout()
            column.addWidget(NeoEyebrow(i18n.overview.text(name), card, square_color=INK))
            column.addWidget(self._copy(card, value, bold=True))
            insights.addLayout(column, 1)
        outer.addLayout(insights)
        outer.addWidget(_InkRule(card))
        grid = QGridLayout()
        outer.addLayout(grid)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(GUTTER_MD)
        focus = summary.review.focus
        heading = i18n.overview.text("Next quest")
        if focus:
            heading += f"  /  {i18n.overview.focus_reason(focus)}"
            text = focus.title
        elif summary.active_daily_quests_count or summary.active_normal_quests_count or summary.total_completions:
            text = i18n.overview.text("No quests available today.")
        else:
            text = i18n.overview.text("No active quests yet.")
        grid.addWidget(NeoEyebrow(heading, card, square_color=INK), 0, 0)
        title = QLabel(card)
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setText(text)
        title.setFont(QtFonts.content("headline_sm"))
        title.setWordWrap(True)
        title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        grid.addWidget(title, 1, 0)
        grid.setColumnStretch(0, 1)

        def open_focus() -> None:
            if focus:
                self.app.navigate("quest_details", quest_id=focus.quest_id,
                                  quest_type=focus.quest_type, return_to="statistics")
            else:
                self.app.navigate("quest_form", mode="create", quest_type="Normal",
                                  return_to="statistics")

        button = NeoButton(i18n.overview.text("Open quest" if focus else "+ New quest"), card,
                           command=open_focus, variant="secondary")
        button.setObjectName("focusAction")
        grid.addWidget(button, 0, 2, 2, 1)
        done, total = summary.active_daily_completed_today, summary.active_daily_quests_count
        if total:
            row, col = (0, 1) if columns == 2 else (2, 0)
            daily_label = QLabel(i18n.overview.template('daily_quests', done, total), card)
            daily_label.setFont(QtFonts.mono_sm())
            grid.addWidget(daily_label, row, col)
            grid.addWidget(NeoProgressBar(card, percentage=100 * done / total,
                                          fill_color=INK, track_color=CARD_BG), row + 1, col)
        for label in card.findChildren(QLabel):
            ThemeStyle(label, lambda c: f"color: {c.ink};")
        return card

    def _activity_calendar(self, parent: QWidget, review: ProgressReview) -> NeoCard:
        card = NeoCard(parent, padding=GUTTER_MD)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        active = sum(d.active for d in review.days)
        self._add_section_card_header(card, layout, i18n.overview.text("Last 28 days"), i18n.overview.template('active_days', active))
        grid = QGridLayout()
        grid.setSpacing(4)
        detail = QLabel(card)
        detail.setObjectName("dayDetail")
        detail.setFont(QtFonts.mono_sm())
        detail.setWordWrap(True)
        # Keep Saturday in logical column zero. QGridLayout mirrors the grid once.
        for col, name in enumerate(WEEKDAYS):
            day_label = QLabel(i18n.overview.weekday(name), card)
            day_label.setFont(QtFonts.mono_sm())
            day_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(day_label, 0, col)
        for i, point in enumerate(review.days):
            row, col = divmod(i + (review.days[0].day.weekday() + 2) % 7, 7)
            cell = QPushButton(i18n.core.digits(point.day.day), card)
            cell.setObjectName(f"activity-{point.day.isoformat()}")
            cell.setFont(QtFonts.mono_sm())
            cell.setFixedHeight(26)
            cell.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            cell.setCursor(Qt.CursorShape.PointingHandCursor)
            cell.setCheckable(True)
            cell.setAutoExclusive(True)
            bg = SECONDARY_BLUE if point.quests >= 2 else SUCCESS_BG if point.active else SECONDARY_BG
            ThemeStyle(cell, lambda c, bg=bg:
                f"QPushButton {{background: {ThemePalette.surface(bg)}; "
                f"color: {c.on_blue if bg == SECONDARY_BLUE else c.ink}; border: 2px solid transparent;}}"
                f"QPushButton:checked {{border-color: {c.border};}}"
                f"QPushButton:hover, QPushButton:focus {{border-color: {PRIMARY_YELLOW};}}"
            )
            stamp = format_short_month_day(point.day)
            count = i18n.core.quest_count(point.quests)
            if point.active and not point.quests:
                count = i18n.overview.text("Subtask progress")
            info = i18n.overview.template('day_info', stamp, count, point.xp)
            cell.setAccessibleName(info)
            cell.setToolTip(info)
            cell.clicked.connect(lambda checked, value=info: detail.setText(value))
            grid.addWidget(cell, row + 1, col)
            if i == len(review.days) - 1:
                cell.setChecked(True)
                detail.setText(info)
        layout.addLayout(grid)
        legend = QHBoxLayout()
        for color, name in ((SECONDARY_BG, "No log"), (SUCCESS_BG, "Active"), (SECONDARY_BLUE, "2+ quests")):
            legend.addWidget(NeoEyebrow(i18n.overview.text(name), card, square_color=color))
        layout.addLayout(legend)
        layout.addWidget(detail)
        return card

    def _comparison_card(self, parent: QWidget, review: ProgressReview) -> NeoCard:
        card = NeoCard(parent, padding=GUTTER_MD)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self._add_section_card_header(card, layout, i18n.overview.text("Last 7 days"), i18n.overview.text("VS PREVIOUS 7"))
        legend = QHBoxLayout()
        for start, end, color in ((-7, -1, SECONDARY_BLUE), (-14, -8, MUTED_INK)):
            dates = f"{format_short_month_day(review.days[start].day)} – {format_short_month_day(review.days[end].day)}"
            legend.addWidget(NeoEyebrow(dates, card, square_color=color))
        layout.addLayout(legend)
        for label, current, previous in review.comparisons:
            layout.addSpacing(4)
            row = QHBoxLayout()
            name = QLabel(i18n.overview.text(label), card)
            name.setFont(QtFonts.label_md())
            row.addWidget(name, 1)
            values = QLabel(i18n.overview.template('versus', current, previous), card)
            values.setFont(QtFonts.mono_md())
            row.addWidget(values)
            delta = current - previous
            row.addWidget(NeoBadge(('+' if delta > 0 else '') + i18n.core.number(delta) if delta else "=", card,
                                   variant="success" if delta > 0 else "neutral", pady=1))
            layout.addLayout(row)
            scale = 7 if label == "Active days" else max(current, previous, 1)
            for value, color in ((current, SECONDARY_BLUE), (previous, MUTED_INK)):
                layout.addWidget(NeoProgressBar(card, height=10, percentage=100 * value / scale,
                                                fill_color=color))
        return card

    @staticmethod
    def _copy(card: QWidget, text: str, *, bold: bool = False) -> QLabel:
        label = QLabel(card)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setText(text)
        label.setFont(QtFonts.label_md() if bold else QtFonts.body_sm())
        label.setWordWrap(True)
        label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        return label

    def _panel(self, parent: QWidget, name: str, meta: str) -> tuple[NeoCard, QVBoxLayout]:
        card = NeoCard(parent, padding=GUTTER_MD)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self._add_section_card_header(card, layout, i18n.overview.text(name), i18n.overview.text(meta))
        return card, layout

    def _rhythm_card(self, parent: QWidget, review: ProgressReview) -> NeoCard:
        card, layout = self._panel(parent, "Weekday rhythm", "28 days")
        bars = [
            BarSpec(i18n.overview.weekday(day), n, i18n.core.number(n), SECONDARY_BLUE if day in review.peak else PRIMARY_YELLOW)
            for day, n in zip(WEEKDAYS, review.rhythm)
        ]
        chart = NeoBarChart(bars, card, height=140)
        chart.setAccessibleName(i18n.overview.text('Weekday rhythm'))
        layout.addWidget(chart)
        if review.peak:
            text = i18n.overview.template('rhythm', (i18n.core.COMMA + ' ').join(i18n.overview.weekday(d) for d in review.peak), max(review.rhythm),
                      (i18n.core.COMMA + ' ').join(i18n.overview.weekday(d) for d in review.quiet), min(review.rhythm))
        elif sum(review.rhythm) and len(set(review.rhythm)) == 1:
            text = "Equal finishes on every weekday."
        else:
            text = "Not enough data yet to compare weekdays."
        layout.addWidget(self._copy(card, i18n.overview.text(text), bold=True))
        return card

    def _habits_card(self, parent: QWidget, review: ProgressReview) -> NeoCard:
        card, layout = self._panel(parent, "Daily habits", "28 days")
        for name, habit, color in (
            ("Most reliable", review.best_habit, SUCCESS_GREEN),
            ("Most missed", review.missed_habit, PRIMARY_YELLOW),
        ):
            layout.addWidget(NeoEyebrow(i18n.overview.text(name), card, square_color=color))
            if habit:
                detail = i18n.overview.template('habit', habit.done, habit.opportunities, round(100 * habit.rate))
                if name == "Most missed":
                    detail = i18n.overview.template('missed_habit', habit.misses, round(100 * habit.rate))
                layout.addWidget(self._copy(card, f"{habit.title}  /  {detail}", bold=True))
                layout.addWidget(NeoProgressBar(card, percentage=100 * habit.rate,
                                                height=12, fill_color=color))
            else:
                if name == "Most missed" and review.best_habit:
                    text = "No missed days"
                elif name == "Most reliable" and review.missed_habit:
                    text = "No completed habits in this period"
                else:
                    text = "Not enough data yet"
                layout.addWidget(self._copy(card, i18n.overview.text(text)))
        layout.addStretch(1)
        layout.addWidget(self._copy(card, i18n.overview.text("Active habits since creation. Past pauses are unknown. Today counts only once completed.")))
        return card

    def _profile_card(self, parent: QWidget, review: ProgressReview, *, category: bool) -> NeoCard:
        title = "Categories" if category else "Difficulty"
        card, layout = self._panel(parent, title, "Normal quests")
        table = QGridLayout()
        table.setHorizontalSpacing(8)
        table.setVerticalSpacing(9)
        table.setColumnStretch(0, 1)
        headings = ("Category", "Done", "Rate", "Late", "Stale") if category else (
            "Level", "Done", "Rate", "Share"
        )
        rows = review.categories if category else review.difficulties
        for i, item in enumerate((None, *rows)):
            if item is None:
                cells = tuple(i18n.overview.text(heading) for heading in headings)
            else:
                rate = i18n.overview.template('percent', round(100 * item.rate)) if item.rate is not None else "—"
                share = i18n.overview.template('percent', round(100 * item.share)) if item.share is not None else "—"
                done = i18n.overview.template('ratio', item.finished, item.finished + item.open_count) if item.rate is not None else "—"
                cells = (i18n.core.label(item.name), done, rate)
                cells += (i18n.core.number(item.overdue), i18n.core.number(item.stale)) if category else (share,)
            for j, value in enumerate(cells):
                cell_label = QLabel(value, card)
                cell_label.setFont(QtFonts.mono_sm() if i and j else QtFonts.label_md())
                table.addWidget(cell_label, i, j, Qt.AlignmentFlag.AlignTrailing if j else Qt.AlignmentFlag.AlignLeading)
        layout.addLayout(table)
        if category:
            layout.addWidget(self._copy(card, i18n.overview.text("Late = overdue. Stale = open over 7 days. Counts can overlap.")))
            for name, item, color in (
                ("Strongest", review.strongest, SUCCESS_GREEN),
                ("Most neglected" if review.neglected != review.strongest else "Backlog",
                 review.neglected, PRIMARY_YELLOW),
            ):
                if item:
                    layout.addWidget(NeoEyebrow(i18n.overview.template('named', i18n.overview.text(name), i18n.core.label(item.name)), card, square_color=color))
        else:
            layout.addWidget(self._copy(card, i18n.overview.text("Share of all finished normal quests"), bold=True))
            for item, color in zip(rows, (SUCCESS_GREEN, SECONDARY_BLUE, PRIMARY_YELLOW)):
                if item.share is not None:
                    self._add_share_bar(card, layout, i18n.core.label(item.name), item.share, color)
            note = i18n.overview.hard_note(review)
            if note:
                layout.addWidget(self._copy(card, note, bold=True))
        if not any(item.finished for item in rows):
            layout.addWidget(self._copy(card, i18n.overview.text("Not enough data yet to compare finishes.")))
        layout.addStretch(1)
        return card

    @staticmethod
    def _add_share_bar(card: QWidget, layout: QVBoxLayout, name: str, share: float, color: str) -> None:
        row = QHBoxLayout()
        label = QLabel(name, card)
        label.setFont(QtFonts.mono_sm())
        label.setFixedWidth(56)
        row.addWidget(label)
        row.addWidget(NeoProgressBar(card, percentage=100 * share, height=12, fill_color=color))
        layout.addLayout(row)

    def _discipline_card(self, parent: QWidget, review: ProgressReview) -> NeoCard:
        card, layout = self._panel(parent, "Deadline discipline", "Normal quests")
        stats = review.discipline
        if stats.rate is not None:
            layout.addWidget(self._copy(card, i18n.overview.template('discipline', stats.on_time, round(100 * stats.rate),
                                                stats.late, round(100 * (1 - stats.rate))), bold=True))
            layout.addWidget(NeoProgressBar(card, percentage=100 * stats.rate,
                                            fill_color=SUCCESS_GREEN, track_color=PRIMARY_YELLOW))
        else:
            layout.addWidget(self._copy(card, i18n.overview.text("Not enough data yet. No finished quests with deadlines.")))
        layout.addWidget(self._copy(card, i18n.overview.template('backlog', stats.overdue, stats.stale), bold=True))
        return card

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
        hdr.addWidget(NeoEyebrow(i18n.overview.text(title_txt), card))
        hdr.addStretch(1)

        switch_txt = "[QUEST LOG]" if self._timeline_mode == "achievements" else "[BADGES]"
        self._timeline_switch_link = _ClickableMonoLink(
            i18n.overview.text(switch_txt),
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

        hdr.addWidget(_ClickableMonoLink(i18n.overview.text("VIEW ALL ->"), _view_all, card, underlined=True))
        cl.addLayout(hdr)
        cl.addWidget(_InkRule(card))

        if self._timeline_mode == "achievements":
            if ach_summary.unlocked_badges:
                shown = ach_summary.unlocked_badges[:5]
                for idx, badge in enumerate(shown):
                    self._add_timeline_item(
                        card,
                        cl,
                        title=i18n.achievements.achievement_title(badge.definition.id),
                        completed_at=badge.unlocked_at or "",
                        xp_awarded=badge.xp_awarded,
                        description=i18n.achievements.achievement_description(badge.definition.id),
                        is_latest=(idx == 0),
                    )
            elif summary.recent_activity:
                hint = QLabel(
                    i18n.overview.text("No badges unlocked yet — showing latest quest completions:"),
                    card,
                )
                hint.setFont(QtFonts.mono_sm())
                ThemeManager.mute(hint)
                hint.setWordWrap(True)
                cl.addWidget(hint)
                for idx, item in enumerate(summary.recent_activity):
                    self._add_timeline_item(
                        card,
                        cl,
                        title=item.title,
                        completed_at=item.completed_at,
                        xp_awarded=item.xp_awarded,
                        description=i18n.overview.activity_description(item),
                        is_latest=(idx == 0),
                    )
            else:
                empty = QLabel(
                    i18n.overview.text("Unlock milestone badges or complete quests to populate your timeline."),
                    card,
                )
                empty.setFont(QtFonts.body_md())
                ThemeManager.mute(empty)
                empty.setWordWrap(True)
                cl.addWidget(empty)
        else:
            if not summary.recent_activity:
                empty = QLabel(
                    i18n.overview.text("No quests completed yet. Complete a quest to populate your timeline."),
                    card,
                )
                empty.setFont(QtFonts.body_md())
                ThemeManager.mute(empty)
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
                        description=i18n.overview.activity_description(item),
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
        meta = QLabel(right_meta, card)
        meta.setFont(QtFonts.mono_sm())
        hdr.addWidget(meta)
        layout.addLayout(hdr)
        layout.addWidget(_InkRule(card))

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
        t_lbl = QLabel(title, card)
        t_lbl.setTextFormat(Qt.TextFormat.PlainText)
        t_lbl.setFont(QtFonts.label_md())
        t_lbl.setWordWrap(True)
        top.addWidget(t_lbl, 1)

        pill = NeoBadge(
            f"{format_short_month_day(completed_at)} · {format_xp(xp_awarded, signed=True)}",
            card,
            variant="success",
            padx=7,
            pady=2,
        )
        top.addWidget(pill, 0, Qt.AlignmentFlag.AlignTop)
        content.addLayout(top)

        d_lbl = QLabel(description, card)
        d_lbl.setTextFormat(Qt.TextFormat.PlainText)
        d_lbl.setFont(QtFonts.body_sm())
        d_lbl.setWordWrap(True)
        content.addWidget(d_lbl)

        row.addLayout(content, 1)
        layout.addLayout(row)
