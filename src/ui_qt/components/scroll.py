"""NeoScrollArea — native wheel scroll container with debounced viewportResized signal."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette


class _ScrollContentWidget(QWidget):
    """Scroll content canvas painting active Light/Dark page background directly."""

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor(ThemePalette.main_bg()))
        painter.end()


class NeoScrollArea(QScrollArea):
    """Vertical scrollable page container with debounced width notifications."""

    viewportResized = Signal(int)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        padding: int = 28,
        max_width: int | None = None,
        debounce_ms: int = 50,
    ) -> None:
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        ThemeStyle(self.verticalScrollBar(), lambda c:
            f"QScrollBar:vertical {{background: {c.secondary}; border-left: 2px solid {c.border};}}"
            f"QScrollBar::handle:vertical {{background: {c.ink};}}"
            f"QScrollBar::handle:vertical:hover {{background: {c.yellow};}}"
        )
        self.setProperty("role", "page")
        self.viewport().setProperty("role", "scroll-viewport")

        self.content = _ScrollContentWidget(self)
        # The canvas fills every exposed pixel. Skip repainting the shell underneath it.
        self.content.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.content.setProperty("role", "scroll-content")
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(padding, padding, padding, padding)
        self.content_layout.setSpacing(20)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._padding = padding
        self._max_width = max_width
        self.setWidget(self.content)

        self._last_emitted_width: int = 0
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(max(10, int(debounce_ms)))
        self._resize_timer.timeout.connect(self._emit_viewport_width)

    def viewport_width(self, default: int = 980) -> int:
        vp_w = self.viewport().width()
        own_w = self.width()
        # Hidden pages receive their viewport resize only when Qt maps them.
        # Use the router's new width for the first layout and cache lookup.
        if own_w > 120 and not self.isVisible():
            bar_width = self.verticalScrollBar().sizeHint().width()
            if not own_w - bar_width <= vp_w <= own_w:
                return max(120, own_w - bar_width)
        if vp_w > 120:
            return vp_w
        if own_w > 120:
            return max(120, own_w - self.verticalScrollBar().sizeHint().width())
        return default

    def scroll_to_top(self) -> None:
        self.verticalScrollBar().setValue(0)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self._max_width is not None:
            inset = max(self._padding, (self.viewport().width() - self._max_width + 1) // 2)
            self.content_layout.setContentsMargins(inset, self._padding, inset, self._padding)
        self._resize_timer.start()

    def _emit_viewport_width(self) -> None:
        w = self.viewport_width()
        if w != self._last_emitted_width:
            self._last_emitted_width = w
            self.viewportResized.emit(w)

    def clear_content(self) -> None:
        """Remove and schedule deletion of all child widgets/items inside `content_layout`."""
        self.content.setUpdatesEnabled(False)
        try:
            while self.content_layout.count():
                item = self.content_layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.hide()
                    widget.deleteLater()
                else:
                    sub = item.layout()
                    if sub is not None:
                        self._clear_layout(sub)
        finally:
            self.content.setUpdatesEnabled(True)

    @classmethod
    def _clear_layout(cls, layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
            else:
                sub = item.layout()
                if sub is not None:
                    cls._clear_layout(sub)
