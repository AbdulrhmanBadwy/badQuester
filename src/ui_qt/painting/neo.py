"""Pixel-snapped QPainter Neo-Brutalist box rendering (0px radius, 2px border, hard shadow)."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication

from src.ui_shared.tokens import BORDER_WIDTH, INK

_INK_COLOR = QColor(INK)


def _rtl(painter: QPainter) -> bool:
    device = painter.device()
    direction = device.layoutDirection() if hasattr(device, "layoutDirection") else QApplication.layoutDirection()
    return direction == Qt.LayoutDirection.RightToLeft


def paint_tab_segment(painter: QPainter, outer: QRect, surface: str, *, first: bool) -> QRect:
    """Only the first tab needs a left edge; its siblings share the preceding right edge."""
    bw = BORDER_WIDTH
    inner = (outer.adjusted(bw, bw, -bw if first else 0, -bw) if _rtl(painter)
             else outer.adjusted(bw if first else 0, bw, -bw, -bw))
    painter.fillRect(outer, _INK_COLOR)
    if inner.isValid():
        painter.fillRect(inner, QColor(surface))
    return inner


def paint_neo_box(
    painter: QPainter,
    outer: QRect,
    surface: QColor | str,
    shadow: int = 0,
    *,
    border_width: int = BORDER_WIDTH,
    pressed: bool = False,
    border_color: QColor | str = INK,
    shadow_color: QColor | str = INK,
) -> QRect:
    """Draw a 0px-radius Neo-Brutalist box with hard offset shadow and crisp 2px border.

    Uses `fillRect` rings rather than centered `QPen` strokes so borders never blur
    across 125% / 150% DPI scaling. Returns the inner content rectangle.
    """
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

    surf_qcolor = surface if isinstance(surface, QColor) else QColor(surface)
    border_qcolor = (
        border_color
        if isinstance(border_color, QColor)
        else (_INK_COLOR if border_color == INK else QColor(border_color))
    )
    shadow_qcolor = (
        shadow_color
        if isinstance(shadow_color, QColor)
        else (_INK_COLOR if shadow_color == INK else QColor(shadow_color))
    )

    off = max(0, int(shadow))
    bw = max(0, int(border_width))
    w = max(0, outer.width() - off)
    h = max(0, outer.height() - off)
    rtl = _rtl(painter)

    if pressed and off > 0:
        body = QRect(outer.x() if rtl else outer.x() + off, outer.y() + off, w, h)
    else:
        body = QRect(outer.x() + off if rtl else outer.x(), outer.y(), w, h)
        if off > 0 and w > 0 and h > 0:
            painter.fillRect(body.translated(-off if rtl else off, off), shadow_qcolor)

    if w > 0 and h > 0:
        if bw > 0:
            painter.fillRect(body, border_qcolor)
            inner = body.adjusted(bw, bw, -bw, -bw)
        else:
            inner = QRect(body)
        if inner.width() > 0 and inner.height() > 0:
            painter.fillRect(inner, surf_qcolor)
    else:
        inner = QRect(body)

    painter.restore()
    return inner
