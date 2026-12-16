"""Screen 07 — Settings (PySide6) matching Google Stitch `07-settings.html`."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.services import QuestServiceError
from src.ui_qt.assets import load_pixmap
from src.ui_qt.components import (
    NeoBadge,
    NeoButton,
    NeoCard,
    NeoComboBox,
    NeoEyebrow,
    NeoFlowLayout,
    NeoLineEdit,
    NeoPageHeader,
    NeoToggle,
)
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.app_identity import APP_NAME, APP_VERSION
from src.ui_shared.formatting import format_editorial_date, format_xp
from src.ui_shared.layout import is_compact_detail_layout
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CREAM_BG,
    ERROR_BG,
    ERROR_RED,
    INK,
    PAPER_BG,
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
        painter.fillRect(self.rect(), QColor(INK))
        painter.end()


class _BorderedPanel(QWidget):
    """Flat 2px-bordered Neo-Brutalist sub-panel (0px radius, 0 shadow)."""

    def __init__(
        self,
        bg: str,
        parent: QWidget | None = None,
        *,
        padx: int = 14,
        pady: int = 12,
    ) -> None:
        super().__init__(parent)
        self._bg = bg
        self._margins = (
            BORDER_WIDTH + padx,
            BORDER_WIDTH + pady,
            BORDER_WIDTH + padx,
            BORDER_WIDTH + pady,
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
        paint_neo_box(painter, self.rect(), self._bg, shadow=0, border_width=BORDER_WIDTH)
        painter.end()


class _ThemeOptionPanel(_BorderedPanel):
    """Clickable theme selector card for Archival Cream vs High-Contrast Paper."""

    def __init__(
        self,
        mode_key: str,
        title_txt: str,
        desc_txt: str,
        swatch_hex: str,
        selected: bool,
        on_select: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            PRIMARY_YELLOW if selected else SECONDARY_BG,
            parent,
            padx=14,
            pady=12,
        )
        self.mode_key = mode_key
        self._on_select = on_select
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(8)

        swatch = QWidget(self)
        swatch.setFixedSize(18, 18)
        swatch.setStyleSheet(f"background-color: {swatch_hex}; border: {BORDER_WIDTH}px solid {INK};")
        top.addWidget(swatch)

        title = QLabel(title_txt, self)
        title.setFont(QtFonts.label_md())
        top.addWidget(title)
        top.addStretch(1)

        self._status_badge = NeoBadge(
            "ACTIVE" if selected else "SELECT",
            self,
            variant="white" if selected else "neutral",
        )
        top.addWidget(self._status_badge)
        layout.addLayout(top)

        desc = QLabel(desc_txt, self)
        desc.setFont(QtFonts.body_sm())
        desc.setWordWrap(True)
        layout.addWidget(desc)

    def set_selected(self, selected: bool) -> None:
        self._bg = PRIMARY_YELLOW if selected else SECONDARY_BG
        self._status_badge.set_badge(
            "ACTIVE" if selected else "SELECT",
            variant="white" if selected else "neutral",
        )
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_select(self.mode_key)
            return
        super().mousePressEvent(event)


class SettingsScreen(BaseScreen):
    """Operator profile, live Cream/Paper theme switch, audio, notifications, data & About."""

    SCREEN_KEY: str = "settings"

    PREVIEW_SOUND_OPTIONS: tuple[tuple[str, str], ...] = (
        ("Quest Complete", "quest_complete"),
        ("Create Task / Quest", "create_task"),
        ("UI Click", "click"),
        ("Subtask Complete", "subtask_complete"),
        ("Level Up", "level_up"),
        ("New Achievement", "achievement_unlock"),
        ("Delete / Reset", "delete"),
        ("Validation / Error", "error"),
    )

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self._compact: bool = False
        self._selected_preview_label: str = self.PREVIEW_SOUND_OPTIONS[0][0]
        self.export_path_provider: Callable[[], str | Path | None] | None = None

        self._profile_values: dict[str, str] = {}
        self.name_edit: NeoLineEdit | None = None
        self.handle_edit: NeoLineEdit | None = None
        self.role_title_edit: NeoLineEdit | None = None
        self.email_edit: NeoLineEdit | None = None
        self.test_sound_combo: NeoComboBox | None = None
        self.test_sound_button: NeoButton | None = None
        self.sound_toggle: NeoToggle | None = None
        self.monthly_archive_toggle: NeoToggle | None = None
        self.theme_cards: dict[str, _ThemeOptionPanel] = {}
        self.notification_toggles: dict[str, NeoToggle] = {}

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = is_compact_detail_layout(width)
        if new_compact != self._compact:
            self._compact = new_compact
            self.refresh(viewport_width=width)
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (is_compact_detail_layout(self.scroll.viewport_width()),)

    def apply_theme(self, mode: str) -> None:
        for key, panel in self.theme_cards.items():
            panel.set_selected(key == mode)
        super().apply_theme(mode)

    def on_show(self, **_context: object) -> None:
        self._compact = is_compact_detail_layout(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(
        self, *, viewport_width: int | None = None, discard_draft: bool = False,
    ) -> None:
        draft = {}
        if not discard_draft:
            for field, saved in self._profile_values.items():
                current = getattr(self, f"{field}_edit").text()
                if current != saved:
                    draft[field] = current
        self.scroll.clear_content()
        self.theme_cards.clear()
        self.notification_toggles.clear()

        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(22)

        effective_width = (
            viewport_width if viewport_width is not None else self.scroll.viewport_width()
        )
        compact = is_compact_detail_layout(effective_width)
        self._compact = compact

        player = self.app.quest_service.get_player()
        summary = self.app.statistics_service.get_statistics_summary()
        lp = summary.level_progress
        st = summary.streak

        # Page Header Banner
        layout.addWidget(
            NeoPageHeader(
                eyebrow="SYSTEM CONFIGURATION",
                title_prefix="OPERATOR",
                accent_word="SETTINGS",
                subtitle=(
                    "Manage your operator dossier, canvas theme, notification alerts, "
                    "and JSON workspace data."
                ),
                parent=container,
            )
        )

        # ------------------------------------------------------------------
        # Section 01: User Profile (4 Stitch fields + Account Created)
        # ------------------------------------------------------------------
        prof_card = NeoCard(container, bg=CARD_BG, padding=22)
        prof_layout = QVBoxLayout(prof_card)
        prof_layout.setContentsMargins(0, 0, 0, 0)
        prof_layout.setSpacing(14)

        prof_hdr = QHBoxLayout()
        prof_hdr.setContentsMargins(0, 0, 0, 0)
        prof_hdr.addWidget(NeoEyebrow("01 · USER PROFILE", prof_card))
        prof_hdr.addStretch(1)
        prof_hdr.addWidget(NeoBadge(f"LVL {lp.current_level}", prof_card, variant="yellow"))
        prof_layout.addLayout(prof_hdr)
        prof_layout.addWidget(_InkRule(prof_card))

        prof_grid = QGridLayout()
        prof_grid.setContentsMargins(0, 0, 0, 0)
        prof_grid.setHorizontalSpacing(18)
        prof_grid.setVerticalSpacing(12)

        self._profile_values = {
            field: getattr(player, field) for field in ("name", "handle", "role_title", "email")
        }
        for field, value in self._profile_values.items():
            setattr(self, f"{field}_edit", NeoLineEdit(draft.get(field, value), prof_card))

        profile_fields = [
            ("DISPLAY NAME *", self.name_edit),
            ("OPERATOR HANDLE", self.handle_edit),
            ("ROLE / RANK TITLE", self.role_title_edit),
            ("EMAIL", self.email_edit),
        ]
        for idx, (label_text, edit) in enumerate(profile_fields):
            edit.returnPressed.connect(self._handle_save_profile)
            r = idx if compact else idx // 2
            c = 0 if compact else idx % 2
            cell = QVBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(6)
            lbl = QLabel(label_text, prof_card)
            lbl.setFont(QtFonts.label_eyebrow())
            cell.addWidget(lbl)
            cell.addWidget(edit)
            prof_grid.addLayout(cell, r, c)
        if not compact:
            prof_grid.setColumnStretch(0, 1)
            prof_grid.setColumnStretch(1, 1)
        prof_layout.addLayout(prof_grid)

        created_row = _BorderedPanel(SECONDARY_BG, prof_card, padx=12, pady=7)
        created_layout = QHBoxLayout(created_row)
        created_layout.setContentsMargins(0, 0, 0, 0)
        created_lbl = QLabel(
            f"ACCOUNT CREATED: {format_editorial_date(player.created_at)}  ({player.created_at})",
            created_row,
        )
        created_lbl.setFont(QtFonts.mono_sm())
        created_lbl.setWordWrap(True)
        created_layout.addWidget(created_lbl)
        prof_layout.addWidget(created_row)

        reassure_lbl = QLabel(
            "Updating profile identity does not alter quest history, XP, level, or streaks.",
            prof_card,
        )
        reassure_lbl.setFont(QtFonts.body_sm())
        reassure_lbl.setProperty("role", "muted")
        reassure_lbl.setWordWrap(True)

        save_btn = NeoButton(
            "SAVE PROFILE ->",
            prof_card,
            command=self._handle_save_profile,
            click_sound=None,
            variant="primary",
            padx=16,
            pady=8,
        )
        if compact:
            prof_layout.addWidget(reassure_lbl)
            prof_layout.addWidget(save_btn, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            footer = QHBoxLayout()
            footer.setContentsMargins(0, 0, 0, 0)
            footer.setSpacing(12)
            footer.addWidget(reassure_lbl, 1)
            footer.addWidget(save_btn, 0)
            prof_layout.addLayout(footer)

        layout.addWidget(prof_card)

        # ------------------------------------------------------------------
        # Section 02: Theme Preference (Stitch Cream vs High-Contrast Paper)
        # ------------------------------------------------------------------
        theme_card = NeoCard(container, bg=CARD_BG, padding=22)
        theme_layout = QVBoxLayout(theme_card)
        theme_layout.setContentsMargins(0, 0, 0, 0)
        theme_layout.setSpacing(14)

        theme_layout.addWidget(NeoEyebrow("02 · THEME PREFERENCE", theme_card), 0, Qt.AlignmentFlag.AlignLeft)
        theme_layout.addWidget(_InkRule(theme_card))

        t_grid = QGridLayout()
        t_grid.setContentsMargins(0, 0, 0, 0)
        t_grid.setHorizontalSpacing(16)
        t_grid.setVerticalSpacing(10)

        theme_specs = [
            (
                "cream",
                "ARCHIVAL CREAM (DEFAULT)",
                "Warm #FAF7F0 editorial canvas with #FFD400 focal accents.",
                CREAM_BG,
            ),
            (
                "paper",
                "HIGH-CONTRAST PAPER",
                "Pure #FFFFFF surfaces with maximum ink separation.",
                PAPER_BG,
            ),
        ]
        for idx, (mode_key, title_txt, desc_txt, swatch_hex) in enumerate(theme_specs):
            opt = _ThemeOptionPanel(
                mode_key=mode_key,
                title_txt=title_txt,
                desc_txt=desc_txt,
                swatch_hex=swatch_hex,
                selected=(player.theme_preference == mode_key),
                on_select=self._handle_theme_change,
                parent=theme_card,
            )
            self.theme_cards[mode_key] = opt
            r = idx if compact else 0
            c = 0 if compact else idx
            t_grid.addWidget(opt, r, c)
        if not compact:
            t_grid.setColumnStretch(0, 1)
            t_grid.setColumnStretch(1, 1)
        theme_layout.addLayout(t_grid)

        layout.addWidget(theme_card)

        # ------------------------------------------------------------------
        # Section 03: Audio & Notification Preferences
        # ------------------------------------------------------------------
        notif_card = NeoCard(container, bg=CARD_BG, padding=22)
        notif_layout = QVBoxLayout(notif_card)
        notif_layout.setContentsMargins(0, 0, 0, 0)
        notif_layout.setSpacing(12)

        notif_layout.addWidget(
            NeoEyebrow("03 · AUDIO & NOTIFICATION PREFERENCES", notif_card),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )
        notif_layout.addWidget(_InkRule(notif_card))

        snd_row = _BorderedPanel(SECONDARY_BG, notif_card, padx=14, pady=12)
        snd_copy = QVBoxLayout()
        snd_copy.setContentsMargins(0, 0, 0, 0)
        snd_copy.setSpacing(2)
        snd_title = QLabel("TACTILE SOUND EFFECTS", snd_row)
        snd_title.setFont(QtFonts.label_md())
        snd_desc = QLabel(
            "Play mechanical clicks, subtask latches, completion chimes, and fanfares "
            "from customizable .wav files in assets/sounds/.",
            snd_row,
        )
        snd_desc.setFont(QtFonts.body_sm())
        snd_desc.setProperty("role", "muted")
        snd_desc.setWordWrap(True)
        snd_copy.addWidget(snd_title)
        snd_copy.addWidget(snd_desc)

        snd_controls = QHBoxLayout()
        snd_controls.setContentsMargins(0, 0, 0, 0)
        snd_controls.setSpacing(8)

        self.test_sound_combo = NeoComboBox(
            [label for label, _slot in self.PREVIEW_SOUND_OPTIONS],
            snd_row,
        )
        self.test_sound_combo.setMinimumWidth(180)
        current_idx = self.test_sound_combo.findText(self._selected_preview_label)
        if current_idx >= 0:
            self.test_sound_combo.setCurrentIndex(current_idx)
        self.test_sound_combo.currentTextChanged.connect(self._on_preview_combo_changed)
        snd_controls.addWidget(self.test_sound_combo)

        self.test_sound_button = NeoButton(
            "TEST SOUND",
            snd_row,
            command=self._handle_test_sound,
            click_sound=None,
            variant="yellow_hover",
            padx=10,
            pady=4,
        )
        snd_controls.addWidget(self.test_sound_button)

        self.sound_toggle = NeoToggle(
            snd_row,
            value=player.sound_enabled,
            on_change=self._handle_sound_toggle,
        )
        snd_controls.addWidget(self.sound_toggle)

        if compact:
            sr_layout = QVBoxLayout(snd_row)
            sr_layout.setContentsMargins(0, 0, 0, 0)
            sr_layout.setSpacing(10)
            sr_layout.addLayout(snd_copy)
            sr_layout.addLayout(snd_controls)
        else:
            sr_layout = QHBoxLayout(snd_row)
            sr_layout.setContentsMargins(0, 0, 0, 0)
            sr_layout.setSpacing(14)
            sr_layout.addLayout(snd_copy, 1)
            sr_layout.addLayout(snd_controls, 0)
        notif_layout.addWidget(snd_row)

        notif_rows = [
            (
                "notify_daily_briefing",
                "DAILY MISSION BRIEFING",
                "Startup summary of active quests and due or overdue deadlines.",
                player.notify_daily_briefing,
            ),
            (
                "notify_streak_alert",
                "STREAK EXPIRATION ALERT",
                "Highlight header status 3 hours before midnight if no daily task is logged.",
                player.notify_streak_alert,
            ),
            (
                "notify_xp_milestone",
                "XP MILESTONE & LEVEL-UP ALERTS",
                "Show banner notifications when unlocking badges or leveling up.",
                player.notify_xp_milestone,
            ),
        ]
        for field_key, title_txt, desc_txt, current_val in notif_rows:
            n_row = _BorderedPanel(SECONDARY_BG, notif_card, padx=14, pady=12)
            nr_layout = QHBoxLayout(n_row)
            nr_layout.setContentsMargins(0, 0, 0, 0)
            nr_layout.setSpacing(14)

            copy_col = QVBoxLayout()
            copy_col.setContentsMargins(0, 0, 0, 0)
            copy_col.setSpacing(2)
            nt = QLabel(title_txt, n_row)
            nt.setFont(QtFonts.label_md())
            nd = QLabel(desc_txt, n_row)
            nd.setFont(QtFonts.body_sm())
            nd.setProperty("role", "muted")
            nd.setWordWrap(True)
            copy_col.addWidget(nt)
            copy_col.addWidget(nd)
            nr_layout.addLayout(copy_col, 1)

            toggle = NeoToggle(
                n_row,
                value=current_val,
                on_change=lambda val, k=field_key: self._handle_notification_toggle(k, val),
            )
            self.notification_toggles[field_key] = toggle
            nr_layout.addWidget(toggle, 0, Qt.AlignmentFlag.AlignVCenter)
            notif_layout.addWidget(n_row)

        layout.addWidget(notif_card)

        monthly = self.app.quest_service.get_monthly_archive_settings()
        archive_card = NeoCard(container, bg=CARD_BG, padding=22)
        archive_layout = QVBoxLayout(archive_card)
        archive_layout.setContentsMargins(0, 0, 0, 0)
        archive_layout.setSpacing(12)
        archive_layout.addWidget(NeoEyebrow("04 · Quest management", archive_card))
        archive_layout.addWidget(_InkRule(archive_card))
        archive_row = QHBoxLayout()
        archive_title = QLabel("Auto-Archive Monthly Quests", archive_card)
        archive_title.setFont(QtFonts.label_md())
        archive_title.setWordWrap(True)
        archive_row.addWidget(archive_title, 1)
        self.monthly_archive_toggle = NeoToggle(
            archive_card, value=monthly.enabled, on_change=self._handle_monthly_archive_toggle,
        )
        self.monthly_archive_toggle.setAccessibleName(archive_title.text())
        archive_row.addWidget(self.monthly_archive_toggle)
        archive_layout.addLayout(archive_row)
        helper = QLabel(
            "Each month, archive older normal quests. Daily quests and work scheduled "
            "for this month or later stay active.",
            archive_card,
        )
        helper.setFont(QtFonts.body_sm())
        helper.setProperty("role", "muted")
        helper.setWordWrap(True)
        archive_layout.addWidget(helper)
        processed = (date.fromisoformat(monthly.last_month + "-01").strftime("%B %Y")
                     if monthly.last_month else "Never")
        status = QLabel(f"LAST PROCESSED   {processed.upper()}", archive_card)
        status.setFont(QtFonts.mono_sm())
        archive_layout.addWidget(status)
        layout.addWidget(archive_card)

        # ------------------------------------------------------------------
        # Section 05: Data Management (Export JSON + NeoModal Reset)
        # ------------------------------------------------------------------
        data_card = NeoCard(container, bg=CARD_BG, padding=22)
        data_layout = QVBoxLayout(data_card)
        data_layout.setContentsMargins(0, 0, 0, 0)
        data_layout.setSpacing(14)

        data_hdr = QHBoxLayout()
        data_hdr.setContentsMargins(0, 0, 0, 0)
        data_hdr.addWidget(NeoEyebrow("05 · DATA MANAGEMENT", data_card, square_color=ERROR_RED))
        data_hdr.addStretch(1)
        data_hdr.addWidget(NeoBadge("JSON SCHEMA v2", data_card, variant="neutral"))
        data_layout.addLayout(data_hdr)
        data_layout.addWidget(_InkRule(data_card))

        export_box = _BorderedPanel(SECONDARY_BG, data_card, padx=16, pady=14)
        exp_copy = QVBoxLayout()
        exp_copy.setContentsMargins(0, 0, 0, 0)
        exp_copy.setSpacing(3)
        exp_title = QLabel("EXPORT WORKSPACE DATA", export_box)
        exp_title.setFont(QtFonts.label_md())
        exp_desc = QLabel(
            "Download a validated JSON backup of all quests, subtasks, XP logs, "
            "streaks, and achievement history.",
            export_box,
        )
        exp_desc.setFont(QtFonts.body_sm())
        exp_desc.setProperty("role", "muted")
        exp_desc.setWordWrap(True)
        exp_copy.addWidget(exp_title)
        exp_copy.addWidget(exp_desc)

        export_btn = NeoButton(
            "EXPORT DATA",
            export_box,
            command=self._handle_export_data,
            click_sound=None,
            variant="yellow_hover",
            padx=16,
            pady=8,
        )
        if compact:
            el = QVBoxLayout(export_box)
            el.setContentsMargins(0, 0, 0, 0)
            el.setSpacing(10)
            el.addLayout(exp_copy)
            el.addWidget(export_btn, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            el = QHBoxLayout(export_box)
            el.setContentsMargins(0, 0, 0, 0)
            el.setSpacing(14)
            el.addLayout(exp_copy, 1)
            el.addWidget(export_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        data_layout.addWidget(export_box)

        reset_box = _BorderedPanel(ERROR_BG, data_card, padx=16, pady=14)
        rst_copy = QVBoxLayout()
        rst_copy.setContentsMargins(0, 0, 0, 0)
        rst_copy.setSpacing(3)
        rst_title = QLabel("RESET ALL PROGRESS", reset_box)
        rst_title.setFont(QtFonts.label_md())
        rst_desc = QLabel(
            f"Permanently erase {format_xp(lp.total_xp)}, your {st.current_streak}-day streak, "
            "achievements, and all active/completed quests. Cannot be undone.",
            reset_box,
        )
        rst_desc.setFont(QtFonts.body_sm())
        rst_desc.setWordWrap(True)
        rst_copy.addWidget(rst_title)
        rst_copy.addWidget(rst_desc)

        reset_btn = NeoButton(
            "RESET PROGRESS",
            reset_box,
            command=self._handle_reset_progress,
            click_sound=None,
            variant="destructive",
            padx=16,
            pady=8,
        )
        if compact:
            rl = QVBoxLayout(reset_box)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(10)
            rl.addLayout(rst_copy)
            rl.addWidget(reset_btn, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            rl = QHBoxLayout(reset_box)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(14)
            rl.addLayout(rst_copy, 1)
            rl.addWidget(reset_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        data_layout.addWidget(reset_box)

        layout.addWidget(data_card)

        # ------------------------------------------------------------------
        # Section 06: About badQuester
        # ------------------------------------------------------------------
        about_card = NeoCard(container, bg=CARD_BG, padding=22)
        about_layout = QVBoxLayout(about_card)
        about_layout.setContentsMargins(0, 0, 0, 0)
        about_layout.setSpacing(14)

        about_hdr = QHBoxLayout()
        about_hdr.setContentsMargins(0, 0, 0, 0)
        about_hdr.addWidget(NeoEyebrow("06 · ABOUT APPLICATION", about_card))
        about_hdr.addStretch(1)
        about_hdr.addWidget(NeoBadge(f"VERSION {APP_VERSION}", about_card, variant="yellow"))
        about_layout.addLayout(about_hdr)
        about_layout.addWidget(_InkRule(about_card))

        about_row = QHBoxLayout()
        about_row.setContentsMargins(0, 0, 0, 0)
        about_row.setSpacing(12)

        logo_pix = load_pixmap(
            "icons",
            "badquester.png",
            width=48,
            height=48,
            dpr=self.devicePixelRatioF(),
        )
        if not logo_pix.isNull():
            logo_lbl = QLabel(about_card)
            logo_lbl.setPixmap(logo_pix)
            logo_lbl.setFixedSize(48, 48)
            about_row.addWidget(logo_lbl, 0, Qt.AlignmentFlag.AlignTop)

        about_copy = QVBoxLayout()
        about_copy.setContentsMargins(0, 0, 0, 0)
        about_copy.setSpacing(4)
        app_lbl = QLabel(APP_NAME, about_card)
        app_lbl.setFont(QtFonts.headline_sm())
        about_desc = QLabel(
            "badQuester turns everyday tasks and long-term goals into structured quests "
            "with split-XP subtasks, deadlines, milestone achievements, linear 100-XP leveling, "
            "and local calendar streaks — built with Python, PySide6, and JSON persistence.",
            about_card,
        )
        about_desc.setFont(QtFonts.body_md())
        about_desc.setProperty("role", "muted")
        about_desc.setWordWrap(True)
        about_copy.addWidget(app_lbl)
        about_copy.addWidget(about_desc)
        about_row.addLayout(about_copy, 1)
        about_layout.addLayout(about_row)

        meta_row = NeoFlowLayout(h_spacing=8, v_spacing=6)
        for tag in ("PYTHON + PYSIDE6", "JSON STORAGE v2", "STITCH PARITY", f"RELEASE v{APP_VERSION}"):
            meta_row.addWidget(NeoBadge(tag, about_card, variant="neutral"))
        about_layout.addLayout(meta_row)

        layout.addWidget(about_card)
        layout.addStretch(1)
        # Publish the compact layout's size hint before the scroll area measures it.
        layout.activate()
        container.updateGeometry()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    # ------------------------------------------------------------------
    # Action Handlers
    # ------------------------------------------------------------------

    def _on_preview_combo_changed(self, text: str) -> None:
        self._selected_preview_label = text
        play_ui_sound("click")

    def _handle_save_profile(self) -> None:
        if (
            self.name_edit is None
            or self.handle_edit is None
            or self.role_title_edit is None
            or self.email_edit is None
        ):
            return
        try:
            updated = self.app.quest_service.update_player_profile(
                name=self.name_edit.text(),
                handle=self.handle_edit.text(),
                role_title=self.role_title_edit.text(),
                email=self.email_edit.text(),
            )
            self.app.refresh_shell_status()
            self.app.show_toast(
                updated.name, title="Profile saved",
                kind="success",
            )
            self.refresh(discard_draft=True)
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_save_name(self) -> None:
        self._handle_save_profile()

    def _handle_theme_change(self, mode: str) -> None:
        try:
            self.app.quest_service.update_preferences(theme_preference=mode)
            play_ui_sound("click")
            self.app.apply_theme_preference(mode)
            label = "High-Contrast Paper" if mode == "paper" else "Archival Cream"
            self.app.show_toast(label, title="Theme applied")
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_sound_toggle(self, value: bool) -> None:
        try:
            self.app.quest_service.update_preferences(sound_enabled=value)
            self.app.sound_manager.set_enabled(value)
            if value:
                self.app.sound_manager.play("subtask_complete")
            state_txt = "On" if value else "Muted"
            self.app.show_toast(
                state_txt, title="Sound effects",
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _selected_preview_sound(self) -> tuple[str, str]:
        chosen_label = (
            self.test_sound_combo.currentText()
            if self.test_sound_combo is not None
            else self._selected_preview_label
        )
        for label, slot_key in self.PREVIEW_SOUND_OPTIONS:
            if label == chosen_label:
                return label, slot_key
        return self.PREVIEW_SOUND_OPTIONS[0]

    def _handle_test_sound(self) -> None:
        if not self.app.sound_manager.enabled:
            self.app.show_toast(
                "Turn on sound effects to hear a preview.",
                kind="info", title="Sound is muted",
            )
            return
        slot_label, slot_key = self._selected_preview_sound()
        self.app.sound_manager.reset_priority_lock()
        self.app.sound_manager.play(slot_key)
        self.app.show_toast(slot_label, title="Sound preview", kind="info")

    def _handle_monthly_archive_toggle(self, value: bool) -> None:
        try:
            self.app.quest_service.set_monthly_archive_enabled(value)
        except QuestServiceError as exc:
            if self.monthly_archive_toggle is not None:
                self.monthly_archive_toggle.set_value(not value)
            self.app.show_toast(str(exc), kind="error")
            return
        self.app.refresh_shell_status()
        self.app.show_toast(
            "Monthly archiving enabled." if value else "Monthly archiving disabled.",
            title="Quest management",
        )

    def _handle_notification_toggle(self, field_key: str, value: bool) -> None:
        try:
            kwargs = {field_key: value}
            self.app.quest_service.update_preferences(**kwargs)  # type: ignore[arg-type]
            self.app.refresh_shell_status()
            preference = {
                "notify_daily_briefing": "Daily briefing",
                "notify_streak_alert": "Streak reminders",
                "notify_xp_milestone": "XP and level alerts",
            }[field_key]
            self.app.show_toast(
                f"{preference} · {'On' if value else 'Off'}", title="Notifications updated",
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_export_data(self) -> None:
        if self.export_path_provider is not None:
            chosen = self.export_path_provider()
        else:
            default_name = f"badQuester_backup_{date.today().isoformat()}.json"
            chosen, _selected_filter = QFileDialog.getSaveFileName(
                self.app,
                "Export badQuester Data Backup",
                default_name,
                "JSON Files (*.json);;All Files (*.*)",
            )

        if not chosen:
            return

        try:
            dest = self.app.quest_service.export_data(chosen)
            self.app.show_toast(
                dest.name, title="Data exported",
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error", title="Export failed")

    def _handle_reset_progress(self) -> None:
        summary = self.app.statistics_service.get_statistics_summary()
        lp = summary.level_progress
        st = summary.streak
        active_total = summary.active_normal_quests_count + summary.active_daily_quests_count
        ach_count = (
            summary.achievement_summary.unlocked_count
            if summary.achievement_summary is not None
            else 0
        )

        warning = (
            "WARNING: This action will permanently erase all badQuester progress!\n\n"
            f"• {format_xp(lp.total_xp)} (Level {lp.current_level})\n"
            f"• Current Streak: {st.current_streak} day(s) / Longest Streak: {st.longest_streak} day(s)\n"
            f"• {active_total} active quest(s), {summary.total_completions} completion(s), "
            f"and {ach_count} unlocked badge(s)\n\n"
            "Export a backup first if you want to keep your records.\n"
            "Are you sure you want to reset all progress?"
        )
        confirmed = self.app.confirm_action(
            "Reset all QUEST progress?",
            warning,
            confirm_text="CONFIRM RESET",
            variant="destructive",
            eyebrow="PERMANENT DATA WIPE",
        )
        if not confirmed:
            return

        try:
            self.app.quest_service.reset_progress(player_name="Player")
            self.app.sound_manager.set_enabled(True)
            play_ui_sound("delete")
            self.app.apply_theme_preference("cream")
            self.app.refresh_shell_status()
            self.app.show_toast(
                "Your data is back to its initial state.", title="Progress reset",
                kind="success",
            )
            self.refresh(discard_draft=True)
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error", title="Reset failed")
