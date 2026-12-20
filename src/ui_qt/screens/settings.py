"""Screen 07 — Settings (PySide6) matching Google Stitch `07-settings.html`."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from src.ui_qt.theme.manager import ThemeManager
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QSignalBlocker, Qt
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
from src.ui_qt.assets import brand_emblem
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
from src.ui_shared.app_identity import APP_VERSION
from src.ui_shared.formatting import format_editorial_date, format_xp
from src.ui_shared import i18n
from src.ui_shared.layout import is_compact_detail_layout
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    CREAM_BG,
    ERROR_BG,
    ERROR_RED,
    INK,
    DARK_BG,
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
        self._swatch = swatch
        self._swatch_hex = swatch_hex
        top.addWidget(swatch)

        title = QLabel(i18n.quests.text(title_txt), self)
        title.setFont(QtFonts.label_md())
        title.setWordWrap(True)
        top.addWidget(title, 1)
        top.addStretch(1)

        self._status_badge = NeoBadge(
            i18n.quests.text("theme_active" if selected else "theme_select"),
            self,
            variant="white" if selected else "neutral",
        )
        top.addWidget(self._status_badge)
        layout.addLayout(top)

        desc = QLabel(i18n.quests.text(desc_txt), self)
        desc.setFont(QtFonts.body_sm())
        desc.setWordWrap(True)
        layout.addWidget(desc)
        self._copy_labels = (title, desc)
        self.set_selected(selected)

    def set_selected(self, selected: bool) -> None:
        self._bg = PRIMARY_YELLOW if selected else SECONDARY_BG
        colors = ThemePalette.colors()
        border = colors.on_bright if selected else colors.border
        self._swatch.setStyleSheet(f"background: {self._swatch_hex}; border: 2px solid {border};")
        for label in self._copy_labels:
            label.setStyleSheet(f"color: {colors.on_bright if selected else colors.ink};")
        self._status_badge.set_badge(
            i18n.quests.text("theme_active" if selected else "theme_select"),
            variant="white" if selected else "neutral",
        )
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_select(self.mode_key)
            return
        super().mousePressEvent(event)


class SettingsScreen(BaseScreen):
    """Operator profile, live Light/Dark theme switch, audio, notifications, data & About."""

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
        self._selected_preview_label: str = self.PREVIEW_SOUND_OPTIONS[0][1]
        self.export_path_provider: Callable[[], str | Path | None] | None = None

        self._profile_values: dict[str, str] = {}
        self.name_edit: NeoLineEdit | None = None
        self.handle_edit: NeoLineEdit | None = None
        self.role_title_edit: NeoLineEdit | None = None
        self.email_edit: NeoLineEdit | None = None
        self.language_combo: NeoComboBox | None = None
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

        snapshot = self.app.dashboard_snapshot()
        player = snapshot.player
        summary = snapshot.summary
        lp = summary.level_progress
        st = summary.streak

        # Page Header Banner
        layout.addWidget(
            NeoPageHeader(
                eyebrow=i18n.quests.text("SYSTEM CONFIGURATION"),
                title_prefix=i18n.quests.text("settings_prefix"),
                accent_word=i18n.quests.text("settings_accent"),
                subtitle=i18n.quests.text("Manage your operator dossier, canvas theme, notification alerts, and JSON workspace data."),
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
        prof_hdr.addWidget(NeoEyebrow(i18n.quests.text("01 · USER PROFILE"), prof_card))
        prof_hdr.addStretch(1)
        prof_hdr.addWidget(NeoBadge(i18n.quests.template("level", lp.current_level), prof_card, variant="yellow"))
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
        self.email_edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.email_edit.setAlignment(Qt.AlignmentFlag.AlignLeft)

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
            lbl = QLabel(i18n.quests.text(label_text), prof_card)
            edit.setAccessibleName(lbl.text())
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
            i18n.quests.template("account_created", format_editorial_date(player.created_at), i18n.quests.ltr(player.created_at)),
            created_row,
        )
        created_lbl.setFont(QtFonts.mono_sm())
        created_lbl.setWordWrap(True)
        created_layout.addWidget(created_lbl)
        prof_layout.addWidget(created_row)

        reassure_lbl = QLabel(
            i18n.quests.text("Updating profile identity does not alter quest history, XP, level, or streaks."),
            prof_card,
        )
        reassure_lbl.setFont(QtFonts.body_sm())
        ThemeManager.mute(reassure_lbl)
        reassure_lbl.setWordWrap(True)

        save_btn = NeoButton(
            i18n.quests.text("SAVE PROFILE ->"),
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

        theme_layout.addWidget(NeoEyebrow(i18n.quests.text("02 · THEME PREFERENCE"), theme_card), 0, Qt.AlignmentFlag.AlignLeading)
        theme_layout.addWidget(_InkRule(theme_card))

        language_row = QHBoxLayout()
        language_label = QLabel(i18n.core.SHELL["language"], theme_card)
        language_label.setFont(QtFonts.label_md())
        language_row.addWidget(language_label, 1)
        if self.language_combo is None:
            self.language_combo = NeoComboBox([], theme_card)
            self.language_combo.addItem("English", "en")
            self.language_combo.addItem("العربية", "ar")
            self.language_combo.currentIndexChanged.connect(self._handle_language_change)
        combo = self.language_combo
        combo.setParent(theme_card)
        combo.setFont(QtFonts.label_md())
        combo.setAccessibleName(language_label.text())
        combo.setMinimumWidth(160)
        self._saved_language = snapshot.language
        with QSignalBlocker(combo):
            combo.setCurrentIndex(combo.findData(self._saved_language))
        combo.show()
        language_row.addWidget(combo)
        theme_layout.addLayout(language_row)

        t_grid = QGridLayout()
        t_grid.setContentsMargins(0, 0, 0, 0)
        t_grid.setHorizontalSpacing(16)
        t_grid.setVerticalSpacing(10)

        theme_specs = [
            (
                "light",
                "Light",
                "Warm #FAF7F0 editorial canvas with #FFD400 focal accents.",
                CREAM_BG,
            ),
            (
                "dark",
                "Dark",
                "Obsidian #121216 with crisp light borders.",
                DARK_BG,
            ),
        ]
        for idx, (mode_key, title_txt, desc_txt, swatch_hex) in enumerate(theme_specs):
            opt = _ThemeOptionPanel(
                mode_key=mode_key,
                title_txt=title_txt,
                desc_txt=desc_txt,
                swatch_hex=swatch_hex,
                selected=(self.app.theme_manager.mode == mode_key),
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
            NeoEyebrow(i18n.quests.text("03 · AUDIO & NOTIFICATION PREFERENCES"), notif_card),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )
        notif_layout.addWidget(_InkRule(notif_card))

        snd_row = _BorderedPanel(SECONDARY_BG, notif_card, padx=14, pady=12)
        snd_copy = QVBoxLayout()
        snd_copy.setContentsMargins(0, 0, 0, 0)
        snd_copy.setSpacing(2)
        snd_title = QLabel(i18n.quests.text("TACTILE SOUND EFFECTS"), snd_row)
        snd_title.setFont(QtFonts.label_md())
        snd_title.setWordWrap(True)
        snd_desc = QLabel(
            i18n.quests.text("sound_files_hint"),
            snd_row,
        )
        snd_desc.setFont(QtFonts.body_sm())
        ThemeManager.mute(snd_desc)
        snd_desc.setWordWrap(True)
        snd_copy.addWidget(snd_title)
        snd_copy.addWidget(snd_desc)

        snd_controls = QHBoxLayout()
        snd_controls.setContentsMargins(0, 0, 0, 0)
        snd_controls.setSpacing(8)

        self.test_sound_combo = NeoComboBox(
            [],
            snd_row,
        )
        self.test_sound_combo.setMinimumWidth(180)
        for sound_label, slot in self.PREVIEW_SOUND_OPTIONS:
            self.test_sound_combo.addItem(i18n.quests.text(sound_label), slot)
        self.test_sound_combo.setAccessibleName(i18n.quests.text("Sound preview"))
        current_idx = self.test_sound_combo.findData(self._selected_preview_label)
        if current_idx >= 0:
            self.test_sound_combo.setCurrentIndex(current_idx)
        self.test_sound_combo.currentIndexChanged.connect(self._on_preview_combo_changed)
        snd_controls.addWidget(self.test_sound_combo)

        self.test_sound_button = NeoButton(
            i18n.quests.text("TEST SOUND"),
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
        self.sound_toggle.setAccessibleName(snd_title.text())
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
            nt = QLabel(i18n.quests.text(title_txt), n_row)
            nt.setFont(QtFonts.label_md())
            nt.setWordWrap(True)
            nd = QLabel(i18n.quests.text(desc_txt), n_row)
            nd.setFont(QtFonts.body_sm())
            ThemeManager.mute(nd)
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
            toggle.setAccessibleName(nt.text())
            nr_layout.addWidget(toggle, 0, Qt.AlignmentFlag.AlignVCenter)
            notif_layout.addWidget(n_row)

        layout.addWidget(notif_card)

        monthly = snapshot.monthly
        archive_card = NeoCard(container, bg=CARD_BG, padding=22)
        archive_layout = QVBoxLayout(archive_card)
        archive_layout.setContentsMargins(0, 0, 0, 0)
        archive_layout.setSpacing(12)
        archive_layout.addWidget(NeoEyebrow(i18n.quests.text("04 · Quest management"), archive_card))
        archive_layout.addWidget(_InkRule(archive_card))
        archive_row = QHBoxLayout()
        archive_title = QLabel(i18n.quests.text("Auto-Archive Monthly Quests"), archive_card)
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
            i18n.quests.text("Each month, archive older normal quests. Daily quests and work scheduled for this month or later stay active."),
            archive_card,
        )
        helper.setFont(QtFonts.body_sm())
        ThemeManager.mute(helper)
        helper.setWordWrap(True)
        archive_layout.addWidget(helper)
        processed = (format_editorial_date(monthly.last_month + "-01")
                     if monthly.last_month else i18n.quests.text("Never"))
        status = QLabel(i18n.quests.template("processed", processed), archive_card)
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
        data_hdr.addWidget(NeoEyebrow(i18n.quests.text("05 · DATA MANAGEMENT"), data_card, square_color=ERROR_RED))
        data_hdr.addStretch(1)
        data_hdr.addWidget(NeoBadge(i18n.quests.text("JSON SCHEMA v2"), data_card, variant="neutral"))
        data_layout.addLayout(data_hdr)
        data_layout.addWidget(_InkRule(data_card))

        export_box = _BorderedPanel(SECONDARY_BG, data_card, padx=16, pady=14)
        exp_copy = QVBoxLayout()
        exp_copy.setContentsMargins(0, 0, 0, 0)
        exp_copy.setSpacing(3)
        exp_title = QLabel(i18n.quests.text("EXPORT WORKSPACE DATA"), export_box)
        exp_title.setFont(QtFonts.label_md())
        exp_desc = QLabel(
            i18n.quests.text("Download a validated JSON backup of all quests, subtasks, XP logs, streaks, and achievement history."),
            export_box,
        )
        exp_desc.setFont(QtFonts.body_sm())
        ThemeManager.mute(exp_desc)
        exp_desc.setWordWrap(True)
        exp_copy.addWidget(exp_title)
        exp_copy.addWidget(exp_desc)

        export_btn = NeoButton(
            i18n.quests.text("EXPORT DATA"),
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
        rst_title = QLabel(i18n.quests.text("RESET ALL PROGRESS"), reset_box)
        rst_title.setFont(QtFonts.label_md())
        rst_desc = QLabel(
            i18n.quests.template("reset_summary", format_xp(lp.total_xp), st.current_streak),
            reset_box,
        )
        rst_desc.setFont(QtFonts.body_sm())
        rst_desc.setWordWrap(True)
        rst_copy.addWidget(rst_title)
        rst_copy.addWidget(rst_desc)

        reset_btn = NeoButton(
            i18n.quests.text("RESET PROGRESS"),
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
        about_hdr.addWidget(NeoEyebrow(i18n.quests.text("06 · ABOUT APPLICATION"), about_card))
        about_hdr.addStretch(1)
        about_hdr.addWidget(NeoBadge(i18n.quests.template("release", i18n.core.digits(APP_VERSION)), about_card, variant="yellow"))
        about_layout.addLayout(about_hdr)
        about_layout.addWidget(_InkRule(about_card))

        about_row = QHBoxLayout()
        about_row.setContentsMargins(0, 0, 0, 0)
        about_row.setSpacing(12)

        about_row.addWidget(brand_emblem(about_card, 48), 0, Qt.AlignmentFlag.AlignTop)

        about_copy = QVBoxLayout()
        about_copy.setContentsMargins(0, 0, 0, 0)
        about_copy.setSpacing(4)
        app_lbl = QLabel(i18n.core.SHELL["app_name"], about_card)
        app_lbl.setFont(QtFonts.headline_sm())
        about_desc = QLabel(
            i18n.quests.text("badQuester turns everyday tasks and long-term goals into structured quests with split-XP subtasks, deadlines, milestone achievements, linear 100-XP leveling, and local calendar streaks — built with Python, PySide6, and JSON persistence."),
            about_card,
        )
        about_desc.setFont(QtFonts.body_md())
        ThemeManager.mute(about_desc)
        about_desc.setWordWrap(True)
        about_copy.addWidget(app_lbl)
        about_copy.addWidget(about_desc)
        about_row.addLayout(about_copy, 1)
        about_layout.addLayout(about_row)

        meta_row = NeoFlowLayout(h_spacing=8, v_spacing=6)
        for tag in (i18n.quests.text("PYTHON + PYSIDE6"), i18n.quests.text("JSON STORAGE v2"), i18n.quests.text("STITCH PARITY"), i18n.quests.template("release", i18n.core.digits(APP_VERSION))):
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

    def _on_preview_combo_changed(self, _index: int) -> None:
        self._selected_preview_label = self.test_sound_combo.currentData()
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
                updated.name, title=i18n.quests.text("Profile saved"),
                kind="success",
            )
            self.refresh(discard_draft=True)
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_save_name(self) -> None:
        self._handle_save_profile()

    def _handle_language_change(self, _index: int) -> None:
        combo = self.language_combo
        if combo is None:
            return
        try:
            self.app.quest_service.set_language(combo.currentData())
        except QuestServiceError as exc:
            with QSignalBlocker(combo):
                combo.setCurrentIndex(combo.findData(self._saved_language))
            self.app.show_toast(i18n.core.error_text(exc), kind="error")
            return
        self._saved_language = combo.currentData()
        play_ui_sound("click")
        self.app.apply_language(self._saved_language)
        self.app.show_toast(i18n.core.SHELL["language_saved"], kind="info")

    def _handle_theme_change(self, mode: str) -> None:
        previous = self.app.theme_manager.mode
        if mode == previous:
            return
        self.app.preview_theme(mode)
        try:
            self.app.quest_service.update_preferences(theme_preference=mode)
            play_ui_sound("click")
            self.app.apply_theme_preference(mode)
            label = "Dark" if mode == "dark" else "Light"
            self.app.show_toast(i18n.quests.text(label), title=i18n.quests.text("Theme applied"))
        except QuestServiceError as exc:
            self.app.preview_theme(previous)
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_sound_toggle(self, value: bool) -> None:
        try:
            self.app.quest_service.update_preferences(sound_enabled=value)
            self.app.sound_manager.set_enabled(value)
            if value:
                self.app.sound_manager.play("subtask_complete")
            state_txt = i18n.quests.text("On" if value else "Muted")
            self.app.show_toast(
                state_txt, title=i18n.quests.text("Sound effects"),
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _selected_preview_sound(self) -> tuple[str, str]:
        chosen_label = (
            self.test_sound_combo.currentData()
            if self.test_sound_combo is not None
            else self._selected_preview_label
        )
        for label, slot_key in self.PREVIEW_SOUND_OPTIONS:
            if slot_key == chosen_label:
                return i18n.quests.text(label), slot_key
        label, slot_key = self.PREVIEW_SOUND_OPTIONS[0]
        return i18n.quests.text(label), slot_key

    def _handle_test_sound(self) -> None:
        if not self.app.sound_manager.enabled:
            self.app.show_toast(
                i18n.quests.text("Turn on sound effects to hear a preview."),
                kind="info", title=i18n.quests.text("Sound is muted"),
            )
            return
        slot_label, slot_key = self._selected_preview_sound()
        self.app.sound_manager.reset_priority_lock()
        self.app.sound_manager.play(slot_key)
        self.app.show_toast(slot_label, title=i18n.quests.text("Sound preview"), kind="info")

    def _handle_monthly_archive_toggle(self, value: bool) -> None:
        try:
            self.app.quest_service.set_monthly_archive_enabled(value)
        except QuestServiceError as exc:
            if self.monthly_archive_toggle is not None:
                self.monthly_archive_toggle.set_value(not value)
            self.app.show_toast(i18n.core.error_text(exc), kind="error")
            return
        self.app.refresh_shell_status()
        self.app.show_toast(
            i18n.quests.text("Monthly archiving enabled." if value else "Monthly archiving disabled."),
            title=i18n.quests.text("Quest management"),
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
                i18n.quests.template("notification", i18n.quests.text(preference), i18n.quests.text("On" if value else "Off")), title=i18n.quests.text("Notifications updated"),
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_export_data(self) -> None:
        if self.export_path_provider is not None:
            chosen = self.export_path_provider()
        else:
            default_name = i18n.quests.template("backup_name", date.today().isoformat())
            chosen, _selected_filter = QFileDialog.getSaveFileName(
                self.app,
                i18n.quests.text("Export badQuester Data Backup"),
                default_name,
                i18n.quests.text("JSON Files (*.json);;All Files (*.*)"),
                options=QFileDialog.Option.DontUseNativeDialog,
            )

        if not chosen:
            return

        try:
            dest = self.app.quest_service.export_data(chosen)
            self.app.show_toast(
                i18n.quests.ltr(dest.name), title=i18n.quests.text("Data exported"),
                kind="success",
            )
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.quests.text("Export failed"))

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

        def warning() -> str:
            return i18n.quests.template("reset_warning", format_xp(lp.total_xp), lp.current_level,
                                        st.current_streak, st.longest_streak, active_total,
                                        summary.total_completions, ach_count)

        confirmed = self.app.confirm_action(
            lambda: i18n.quests.text("Reset all QUEST progress?"),
            warning,
            confirm_text=lambda: i18n.quests.text("CONFIRM RESET"),
            variant="destructive",
            eyebrow=lambda: i18n.quests.text("PERMANENT DATA WIPE"),
        )
        if not confirmed:
            return

        try:
            self.app.quest_service.reset_progress(player_name="Player")
            self.app.clear_suspended_draft()
            self.app.sound_manager.set_enabled(True)
            play_ui_sound("delete")
            self.app.apply_language(self.app.quest_service.get_language())
            self.app.apply_theme_preference("light")
            self.app.refresh_shell_status()
            self.app.show_toast(
                i18n.quests.text("Your data is back to its initial state."), title=i18n.quests.text("Progress reset"),
                kind="success",
            )
            self.refresh(discard_draft=True)
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.quests.text("Reset failed"))
