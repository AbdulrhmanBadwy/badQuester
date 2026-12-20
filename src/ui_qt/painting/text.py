"""Bounded shaped-ink metrics and single-line painting without baseline clipping."""

from collections import OrderedDict
from math import ceil

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QPainter

_INK_CACHE: OrderedDict[tuple[str, str], QRectF] = OrderedDict()
_CACHE_LIMIT = 1024


def ink_bounds(font: QFont, text: str) -> QRectF:
    """Measure shaped text once per font/text pair, not on every repaint."""
    key = (font.key(), text)
    bounds = _INK_CACHE.get(key)
    if bounds is None:
        metrics = QFontMetricsF(font)
        tight = metrics.tightBoundingRect(text)
        if text:
            logical = metrics.boundingRect(text)
            left = min(tight.left(), logical.left(), 0.0)
            right = max(tight.right(), logical.right(), metrics.horizontalAdvance(text))
            bounds = QRectF(left, tight.top(), max(0.0, right - left), tight.height())
        else:
            bounds = QRectF(tight)
        _INK_CACHE[key] = bounds
        if len(_INK_CACHE) > _CACHE_LIMIT:
            _INK_CACHE.popitem(last=False)
    else:
        _INK_CACHE.move_to_end(key)
    return QRectF(bounds)


def text_width(font: QFont, text: str) -> int:
    """Reserve native advance width or full shaped ink span, whichever is wider."""
    return ceil(max(QFontMetricsF(font).horizontalAdvance(text), ink_bounds(font, text).width()))


def text_height(font: QFont, text: str) -> int:
    """Reserve native line metrics or actual marked ink, whichever is taller."""
    return ceil(max(QFontMetricsF(font).height(), ink_bounds(font, text).height()))


def text_origin(font: QFont, rect: QRect | QRectF, flags: Qt.AlignmentFlag, text: str) -> QPointF:
    """Position the ink, rather than the font's unusually low logical baseline."""
    area = QRectF(rect)
    ink = ink_bounds(font, text)
    if flags & Qt.AlignmentFlag.AlignHCenter:
        x = area.center().x() - ink.center().x()
    elif flags & Qt.AlignmentFlag.AlignRight:
        x = area.right() - ink.right()
    else:
        x = area.left() - ink.left()
    if flags & Qt.AlignmentFlag.AlignVCenter:
        y = area.center().y() - ink.center().y()
    elif flags & Qt.AlignmentFlag.AlignBottom:
        y = area.bottom() - ink.bottom()
    else:
        y = area.top() - ink.top()
    return QPointF(x, y)


def draw_text(painter: QPainter, rect: QRect | QRectF, flags: Qt.AlignmentFlag, text: str) -> None:
    """Paint a shaped single line, keeping existing horizontal/layout direction."""
    if not text:
        return
    painter.save()
    painter.setClipRect(QRectF(rect), Qt.ClipOperation.IntersectClip)
    painter.drawText(text_origin(painter.font(), rect, flags, text), text)
    painter.restore()
