"""Runtime ThemeManager for live Light / Dark switching via dynamic QSS."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QLabel

from src.ui_qt.theme.qss import build_static_shell_qss
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.palette import ThemePalette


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
        """Apply 'light' (#FAF7F0) or 'dark' (#121216) live without global QSS reparsing."""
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

            colors = ThemePalette.colors()
            main_color = QColor(ThemePalette.main_bg())
            input_color = QColor(ThemePalette.input_bg())
            pal = app.palette()
            for grp in (
                QPalette.ColorGroup.Active,
                QPalette.ColorGroup.Inactive,
                QPalette.ColorGroup.Disabled,
            ):
                pal.setColor(grp, QPalette.ColorRole.Window, main_color)
                pal.setColor(grp, QPalette.ColorRole.PlaceholderText, QColor(colors.muted))
                pal.setColor(grp, QPalette.ColorRole.Base, input_color)
                for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                             QPalette.ColorRole.ButtonText, QPalette.ColorRole.ToolTipText,
                             QPalette.ColorRole.HighlightedText):
                    pal.setColor(grp, role, QColor(colors.ink))
                pal.setColor(grp, QPalette.ColorRole.HighlightedText, QColor(colors.on_bright))
                pal.setColor(grp, QPalette.ColorRole.Mid, QColor(colors.border))
                pal.setColor(grp, QPalette.ColorRole.Midlight, QColor(colors.muted))
                pal.setColor(grp, QPalette.ColorRole.Dark, QColor(colors.sidebar))
                pal.setColor(grp, QPalette.ColorRole.Shadow, QColor(colors.shadow))
                pal.setColor(grp, QPalette.ColorRole.Button, QColor(colors.card))
                pal.setColor(grp, QPalette.ColorRole.AlternateBase, QColor(colors.secondary))
                pal.setColor(grp, QPalette.ColorRole.ToolTipBase, QColor(colors.card))
                pal.setColor(grp, QPalette.ColorRole.Highlight, QColor(colors.yellow))
                for role in (QPalette.ColorRole.Link, QPalette.ColorRole.LinkVisited,
                             QPalette.ColorRole.BrightText, QPalette.ColorRole.Accent):
                    pal.setColor(grp, role, QColor(colors.ink))
                pal.setColor(grp, QPalette.ColorRole.Link, QColor(colors.red))
                pal.setColor(grp, QPalette.ColorRole.LinkVisited, QColor(colors.green))
            app.setPalette(pal)
            # A polished label can retain the previous system palette even
            # after QApplication changes. Refresh only its text brush.
            for widget in app.allWidgets():
                if isinstance(widget, QLabel) and not widget.styleSheet():
                    self.apply_label(widget)

        self._applied_mode = normalized
        self.changed.emit(normalized)
        return normalized

    @staticmethod
    def mute(widget: QLabel) -> None:
        widget.setProperty("role", "muted")
        ThemeManager.apply_label(widget)

    @staticmethod
    def apply_label(widget: QLabel) -> None:
        colors = ThemePalette.colors()
        fg = colors.muted if widget.property("role") == "muted" else colors.ink
        palette = widget.palette()
        palette.setColor(QPalette.ColorRole.WindowText, QColor(fg))
        widget.setPalette(palette)
