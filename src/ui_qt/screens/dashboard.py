"""Screen 01 — Dashboard (PySide6) matching Google Stitch `01-dashboard.html`."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Callable

from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.models import Quest
from src.ui_qt.components import (
    NeoBadge,
    NeoButton,
    NeoCard,
    NeoEyebrow,
    NeoPageHeader,
    NeoProgressBar,
    QuestCard,
)
from src.ui_qt.painting import draw_achievement_icon, paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import (
    format_deadline_caption,
    format_editorial_date,
    format_xp,
)
from src.ui_shared.layout import dashboard_layout_mode
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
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


class _BorderedRow(QWidget):
    """Flat 2px-bordered Neo-Brutalist list row preserving margins across QSS polish."""

    def __init__(
        self,
        bg: str,
        parent: QWidget | None = None,
        *,
        padx: int = 10,
        pady: int = 8,
        border_width: int = BORDER_WIDTH,
    ) -> None:
        super().__init__(parent)
        self._bg = bg
        self._bw = border_width
        self._margins = (
            border_width + padx,
            border_width + pady,
            border_width + padx,
            border_width + pady,
        )
        self.setContentsMargins(*self._margins)

    def event(self, ev: QEvent) -> bool:
        handled = super().event(ev)
        if ev.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange):
            self.setContentsMargins(*self._margins)
        return handled

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        paint_neo_box(painter, self.rect(), self._bg, shadow=0, border_width=self._bw)
        painter.end()


class _ClickableLabel(QLabel):
    def __init__(
        self,
        text: str,
        on_click: Callable[[], None],
        parent: QWidget | None = None,
        *,
        hover_yellow: bool = False,
        muted: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._on_click = on_click
        self._hover_yellow = hover_yellow
        self._hovered = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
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
        if self._hovered and self._hover_yellow:
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor(PRIMARY_YELLOW))
            painter.end()
        super().paintEvent(event)


class _SevenDayStrip(QWidget):
    """Single painted 7-day activity strip (7 cells, 0 child widgets)."""

    def __init__(
        self,
        days: list[tuple[str, bool, bool]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._days = days  # [(letter, done, is_today), ...]
        self.setFont(QtFonts.mono_sm())
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(200, 28)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        count = len(self._days)
        if count <= 0:
            return
        gap = 4
        cell_w = max(16, (self.width() - gap * (count - 1)) // count)
        painter = QPainter(self)
        painter.setFont(self.font())

        for idx, (letter, done, is_today) in enumerate(self._days):
            x = idx * (cell_w + gap)
            w = (self.width() - x) if idx == count - 1 else cell_w
            if done and is_today:
                bg, fg = INK, PRIMARY_YELLOW
            elif done:
                bg, fg = PRIMARY_YELLOW, ON_PRIMARY_YELLOW
            else:
                bg, fg = SECONDARY_BG, MUTED_INK
            inner = paint_neo_box(
                painter,
                QRect(x, 0, w, self.height()),
                bg,
                shadow=0,
                border_width=BORDER_WIDTH,
            )
            painter.setPen(QColor(fg))
            painter.drawText(inner, Qt.AlignmentFlag.AlignCenter, letter)

        painter.end()


class _MiniAchievementIcon(QWidget):
    def __init__(self, icon_kind: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._kind = icon_kind
        self.setFixedSize(36, 36)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        inner = paint_neo_box(painter, self.rect(), PRIMARY_YELLOW, shadow=0, border_width=BORDER_WIDTH)
        icon_rect = QRect(inner.x() + 2, inner.y() + 2, max(12, inner.width() - 4), max(12, inner.height() - 4))
        draw_achievement_icon(painter, icon_rect, self._kind, INK)
        painter.end()


class DashboardScreen(BaseScreen):
    """Main Dashboard displaying progress, rank, streaks, active/daily quests, and achievements."""

    SCREEN_KEY: str = "dashboard"

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self._layout_mode: tuple[int, int, int] = (3, 2, 2)
        self._feed_mode: str = "achievements"  # "achievements" | "activity"
        self.active_quest_cards: list[QuestCard] = []

    @property
    def feed_mode(self) -> str:
        return self._feed_mode

    def _on_viewport_resize(self, width: int) -> None:
        new_mode = dashboard_layout_mode(width)
        if new_mode != self._layout_mode:
            self._layout_mode = new_mode
            self.refresh(viewport_width=width)
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (
            dashboard_layout_mode(self.scroll.viewport_width()),
            self._feed_mode,
        )

    def on_show(self, **_context: object) -> None:
        self._layout_mode = dashboard_layout_mode(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    @staticmethod
    def _quest_urgency_sort_key(quest: Quest, today: date) -> tuple[int, str, str]:
        urg = quest.urgency_state(today)
        urg_rank = {"overdue": 0, "due_soon": 1, "scheduled": 2, "none": 3}.get(urg, 3)
        due_str = quest.deadline if quest.deadline else "9999-12-31"
        return (urg_rank, due_str, quest.created_at)

    def refresh(self, *, viewport_width: int | None = None) -> None:
        self.scroll.clear_content()
        self.active_quest_cards.clear()

        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(20)

        effective_width = (
            viewport_width if viewport_width is not None else self.scroll.viewport_width()
        )
        prog_cols, ws_cols, aq_cols = dashboard_layout_mode(effective_width)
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
        layout.addWidget(
            NeoPageHeader(
                eyebrow=f"MISSION BRIEFING · {format_editorial_date()}",
                title_prefix="READY FOR YOUR",
                accent_word="NEXT QUEST?",
                subtitle=(
                    f"Welcome back, {player.name}. Turn your goals into missions. "
                    "Turn your missions into progress."
                ),
                cta_text="+ CREATE NEW QUEST",
                cta_command=lambda: self.app.navigate(
                    "quest_form",
                    mode="create",
                    quest_type="Normal",
                    return_to="dashboard",
                ),
                parent=container,
            )
        )

        # ------------------------------------------------------------------
        # B & C. YOUR PROGRESS Section (Level, Streak, Total XP Cards)
        # ------------------------------------------------------------------
        prog_hdr = QHBoxLayout()
        prog_hdr.setContentsMargins(0, 0, 0, 0)
        prog_hdr.addWidget(NeoEyebrow("YOUR PROGRESS", container))
        prog_hdr.addStretch(1)
        telemetry_link = _ClickableLabel(
            "VIEW FULL TELEMETRY ->",
            lambda: (play_ui_sound("click"), self.app.navigate("statistics")),
            container,
            hover_yellow=True,
        )
        link_font = QtFonts.mono_sm()
        link_font.setUnderline(True)
        telemetry_link.setFont(link_font)
        telemetry_link.setContentsMargins(4, 2, 4, 2)
        prog_hdr.addWidget(telemetry_link)
        layout.addLayout(prog_hdr)

        cards_grid = QGridLayout()
        cards_grid.setContentsMargins(0, 0, 0, 4)
        cards_grid.setHorizontalSpacing(16)
        cards_grid.setVerticalSpacing(12)
        for col in range(prog_cols):
            cards_grid.setColumnStretch(col, 1)

        # Card 1: Current Level & XP Progress
        lvl_card = NeoCard(container, bg=CARD_BG, padding=18)
        ll = QVBoxLayout(lvl_card)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(6)

        lvl_top = QHBoxLayout()
        lvl_top.setContentsMargins(0, 0, 0, 2)
        lvl_eb = QLabel("CURRENT LEVEL", lvl_card)
        lvl_eb.setFont(QtFonts.label_eyebrow())
        lvl_top.addWidget(lvl_eb)
        lvl_top.addStretch(1)
        lvl_top.addWidget(NeoBadge(f"LVL {lp.current_level}", lvl_card, variant="yellow"))
        ll.addLayout(lvl_top)

        role_lbl = QLabel((player.role_title or "OPERATOR").upper(), lvl_card)
        role_lbl.setFont(QtFonts.headline_md())
        role_lbl.setWordWrap(True)
        ll.addWidget(role_lbl)

        next_lbl = QLabel(f"{lp.xp_to_next_level} XP TO LEVEL {lp.current_level + 1}", lvl_card)
        next_lbl.setFont(QtFonts.mono_sm())
        next_lbl.setProperty("role", "muted")
        ll.addWidget(next_lbl)

        ll.addStretch(1)

        bar_meta = QHBoxLayout()
        bar_meta.setContentsMargins(0, 4, 0, 0)
        bm_left = QLabel(f"{lp.total_xp:,} / {lp.next_level_xp:,} XP", lvl_card)
        bm_left.setFont(QtFonts.mono_sm())
        bm_right = QLabel(f"{int(round(lp.progress_percentage))}%", lvl_card)
        bm_right.setFont(QtFonts.mono_sm())
        bar_meta.addWidget(bm_left)
        bar_meta.addStretch(1)
        bar_meta.addWidget(bm_right)
        ll.addLayout(bar_meta)
        ll.addWidget(NeoProgressBar(lvl_card, percentage=lp.progress_percentage, height=13))
        cards_grid.addWidget(lvl_card, 0, 0)

        # Card 2: Daily Streak + Last 7 Days Strip
        streak_card = NeoCard(container, bg=CARD_BG, padding=18)
        sl = QVBoxLayout(streak_card)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(6)

        st_top = QHBoxLayout()
        st_top.setContentsMargins(0, 0, 0, 2)
        st_eb = QLabel("DAILY STREAK", streak_card)
        st_eb.setFont(QtFonts.label_eyebrow())
        st_top.addWidget(st_eb)
        st_top.addStretch(1)
        if st.completed_today:
            st_badge_txt, st_badge_var = "ACTIVE TODAY", "success"
        elif st.is_active:
            st_badge_txt, st_badge_var = "ACTIVE", "yellow"
        else:
            st_badge_txt, st_badge_var = "INACTIVE", "neutral"
        st_top.addWidget(NeoBadge(st_badge_txt, streak_card, variant=st_badge_var))
        sl.addLayout(st_top)

        st_mid = QHBoxLayout()
        st_mid.setContentsMargins(0, 0, 0, 0)
        day_word = "DAY" if st.current_streak == 1 else "DAYS"
        st_val = QLabel(f"{st.current_streak} {day_word}", streak_card)
        st_val.setFont(QtFonts.mono_lg())
        st_best = QLabel(f"BEST: {st.longest_streak}D", streak_card)
        st_best.setFont(QtFonts.mono_sm())
        st_best.setProperty("role", "muted")
        st_mid.addWidget(st_val)
        st_mid.addStretch(1)
        st_mid.addWidget(st_best, 0, Qt.AlignmentFlag.AlignBottom)
        sl.addLayout(st_mid)

        sl.addStretch(1)
        days_lbl = QLabel("LAST 7 DAYS", streak_card)
        days_lbl.setFont(QtFonts.mono_sm())
        days_lbl.setProperty("role", "muted")
        sl.addWidget(days_lbl)

        days_data: list[tuple[str, bool, bool]] = []
        for offset in range(6, -1, -1):
            d = today_date - timedelta(days=offset)
            days_data.append((d.strftime("%a")[0].upper(), d in completion_dates_set, d == today_date))
        sl.addWidget(_SevenDayStrip(days_data, streak_card))
        cards_grid.addWidget(streak_card, 0 if prog_cols == 3 else 1, 1 if prog_cols == 3 else 0)

        # Card 3: Total XP Earned
        tot_card = NeoCard(container, bg=CARD_BG, padding=18)
        tl = QVBoxLayout(tot_card)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(6)

        tot_top = QHBoxLayout()
        tot_top.setContentsMargins(0, 0, 0, 2)
        tot_eb = QLabel("TOTAL XP EARNED", tot_card)
        tot_eb.setFont(QtFonts.label_eyebrow())
        tot_top.addWidget(tot_eb)
        tot_top.addStretch(1)
        tot_top.addWidget(NeoBadge(f"+{summary.xp_last_7_days:,} WK", tot_card, variant="blue"))
        tl.addLayout(tot_top)

        tot_val = QLabel(format_xp(lp.total_xp), tot_card)
        tot_val.setFont(QtFonts.mono_lg())
        tl.addWidget(tot_val)

        tot_sub = QLabel(
            f"{summary.total_completions} quests completed · {int(round(summary.completion_rate))}% rate",
            tot_card,
        )
        tot_sub.setFont(QtFonts.body_sm())
        tot_sub.setProperty("role", "muted")
        tl.addWidget(tot_sub)

        tl.addStretch(1)
        tl.addWidget(_InkRule(tot_card))

        tot_foot = QHBoxLayout()
        tot_foot.setContentsMargins(0, 2, 0, 0)
        mission_xp = lp.normal_quest_xp + lp.daily_quest_xp + lp.active_subtask_xp
        tf_left = QLabel(f"MISSIONS: {mission_xp:,} XP", tot_card)
        tf_left.setFont(QtFonts.mono_sm())
        tf_right = QLabel(f"BADGES: +{lp.achievement_xp:,} XP", tot_card)
        tf_right.setFont(QtFonts.mono_sm())
        tot_foot.addWidget(tf_left)
        tot_foot.addStretch(1)
        tot_foot.addWidget(tf_right)
        tl.addLayout(tot_foot)
        cards_grid.addWidget(tot_card, 0 if prog_cols == 3 else 2, 2 if prog_cols == 3 else 0)

        layout.addLayout(cards_grid)

        # ------------------------------------------------------------------
        # D, E, F. Workspace Grid: Active Quests (Left) + Daily & Achievements (Right)
        # ------------------------------------------------------------------
        ws_grid = QGridLayout()
        ws_grid.setContentsMargins(0, 0, 0, 0)
        ws_grid.setHorizontalSpacing(22)
        ws_grid.setVerticalSpacing(20)
        if ws_cols == 2:
            ws_grid.setColumnStretch(0, 3)
            ws_grid.setColumnStretch(1, 2)
        else:
            ws_grid.setColumnStretch(0, 1)

        # Left Column: Active Normal Quests
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(12)

        aq_hdr = QHBoxLayout()
        aq_hdr.setContentsMargins(0, 0, 0, 0)
        aq_hdr.addWidget(NeoEyebrow(f"ACTIVE QUESTS ({len(active_quests)})", container))
        aq_hdr.addStretch(1)
        all_q_link = _ClickableLabel(
            "ALL QUESTS ->",
            lambda: (play_ui_sound("click"), self.app.navigate("quests", tab="all")),
            container,
            hover_yellow=True,
        )
        all_q_link.setFont(link_font)
        all_q_link.setContentsMargins(4, 2, 4, 2)
        aq_hdr.addWidget(all_q_link)
        left_col.addLayout(aq_hdr)

        if not active_quests:
            empty_aq = NeoCard(container, bg=CARD_BG, padding=24)
            el = QVBoxLayout(empty_aq)
            el.setContentsMargins(0, 0, 0, 0)
            el.setSpacing(8)
            et = QLabel("NO ACTIVE NORMAL QUESTS YET", empty_aq)
            et.setFont(QtFonts.headline_sm())
            el.addWidget(et)
            ed = QLabel(
                "Every great achievement starts with a single quest. "
                "Create your first normal quest and claim your XP reward.",
                empty_aq,
            )
            ed.setFont(QtFonts.body_md())
            ed.setProperty("role", "muted")
            ed.setWordWrap(True)
            el.addWidget(ed)
            el.addSpacing(4)
            el.addWidget(
                NeoButton(
                    "+ CREATE FIRST QUEST",
                    empty_aq,
                    command=lambda: self.app.navigate(
                        "quest_form", mode="create", quest_type="Normal", return_to="dashboard"
                    ),
                    variant="primary",
                ),
                0,
                Qt.AlignmentFlag.AlignLeft,
            )
            left_col.addWidget(empty_aq)
        else:
            eff_aq_cols = 1 if len(active_quests) == 1 else aq_cols
            aq_grid = QGridLayout()
            aq_grid.setContentsMargins(0, 0, 0, 0)
            aq_grid.setHorizontalSpacing(12)
            aq_grid.setVerticalSpacing(12)
            for c_i in range(eff_aq_cols):
                aq_grid.setColumnStretch(c_i, 1)

            for idx, quest in enumerate(active_quests[:4]):
                qid = quest.id
                r_i, c_i = divmod(idx, eff_aq_cols)
                due_caption, urgency = format_deadline_caption(quest.deadline, today_date)
                is_urgent = urgency in ("overdue", "due_soon")
                if urgency == "overdue":
                    st_lbl, st_var = "OVERDUE", "error_solid"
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
                    container,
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
                    on_open=lambda q_id=qid: self.app.navigate(
                        "quest_details",
                        quest_type="Normal",
                        quest_id=q_id,
                        return_to="dashboard",
                    ),
                    actions=[
                        ("COMPLETE", "success", lambda q_id=qid: self._complete_normal(q_id), True),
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
                )
                self.active_quest_cards.append(card)
                aq_grid.addWidget(card, r_i, c_i)
            left_col.addLayout(aq_grid)

            if len(active_quests) > 4:
                left_col.addWidget(
                    NeoButton(
                        f"VIEW ALL {len(active_quests)} ACTIVE QUESTS ->",
                        container,
                        command=lambda: self.app.navigate("quests", tab="all"),
                        variant="secondary",
                    ),
                    0,
                    Qt.AlignmentFlag.AlignLeft,
                )

        left_col.addStretch(1)
        ws_grid.addLayout(left_col, 0, 0)

        # Right Column: Daily Quests + Recent Achievements/Activity
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(18)

        # E. Daily Progress Card
        daily_card = NeoCard(container, bg=CARD_BG, padding=18)
        dl = QVBoxLayout(daily_card)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(10)

        total_daily = summary.active_daily_quests_count
        done_daily = summary.active_daily_completed_today
        daily_pct = (done_daily / total_daily * 100.0) if total_daily > 0 else 0.0

        dq_hdr = QHBoxLayout()
        dq_hdr.setContentsMargins(0, 0, 0, 0)
        dq_hdr.addWidget(NeoEyebrow("DAILY PROGRESS", daily_card))
        dq_hdr.addStretch(1)
        dq_hdr.addWidget(
            NeoBadge(
                f"{done_daily} / {total_daily} DONE",
                daily_card,
                variant="success" if (total_daily > 0 and done_daily == total_daily) else "yellow",
            )
        )
        dl.addLayout(dq_hdr)
        dl.addWidget(_InkRule(daily_card))
        dl.addWidget(
            NeoProgressBar(
                daily_card,
                percentage=daily_pct,
                height=12,
                fill_color=(
                    SUCCESS_GREEN if (total_daily > 0 and done_daily == total_daily) else PRIMARY_YELLOW
                ),
            )
        )

        if not active_daily_quests:
            dq_empty = QLabel(
                "No active daily quests yet. Add a recurring daily quest to build consistent habits.",
                daily_card,
            )
            dq_empty.setFont(QtFonts.body_sm())
            dq_empty.setProperty("role", "muted")
            dq_empty.setWordWrap(True)
            dl.addWidget(dq_empty)
            dl.addWidget(
                NeoButton(
                    "+ ADD DAILY QUEST",
                    daily_card,
                    command=lambda: self.app.navigate(
                        "quest_form", mode="create", quest_type="Daily", return_to="dashboard"
                    ),
                    variant="primary",
                    padx=12,
                    pady=5,
                ),
                0,
                Qt.AlignmentFlag.AlignLeft,
            )
        else:
            for dq in active_daily_quests[:6]:
                dq_id = dq.id
                is_done = dq_id in completed_daily_ids
                row = _BorderedRow(SUCCESS_BG if is_done else CARD_BG, daily_card, padx=10, pady=8)
                rl = QHBoxLayout(row)
                rl.setContentsMargins(0, 0, 0, 0)
                rl.setSpacing(8)

                t_lbl = _ClickableLabel(
                    dq.title,
                    lambda d_id=dq_id: (
                        play_ui_sound("click"),
                        self.app.navigate(
                            "quest_details",
                            quest_type="Daily",
                            quest_id=d_id,
                            return_to="dashboard",
                        ),
                    ),
                    row,
                )
                t_lbl.setFont(QtFonts.body_sm_strike() if is_done else QtFonts.label_md())
                t_lbl.setWordWrap(True)
                rl.addWidget(t_lbl, 1)

                if is_done:
                    rl.addWidget(NeoBadge(f"DONE · +{dq.xp_reward} XP", row, variant="white"))
                else:
                    rl.addWidget(
                        NeoButton(
                            f"COMPLETE +{dq.xp_reward}",
                            row,
                            command=lambda d_id=dq_id: self._complete_daily(d_id),
                            variant="primary",
                            shadow_offset=4,
                            padx=8,
                            pady=3,
                        )
                    )
                dl.addWidget(row)

            dl.addWidget(
                NeoButton(
                    "MANAGE DAILY QUESTS ->",
                    daily_card,
                    command=lambda: self.app.navigate("quests", tab="daily"),
                    variant="secondary",
                    padx=10,
                    pady=4,
                ),
                0,
                Qt.AlignmentFlag.AlignRight,
            )

        right_col.addWidget(daily_card)

        # F. Recent Achievements / Activity Card
        ach_card = NeoCard(container, bg=CARD_BG, padding=18)
        al = QVBoxLayout(ach_card)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(10)

        ach_hdr = QHBoxLayout()
        ach_hdr.setContentsMargins(0, 0, 0, 0)
        hdr_title = "RECENT ACHIEVEMENTS" if self._feed_mode == "achievements" else "RECENT ACTIVITY"
        ach_hdr.addWidget(NeoEyebrow(hdr_title, ach_card))
        ach_hdr.addStretch(1)

        toggle_txt = "[ACTIVITY]" if self._feed_mode == "achievements" else "[BADGES]"
        toggle_lbl = _ClickableLabel(toggle_txt, self._toggle_feed_mode, ach_card, muted=True)
        toggle_lbl.setFont(QtFonts.mono_sm())
        toggle_lbl.setContentsMargins(3, 0, 6, 0)
        ach_hdr.addWidget(toggle_lbl)

        target_screen = "achievements" if self._feed_mode == "achievements" else "statistics"
        all_lbl = _ClickableLabel(
            "ALL ->",
            lambda scr=target_screen: (play_ui_sound("click"), self.app.navigate(scr)),
            ach_card,
            hover_yellow=True,
        )
        all_lbl.setFont(link_font)
        all_lbl.setContentsMargins(3, 1, 3, 1)
        ach_hdr.addWidget(all_lbl)
        al.addLayout(ach_hdr)
        al.addWidget(_InkRule(ach_card))

        if self._feed_mode == "achievements":
            if ach_summary.unlocked_badges:
                for badge in ach_summary.unlocked_badges[:4]:
                    defn = badge.definition
                    b_row = _BorderedRow(CARD_BG, ach_card, padx=10, pady=8)
                    bl = QHBoxLayout(b_row)
                    bl.setContentsMargins(0, 0, 0, 0)
                    bl.setSpacing(8)
                    bl.addWidget(_MiniAchievementIcon(defn.icon_kind, b_row))

                    info = QVBoxLayout()
                    info.setContentsMargins(0, 0, 0, 0)
                    info.setSpacing(1)
                    bt = QLabel(defn.title, b_row)
                    bt.setFont(QtFonts.label_md())
                    bd = QLabel(format_editorial_date(badge.unlocked_at), b_row)
                    bd.setFont(QtFonts.mono_sm())
                    bd.setProperty("role", "muted")
                    info.addWidget(bt)
                    info.addWidget(bd)
                    bl.addLayout(info, 1)

                    bl.addWidget(NeoBadge(format_xp(badge.xp_awarded, signed=True), b_row, variant="yellow"))
                    al.addWidget(b_row)
            else:
                next_lbl = QLabel("NEXT MILESTONE TARGETS", ach_card)
                next_lbl.setFont(QtFonts.mono_sm())
                next_lbl.setProperty("role", "muted")
                al.addWidget(next_lbl)
                for target in ach_summary.locked_targets[:3]:
                    defn = target.definition
                    t_row = _BorderedRow(SECONDARY_BG, ach_card, padx=10, pady=7, border_width=1)
                    tl_row = QVBoxLayout(t_row)
                    tl_row.setContentsMargins(0, 0, 0, 0)
                    tl_row.setSpacing(4)
                    top_t = QHBoxLayout()
                    top_t.setContentsMargins(0, 0, 0, 0)
                    tt = QLabel(defn.title, t_row)
                    tt.setFont(QtFonts.label_md())
                    tv = QLabel(f"{target.current_value}/{target.target_value} {defn.unit_label}", t_row)
                    tv.setFont(QtFonts.mono_sm())
                    tv.setProperty("role", "muted")
                    top_t.addWidget(tt)
                    top_t.addStretch(1)
                    top_t.addWidget(tv)
                    tl_row.addLayout(top_t)
                    tl_row.addWidget(
                        NeoProgressBar(
                            t_row,
                            percentage=target.progress_percentage,
                            height=8,
                            fill_color=PRIMARY_YELLOW,
                            track_color=CARD_BG,
                        )
                    )
                    al.addWidget(t_row)
        else:
            if not summary.recent_activity:
                empty_act = QLabel("No quests have been completed yet.", ach_card)
                empty_act.setFont(QtFonts.body_sm())
                empty_act.setProperty("role", "muted")
                al.addWidget(empty_act)
            else:
                for item in summary.recent_activity:
                    item_row = _BorderedRow(CARD_BG, ach_card, padx=10, pady=7, border_width=1)
                    il = QHBoxLayout(item_row)
                    il.setContentsMargins(0, 0, 0, 0)
                    il.setSpacing(8)
                    info = QVBoxLayout()
                    info.setContentsMargins(0, 0, 0, 0)
                    info.setSpacing(1)
                    it = QLabel(item.title, item_row)
                    it.setFont(QtFonts.label_md())
                    it.setWordWrap(True)
                    im = QLabel(
                        f"{item.quest_type.upper()} · {format_editorial_date(item.completed_at)}",
                        item_row,
                    )
                    im.setFont(QtFonts.mono_sm())
                    im.setProperty("role", "muted")
                    info.addWidget(it)
                    info.addWidget(im)
                    il.addLayout(info, 1)
                    il.addWidget(NeoBadge(format_xp(item.xp_awarded, signed=True), item_row, variant="success"))
                    al.addWidget(item_row)

        right_col.addWidget(ach_card)
        right_col.addStretch(1)

        if ws_cols == 2:
            ws_grid.addLayout(right_col, 0, 1)
        else:
            ws_grid.addLayout(right_col, 1, 0)
        layout.addLayout(ws_grid)
        layout.addStretch(1)

        self.app.mark_screen_clean(self.SCREEN_KEY)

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
