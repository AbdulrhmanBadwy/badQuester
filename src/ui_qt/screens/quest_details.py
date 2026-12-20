"""Screen 04 — Quest Details (PySide6) matching Google Stitch `04-quest-details.html`."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Callable

from src.ui_qt.theme.manager import ThemeManager
from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.models import Quest, QuestHistoryRecord, Subtask
from src.services import QuestServiceError
from src.ui_qt.components import (
    NeoBadge,
    NeoButton,
    NeoCard,
    NeoCheckBox,
    NeoEyebrow,
    NeoFlowLayout,
    NeoPageHeader,
    NeoProgressBar,
)
from src.ui_qt.components.quest_card import QuestTitle
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import (
    difficulty_badge_variant,
    format_deadline_caption,
    format_editorial_date,
    format_xp,
)
from src.ui_shared.layout import is_compact_detail_layout
from src.ui_shared import i18n
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CREAM_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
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
        painter.fillRect(self.rect(), QColor(ThemePalette.colors().border))
        painter.end()


class _CompletionMark(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(48, 48)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        paint_neo_box(painter, self.rect(), SUCCESS_GREEN, shadow=0)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(ThemePalette.colors().on_blue), 4))
        painter.drawLine(13, 24, 21, 32)
        painter.drawLine(21, 32, 35, 16)
        painter.end()


class _SubtaskRow(QWidget):
    """Clickable 2px-bordered subtask checklist row preserving padding across QSS polish."""

    def __init__(
        self,
        subtask: Subtask,
        *,
        editable: bool,
        on_toggle: Callable[[], None] | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.subtask_id = subtask.id
        self._bg = SUCCESS_BG if subtask.is_completed else CARD_BG
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, editable and not subtask.is_completed)
        self._editable = editable
        self._on_toggle = on_toggle
        self._margins = (
            BORDER_WIDTH + 12,
            BORDER_WIDTH + 10,
            BORDER_WIDTH + 12,
            BORDER_WIDTH + 10,
        )
        self.setContentsMargins(*self._margins)
        if editable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

        row_l = QHBoxLayout(self)
        row_l.setContentsMargins(0, 0, 0, 0)
        row_l.setSpacing(10)

        self.checkbox = NeoCheckBox(
            self,
            checked=subtask.is_completed,
            on_toggle=(lambda _v: on_toggle()) if (editable and on_toggle is not None) else None,
            enabled=editable,
        )
        self.checkbox.setAccessibleName(subtask.title)
        row_l.addWidget(self.checkbox)

        self.title_label = QuestTitle(subtask.title, self)
        self.title_label.setFont(
            QtFonts.body_sm_strike() if subtask.is_completed else QtFonts.content("label_md")
        )
        self.title_label.setWordWrap(True)
        row_l.addWidget(self.title_label, 1)

        row_l.addWidget(
            NeoBadge(
                i18n.quests.template("xp", subtask.xp_share),
                self,
                variant="white" if subtask.is_completed else "yellow",
            )
        )
        row_l.addWidget(
            NeoBadge(
                i18n.quests.text("DONE" if subtask.is_completed else "PENDING"),
                self,
                variant="white" if subtask.is_completed else "neutral",
            )
        )

    def event(self, ev: QEvent) -> bool:
        handled = super().event(ev)
        if ev.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange):
            self.setContentsMargins(*self._margins)
        return handled

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self._editable
            and self._on_toggle is not None
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self._on_toggle()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        hover = self._editable and self._bg == CARD_BG and self.underMouse()
        paint_neo_box(painter, self.rect(), CREAM_BG if hover else self._bg, shadow=0, border_width=BORDER_WIDTH)
        painter.end()


class QuestDetailsScreen(BaseScreen):
    """Displays full dossier, interactive subtasks checklist, timeline, and mission actions."""

    SCREEN_KEY: str = "quest_details"

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self.quest_type: str = "Normal"  # "Normal" | "Daily" | "History"
        self.quest_id: str | None = None
        self.return_to: str = "quests"
        self._celebration_xp: int | None = None
        self._compact_meta: bool = False
        self.subtask_rows: list[_SubtaskRow] = []
        self.rendered_view: str = "missing"  # "normal" | "history" | "daily" | "missing"

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = is_compact_detail_layout(width)
        if new_compact != self._compact_meta:
            self._compact_meta = new_compact
            self.refresh(viewport_width=width)
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def _resolve_context(self, context: dict[str, object]) -> tuple[str, str | None, str]:
        q_type = self.quest_type
        if "quest_type" in context:
            raw_t = str(context["quest_type"]).lower()
            if raw_t == "daily":
                q_type = "Daily"
            elif raw_t == "history":
                q_type = "History"
            else:
                q_type = "Normal"

        q_id = self.quest_id
        if "quest_id" in context:
            raw_id = context["quest_id"]
            q_id = str(raw_id) if isinstance(raw_id, str) and raw_id else None

        ret = self.return_to
        if "return_to" in context:
            raw_ret = context["return_to"]
            if isinstance(raw_ret, str) and raw_ret in self.app.SCREEN_NAMES:
                ret = raw_ret
        return q_type, q_id, ret

    def cache_key(self, **context: object) -> tuple[object, ...] | None:
        if self._celebration_xp is not None:
            return None
        q_type, q_id, ret = self._resolve_context(context)
        return (q_type, q_id, ret, is_compact_detail_layout(self.scroll.viewport_width()))

    def on_show(self, **context: object) -> None:
        self._celebration_xp = None
        q_type, q_id, ret = self._resolve_context(context)
        self.quest_type = q_type
        self.quest_id = q_id
        self.return_to = ret
        self._compact_meta = is_compact_detail_layout(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self, *, viewport_width: int | None = None) -> None:
        self.scroll.clear_content()
        self.subtask_rows.clear()

        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(18)

        effective_width = (
            viewport_width if viewport_width is not None else self.scroll.viewport_width()
        )
        self._compact_meta = is_compact_detail_layout(effective_width)

        back_label = (
            i18n.quests.template("back", i18n.core.label(self.return_to))
            if self.return_to in ("dashboard", "timeline", "statistics")
            else i18n.quests.text("<- BACK TO QUEST MANAGEMENT")
        )
        layout.addWidget(
            NeoButton(
                back_label,
                container,
                command=self._go_back,
                variant="secondary",
                padx=12,
                pady=5,
            ),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        if self.quest_id is None:
            self._render_missing_selection(container, layout)
            layout.addStretch(1)
            self.app.mark_screen_clean(self.SCREEN_KEY)
            return

        try:
            if self.quest_type == "Daily":
                self._render_daily_details(container, layout, self.quest_id)
            elif self.quest_type == "History":
                rec = self.app.quest_service.get_history_record(self.quest_id)
                self._render_history_details(container, layout, rec)
            else:
                try:
                    quest = self.app.quest_service.get_quest(self.quest_id)
                    self._render_normal_details(container, layout, quest)
                except QuestServiceError:
                    rec = self.app.quest_service.get_history_record(self.quest_id)
                    self._render_history_details(container, layout, rec)
        except QuestServiceError:
            self._render_missing_selection(container, layout)

        layout.addStretch(1)
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _render_missing_selection(self, container: QWidget, layout: QVBoxLayout) -> None:
        self.rendered_view = "missing"
        layout.addWidget(
            NeoPageHeader(
                eyebrow=i18n.quests.text("MISSION DOSSIER"),
                title_prefix=i18n.quests.text("DETAILS"),
                accent_word=i18n.quests.text("QUEST"),
                subtitle=i18n.quests.text("Select an active normal quest or daily quest from Quest Management to inspect it."),
                parent=container,
            )
        )
        card = NeoCard(container, bg=CARD_BG, padding=24)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(8)
        t = QLabel(i18n.quests.text("NO ACTIVE QUEST SELECTED"), card)
        t.setFont(QtFonts.content("headline_sm"))
        cl.addWidget(t)
        d = QLabel(
            i18n.quests.text("Choose any quest card on the Dashboard or Quest Management screen to inspect its full details."),
            card,
        )
        d.setFont(QtFonts.body_md())
        ThemeManager.mute(d)
        d.setWordWrap(True)
        cl.addWidget(d)
        cl.addSpacing(4)
        cl.addWidget(
            NeoButton(
                i18n.quests.text("OPEN QUEST MANAGEMENT ->"),
                card,
                command=lambda: self.app.navigate("quests"),
                variant="primary",
            ),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )
        layout.addWidget(card)

    # ------------------------------------------------------------------
    # Active / Archived Normal Quest Details
    # ------------------------------------------------------------------

    def _render_normal_details(
        self,
        container: QWidget,
        layout: QVBoxLayout,
        quest: Quest,
    ) -> None:
        self.rendered_view = "normal"
        today_date = date.today()
        due_caption, urgency = format_deadline_caption(quest.deadline, today_date)

        if quest.is_archived:
            st_lbl, st_var = "ARCHIVED", "neutral"
        elif urgency == "overdue":
            st_lbl, st_var = "OVERDUE", "error_solid"
        elif urgency == "due_soon":
            st_lbl, st_var = "DUE SOON", "yellow"
        else:
            st_lbl, st_var = "ACTIVE", "blue"

        # 1. Dossier Main Card
        dossier = NeoCard(container, bg=CARD_BG, padding=24)
        dl = QVBoxLayout(dossier)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(12)

        badges_row = NeoFlowLayout(h_spacing=8, v_spacing=6, margins=(0, 0, 0, 2))
        badges_row.addWidget(
            NeoBadge(
                i18n.quests.template("difficulty", i18n.core.label(quest.difficulty)),
                dossier,
                variant=difficulty_badge_variant(quest.difficulty),
            )
        )
        badges_row.addWidget(NeoBadge(i18n.core.label(quest.category), dossier, variant="neutral"))
        badges_row.addWidget(NeoBadge(i18n.quests.text("NORMAL QUEST"), dossier, variant="white"))
        badges_row.addWidget(NeoBadge(i18n.quests.text(st_lbl), dossier, variant=st_var))
        reward = NeoBadge(
            i18n.quests.template("reward", format_xp(quest.xp_reward, signed=True)),
            dossier, variant="yellow", padx=10, pady=4,
        )
        reward.setFont(QtFonts.mono_md())
        top = QHBoxLayout()
        top.addLayout(badges_row, 1)
        top.addWidget(reward, 0, Qt.AlignmentFlag.AlignTop)
        dl.addLayout(top)

        title_lbl = QuestTitle(quest.title, dossier)
        title_lbl.setFont(QtFonts.content("display_lg"))
        title_lbl.setWordWrap(True)
        dl.addWidget(title_lbl)

        has_desc = bool(quest.description and quest.description.strip())
        desc_lbl = QLabel(
            quest.description if has_desc else i18n.quests.text("No description provided for this quest."),
            dossier,
        )
        desc_lbl.setFont(QtFonts.body_lg())
        if not has_desc:
            ThemeManager.mute(desc_lbl)
        desc_lbl.setWordWrap(True)
        dl.addWidget(desc_lbl)

        deadline_display = format_editorial_date(quest.deadline) if quest.deadline else i18n.quests.text("NO DEADLINE")
        subtask_display = (
            i18n.quests.template("done_count", quest.completed_subtasks_count, quest.total_subtasks_count)
            if quest.subtasks
            else i18n.quests.text("SINGLE STEP")
        )
        self._add_metadata_grid(
            dossier,
            dl,
            items=[
                ("CREATED", format_editorial_date(quest.created_at)),
                ("DEADLINE", deadline_display),
                ("PROGRESS", i18n.quests.template("percent", int(round(quest.progress_percentage)))),
                ("SUBTASKS", subtask_display),
            ],
            compact=self._compact_meta,
        )

        # Optional Timeline & Urgency Countdown Bar
        if quest.deadline is not None:
            elapsed = quest.timeline_elapsed_percentage(today_date) or 0.0
            is_urg = urgency in ("overdue", "due_soon")
            # Two full English dates can exceed the compact viewport on Windows.
            tl_hdr = QVBoxLayout() if self._compact_meta else QHBoxLayout()
            tl_hdr.setContentsMargins(0, 4, 0, 0)
            start_lbl = (
                i18n.quests.template("start", format_editorial_date(quest.start_date))
                if quest.start_date
                else i18n.quests.template("created", format_editorial_date(quest.created_at))
            )
            tl_left = QLabel(i18n.quests.template("timeline", start_lbl), dossier)
            tl_left.setFont(QtFonts.content("mono_sm"))
            tl_left.setWordWrap(True)
            ThemeManager.mute(tl_left)
            tl_right = QLabel(due_caption, dossier)
            tl_right.setFont(QtFonts.content("mono_sm"))
            tl_right.setWordWrap(True)
            if is_urg:
                ThemeStyle(tl_right, lambda c: f"color: {c.red}; background: transparent;")
            tl_hdr.addWidget(tl_left)
            if not self._compact_meta:
                tl_hdr.addStretch(1)
            tl_hdr.addWidget(tl_right)
            dl.addLayout(tl_hdr)
            dl.addWidget(
                NeoProgressBar(
                    dossier,
                    percentage=elapsed,
                    height=10,
                    fill_color=ERROR_RED if is_urg else PRIMARY_YELLOW,
                    track_color=SECONDARY_BG,
                )
            )

        layout.addWidget(dossier)

        # 2. Interactive Subtasks Checklist Card
        if quest.subtasks:
            self._add_subtasks_card(
                container,
                layout,
                subtasks=quest.subtasks,
                quest_id=quest.id,
                editable=not quest.is_archived,
            )

        # 3. Mission Actions Card
        actions_card = NeoCard(container, bg=CARD_BG, padding=20)
        al = QVBoxLayout(actions_card)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(12)
        al.addWidget(NeoEyebrow(i18n.quests.text("MISSION ACTIONS"), actions_card), 0, Qt.AlignmentFlag.AlignLeading)
        al.addWidget(_InkRule(actions_card))

        lp = self.app.xp_service.get_level_progress()
        rem_xp = quest.remaining_xp
        transition = self.app.xp_service.calculate_level_transition(lp.total_xp, rem_xp)
        if quest.subtasks and quest.earned_subtask_xp > 0:
            projection = i18n.quests.template("projection_split", quest.earned_subtask_xp, rem_xp,
                                     format_xp(transition.new_total_xp), transition.new_level)
        else:
            projection = i18n.quests.template("projection", quest.xp_reward,
                                     format_xp(transition.new_total_xp), transition.new_level)
        proj_lbl = QLabel(projection, actions_card)
        proj_lbl.setFont(QtFonts.body_md())
        ThemeManager.mute(proj_lbl)
        proj_lbl.setWordWrap(True)
        al.addWidget(proj_lbl)

        if self._compact_meta:
            btn_row: QHBoxLayout | NeoFlowLayout = NeoFlowLayout(
                h_spacing=8, v_spacing=8, margins=(0, 2, 0, 0)
            )
        else:
            btn_row = QHBoxLayout()
            btn_row.setContentsMargins(0, 2, 0, 0)
            btn_row.setSpacing(10)

        if quest.is_archived:
            btn_row.addWidget(
                NeoButton(
                    i18n.quests.text("RESTORE QUEST ->"),
                    actions_card,
                    command=lambda: self._unarchive_item(quest.id),
                    click_sound=None,
                    variant="primary",
                    padx=18,
                    pady=9,
                )
            )
        else:
            btn_row.addWidget(
                NeoButton(
                    i18n.quests.text("COMPLETE QUEST ->"),
                    actions_card,
                    command=lambda: self._complete_normal(quest.id),
                    click_sound=None,
                    variant="primary",
                    shadow_offset=4,
                    padx=18,
                    pady=9,
                )
            )
            btn_row.addWidget(
                NeoButton(
                    i18n.quests.text("EDIT QUEST"),
                    actions_card,
                    command=lambda: self.app.navigate(
                        "quest_form",
                        mode="edit",
                        quest_type="Normal",
                        quest_id=quest.id,
                        return_to="quest_details", details_origin=self.return_to,
                    ),
                    variant="secondary",
                    padx=14,
                    pady=9,
                )
            )
            btn_row.addWidget(
                NeoButton(
                    i18n.quests.text("ARCHIVE"),
                    actions_card,
                    command=lambda: self._archive_item(quest.id),
                    click_sound=None,
                    variant="secondary",
                    padx=14,
                    pady=9,
                )
            )

        if isinstance(btn_row, QHBoxLayout):
            btn_row.addStretch(1)
        btn_row.addWidget(
            NeoButton(
                i18n.quests.text("DELETE QUEST"),
                actions_card,
                command=lambda: self._delete_normal(quest.id, quest.title),
                click_sound=None,
                variant="destructive",
                padx=14,
                pady=9,
            )
        )
        al.addLayout(btn_row)
        layout.addWidget(actions_card)

    # ------------------------------------------------------------------
    # Completed Normal Quest Snapshot + Stitch Celebration Banner
    # ------------------------------------------------------------------

    def _render_history_details(
        self,
        container: QWidget,
        layout: QVBoxLayout,
        rec: QuestHistoryRecord,
    ) -> None:
        self.rendered_view = "history"
        lp = self.app.xp_service.get_level_progress()

        banner = NeoCard(container, bg=SUCCESS_BG, padding=20)
        bl = QVBoxLayout(banner)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(6)

        b_top = QHBoxLayout()
        b_top.setContentsMargins(0, 0, 0, 0)
        b_top.addWidget(_CompletionMark(banner))
        b_top.addWidget(NeoEyebrow(i18n.quests.text("MISSION ACCOMPLISHED"), banner, square_color=SUCCESS_GREEN))
        b_top.addStretch(1)
        b_top.addWidget(NeoBadge(i18n.quests.template("total", format_xp(lp.total_xp)), banner, variant="white"))
        bl.addLayout(b_top)

        awarded = self._celebration_xp if self._celebration_xp is not None else rec.xp_awarded
        b_head = QLabel(i18n.quests.template("awarded", awarded), banner)
        b_head.setFont(QtFonts.headline_lg())
        b_head.setWordWrap(True)
        bl.addWidget(b_head)
        layout.addWidget(banner)

        dossier = NeoCard(container, bg=CARD_BG, padding=24)
        dl = QVBoxLayout(dossier)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(12)

        badges_row = NeoFlowLayout(h_spacing=8, v_spacing=6, margins=(0, 0, 0, 2))
        badges_row.addWidget(
            NeoBadge(i18n.core.label(rec.difficulty), dossier, variant=difficulty_badge_variant(rec.difficulty))
        )
        badges_row.addWidget(NeoBadge(i18n.core.label(rec.category), dossier, variant="neutral"))
        badges_row.addWidget(NeoBadge(i18n.quests.text("COMPLETED"), dossier, variant="ink_white"))
        badges_row.addWidget(
            NeoBadge(
                i18n.quests.template("earned", format_xp(rec.xp_awarded, signed=True)),
                dossier,
                variant="yellow",
                padx=10,
                pady=4,
            )
        )
        dl.addLayout(badges_row)

        t_lbl = QuestTitle(rec.title, dossier)
        t_lbl.setFont(QtFonts.content("display_lg"))
        t_lbl.setWordWrap(True)
        dl.addWidget(t_lbl)

        if rec.description:
            d_lbl = QLabel(rec.description, dossier)
            d_lbl.setFont(QtFonts.body_lg())
            d_lbl.setWordWrap(True)
            dl.addWidget(d_lbl)

        self._add_metadata_grid(
            dossier,
            dl,
            items=[
                ("CREATED", format_editorial_date(rec.created_at)),
                ("COMPLETED", format_editorial_date(rec.completed_at)),
                ("PROGRESS", i18n.quests.template("percent", 100)),
                (
                    "SUBTASKS",
                    i18n.quests.template("done_count", len(rec.subtasks), len(rec.subtasks))
                    if rec.subtasks
                    else i18n.quests.text("SINGLE STEP"),
                ),
            ],
            compact=self._compact_meta,
        )
        layout.addWidget(dossier)

        if rec.subtasks:
            self._add_subtasks_card(
                container,
                layout,
                subtasks=rec.subtasks,
                quest_id=rec.quest_id,
                editable=False,
            )

    def _add_subtasks_card(
        self,
        container: QWidget,
        layout: QVBoxLayout,
        *,
        subtasks: list[Subtask],
        quest_id: str,
        editable: bool,
    ) -> None:
        st_card = NeoCard(container, bg=CARD_BG, padding=22)
        sl = QVBoxLayout(st_card)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.addWidget(NeoEyebrow(i18n.quests.text("SUBTASKS CHECKLIST"), st_card))
        hdr.addStretch(1)
        done_count = sum(1 for s in subtasks if s.is_completed)
        hint = QLabel(
            i18n.quests.text("CLICK TO TOGGLE") if editable else i18n.quests.template("done_count", done_count, len(subtasks)),
            st_card,
        )
        hint.setFont(QtFonts.content("mono_sm"))
        ThemeManager.mute(hint)
        hdr.addWidget(hint)
        sl.addLayout(hdr)
        sl.addWidget(_InkRule(st_card))

        pct = (done_count / len(subtasks) * 100.0) if subtasks else 0.0
        sl.addWidget(
            NeoProgressBar(
                st_card,
                percentage=pct,
                height=12,
                fill_color=SUCCESS_GREEN if done_count == len(subtasks) else PRIMARY_YELLOW,
            )
        )

        for st in subtasks:
            st_id = st.id
            row = _SubtaskRow(
                st,
                editable=editable,
                on_toggle=(
                    (lambda q_id=quest_id, s_id=st_id: self._toggle_subtask(q_id, s_id))
                    if editable
                    else None
                ),
                parent=st_card,
            )
            self.subtask_rows.append(row)
            sl.addWidget(row)

        layout.addWidget(st_card)

    # ------------------------------------------------------------------
    # Daily Quest Details
    # ------------------------------------------------------------------

    def _render_daily_details(
        self,
        container: QWidget,
        layout: QVBoxLayout,
        daily_quest_id: str,
    ) -> None:
        self.rendered_view = "daily"
        dq = self.app.quest_service.get_daily_quest(daily_quest_id)
        done_today = self.app.quest_service.is_daily_quest_completed_on(daily_quest_id)
        completions = self.app.quest_service.get_daily_completions(daily_quest_id=daily_quest_id)

        if not dq.is_active:
            status_text, status_variant = "INACTIVE", "neutral"
        elif done_today:
            status_text, status_variant = "COMPLETED TODAY", "ink_white"
        else:
            status_text, status_variant = "AVAILABLE TODAY", "blue"

        dossier = NeoCard(container, bg=CARD_BG, padding=24)
        dl = QVBoxLayout(dossier)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(12)

        badges_row = NeoFlowLayout(h_spacing=8, v_spacing=6, margins=(0, 0, 0, 2))
        badges_row.addWidget(
            NeoBadge(i18n.core.label(dq.difficulty), dossier, variant=difficulty_badge_variant(dq.difficulty))
        )
        badges_row.addWidget(NeoBadge(i18n.core.label(dq.category), dossier, variant="neutral"))
        badges_row.addWidget(NeoBadge(i18n.quests.text("DAILY QUEST"), dossier, variant="ink"))
        badges_row.addWidget(NeoBadge(i18n.quests.text(status_text), dossier, variant=status_variant))
        badges_row.addWidget(
            NeoBadge(
                i18n.quests.template("per_day", format_xp(dq.xp_reward, signed=True)),
                dossier,
                variant="yellow",
                padx=10,
                pady=4,
            )
        )
        dl.addLayout(badges_row)

        t_lbl = QuestTitle(dq.title, dossier)
        t_lbl.setFont(QtFonts.content("display_lg"))
        t_lbl.setWordWrap(True)
        dl.addWidget(t_lbl)

        has_desc = bool(dq.description and dq.description.strip())
        d_lbl = QLabel(
            dq.description if has_desc else i18n.quests.text("No description provided for this daily quest."),
            dossier,
        )
        d_lbl.setFont(QtFonts.body_lg())
        if not has_desc:
            ThemeManager.mute(d_lbl)
        d_lbl.setWordWrap(True)
        dl.addWidget(d_lbl)

        self._add_metadata_grid(
            dossier,
            dl,
            items=[
                ("QUEST ID", i18n.quests.ltr(dq.id)),
                ("QUEST TYPE", i18n.quests.text("DAILY (RECURRING)")),
                ("CREATED", format_editorial_date(dq.created_at)),
                ("TOTAL CHECK-INS", i18n.quests.template("days", len(completions))),
            ],
            compact=self._compact_meta,
        )
        layout.addWidget(dossier)

        actions_card = NeoCard(container, bg=CARD_BG, padding=20)
        al = QVBoxLayout(actions_card)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(12)
        al.addWidget(NeoEyebrow(i18n.quests.text("DAILY MISSION ACTIONS"), actions_card), 0, Qt.AlignmentFlag.AlignLeading)
        al.addWidget(_InkRule(actions_card))

        if not dq.is_active:
            helper = i18n.quests.text("This daily quest is currently deactivated. Reactivate it to complete or edit it.")
        elif done_today:
            helper = i18n.quests.text("Completed for today! This daily quest will become available again tomorrow at local midnight.")
        else:
            helper = i18n.quests.template("available", dq.xp_reward)

        h_lbl = QLabel(helper, actions_card)
        h_lbl.setFont(QtFonts.body_md())
        ThemeManager.mute(h_lbl)
        h_lbl.setWordWrap(True)
        al.addWidget(h_lbl)

        if self._compact_meta:
            btn_row: QHBoxLayout | NeoFlowLayout = NeoFlowLayout(
                h_spacing=8, v_spacing=8, margins=(0, 2, 0, 0)
            )
        else:
            btn_row = QHBoxLayout()
            btn_row.setContentsMargins(0, 2, 0, 0)
            btn_row.setSpacing(10)

        can_complete = dq.is_active and not done_today
        complete_text = i18n.quests.text("COMPLETED TODAY" if done_today else "COMPLETE TODAY ->")
        btn_row.addWidget(
            NeoButton(
                complete_text,
                actions_card,
                command=lambda: self._complete_daily(dq.id),
                click_sound=None,
                variant="primary",
                shadow_offset=4,
                padx=18,
                pady=9,
                enabled=can_complete,
            )
        )
        btn_row.addWidget(
            NeoButton(
                i18n.quests.text("EDIT QUEST"),
                actions_card,
                command=lambda: self.app.navigate(
                    "quest_form",
                    mode="edit",
                    quest_type="Daily",
                    quest_id=dq.id,
                    return_to="quest_details", details_origin=self.return_to,
                ),
                variant="secondary",
                padx=14,
                pady=9,
                enabled=dq.is_active,
            )
        )
        if isinstance(btn_row, QHBoxLayout):
            btn_row.addStretch(1)

        if dq.is_active:
            btn_row.addWidget(
                NeoButton(
                    i18n.quests.text("DEACTIVATE QUEST"),
                    actions_card,
                    command=lambda: self._deactivate_daily(dq.id, dq.title),
                    click_sound=None,
                    variant="destructive",
                    padx=14,
                    pady=9,
                )
            )
        else:
            btn_row.addWidget(
                NeoButton(
                    i18n.quests.text("REACTIVATE QUEST"),
                    actions_card,
                    command=lambda: self._reactivate_daily(dq.id),
                    click_sound=None,
                    variant="primary",
                    padx=14,
                    pady=9,
                )
            )
        al.addLayout(btn_row)
        layout.addWidget(actions_card)

    @staticmethod
    def _add_metadata_grid(
        parent: QWidget,
        layout: QVBoxLayout,
        *,
        items: list[tuple[str, str]],
        compact: bool = False,
    ) -> None:
        layout.addWidget(_InkRule(parent))
        grid = QGridLayout()
        grid.setContentsMargins(0, 4, 0, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        cols = 2 if compact else len(items)
        for c in range(cols):
            grid.setColumnStretch(c, 1)
        for idx, (label, value) in enumerate(items):
            r, c = divmod(idx, cols)
            cell = QVBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(2)
            l_lbl = QLabel(i18n.quests.text(label), parent)
            l_lbl.setFont(QtFonts.label_eyebrow())
            ThemeManager.mute(l_lbl)
            v_lbl = QLabel(value, parent)
            v_lbl.setFont(QtFonts.mono_md())
            v_lbl.setWordWrap(True)
            cell.addWidget(l_lbl)
            cell.addWidget(v_lbl)
            grid.addLayout(cell, r, c)
        layout.addLayout(grid)

    # ------------------------------------------------------------------
    # Action Callbacks
    # ------------------------------------------------------------------

    def _toggle_subtask(self, quest_id: str, subtask_id: str) -> None:
        if self.app.toggle_subtask_action(quest_id, subtask_id):
            try:
                self.app.quest_service.get_quest(quest_id)
            except QuestServiceError:
                try:
                    rec = self.app.quest_service.get_history_record(quest_id)
                    self._celebration_xp = rec.xp_awarded
                    self.quest_type = "History"
                    self.quest_id = quest_id
                except QuestServiceError:
                    pass
            self.refresh()

    def _complete_normal(self, quest_id: str) -> None:
        prev_xp = self.app.xp_service.get_total_xp()
        if self.app.complete_normal_quest_action(quest_id):
            gained = max(0, self.app.xp_service.get_total_xp() - prev_xp)
            self._celebration_xp = gained
            self.quest_type = "History"
            self.quest_id = quest_id
            self.refresh()

    def _archive_item(self, quest_id: str) -> None:
        try:
            item = self.app.quest_service.archive_quest(quest_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(item.title, title=i18n.quests.text("Quest archived"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _unarchive_item(self, quest_id: str) -> None:
        try:
            item = self.app.quest_service.unarchive_quest(quest_id)
            self.app.refresh_shell_status()
            play_ui_sound("click")
            self.app.show_toast(item.title, title=i18n.quests.text("Quest restored"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _delete_normal(self, quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            lambda: i18n.quests.template("delete_title", title),
            lambda: i18n.quests.template("delete_body", title),
            confirm_text=lambda: i18n.quests.text("DELETE QUEST"),
            variant="destructive",
            eyebrow=lambda: i18n.quests.text("DESTRUCTIVE ACTION"),
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.delete_quest(quest_id)
            self.quest_id = None
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(title, title=i18n.quests.text("Quest deleted"))
            self._go_back()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()

    def _deactivate_daily(self, daily_quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            lambda: i18n.quests.template("pause_title", title),
            lambda: i18n.quests.template("pause_body", title),
            confirm_text=lambda: i18n.quests.text("DEACTIVATE"),
            variant="destructive",
            eyebrow=lambda: i18n.quests.text("DAILY HABIT STATUS"),
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.deactivate_daily_quest(daily_quest_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(title, title=i18n.quests.text("Daily quest paused"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _reactivate_daily(self, daily_quest_id: str) -> None:
        try:
            dq = self.app.quest_service.reactivate_daily_quest(daily_quest_id)
            self.app.refresh_shell_status()
            play_ui_sound("click")
            self.app.show_toast(dq.title, title=i18n.quests.text("Daily quest reactivated"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _go_back(self) -> None:
        if self.return_to in ("dashboard", "timeline", "statistics"):
            self.app.navigate(self.return_to)
        elif self.quest_type == "History":
            self.app.navigate("quests", tab="history")
        else:
            tab = "daily" if self.quest_type == "Daily" else "normal"
            self.app.navigate("quests", tab=tab)
