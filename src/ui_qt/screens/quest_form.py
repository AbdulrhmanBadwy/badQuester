"""Screen 03 — Create / Edit Quest Form (PySide6) matching Stitch `03-create-edit-quest.html`."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

from src.ui_qt.theme.manager import ThemeManager
from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QTextCursor
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES, allocate_subtask_xp, validate_optional_iso_date
from src.services import QuestServiceError
from src.ui_qt.components import (
    AutoGrowPlainTextEdit,
    NeoBadge,
    NeoButton,
    NeoCard,
    NeoComboBox,
    NeoEyebrow,
    NeoLineEdit,
    NeoPageHeader,
    NeoPlainTextEdit,
    NeoTabs,
)
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.layout import is_compact_detail_layout
from src.ui_shared import i18n
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_BG,
    INK,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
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


class _BorderedBox(QWidget):
    """Flat bordered box preserving inner padding across QSS polish passes."""

    def __init__(
        self,
        bg: str,
        parent: QWidget | None = None,
        *,
        padx: int = 12,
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


class QuestFormScreen(BaseScreen):
    """Shared validated 4-section form for creating/editing Normal and Daily quests."""

    SCREEN_KEY: str = "quest_form"

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self.mode: str = "create"
        self.quest_type: str = "Normal"
        self.quest_id: str | None = None
        self.return_to: str = "quests"

        self._title_value: str = ""
        self._description_value: str = ""
        self._category_value: str = QUEST_CATEGORIES[0]
        self._difficulty_value: str = "Medium"
        self._start_date_value: str = ""
        self._deadline_value: str = ""
        self._subtask_values: list[str] = []
        self._subtask_ids: list[str | None] = []
        self._compact_cls: bool = False

        self.error_panel: _BorderedBox | None = None
        self.error_label: QLabel | None = None
        self.field_errors: dict[NeoLineEdit, QLabel] = {}
        self._show_errors = False
        self._initial_values: tuple[object, ...] | None = None
        self.title_edit: NeoLineEdit | None = None
        self.description_edit: NeoPlainTextEdit | None = None
        self.category_combo: NeoComboBox | None = None
        self.difficulty_combo: NeoComboBox | None = None
        self.start_date_edit: NeoLineEdit | None = None
        self.deadline_edit: NeoLineEdit | None = None
        self.xp_preview_label: QLabel | None = None
        self.split_xp_hint_label: QLabel | None = None
        self.subtasks_container: QWidget | None = None
        self._subtasks_layout: QVBoxLayout | None = None
        self.subtask_inputs: list[AutoGrowPlainTextEdit] = []
        self._subtask_xp_badges: list[NeoBadge] = []
        self.clear_button: NeoButton | None = None

    def cache_key(self, **_context: object) -> tuple[object, ...] | None:
        # Always re-render fresh on navigation.
        return None

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = is_compact_detail_layout(width)
        if new_compact != self._compact_cls:
            self._compact_cls = new_compact
            self.refresh(viewport_width=width)

    def _snapshot_form_values(self) -> None:
        if self.title_edit is not None:
            self._title_value = self.title_edit.text()
        if self.description_edit is not None:
            self._description_value = self.description_edit.toPlainText()
        if self.category_combo is not None:
            self._category_value = self.category_combo.currentData()
        if self.difficulty_combo is not None:
            self._difficulty_value = self.difficulty_combo.currentData()
        if self.start_date_edit is not None:
            self._start_date_value = self.start_date_edit.text()
        if self.deadline_edit is not None:
            self._deadline_value = self.deadline_edit.text()
        if self.subtask_inputs:
            self._subtask_values = [ed.toPlainText() for ed in self.subtask_inputs]

    def _draft_values(self) -> tuple[object, ...]:
        self._snapshot_form_values()
        return (
            self.quest_type, self._title_value, self._description_value,
            self._category_value, self._difficulty_value, self._start_date_value,
            self._deadline_value, tuple(self._subtask_values), tuple(self._subtask_ids),
        )

    def has_unsaved_changes(self) -> bool:
        return self._initial_values is not None and self._draft_values() != self._initial_values

    def discard_draft(self) -> None:
        self._initial_values = None
        self._original = None
        self._handle_clear()

    def on_show(self, **context: object) -> None:
        if context.get("resume_draft") and self._initial_values is not None:
            self.refresh()
            return
        self._show_errors = False
        self._original = None
        mode = context.get("mode", "create")
        self.mode = mode if mode in ("create", "edit") else "create"

        q_type = context.get("quest_type", "Normal")
        self.quest_type = "Daily" if str(q_type).lower() == "daily" else "Normal"

        q_id = context.get("quest_id")
        self.quest_id = str(q_id) if isinstance(q_id, str) and q_id else None

        self.details_origin = context.get("details_origin", "quests")
        ret = context.get("return_to", "quests")
        self.return_to = str(ret) if isinstance(ret, str) and ret in self.app.SCREEN_NAMES else "quests"

        self._title_value = ""
        self._description_value = ""
        self._category_value = QUEST_CATEGORIES[0]
        self._difficulty_value = "Medium"
        self._start_date_value = ""
        self._deadline_value = ""
        self._subtask_values = []
        self._subtask_ids = []

        if self.mode == "edit" and self.quest_id is not None:
            try:
                if self.quest_type == "Normal":
                    quest = self.app.quest_service.get_quest(self.quest_id)
                    self._original = quest
                    self._title_value = quest.title
                    self._category_value = quest.category
                    self._difficulty_value = quest.difficulty
                    self._start_date_value = quest.start_date or ""
                    self._deadline_value = quest.deadline or ""
                    self._subtask_values = [st.title for st in quest.subtasks]
                    self._subtask_ids = [st.id for st in quest.subtasks]
                    self._description_value = quest.description
                else:
                    dq = self.app.quest_service.get_daily_quest(self.quest_id)
                    if not dq.is_active:
                        self.app.show_toast(
                            i18n.quests.text("Reactivate this daily quest to edit it."),
                            kind="error",
                        )
                        self._navigate_back()
                        return
                    self._original = dq
                    self._title_value = dq.title
                    self._category_value = dq.category
                    self._difficulty_value = dq.difficulty
                    self._description_value = dq.description
            except QuestServiceError as exc:
                self.app.show_toast(i18n.core.error_text(exc), kind="error")
                self._navigate_back()
                return
        else:
            self.mode = "create"
            self.quest_id = None

        self._render_form()
        self._initial_values = self._draft_values()
        self.scroll.scroll_to_top()

    def refresh(self, *, viewport_width: int | None = None) -> None:
        self._snapshot_form_values()
        self._render_form(viewport_width=viewport_width)

    def _render_form(self, *, viewport_width: int | None = None) -> None:
        self.scroll.clear_content()
        self.field_errors.clear()
        self.subtask_inputs.clear()
        self._subtask_xp_badges.clear()
        self.subtasks_container = None
        self._subtasks_layout = None
        self.start_date_edit = None
        self.deadline_edit = None
        self.clear_button = None

        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(20)

        effective_width = (
            viewport_width if viewport_width is not None else self.scroll.viewport_width()
        )
        self._compact_cls = is_compact_detail_layout(effective_width)

        # Back Bar
        layout.addWidget(
            NeoButton(
                i18n.quests.text("<- BACK TO STATISTICS" if self.return_to == "statistics" else "<- CANCEL & RETURN"),
                container,
                command=self._navigate_back,
                variant="secondary",
                padx=12,
                pady=5,
            ),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        # Page Header Banner
        if self.mode == "edit":
            layout.addWidget(
                NeoPageHeader(
                    eyebrow=i18n.quests.template("editor", i18n.core.label(self.quest_type)),
                    title_prefix=i18n.quests.text("EDIT"),
                    accent_word=i18n.quests.text("QUEST"),
                    subtitle=i18n.quests.text("Update mission identity, classification, timeline dates, or subtasks."),
                    parent=container,
                )
            )
        else:
            layout.addWidget(
                NeoPageHeader(
                    eyebrow=i18n.quests.text("NEW MISSION BRIEF"),
                    title_prefix=i18n.quests.text("CREATE"),
                    accent_word=i18n.quests.text("NEW QUEST"),
                    subtitle=i18n.quests.text("Define your next structured mission with optional timeline and subtasks, or create a recurring daily habit."),
                    parent=container,
                )
            )

        # Reserve the page banner for failures unrelated to a specific field.
        self.error_panel = _BorderedBox(ERROR_BG, container, padx=14, pady=10)
        ep_layout = QHBoxLayout(self.error_panel)
        ep_layout.setContentsMargins(0, 0, 0, 0)
        self.error_label = QLabel("", self.error_panel)
        self.error_label.setTextFormat(Qt.TextFormat.PlainText)
        self.error_label.setFont(QtFonts.label_md())
        self.error_label.setProperty("role", "error")
        self.error_label.setWordWrap(True)
        ep_layout.addWidget(self.error_label)
        self.error_panel.setVisible(False)
        layout.addWidget(self.error_panel)

        # ------------------------------------------------------------------
        # Section 01: Quest Type & Mission Identity
        # ------------------------------------------------------------------
        sec1 = NeoCard(container, bg=CARD_BG, padding=22)
        s1 = QVBoxLayout(sec1)
        s1.setContentsMargins(0, 0, 0, 0)
        s1.setSpacing(12)

        hdr1 = QHBoxLayout()
        hdr1.setContentsMargins(0, 0, 0, 0)
        hdr1.addWidget(NeoEyebrow(i18n.quests.text("01 · MISSION IDENTITY"), sec1))
        hdr1.addStretch(1)
        if self.mode == "edit" and self.quest_id:
            hdr1.addWidget(NeoBadge(i18n.quests.template("id", i18n.quests.ltr(self.quest_id)), sec1, variant="neutral"))
        s1.addLayout(hdr1)
        s1.addWidget(_InkRule(sec1))

        qt_lbl = QLabel(i18n.quests.text("QUEST TYPE *"), sec1)
        qt_lbl.setFont(QtFonts.label_eyebrow())
        s1.addWidget(qt_lbl)

        if self.mode == "create":
            type_tabs = NeoTabs(
                [
                    ("Normal", i18n.quests.text("NORMAL QUEST (ONE-TIME)")),
                    ("Daily", i18n.quests.text("DAILY QUEST (RECURRING)")),
                ],
                on_select=self._on_type_changed,
                parent=sec1,
                initial_key=self.quest_type,
            )
            s1.addWidget(type_tabs, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            s1.addWidget(
                NeoBadge(
                    i18n.quests.template("locked", i18n.core.label(self.quest_type)),
                    sec1,
                    variant="ink" if self.quest_type == "Daily" else "blue",
                    padx=10,
                    pady=4,
                ),
                0,
                Qt.AlignmentFlag.AlignLeft,
            )

        title_lbl = QLabel(i18n.quests.text("QUEST TITLE *"), sec1)
        title_lbl.setFont(QtFonts.label_eyebrow())
        s1.addWidget(title_lbl)

        self.title_edit = NeoLineEdit(self._title_value, sec1, placeholder=i18n.quests.text("e.g. Ship API v2 Rate Limiter"))
        self.title_edit.setAccessibleName(i18n.quests.text("QUEST TITLE *"))
        self.title_edit.setFont(QtFonts.body_lg())
        s1.addWidget(self.title_edit)
        self._add_field_error(self.title_edit, s1)

        title_hint = QLabel(i18n.quests.text("Required. Keep mission titles clear and action-oriented."), sec1)
        title_hint.setFont(QtFonts.body_sm())
        ThemeManager.mute(title_hint)
        s1.addWidget(title_hint)

        desc_lbl = QLabel(i18n.quests.text("DESCRIPTION & ACCEPTANCE CRITERIA (OPTIONAL)"), sec1)
        desc_lbl.setFont(QtFonts.label_eyebrow())
        s1.addWidget(desc_lbl)

        self.description_edit = NeoPlainTextEdit(self._description_value, sec1)
        self.description_edit.setAccessibleName(desc_lbl.text())
        self.description_edit.setFixedHeight(104)
        s1.addWidget(self.description_edit)

        layout.addWidget(sec1)

        # ------------------------------------------------------------------
        # Section 02: Classification & Fixed XP Reward
        # ------------------------------------------------------------------
        sec2 = NeoCard(container, bg=CARD_BG, padding=22)
        s2 = QVBoxLayout(sec2)
        s2.setContentsMargins(0, 0, 0, 0)
        s2.setSpacing(12)

        s2.addWidget(NeoEyebrow(i18n.quests.text("02 · CLASSIFICATION & XP REWARD"), sec2), 0, Qt.AlignmentFlag.AlignLeading)
        s2.addWidget(_InkRule(sec2))

        cls_grid = QGridLayout()
        cls_grid.setContentsMargins(0, 0, 0, 0)
        cls_grid.setHorizontalSpacing(18)
        cls_grid.setVerticalSpacing(12)

        cat_col = QVBoxLayout()
        cat_col.setContentsMargins(0, 0, 0, 0)
        cat_col.setSpacing(6)
        cat_lbl = QLabel(i18n.quests.text("CATEGORY *"), sec2)
        cat_lbl.setFont(QtFonts.label_eyebrow())
        self.category_combo = NeoComboBox([], sec2)
        i18n.quests.combo_items(self.category_combo, QUEST_CATEGORIES)
        self.category_combo.setAccessibleName(cat_lbl.text())
        cat_idx = self.category_combo.findData(self._category_value)
        if cat_idx >= 0:
            self.category_combo.setCurrentIndex(cat_idx)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        cat_col.addWidget(cat_lbl)
        cat_col.addWidget(self.category_combo)

        diff_col = QVBoxLayout()
        diff_col.setContentsMargins(0, 0, 0, 0)
        diff_col.setSpacing(6)
        diff_lbl = QLabel(i18n.quests.text("DIFFICULTY *"), sec2)
        diff_lbl.setFont(QtFonts.label_eyebrow())
        self.difficulty_combo = NeoComboBox([], sec2)
        i18n.quests.combo_items(self.difficulty_combo, DIFFICULTY_XP)
        self.difficulty_combo.setAccessibleName(diff_lbl.text())
        diff_idx = self.difficulty_combo.findData(self._difficulty_value)
        if diff_idx >= 0:
            self.difficulty_combo.setCurrentIndex(diff_idx)
        self.difficulty_combo.currentIndexChanged.connect(self._on_difficulty_changed)
        diff_col.addWidget(diff_lbl)
        diff_col.addWidget(self.difficulty_combo)

        xp_col = QVBoxLayout()
        xp_col.setContentsMargins(0, 0, 0, 0)
        xp_col.setSpacing(6)
        xp_lbl = QLabel(i18n.quests.text("XP REWARD (FIXED BY DIFFICULTY)"), sec2)
        xp_lbl.setFont(QtFonts.label_eyebrow())
        xp_lbl.setWordWrap(True)
        xp_box = _BorderedBox(PRIMARY_YELLOW, sec2, padx=12, pady=6)
        xb_l = QHBoxLayout(xp_box)
        xb_l.setContentsMargins(0, 0, 0, 0)
        self.xp_preview_label = QLabel(i18n.quests.template("xp", 25), xp_box)
        self.xp_preview_label.setFont(QtFonts.mono_md())
        self.xp_preview_label.setStyleSheet(f"color: {ON_PRIMARY_YELLOW}; background: transparent;")
        xb_l.addWidget(self.xp_preview_label)
        xp_col.addWidget(xp_lbl)
        xp_col.addWidget(xp_box)

        if self._compact_cls:
            cls_grid.addLayout(cat_col, 0, 0)
            cls_grid.addLayout(diff_col, 1, 0)
            cls_grid.addLayout(xp_col, 2, 0)
            cls_grid.setColumnStretch(0, 1)
        else:
            cls_grid.addLayout(cat_col, 0, 0)
            cls_grid.addLayout(diff_col, 0, 1)
            cls_grid.addLayout(xp_col, 0, 2)
            for c in range(3):
                cls_grid.setColumnStretch(c, 1)
        s2.addLayout(cls_grid)

        self.split_xp_hint_label = QLabel(
            i18n.quests.text("Easy = +10 XP · Medium = +25 XP · Hard = +50 XP (assigned automatically)."),
            sec2,
        )
        self.split_xp_hint_label.setFont(QtFonts.body_sm())
        ThemeManager.mute(self.split_xp_hint_label)
        self.split_xp_hint_label.setWordWrap(True)
        s2.addWidget(self.split_xp_hint_label)
        layout.addWidget(sec2)

        # ------------------------------------------------------------------
        # Sections 03 & 04: Timeline & Subtasks Checklist (Normal Quests)
        # ------------------------------------------------------------------
        if self.quest_type == "Normal":
            self._build_timeline_section(container, layout)
            self._build_subtasks_section(container, layout)

        self._update_xp_preview()

        # ------------------------------------------------------------------
        # Form Actions Bar
        # ------------------------------------------------------------------
        actions_row = QHBoxLayout()
        actions_row.setContentsMargins(0, 4, 0, 0)
        actions_row.setSpacing(12)
        actions_row.addStretch(1)

        actions_row.addWidget(
            NeoButton(
                i18n.quests.text("CANCEL"),
                container,
                command=self._navigate_back,
                variant="secondary",
                padx=16,
                pady=10,
            )
        )
        if self.mode == "create":
            self.clear_button = NeoButton(
                i18n.quests.text("CLEAR FORM"),
                container,
                command=self._handle_clear,
                variant="secondary",
                padx=16,
                pady=10,
                click_sound="delete",
            )
            actions_row.addWidget(self.clear_button)

        save_text = i18n.quests.text("SAVE CHANGES ->" if self.mode == "edit" else "SAVE QUEST ->")
        save_button = NeoButton(
            save_text, container, command=self._handle_save, click_sound=None,
            variant="primary", shadow_offset=4, padx=22, pady=10,
        )
        save_button.setObjectName("save_quest")
        actions_row.addWidget(save_button)
        layout.addLayout(actions_row)
        layout.addStretch(1)
        self._refresh_errors()

    def _build_timeline_section(self, container: QWidget, layout: QVBoxLayout) -> None:
        sec3 = NeoCard(container, bg=CARD_BG, padding=22)
        s3 = QVBoxLayout(sec3)
        s3.setContentsMargins(0, 0, 0, 0)
        s3.setSpacing(12)

        s3.addWidget(NeoEyebrow(i18n.quests.text("03 · TIMELINE (OPTIONAL)"), sec3), 0, Qt.AlignmentFlag.AlignLeading)
        s3.addWidget(_InkRule(sec3))

        t_grid = QGridLayout()
        t_grid.setContentsMargins(0, 0, 0, 0)
        t_grid.setHorizontalSpacing(18)
        t_grid.setVerticalSpacing(12)

        # Start Date
        s_col = QVBoxLayout()
        s_col.setContentsMargins(0, 0, 0, 0)
        s_col.setSpacing(6)
        sl = QLabel(i18n.quests.text("START DATE (YYYY-MM-DD)"), sec3)
        sl.setFont(QtFonts.label_eyebrow())
        self.start_date_edit = NeoLineEdit(self._start_date_value, sec3, placeholder="YYYY-MM-DD")
        self.start_date_edit.setFont(QtFonts.mono_md())
        self.start_date_edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.start_date_edit.setAccessibleName(sl.text())
        s_btns = QHBoxLayout()
        s_btns.setContentsMargins(0, 0, 0, 0)
        s_btns.setSpacing(6)
        s_btns.addWidget(
            NeoButton(
                i18n.quests.text("TODAY"),
                sec3,
                command=lambda: self._set_start_date(date.today().isoformat()),
                variant="secondary",
                padx=8,
                pady=3,
            )
        )
        s_btns.addWidget(
            NeoButton(
                i18n.quests.text("CLEAR"),
                sec3,
                command=lambda: self._set_start_date(""),
                variant="secondary",
                padx=8,
                pady=3,
            )
        )
        s_btns.addStretch(1)
        s_col.addWidget(sl)
        s_col.addWidget(self.start_date_edit)
        self._add_field_error(self.start_date_edit, s_col)
        s_col.addLayout(s_btns)

        # Deadline
        d_col = QVBoxLayout()
        d_col.setContentsMargins(0, 0, 0, 0)
        d_col.setSpacing(6)
        dl = QLabel(i18n.quests.text("DEADLINE (YYYY-MM-DD)"), sec3)
        dl.setFont(QtFonts.label_eyebrow())
        self.deadline_edit = NeoLineEdit(self._deadline_value, sec3, placeholder="YYYY-MM-DD")
        self.deadline_edit.setFont(QtFonts.mono_md())
        self.deadline_edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.deadline_edit.setAccessibleName(dl.text())
        d_btns = QHBoxLayout()
        d_btns.setContentsMargins(0, 0, 0, 0)
        d_btns.setSpacing(6)
        for lbl, delta_days in (("TODAY", 0), ("+3D", 3), ("+7D", 7)):
            d_btns.addWidget(
                NeoButton(
                    i18n.quests.text(lbl),
                    sec3,
                    command=lambda dd=delta_days: self._set_deadline(
                        (date.today() + timedelta(days=dd)).isoformat()
                    ),
                    variant="secondary",
                    padx=8,
                    pady=3,
                )
            )
        d_btns.addWidget(
            NeoButton(
                i18n.quests.text("CLEAR"),
                sec3,
                command=lambda: self._set_deadline(""),
                variant="secondary",
                padx=8,
                pady=3,
            )
        )
        d_btns.addStretch(1)
        d_col.addWidget(dl)
        d_col.addWidget(self.deadline_edit)
        self._add_field_error(self.deadline_edit, d_col)
        d_col.addLayout(d_btns)

        if self._compact_cls:
            t_grid.addLayout(s_col, 0, 0)
            t_grid.addLayout(d_col, 1, 0)
            t_grid.setColumnStretch(0, 1)
        else:
            t_grid.addLayout(s_col, 0, 0)
            t_grid.addLayout(d_col, 0, 1)
            t_grid.setColumnStretch(0, 1)
            t_grid.setColumnStretch(1, 1)

        s3.addLayout(t_grid)
        layout.addWidget(sec3)

    def _build_subtasks_section(self, container: QWidget, layout: QVBoxLayout) -> None:
        sec4 = NeoCard(container, bg=CARD_BG, padding=22)
        s4 = QVBoxLayout(sec4)
        s4.setContentsMargins(0, 0, 0, 0)
        s4.setSpacing(12)

        hdr4 = QHBoxLayout()
        hdr4.setContentsMargins(0, 0, 0, 0)
        hdr4.addWidget(NeoEyebrow(i18n.quests.text("04 · SUBTASKS CHECKLIST (OPTIONAL)"), sec4))
        hdr4.addStretch(1)
        add_button = NeoButton(
            i18n.quests.text("+ ADD SUBTASK"), sec4,
            command=lambda: self.add_subtask_row("", focus=True),
            click_sound=None, variant="yellow_hover", padx=12, pady=5,
        )
        add_button.setObjectName("add_subtask")
        hdr4.addWidget(add_button)
        s4.addLayout(hdr4)
        s4.addWidget(_InkRule(sec4))

        help_lbl = QLabel(
            i18n.quests.text("Break complex missions into checkable steps. The quest's XP reward is automatically divided across subtasks. Press Enter to add a subtask · Shift+Enter for a new line."),
            sec4,
        )
        help_lbl.setFont(QtFonts.body_sm())
        ThemeManager.mute(help_lbl)
        help_lbl.setWordWrap(True)
        s4.addWidget(help_lbl)

        self.subtasks_container = QWidget(sec4)
        self._subtasks_layout = QVBoxLayout(self.subtasks_container)
        self._subtasks_layout.setContentsMargins(0, 0, 0, 0)
        self._subtasks_layout.setSpacing(8)
        s4.addWidget(self.subtasks_container)

        self._rebuild_subtask_rows()
        layout.addWidget(sec4)

    # ------------------------------------------------------------------
    # Subtask Row Management
    # ------------------------------------------------------------------

    def _sync_subtask_values_from_widgets(self) -> None:
        if self.subtask_inputs:
            self._subtask_values = [ed.toPlainText() for ed in self.subtask_inputs]

    def add_subtask_row(
        self,
        title: str = "",
        index: int | None = None,
        focus: bool = False,
    ) -> AutoGrowPlainTextEdit | None:
        """Insert or append a subtask row, recalculate split XP badges, and optionally focus it."""
        self._sync_subtask_values_from_widgets()
        if index is None or index >= len(self._subtask_values):
            self._subtask_values.append(title)
            target_idx = len(self._subtask_values) - 1
        else:
            target_idx = max(0, index)
            self._subtask_values.insert(target_idx, title)
        self._subtask_ids.insert(target_idx, None)

        self._rebuild_subtask_rows()
        self._update_xp_preview()
        if 0 <= target_idx < len(self.subtask_inputs):
            play_ui_sound("click")
            target = self.subtask_inputs[target_idx]
            if focus:
                target.moveCursor(QTextCursor.MoveOperation.End)
                target.setFocus()
            return target
        return None

    def remove_subtask_row(self, index: int) -> None:
        self._sync_subtask_values_from_widgets()
        if 0 <= index < len(self._subtask_values):
            del self._subtask_values[index]
            del self._subtask_ids[index]
            play_ui_sound("delete")
            self._rebuild_subtask_rows()
            self._update_xp_preview()

    def _rebuild_subtask_rows(self) -> None:
        self.subtask_inputs.clear()
        self._subtask_xp_badges.clear()
        if self.subtasks_container is None or self._subtasks_layout is None:
            return

        while self._subtasks_layout.count():
            item = self._subtasks_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
            else:
                sub = item.layout()
                if sub is not None:
                    self.scroll._clear_layout(sub)

        if not self._subtask_values:
            empty_box = _BorderedBox(
                SECONDARY_BG,
                self.subtasks_container,
                padx=12,
                pady=10,
                border_width=1,
            )
            el = QHBoxLayout(empty_box)
            el.setContentsMargins(0, 0, 0, 0)
            lbl = QLabel(
                i18n.quests.text("NO SUBTASKS ADDED — QUEST COMPLETES AS A SINGLE MISSION."),
                empty_box,
            )
            lbl.setFont(QtFonts.mono_sm())
            ThemeManager.mute(lbl)
            lbl.setWordWrap(True)
            el.addWidget(lbl)
            self._subtasks_layout.addWidget(empty_box)
            return

        diff = (
            self.difficulty_combo.currentData()
            if self.difficulty_combo is not None
            else self._difficulty_value
        )
        total_xp = DIFFICULTY_XP.get(diff, 25)
        shares = allocate_subtask_xp(total_xp, len(self._subtask_values))

        for idx, text_val in enumerate(self._subtask_values):
            row_l = QHBoxLayout()
            row_l.setContentsMargins(0, 0, 0, 0)
            row_l.setSpacing(8)

            idx_badge = NeoBadge(i18n.core.digits(f"{idx + 1:02d}"), self.subtasks_container, variant="neutral", padx=8, pady=6)
            row_l.addWidget(idx_badge, 0, Qt.AlignmentFlag.AlignTop)

            editor = AutoGrowPlainTextEdit(text_val, self.subtasks_container)
            editor.setAccessibleName(i18n.quests.template("subtask_name", idx + 1))
            editor.textChanged.connect(self._on_subtask_text_changed)
            editor.newRowRequested.connect(
                lambda i=idx: self.add_subtask_row("", index=i + 1, focus=True)
            )
            self.subtask_inputs.append(editor)
            row_l.addWidget(editor, 1)

            xp_badge = NeoBadge(
                i18n.quests.template("xp", shares[idx]),
                self.subtasks_container,
                variant="yellow",
                padx=8,
                pady=6,
            )
            self._subtask_xp_badges.append(xp_badge)
            row_l.addWidget(xp_badge, 0, Qt.AlignmentFlag.AlignTop)

            rm_btn = NeoButton(
                "×",
                self.subtasks_container,
                command=lambda i=idx: self.remove_subtask_row(i),
                click_sound=None,
                variant="destructive",
                padx=10,
                pady=6,
            )
            row_l.addWidget(rm_btn, 0, Qt.AlignmentFlag.AlignTop)
            rm_btn.setAccessibleName(i18n.quests.template("remove_subtask", idx + 1))
            rm_btn.setObjectName(f"remove_subtask_{idx}")
            rm_btn.setToolTip(rm_btn.accessibleName())

            self._subtasks_layout.addLayout(row_l)

    def _on_subtask_text_changed(self) -> None:
        self._sync_subtask_values_from_widgets()
        self._update_xp_preview()

    def _set_start_date(self, value: str) -> None:
        self._start_date_value = value
        if self.start_date_edit is not None:
            self.start_date_edit.setText(value)

    def _set_deadline(self, value: str) -> None:
        self._deadline_value = value
        if self.deadline_edit is not None:
            self.deadline_edit.setText(value)

    def _on_category_changed(self, _index: int) -> None:
        self._category_value = self.category_combo.currentData()
        play_ui_sound("click")

    def _on_type_changed(self, new_type: str) -> None:
        resolved = "Daily" if new_type == "Daily" else "Normal"
        if resolved == self.quest_type:
            return
        self._snapshot_form_values()
        self.quest_type = resolved
        self._render_form()

    def _on_difficulty_changed(self, _index: int) -> None:
        self._difficulty_value = self.difficulty_combo.currentData()
        play_ui_sound("click")
        self._update_xp_preview()

    def _update_xp_preview(self) -> None:
        diff = (
            self.difficulty_combo.currentData()
            if self.difficulty_combo is not None
            else self._difficulty_value
        )
        xp = DIFFICULTY_XP.get(diff, 10)
        if self.xp_preview_label is not None:
            self.xp_preview_label.setText(i18n.quests.template("xp", xp))

        if self._subtask_xp_badges and len(self._subtask_xp_badges) == len(self._subtask_values):
            shares = allocate_subtask_xp(xp, len(self._subtask_values))
            for badge, share in zip(self._subtask_xp_badges, shares):
                badge.set_badge(i18n.quests.template("xp", share))

        if self.split_xp_hint_label is not None:
            non_empty = [val.strip() for val in self._subtask_values if val.strip()]
            if self.quest_type == "Normal" and non_empty:
                shares = allocate_subtask_xp(xp, len(non_empty))
                splits = (i18n.core.COMMA + " ").join("+" + i18n.core.number(s) for s in shares)
                self.split_xp_hint_label.setText(
                    i18n.quests.template("split", len(non_empty), splits, xp)
                )
            else:
                self.split_xp_hint_label.setText(
                    i18n.quests.text("Easy = +10 XP · Medium = +25 XP · Hard = +50 XP (assigned automatically).")
                )

    def _add_field_error(self, field: NeoLineEdit, layout: QVBoxLayout) -> None:
        label = QLabel(field.parentWidget())
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.setFont(QtFonts.body_sm())
        ThemeStyle(label, lambda c:
            f"background: {c.error_bg}; color: {c.ink}; border: {BORDER_WIDTH}px solid {c.border};"
            " border-radius: 0px; padding: 6px 10px;"
        )
        label.hide()
        layout.addWidget(label)
        self.field_errors[field] = label
        field.textChanged.connect(self._refresh_errors)

    def _refresh_errors(self) -> NeoLineEdit | None:
        errors = {}
        if self._show_errors:
            if not self.title_edit.text().strip():
                errors[self.title_edit] = i18n.quests.text("Give your quest a title, like “Read chapter 1”.")
            start, due = self.start_date_edit, self.deadline_edit
            if start is not None and due is not None:
                for field, name in ((start, "start date"), (due, "deadline")):
                    try:
                        validate_optional_iso_date(i18n.core.ascii_digits(field.text()), name)
                    except ValueError:
                        errors[field] = i18n.quests.template("invalid_date", i18n.quests.text(name))
                if start not in errors and due not in errors:
                    first, last = i18n.core.ascii_digits(start.text()).strip(), i18n.core.ascii_digits(due.text()).strip()
                    if first and last and date.fromisoformat(last) < date.fromisoformat(first):
                        errors[due] = i18n.quests.template("date_order", i18n.quests.ltr(i18n.core.digits(first)))
        for field, label in self.field_errors.items():
            message = errors.get(field, "")
            if label.text() != message:
                label.setText(message)
                label.setVisible(bool(message))
                field.setAccessibleDescription(message)
        return next(iter(errors), None)

    def _handle_clear(self) -> None:
        self._show_errors = False
        self._refresh_errors()
        self._title_value = ""
        self._description_value = ""
        self._category_value = QUEST_CATEGORIES[0]
        self._difficulty_value = "Medium"
        self._start_date_value = ""
        self._deadline_value = ""
        self._subtask_values = []
        self._subtask_ids = []
        if self.title_edit is not None:
            self.title_edit.setText("")
        if self.description_edit is not None:
            self.description_edit.setPlainText("")
        if self.category_combo is not None:
            self.category_combo.blockSignals(True)
            self.category_combo.setCurrentIndex(0)
            self.category_combo.blockSignals(False)
        if self.difficulty_combo is not None:
            idx = self.difficulty_combo.findData("Medium")
            if idx >= 0:
                self.difficulty_combo.blockSignals(True)
                self.difficulty_combo.setCurrentIndex(idx)
                self.difficulty_combo.blockSignals(False)
        if self.start_date_edit is not None:
            self.start_date_edit.setText("")
        if self.deadline_edit is not None:
            self.deadline_edit.setText("")
        if self.error_panel is not None:
            self.error_panel.setVisible(False)
        self._rebuild_subtask_rows()
        self._update_xp_preview()

    def _handle_save(self) -> None:
        self._snapshot_form_values()
        self.error_panel.hide()
        self._show_errors = True
        invalid = self._refresh_errors()
        if invalid is not None:
            play_ui_sound("error")
            invalid.setFocus()
            self.scroll.content_layout.activate()
            self.scroll.ensureWidgetVisible(invalid, 0, 110)
            return

        title = self._title_value
        category = self._category_value
        difficulty = self._difficulty_value
        description = self._description_value.strip()
        start_date = i18n.core.ascii_digits(self._start_date_value).strip() or None
        deadline = i18n.core.ascii_digits(self._deadline_value).strip() or None
        subtask_titles = [val.strip() for val in self._subtask_values if val.strip()]

        try:
            if self.mode == "create":
                if self.quest_type == "Daily":
                    dq = self.app.quest_service.create_daily_quest(
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                    )
                    play_ui_sound("create_task")
                    self.app.show_toast(
                        dq.title, title=i18n.quests.text("Daily quest created"),
                    )
                else:
                    quest = self.app.quest_service.create_quest(
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                        start_date=start_date,
                        deadline=deadline,
                        subtask_titles=subtask_titles,
                    )
                    play_ui_sound("create_task")
                    self.app.show_toast(
                        quest.title, title=i18n.quests.text("Quest created"),
                    )
                self._navigate_back()
            else:
                assert self.quest_id is not None
                if self.quest_type == "Daily":
                    dq = self.app.quest_service.edit_daily_quest(
                        original=self._original,
                        daily_quest_id=self.quest_id,
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                    )
                    self.app.show_toast(
                        dq.title, title=i18n.quests.text("Daily quest updated"),
                    )
                else:
                    quest = self.app.quest_service.edit_quest(
                        subtask_ids=[
                            key for key, value in zip(self._subtask_ids, self._subtask_values)
                            if value.strip()
                        ],
                        original=self._original,
                        quest_id=self.quest_id,
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                        start_date=start_date,
                        deadline=deadline,
                        subtask_titles=subtask_titles,
                    )
                    self.app.refresh_shell_status()
                    self.app.show_toast(
                        quest.title, title=i18n.quests.text("Quest updated"),
                    )
                play_ui_sound("click")
                self._navigate_back()
        except QuestServiceError as exc:
            play_ui_sound("error")
            self.error_label.setText(i18n.quests.template("save_error", i18n.core.error_text(exc)))
            self.error_panel.show()
            self.scroll.scroll_to_top()

    def _navigate_back(self) -> None:
        self._initial_values = None
        if self.return_to == "quest_details" and self.quest_id is not None:
            self.app.navigate(
                "quest_details",
                quest_type=self.quest_type,
                quest_id=self.quest_id,
                return_to=self.details_origin,
            )
        elif self.return_to in ("dashboard", "timeline", "statistics"):
            self.app.navigate(self.return_to)
        else:
            tab = "daily" if self.quest_type == "Daily" else "normal"
            self.app.navigate("quests", tab=tab)
