"""Runtime ThemeManager for live Cream / Paper switching via dynamic QSS."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit, QPlainTextEdit

from src.ui_qt.theme.qss import (
    build_combo_input_qss,
    build_line_input_qss,
    build_static_shell_qss,
)
from src.ui_shared.palette import ThemePalette


class ThemeManager(QObject):
    """Singleton theme controller synchronizing ThemePalette, QPalette, and input QSS."""

    changed = Signal(str)

    _instance: ThemeManager | None = None

    def __init__(self) -> None:
        super().__init__()
        self._applied_mode: str | None = None
        self._shell_qss_app_id: int | None = None

    @classmethod
    def instance(cls) -> ThemeManager:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def mode(self) -> str:
        return ThemePalette.mode()

    def apply(self, mode: str, *, force: bool = False) -> str:
        """Apply 'cream' (#FAF7F0) or 'paper' (#FFFFFF) live without global QSS reparsing."""
        ThemePalette.set_mode(mode)
        normalized = ThemePalette.mode()
        app = QApplication.instance()
        need_shell_qss = isinstance(app, QApplication) and (
            self._shell_qss_app_id != id(app) or not app.styleSheet()
        )
        if not force and not need_shell_qss and self._applied_mode == normalized:
            return normalized

        if isinstance(app, QApplication):
            if need_shell_qss:
                app.setStyleSheet(build_static_shell_qss())
                self._shell_qss_app_id = id(app)

            main_color = QColor(ThemePalette.main_bg())
            input_color = QColor(ThemePalette.input_bg())
            pal = app.palette()
            for grp in (
                QPalette.ColorGroup.Active,
                QPalette.ColorGroup.Inactive,
                QPalette.ColorGroup.Disabled,
            ):
                pal.setColor(grp, QPalette.ColorRole.Window, main_color)
            for grp in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
                pal.setColor(grp, QPalette.ColorRole.Base, input_color)
            app.setPalette(pal)

            line_qss = build_line_input_qss(normalized)
            combo_qss = build_combo_input_qss(normalized)
            for top in app.topLevelWidgets():
                for le in top.findChildren(QLineEdit):
                    le.setStyleSheet(line_qss)
                for pte in top.findChildren(QPlainTextEdit):
                    pte.setStyleSheet(line_qss)
                for cb in top.findChildren(QComboBox):
                    cb.setStyleSheet(combo_qss)
                top.update()

        self._applied_mode = normalized
        self.changed.emit(normalized)
        return normalized
