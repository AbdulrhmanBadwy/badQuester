"""Small, widget-owned style bindings for colors outside QPalette roles."""
from collections.abc import Callable

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QWidget

from src.ui_qt.theme.manager import ThemeManager
from src.ui_shared.palette import Colors, ThemePalette


class ThemeStyle(QObject):
    """Bind an exceptional local style to the widget's lifetime."""

    def __init__(self, widget: QWidget, render: Callable[[Colors], str]) -> None:
        super().__init__(widget)
        self.render = render
        ThemeManager.instance().changed.connect(self.refresh)
        self.refresh()

    @Slot()
    def refresh(self) -> None:
        widget = self.parent()
        style = self.render(ThemePalette.colors())
        if isinstance(widget, QWidget) and widget.styleSheet() != style:
            widget.setStyleSheet(style)
