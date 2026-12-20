"""BaseScreen — shared PySide6 screen contract with scrollable viewport & cache keys."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from src.ui_qt.components.scroll import NeoScrollArea
from src.ui_shared.palette import ThemePalette

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


class BaseScreen(QWidget):
    """Base class for all PySide6 screens with scroll viewport and theme/cache hooks."""

    SCREEN_KEY: str = ""
    CONTENT_WIDTHS = {
        "quest_form": 960, "settings": 960, "quest_details": 1040,
        "timeline": 1360, "dashboard": 1360, "statistics": 1360, "achievements": 1360,
    }

    def __init__(
        self,
        app: QtBadQuesterApp,
        parent: QWidget | None = None,
        *,
        padding: int = 28,
    ) -> None:
        super().__init__(parent)
        self.app = app
        self.setProperty("role", "page")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.scroll = NeoScrollArea(self, padding=padding, max_width=self.CONTENT_WIDTHS.get(self.SCREEN_KEY))
        self.scroll.viewportResized.connect(self._handle_viewport_resize)
        root.addWidget(self.scroll)

    def _handle_viewport_resize(self, width: int) -> None:
        if self.SCREEN_KEY and self.app.current_screen_name == self.SCREEN_KEY:
            self._on_viewport_resize(width)

    def _on_viewport_resize(self, width: int) -> None:
        del width

    def cache_key(self, **context: object) -> tuple[object, ...] | None:
        """Return screen-specific cache key tuple, or None to disable caching."""
        del context
        return (self.scroll.viewport_width() // 40,)

    def on_show(self, **context: object) -> None:
        """Called when routing to this screen on a cache miss."""
        del context
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        """Rebuild or update screen content from services."""

    def retranslate(self) -> None:
        """Rebuild localized content while keeping screen state and drafts."""
        self.refresh()

    def apply_theme(self, mode: str) -> None:
        """Respond to live Cream / Paper theme changes."""
        del mode
        self.update()
        self.scroll.viewport().update()
        self.scroll.content.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(ThemePalette.main_bg()))
        painter.end()
