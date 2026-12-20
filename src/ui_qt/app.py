"""QtBadQuesterApp — PySide6 single-window Neo-Brutalist shell."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QColor, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMainWindow, QVBoxLayout, QWidget

from src.services import (
    AchievementService,
    QuestService,
    QuestServiceError,
    StatisticsService,
    StreakService,
    XPService,
)
from src.services.statistics_service import DashboardSnapshot
from src.ui_qt import screens
from src.ui_qt.assets import load_icon
from src.ui_qt.components import NeoButton, NeoModal, NeoToast, Sidebar, TopHeader
from src.ui_qt.live_reload import DataFileWatcher
from src.ui_qt.localization import configure_application
from src.ui_qt.platform.windows import release_app_mutex
from src.ui_qt.router import ScreenRouter
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts, ThemeManager
from src.ui_shared.actions import ActionOutcome, QuestActions
from src.ui_shared.formatting import format_editorial_date
from src.ui_shared import i18n
from src.ui_shared.palette import ThemePalette
from src.ui_shared.screen_cache import build_shell_cache_token
from src.ui_shared.screens import SCREEN_NAMES, SCREEN_REGISTRY
from src.ui_shared.sound import SoundManager, set_active_sound_manager


class QtBadQuesterApp(QMainWindow):
    """Single-window Neo-Brutalist PySide6 shell with persistent sidebar, header, and lazy screens."""

    SCREEN_NAMES: tuple[str, ...] = SCREEN_NAMES

    def __init__(
        self,
        quest_service: QuestService,
        xp_service: XPService,
        streak_service: StreakService,
        statistics_service: StatisticsService,
        achievement_service: AchievementService,
        *,
        data_file_path: Path | None = None,
        confirm_handler: Callable[[str, str], bool] | None = None,
        enable_file_watcher: bool = True,
        prepare_audio: bool = False,
    ) -> None:
        super().__init__()
        QtFonts.init_fonts()

        self.quest_service = quest_service
        self.xp_service = xp_service
        self.streak_service = streak_service
        self.statistics_service = statistics_service
        self.achievement_service = achievement_service
        self.confirm_handler = confirm_handler
        self._data_file_path = data_file_path

        self._actions = QuestActions(
            quest_service=self.quest_service,
            xp_service=self.xp_service,
            achievement_service=self.achievement_service,
            statistics_service=self.statistics_service,
        )

        self._dashboard_key: tuple[tuple[int, int, int], date] | None = None
        initial_snapshot = self.dashboard_snapshot()
        initial_player = initial_snapshot.player
        initial_theme = initial_player.theme_preference
        self._stored_language = initial_snapshot.language
        self._stored_theme = initial_theme
        sound_pref = initial_player.sound_enabled

        self.sound_manager = SoundManager(enabled=sound_pref, audible=prepare_audio)
        set_active_sound_manager(self.sound_manager)

        self.theme_manager = ThemeManager.instance()
        self.theme_manager.apply(initial_theme, force=True)

        self.setWindowTitle(i18n.core.SHELL["app_name"])
        self.resize(1280, 800)
        self.setMinimumSize(820, 600)
        app_icon = load_icon("icons", "badquester.ico")
        if not app_icon.isNull():
            self.setWindowIcon(app_icon)

        self._last_shell_token: tuple[object, ...] | None = None
        self._last_state_token: tuple[object, ...] | None = None

        self._modal: NeoModal | None = None
        self._build_layout()

        self._file_watcher: DataFileWatcher | None = None
        if enable_file_watcher and self._data_file_path is not None:
            self._file_watcher = DataFileWatcher(
                data_file_path=self._data_file_path,
                state_token_provider=self.quest_service.get_state_token,
                last_known_token_provider=lambda: self._last_state_token,
                parent=self,
            )
            self._file_watcher.externalChangeDetected.connect(self._on_external_data_changed)

        self.refresh_shell_status()
        self.navigate("dashboard")
        self._interactive = False
        self._archive_retry_pending = False
        self._briefing_timer = QTimer(self)
        self._briefing_timer.setSingleShot(True)
        self._briefing_timer.timeout.connect(self.check_startup_notifications)
        self._local_day = date.today()
        self._midnight = QTimer(self)
        self._midnight.setSingleShot(True)
        self._midnight.timeout.connect(self._check_day)
        self._check_day()

    def _check_day(self) -> None:
        now = datetime.now()
        tomorrow = datetime.combine(now.date() + timedelta(days=1), datetime.min.time())
        self._midnight.start(int((tomorrow - now).total_seconds() * 1000) + 50)
        rollover = now.date() != self._local_day
        if rollover or self._archive_retry_pending:
            self._local_day = now.date()
            self._process_calendar_change(self._local_day, rollover=rollover)

    def _process_calendar_change(
        self, today: date, *, rollover: bool = False, defer_refresh: bool = False,
    ) -> bool:
        """Refresh from the committed snapshot, leaving any open quest form intact."""
        archive = None
        if self._interactive:
            try:
                archive = self.quest_service.run_monthly_archive(today)
            except QuestServiceError as exc:
                self._archive_retry_pending = True
                self.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.core.SHELL['monthly_error'])
            else:
                self._archive_retry_pending = False

        if not defer_refresh and (rollover or archive is not None):
            self.router.invalidate_all()
            try:
                if self.current_screen_name == "quest_form":
                    self.refresh_shell_status()
                else:
                    self.refresh_current_screen()
            except QuestServiceError as exc:
                self.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.core.SHELL['refresh_error'])
                return False
        if archive and archive.count:
            self.show_toast(
                i18n.core.SHELL['archive_summary'].format(count=i18n.core.quest_count(archive.count),
                    completed=i18n.core.number(len(archive.completed_ids)), unfinished=i18n.core.number(len(archive.unfinished_ids))),
                title=i18n.core.SHELL['monthly_cleanup'].format(date=format_editorial_date(today)),
                duration_ms=5000,
            )

        return archive is not None

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.WindowActivate and hasattr(self, "_midnight"):
            self._check_day()
            if self.quest_service.get_state_token() != self._last_state_token:
                self._on_external_data_changed()
        return super().event(event)

    # ------------------------------------------------------------------
    # Shell Layout (Persistent Sidebar + Top Header + Toast + Router)
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        central = QWidget(self)
        central.setProperty("role", "page")
        self.setCentralWidget(central)

        root_h = QHBoxLayout(central)
        root_h.setContentsMargins(0, 0, 0, 0)
        root_h.setSpacing(0)

        self.sidebar = Sidebar(on_navigate=lambda key: self.navigate(key), parent=central)
        root_h.addWidget(self.sidebar)

        right_shell = QWidget(central)
        right_shell.setProperty("role", "page")
        right_v = QVBoxLayout(right_shell)
        right_v.setContentsMargins(0, 0, 0, 0)
        right_v.setSpacing(0)

        self.header = TopHeader(
            on_profile_click=lambda: self.navigate("settings"),
            parent=right_shell,
        )
        right_v.addWidget(self.header)

        self.draft_bar = QWidget(right_shell)
        row = QHBoxLayout(self.draft_bar)
        row.addStretch()
        self.resume_draft = NeoButton("", self.draft_bar, command=lambda: self.navigate("quest_form"))
        self.discard_draft = NeoButton("", self.draft_bar, variant="secondary", command=self._discard_draft)
        row.addWidget(self.resume_draft)
        row.addWidget(self.discard_draft)
        self._translate_draft_bar()
        self.draft_bar.hide()
        right_v.addWidget(self.draft_bar)

        self.router = ScreenRouter(
            state_token_provider=self.quest_service.get_state_token,
            parent=right_shell,
        )
        self._register_screens()
        right_v.addWidget(self.router, 1)

        root_h.addWidget(right_shell, 1)
        self.toast = NeoToast(central)
        self._toast_wrap = self.toast  # Preserve the existing visibility handle.

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        if not self.toast.isHidden():
            self.toast.position_overlay()

    def _register_screens(self) -> None:
        factories = {
            "dashboard": lambda: screens.DashboardScreen(self, self.router),
            "quests": lambda: screens.QuestsScreen(self, self.router),
            "quest_form": lambda: screens.QuestFormScreen(self, self.router),
            "quest_details": lambda: screens.QuestDetailsScreen(self, self.router),
            "timeline": lambda: screens.TimelineScreen(self, self.router),
            "statistics": lambda: screens.StatisticsScreen(self, self.router),
            "achievements": lambda: screens.AchievementsScreen(self, self.router),
            "settings": lambda: screens.SettingsScreen(self, self.router),
        }
        for spec in SCREEN_REGISTRY:
            self.router.register(spec.key, factories[spec.key])

    @property
    def modal(self) -> NeoModal:
        if self._modal is None:
            self._modal = NeoModal(self)
        return self._modal

    @property
    def current_screen_name(self) -> str:
        return self.router.current_screen_name

    @property
    def screens(self) -> dict[str, BaseScreen]:
        return self.router.screens

    @property
    def avatar_label(self) -> QLabel:
        return self.header.avatar_label

    @property
    def chip_name_label(self) -> QLabel:
        return self.header.chip_name_label

    @property
    def chip_level_label(self) -> QLabel:
        return self.header.chip_level_label

    # ------------------------------------------------------------------
    # Live Theme Preference Application
    # ------------------------------------------------------------------

    def preview_theme(self, mode: str) -> None:
        """Flush the visible palette before a potentially slow atomic save."""
        normalized = self.theme_manager.apply(mode)
        for screen in self.router.screens.values():
            screen.apply_theme(normalized)
        self.repaint()

    def apply_theme_preference(
        self, mode: str, *, revision: tuple[int, int, int] | None = None,
    ) -> None:
        """Repaint the shell and promote only screens backed by equivalent data."""
        previous = self._last_state_token
        state = revision if revision is not None else self.quest_service.get_state_token()
        if mode != self.theme_manager.mode:
            self.preview_theme(mode)
        normalized = self.theme_manager.mode
        if previous != state and not self.quest_service.theme_only_change(previous, state):
            # Repaint previews immediately, but leave unrelated edits pending.
            # Navigation or the watcher will refresh from the new revision.
            return
        if previous != state:
            self._stored_theme = normalized
            timeline = self.screens.get("timeline")
            if timeline is not None:
                timeline.promote_theme_revision(previous, state)
        self.router.retheme_cached_screens(previous, state)
        if self._dashboard_key == (previous, date.today()) and previous != state:
            player = replace(self._dashboard.player, theme_preference=normalized)
            self._dashboard = replace(self._dashboard, player=player)
            self._dashboard_key = (state, date.today())
        self._last_state_token = state
        self._last_shell_token = build_shell_cache_token(state)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(ThemePalette.main_bg()))
        painter.end()

    # ------------------------------------------------------------------
    # Navigation, Caching, Live Reload & Shell Status
    # ------------------------------------------------------------------

    def mark_screen_clean(self, screen_name: str) -> None:
        self.router.mark_clean(screen_name)

    def _translate_draft_bar(self) -> None:
        for button, key in ((self.resume_draft, "resume_draft"), (self.discard_draft, "discard_draft")):
            button.setFont(QtFonts.label_md())
            button.set_text(i18n.core.SHELL[key])

    def _discard_draft(self) -> bool:
        if not self.confirm_action(
            lambda: i18n.core.SHELL["discard_title"],
            lambda: i18n.core.SHELL["discard_warning"],
            confirm_text=lambda: i18n.core.SHELL["discard_draft"],
        ):
            return False
        self.clear_suspended_draft()
        return True

    def clear_suspended_draft(self) -> None:
        if not self.draft_bar.isHidden():
            self.draft_bar.hide()
            self.screens["quest_form"].discard_draft()

    def navigate(self, screen_name: str, **context: object) -> None:
        if screen_name not in self.SCREEN_NAMES:
            raise ValueError(f"Unknown screen {screen_name!r}.")

        revision = self.quest_service.get_state_token()
        if build_shell_cache_token(revision) != self._last_shell_token:
            previous = self._last_state_token
            # Navigation can beat the watcher debounce. A changed digest with
            # the same local write counter is an external edit.
            if (self._file_watcher is not None and previous and revision != previous
                    and revision[0] == previous[0]):
                self._on_external_data_changed()
            else:
                self.refresh_shell_status()
        if screen_name == "quest_form" and not self.draft_bar.isHidden():
            if context and not self._discard_draft():
                return
            if not context:
                context["resume_draft"] = True
                self.draft_bar.hide()
        elif self.current_screen_name == "quest_form" and screen_name != "quest_form":
            self.draft_bar.setVisible(self.screens["quest_form"].has_unsaved_changes())
        self.sidebar.set_active_screen(screen_name)
        self.router.navigate(screen_name, **context)

    def refresh_current_screen(self) -> None:
        self._last_shell_token = None
        current_name = self.current_screen_name
        if current_name:
            self.router.invalidate(current_name)
        self.refresh_shell_status()
        current = self.router.screens.get(current_name)
        if current is not None:
            current.refresh()
            self.router.mark_clean(current_name)

    def dashboard_snapshot(self) -> DashboardSnapshot:
        key = (self.quest_service.get_state_token(), date.today())
        if key != self._dashboard_key:
            self._dashboard = self.statistics_service.dashboard_snapshot(key[1])
            self._dashboard_key = key
        return self._dashboard

    def refresh_shell_status(self, *, language: str | None = None) -> None:
        snapshot = self.dashboard_snapshot()
        # A local write can incorporate external preferences before the watcher fires.
        # Compare saved values so unrelated writes also preserve an unsaved UI preview.
        theme = snapshot.player.theme_preference
        if theme != self._stored_theme and theme != self.theme_manager.mode:
            self.preview_theme(theme)
        if snapshot.language != self._stored_language:
            language = snapshot.language
        if language is not None and language != i18n.language:
            self._retranslate_shell(language, snapshot)
        else:
            self._update_shell_status(snapshot)

    def _update_shell_status(self, snapshot: DashboardSnapshot) -> None:
        player = snapshot.player
        progress = snapshot.summary.level_progress
        streak = snapshot.summary.streak

        now_hour = datetime.now().hour
        streak_at_risk = (
            player.notify_streak_alert
            and streak.is_active
            and not streak.completed_today
            and now_hour >= 21
        )
        self.header.update_status(
            player_name=player.name,
            level=progress.current_level,
            streak_at_risk=streak_at_risk,
            current_streak=streak.current_streak,
        )
        self.sidebar.update_operator_status(
            level=progress.current_level,
            progress_percentage=progress.progress_percentage,
            total_xp=progress.total_xp,
            current_streak=streak.current_streak,
        )
        assert self._dashboard_key is not None
        state_tok = self._dashboard_key[0]
        if state_tok != self._last_state_token:
            self.router.invalidate_all()
        self._stored_language = snapshot.language
        self._stored_theme = player.theme_preference
        self._last_state_token = state_tok
        self._last_shell_token = build_shell_cache_token(state_tok)

    def apply_language(self, language: str) -> None:
        """Relocalize the shell and current page, leaving inactive pages lazy."""
        if language != i18n.language:
            self.refresh_shell_status(language=language)

    def _retranslate_shell(self, language: str, snapshot: DashboardSnapshot) -> None:
        updates_enabled = self.updatesEnabled()
        self.setUpdatesEnabled(False)
        try:
            configure_application(QApplication.instance(), language)
            self.theme_manager.apply(self.theme_manager.mode, force=True)
            self.setWindowTitle(i18n.core.SHELL["app_name"])
            # Keep the router, page state, watcher and timers attached to this window.
            central = self.centralWidget()
            sidebar = Sidebar(on_navigate=self.navigate, parent=central)
            header = TopHeader(on_profile_click=lambda: self.navigate("settings"),
                               parent=self.header.parentWidget())
            for old, new in ((self.sidebar, sidebar), (self.header, header)):
                old.parentWidget().layout().replaceWidget(old, new)
                old.hide()
                old.deleteLater()
                new.show()
            self.sidebar, self.header = sidebar, header
            self.sidebar.set_active_screen(self.current_screen_name)
            self.toast.retranslate()
            self._translate_draft_bar()
            if self._modal is not None:
                self._modal.retranslate()
            self.router.invalidate_all()
            self._update_shell_status(snapshot)
            current = self.screens.get(self.current_screen_name)
            if current is None:
                return
            scroll = current.scroll.verticalScrollBar()
            position = scroll.value()
            current.retranslate()
            self.router.mark_clean(self.current_screen_name)
            QTimer.singleShot(0, current, lambda: scroll.setValue(position))
        finally:
            self.setUpdatesEnabled(updates_enabled)

    def _on_external_data_changed(self) -> None:
        """Handle external edits to `data.json` (e.g., future local MCP server).

        Adjustment 3a: never wipe unsaved form inputs while the user is on `quest_form`.
        """
        try:
            player, language, revision = self.quest_service.reload_preferences()
            previous_language = i18n.language
            if (language == previous_language
                    and self.quest_service.theme_only_change(self._last_state_token, revision)):
                self.apply_theme_preference(player.theme_preference, revision=revision)
                return

            # Reconcile from the dashboard snapshot that the shell actually observes.
            if self.sound_manager.enabled != player.sound_enabled:
                self.sound_manager.set_enabled(player.sound_enabled)
            self.refresh_shell_status()
            changed = previous_language != i18n.language
        except QuestServiceError as exc:
            self.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.core.SHELL['reload_error'])
            return

        if self.current_screen_name == "quest_form":
            self.show_toast(
                i18n.core.SHELL['external_change'],
                kind="info", title=i18n.core.SHELL['data_updated'],
                duration_ms=5500,
            )
            return

        current = self.router.screens.get(self.current_screen_name)
        if current is not None and not changed:
            scroll = current.scroll.verticalScrollBar()
            position = scroll.value()
            current.refresh()
            self.router.mark_clean(self.current_screen_name)
            QTimer.singleShot(0, current, lambda: scroll.setValue(position))

    # ------------------------------------------------------------------
    # Shared Quest Actions, Confirmation Modal, and Toasts
    # ------------------------------------------------------------------

    def confirm_action(
        self,
        title: str | Callable[[], str],
        message: str | Callable[[], str],
        *,
        confirm_text: str | Callable[[], str] | None = None,
        variant: str = "destructive",
        eyebrow: str | Callable[[], str] | None = None,
    ) -> bool:
        """Prompt user confirmation using in-window Neo-Brutalist modal (or test handler)."""
        if self.confirm_handler is not None:
            return bool(self.confirm_handler(title() if callable(title) else title,
                                             message() if callable(message) else message))
        return self.modal.exec_modal(
            title=title,
            message=message,
            confirm_text=confirm_text,
            variant=variant,
            eyebrow=eyebrow,
        )

    def _apply_action_outcome(self, outcome: ActionOutcome, *, kind: str | None = None) -> None:
        if outcome.sound is not None:
            self.sound_manager.play(outcome.sound)
        if outcome.toast is not None:
            title, message = outcome.banner or (None, outcome.toast)
            self.show_toast(
                message,
                title=title,
                kind=kind or outcome.toast_kind,
                duration_ms=outcome.toast_duration_ms,
                medals=outcome.unlock_ids,
            )

    def complete_normal_quest_action(self, quest_id: str) -> bool:
        outcome = self._actions.complete_normal(quest_id)
        self._apply_action_outcome(outcome)
        if outcome.ok:
            self.refresh_shell_status()
        return outcome.ok

    def toggle_subtask_action(self, quest_id: str, subtask_id: str) -> bool:
        outcome = self._actions.toggle_subtask(quest_id, subtask_id)
        self._apply_action_outcome(outcome)
        if outcome.ok:
            self.refresh_shell_status()
        return outcome.ok

    def complete_daily_quest_action(self, daily_quest_id: str) -> bool:
        outcome = self._actions.complete_daily(daily_quest_id)
        self._apply_action_outcome(outcome)
        if outcome.ok:
            self.refresh_shell_status()
        return outcome.ok

    def check_startup_notifications(self) -> None:
        outcome = self._actions.startup_briefing()
        if outcome is not None:
            self._apply_action_outcome(outcome, kind="info" if outcome.toast_kind == "level_up" else None)

    def show_toast(
        self,
        message: str,
        kind: str = "success",
        duration_ms: int = 4500,
        *,
        title: str | None = None,
        medals: tuple[str, ...] = (),
    ) -> None:
        accepted = self.toast.show_toast(
            message, kind=kind, duration_ms=duration_ms, title=title, medals=medals,
        )
        if accepted and kind == "error":
            self.sound_manager.play("error")

    def hide_toast(self) -> None:
        self.toast.clear()

    # ------------------------------------------------------------------
    # Window Lifecycle & Single-Instance Focus Helper
    # ------------------------------------------------------------------

    def bring_to_front(self) -> None:
        """Restore and raise the main window when a second instance activates it."""
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    def start_interactive_session(self) -> None:
        """Run maintenance only on interactive launches, never during read-only smoke checks."""
        self._interactive = True
        self.sound_manager.set_audible(True)
        changed = self._process_calendar_change(date.today(), defer_refresh=True)
        awards = []
        try:
            awards = self.achievement_service.evaluate_and_unlock()
        except QuestServiceError as exc:
            self.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.core.SHELL['achievement_error'])
        try:
            if changed or awards:
                self.refresh_current_screen()
            if awards and self._dashboard.player.notify_xp_milestone:
                ids = tuple(award.achievement_id for award in awards)
                if self.toast.isHidden() or self.toast.kind == "error":
                    self.show_toast("", title=i18n.achievements.TEXT['unlocks'], kind="level_up", medals=ids)
                else:
                    self.toast.show_medals(ids)
                self.sound_manager.play("achievement_unlock")
        except QuestServiceError as exc:
            self.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.core.SHELL['refresh_error'])
        self._briefing_timer.start(250 if self.toast.isHidden() else 8000)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._midnight.stop()
        self._briefing_timer.stop()
        # Adjustment 3b: cancel any open NeoModal and exit its local QEventLoop cleanly first
        if self._modal is not None and self._modal.is_open:
            self.modal.cancel()
        if self._file_watcher is not None:
            self._file_watcher.stop()
        self.toast.clear()
        self.sound_manager.close()
        release_app_mutex()
        event.accept()
        super().closeEvent(event)
