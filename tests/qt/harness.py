"""Shared unittest harness for headless PySide6 UI tests."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import time
from typing import Callable
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication
    HAS_PYSIDE6 = True
except ImportError:
    QCoreApplication = None  # type: ignore[assignment]
    QEvent = None  # type: ignore[assignment]
    QApplication = None  # type: ignore[assignment]
    HAS_PYSIDE6 = False

from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage import JsonManager


def ensure_qapplication():
    """Return the shared offscreen QApplication singleton for Qt tests."""
    if not HAS_PYSIDE6 or QApplication is None:
        raise unittest.SkipTest("PySide6-Essentials is not installed")
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
        from src.ui_qt.theme.fonts import QtFonts

        QtFonts.apply_default(app)
    from src.ui_qt.localization import configure_arabic_application

    configure_arabic_application(app)
    return app


def pump_until(
    predicate: Callable[[], bool],
    *,
    timeout_s: float = 2.0,
    step_s: float = 0.015,
) -> bool:
    """Process Qt events until `predicate()` returns True or `timeout_s` elapses."""
    qapp = QApplication.instance() or ensure_qapplication()
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        qapp.processEvents()
        if predicate():
            return True
        time.sleep(step_s)
    qapp.processEvents()
    return bool(predicate())


class QtAppTestCase(unittest.TestCase):
    """Base TestCase providing an isolated temp data.json, services, and QtBadQuesterApp."""

    enable_file_watcher: bool = False
    language = "ar"

    def setUp(self) -> None:
        if not HAS_PYSIDE6:
            self.skipTest("PySide6-Essentials is not installed")
        self.qapp = ensure_qapplication()
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.quest_service = QuestService(self.storage)
        self.quest_service.set_language(self.language)
        from src.ui_qt.localization import configure_application
        configure_application(self.qapp, self.language)
        self.xp_service = XPService(self.storage)
        self.streak_service = StreakService(self.storage)
        self.stats_service = StatisticsService(self.storage)
        self.achievement_service = AchievementService(self.storage)

        from src.ui_qt.app import QtBadQuesterApp

        self.app = QtBadQuesterApp(
            quest_service=self.quest_service,
            xp_service=self.xp_service,
            streak_service=self.streak_service,
            statistics_service=self.stats_service,
            achievement_service=self.achievement_service,
            data_file_path=self.data_path,
            enable_file_watcher=self.enable_file_watcher,
        )
        self.qapp.processEvents()

    def tearDown(self) -> None:
        if hasattr(self, "app") and self.app is not None:
            self.app.close()
            self.app.deleteLater()
            if QCoreApplication is not None and QEvent is not None:
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            self.qapp.processEvents()
        if hasattr(self, "_tmp_dir"):
            self._tmp_dir.cleanup()
