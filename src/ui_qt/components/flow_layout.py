"""NeoFlowLayout — zero-widget wrapping QLayout for responsive Neo-Brutalist badges & actions."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QStyle, QWidget


class NeoFlowLayout(QLayout):
    """Wraps child widgets onto additional rows without adding wrapper QWidgets."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        h_spacing: int = 6,
        v_spacing: int = 6,
        margins: tuple[int, int, int, int] = (0, 0, 0, 0),
    ) -> None:
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._h_space = max(0, int(h_spacing))
        self._v_space = max(0, int(v_spacing))
        self._height_for_width_cache: tuple[int, int] | None = None
        self.setContentsMargins(*margins)

    def __del__(self) -> None:
        item = self.takeAt(0)
        while item is not None:
            item = self.takeAt(0)

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802
        self._items.append(item)
        self._height_for_width_cache = None

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        if 0 <= index < len(self._items):
            item = self._items.pop(index)
            self._height_for_width_cache = None
            return item
        return None

    def invalidate(self) -> None:
        self._height_for_width_cache = None
        super().invalidate()

    def expandingDirections(self) -> Qt.Orientation:  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        key = max(1, int(width))
        cached = self._height_for_width_cache
        if cached is not None and cached[0] == key:
            return cached[1]
        height = self._do_layout(QRect(0, 0, key, 0), test_only=True)
        self._height_for_width_cache = (key, height)
        return height

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            if item.isEmpty():
                continue
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect: QRect, *, test_only: bool) -> int:
        m = self.contentsMargins()
        effective = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0
        line_items: list[tuple[QLayoutItem, int, QSize]] = []

        def _flush_line(cur_y: int, cur_lh: int) -> None:
            if test_only:
                return
            for l_item, ix, isize in line_items:
                iy = cur_y + (cur_lh - isize.height()) // 2
                geometry = QRect(QPoint(ix, iy), isize)
                parent = self.parentWidget()
                if parent is not None:
                    geometry = QStyle.visualRect(parent.layoutDirection(), effective, geometry)
                l_item.setGeometry(geometry)

        for item in self._items:
            if item.isEmpty():
                continue
            sz = item.sizeHint()
            next_x = x + sz.width() + self._h_space
            if line_items and next_x - self._h_space > effective.right() + 1:
                _flush_line(y, line_height)
                line_items.clear()
                x = effective.x()
                y = y + line_height + self._v_space
                line_height = 0
                next_x = x + sz.width() + self._h_space

            line_items.append((item, x, sz))
            x = next_x
            line_height = max(line_height, sz.height())

        if line_items:
            _flush_line(y, line_height)

        return (y + line_height - rect.y()) + m.bottom()
