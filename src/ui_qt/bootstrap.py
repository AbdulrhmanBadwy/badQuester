"""PySide6 application bootstrap enforcing strict startup order (AUMID -> QApplication -> Load)."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QMessageBox

from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.ui_qt.app import QtBadQuesterApp
from src.ui_qt.assets import load_icon
from src.ui_qt.localization import configure_application
from src.ui_qt.platform.windows import release_app_mutex, set_app_user_model_id
from src.ui_qt.single_instance import SingleInstanceGuard
from src.ui_shared.app_identity import APP_USER_MODEL_ID


def run_qt(
    *,
    load_startup: Callable[[], tuple[str, str | None]],
    error_title: str,
    quest_service: QuestService,
    xp_service: XPService,
    streak_service: StreakService,
    statistics_service: StatisticsService,
    achievement_service: AchievementService,
    data_file_path: Path | None = None,
    error_callback: Callable[[str, str], None] | None = None,
    run_loop: bool = True,
    smoke: bool = False,
    single_instance: bool = True,
) -> int:
    """Initialize Windows AUMID, QApplication, storage, and QtBadQuesterApp safely."""
    # 1. Windows AppUserModelID MUST be set before constructing QApplication()
    set_app_user_model_id(APP_USER_MODEL_ID)

    # 2. Configure crisp High-DPI rounding policy before QApplication()
    existing_app = QApplication.instance()
    if existing_app is None:
        QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        qt_app = QApplication(sys.argv)
    else:
        qt_app = existing_app  # type: ignore[assignment]

    # 3. Single-instance QLocalServer focus handoff + Win32 AppMutex
    guard: SingleInstanceGuard | None = None
    if single_instance and not smoke:
        guard = SingleInstanceGuard()
        if guard.forward_to_primary():
            return 0
        guard.listen()

    # Secondary launches only hand off focus and never need UI assets.
    app_icon = load_icon("icons", "badquester.ico")
    if not app_icon.isNull():
        qt_app.setWindowIcon(app_icon)

    # 4. Validate and load data.json safely (never overwrites corrupted data)
    language, error_body = load_startup()
    configure_application(qt_app, language)
    if error_body is not None:
        if error_callback is not None:
            error_callback(error_title, error_body)
        else:
            QMessageBox.critical(None, error_title, error_body)
        if guard is not None:
            guard.close()
        release_app_mutex()
        return 1

    if smoke and getattr(sys, "frozen", False):
        if language == "ar":
            translator = getattr(qt_app, "_arabic_translator", None)
            if (translator is None or translator.isEmpty()
                    or qt_app.layoutDirection() != Qt.LayoutDirection.RightToLeft):
                return 1
        elif qt_app.layoutDirection() != Qt.LayoutDirection.LeftToRight:
            return 1

    # 5. Construct and show single-window Neo-Brutalist shell
    window = QtBadQuesterApp(
        quest_service=quest_service,
        xp_service=xp_service,
        streak_service=streak_service,
        statistics_service=statistics_service,
        achievement_service=achievement_service,
        data_file_path=data_file_path,
        enable_file_watcher=run_loop,
        prepare_audio=run_loop and not smoke,
    )
    if guard is not None:
        guard.activated.connect(window.bring_to_front)

    try:
        if smoke:
            for screen_name in QtBadQuesterApp.SCREEN_NAMES:
                window.navigate(screen_name)
                qt_app.processEvents()
            window.close()
            qt_app.processEvents()
            return 0

        if run_loop:
            window.show()
            window.start_interactive_session()
            return int(qt_app.exec())

        qt_app.processEvents()
        window.close()
        qt_app.processEvents()
        return 0
    finally:
        if guard is not None:
            guard.close()
