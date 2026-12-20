"""Runtime ThemeManager for live Cream / Paper switching via dynamic QSS."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from src.ui_qt.theme.qss import build_static_shell_qss
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.palette import ThemePalette
from src.ui_shared.tokens import CARD_BG, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG


class ThemeManager(QObject):
    """Singleton theme controller synchronizing ThemePalette, QPalette, and input QSS."""

    changed = Signal(str)

    _instance: ThemeManager | None = None

    def __init__(self) -> None:
        super().__init__()
        self._applied_mode: str | None = None
        self._shell_language: str | None = None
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
            self._shell_language != QtFonts.language or self._shell_qss_app_id != id(app) or not app.styleSheet()
        )
        if not force and not need_shell_qss and self._applied_mode == normalized:
            return normalized

        if isinstance(app, QApplication):
            if need_shell_qss:
                QtFonts.apply_default(app)
                app.setStyleSheet(build_static_shell_qss())
                self._shell_qss_app_id = id(app)
                self._shell_language = QtFonts.language

            main_color = QColor(ThemePalette.main_bg())
            input_color = QColor(ThemePalette.input_bg())
            pal = app.palette()
            for grp in (
                QPalette.ColorGroup.Active,
                QPalette.ColorGroup.Inactive,
                QPalette.ColorGroup.Disabled,
            ):
                pal.setColor(grp, QPalette.ColorRole.Window, main_color)
                pal.setColor(grp, QPalette.ColorRole.PlaceholderText, QColor(MUTED_INK))
                pal.setColor(grp, QPalette.ColorRole.Base, input_color)
                for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                             QPalette.ColorRole.ButtonText, QPalette.ColorRole.ToolTipText,
                             QPalette.ColorRole.HighlightedText):
                    pal.setColor(grp, role, QColor(INK))
                pal.setColor(grp, QPalette.ColorRole.Button, QColor(CARD_BG))
                pal.setColor(grp, QPalette.ColorRole.AlternateBase, QColor(SECONDARY_BG))
                pal.setColor(grp, QPalette.ColorRole.ToolTipBase, QColor(CARD_BG))
                pal.setColor(grp, QPalette.ColorRole.Highlight, QColor(PRIMARY_YELLOW))
                for role in (QPalette.ColorRole.Link, QPalette.ColorRole.LinkVisited,
                             QPalette.ColorRole.BrightText, QPalette.ColorRole.Accent):
                    pal.setColor(grp, role, QColor(INK))
            app.setPalette(pal)

        self._applied_mode = normalized
        self.changed.emit(normalized)
        return normalized
