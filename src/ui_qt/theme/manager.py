"""Runtime ThemeManager for live Cream / Paper switching via dynamic QSS."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from src.ui_qt.theme.qss import build_qss
from src.ui_shared.palette import ThemePalette


class ThemeManager(QObject):
    """Singleton theme controller synchronizing ThemePalette, QSS, and painted widgets."""

    changed = Signal(str)

    _instance: ThemeManager | None = None

    def __init__(self) -> None:
        super().__init__()
        self._applied_mode: str | None = None

    @classmethod
    def instance(cls) -> ThemeManager:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def mode(self) -> str:
        return ThemePalette.mode()

    def apply(self, mode: str, *, force: bool = False) -> str:
        """Apply 'cream' (#FAF7F0) or 'paper' (#FFFFFF) live via QApplication QSS."""
        ThemePalette.set_mode(mode)
        normalized = ThemePalette.mode()
        if not force and self._applied_mode == normalized:
            return normalized

        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(build_qss(normalized))

        self._applied_mode = normalized
        self.changed.emit(normalized)
        return normalized
