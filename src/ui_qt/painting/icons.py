"""Crisp 2px geometric vector icons (Lucide-style) rendered with QPainterPath."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from src.ui_shared.tokens import INK


def _icon_pen(color: QColor | str, width: float = 2.0) -> QPen:
    qcolor = color if isinstance(color, QColor) else QColor(color)
    pen = QPen(qcolor)
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.SquareCap)
    pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
    return pen


def draw_nav_icon(
    painter: QPainter,
    rect: QRect,
    kind: str,
    stroke: QColor | str = INK,
) -> None:
    """Draw a 18x18-normalized sidebar navigation icon inside `rect`."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    sx = rect.width() / 18.0
    sy = rect.height() / 18.0
    painter.translate(rect.x(), rect.y())
    painter.scale(sx, sy)

    qstroke = stroke if isinstance(stroke, QColor) else QColor(stroke)
    pen = _icon_pen(qstroke, 1.8)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "dashboard":
        painter.drawRect(QRectF(2, 2, 6, 6))
        painter.drawRect(QRectF(10, 2, 6, 6))
        painter.drawRect(QRectF(2, 10, 6, 6))
        painter.drawRect(QRectF(10, 10, 6, 6))
    elif kind == "quests":
        painter.drawRect(QRectF(3, 2, 12, 14))
        painter.drawLine(QPointF(6, 6), QPointF(12, 6))
        painter.drawLine(QPointF(6, 10), QPointF(12, 10))
        painter.drawLine(QPointF(6, 13), QPointF(10, 13))
    elif kind == "calendar":
        painter.drawRect(QRectF(2, 3, 14, 13))
        painter.drawLine(2, 7, 16, 7)
        for x in (6, 12):
            painter.drawLine(x, 1, x, 5)
        painter.fillRect(QRectF(5, 10, 3, 3), qstroke)
    elif kind == "statistics":
        painter.fillRect(QRectF(2, 10, 3, 6), qstroke)
        painter.fillRect(QRectF(7.5, 6, 3, 10), qstroke)
        painter.fillRect(QRectF(13, 2, 3, 14), qstroke)
    elif kind == "achievements":
        painter.drawRect(QRectF(4, 2, 10, 8))
        painter.drawLine(QPointF(9, 10), QPointF(9, 14))
        painter.drawLine(QPointF(5, 15), QPointF(13, 15))
    else:  # settings (sliders)
        painter.drawLine(QPointF(2, 5), QPointF(16, 5))
        painter.fillRect(QRectF(5, 3, 3, 4), qstroke)
        painter.drawLine(QPointF(2, 13), QPointF(16, 13))
        painter.fillRect(QRectF(11, 11, 3, 4), qstroke)

    painter.restore()


def draw_tab_icon(
    painter: QPainter,
    rect: QRect,
    kind: str,
    stroke: QColor | str = INK,
) -> None:
    """Draw a compact 14x14-normalized icon for BrutalistTabs."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    sx = rect.width() / 14.0
    sy = rect.height() / 14.0
    painter.translate(rect.x(), rect.y())
    painter.scale(sx, sy)

    qstroke = stroke if isinstance(stroke, QColor) else QColor(stroke)
    painter.setPen(_icon_pen(qstroke, 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "grid":
        painter.drawRect(QRectF(1.5, 1.5, 4.5, 4.5))
        painter.drawRect(QRectF(8, 1.5, 4.5, 4.5))
        painter.drawRect(QRectF(1.5, 8, 4.5, 4.5))
        painter.drawRect(QRectF(8, 8, 4.5, 4.5))
    elif kind == "list":
        painter.drawLine(QPointF(2, 3), QPointF(12, 3))
        painter.drawLine(QPointF(2, 7), QPointF(12, 7))
        painter.drawLine(QPointF(2, 11), QPointF(12, 11))
    else:
        painter.drawRect(QRectF(2, 2, 10, 10))

    painter.restore()


def draw_achievement_icon(
    painter: QPainter,
    rect: QRect,
    icon_kind: str,
    stroke: QColor | str = INK,
) -> None:
    """Draw crisp 2px geometric Lucide-style achievement badge icon inside `rect`."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    sx = rect.width() / 24.0
    sy = rect.height() / 24.0
    painter.translate(rect.x(), rect.y())
    painter.scale(sx, sy)

    qstroke = stroke if isinstance(stroke, QColor) else QColor(stroke)
    painter.setPen(_icon_pen(qstroke, 2.0))
    painter.setBrush(Qt.BrushStyle.NoBrush)

    path = QPainterPath()
    if icon_kind == "flame":
        path.moveTo(12, 3)
        path.lineTo(18, 11)
        path.lineTo(16, 20)
        path.lineTo(8, 20)
        path.lineTo(6, 12)
        path.closeSubpath()
        painter.drawPath(path)
        inner = QPainterPath()
        inner.moveTo(12, 10)
        inner.lineTo(14.5, 14.5)
        inner.lineTo(12, 17.5)
        inner.lineTo(9.5, 14.5)
        inner.closeSubpath()
        painter.drawPath(inner)
    elif icon_kind == "shield":
        path.moveTo(12, 3)
        path.lineTo(20, 6)
        path.lineTo(19, 14)
        path.lineTo(12, 21)
        path.lineTo(5, 14)
        path.lineTo(4, 6)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(8.5, 12), QPointF(11, 14.5))
        painter.drawLine(QPointF(11, 14.5), QPointF(15.5, 9.5))
    elif icon_kind == "target":
        painter.drawRect(QRectF(4, 4, 16, 16))
        painter.drawRect(QRectF(8, 8, 8, 8))
        painter.fillRect(QRectF(11, 11, 2, 2), qstroke)
    elif icon_kind == "sword":
        painter.drawLine(QPointF(5, 19), QPointF(19, 5))
        painter.drawLine(QPointF(13, 5), QPointF(19, 5))
        painter.drawLine(QPointF(19, 5), QPointF(19, 11))
        painter.drawLine(QPointF(7, 13), QPointF(11, 17))
    elif icon_kind == "clock":
        painter.drawRect(QRectF(4, 4, 16, 16))
        painter.drawLine(QPointF(12, 8), QPointF(12, 12))
        painter.drawLine(QPointF(12, 12), QPointF(16, 14))
    elif icon_kind == "check":
        path.moveTo(3, 12)
        path.lineTo(9, 18)
        path.lineTo(21, 5)
        painter.drawPath(path)
    elif icon_kind == "cpu":
        painter.drawRect(QRectF(5, 5, 14, 14))
        painter.drawRect(QRectF(9, 9, 6, 6))
        for pin in (8, 12, 16):
            for start, end in ((2, 5), (19, 22)):
                painter.drawLine(pin, start, pin, end)
                painter.drawLine(start, pin, end, pin)
    elif icon_kind in ("bolt", "zap"):
        path.moveTo(13, 3)
        path.lineTo(6, 13)
        path.lineTo(12, 13)
        path.lineTo(11, 21)
        path.lineTo(18, 11)
        path.lineTo(12, 11)
        path.closeSubpath()
        painter.drawPath(path)
    elif icon_kind == "star":
        pts = [
            (12, 3), (14.6, 8.8), (21, 9.4), (16.1, 13.6), (17.5, 20),
            (12, 16.6), (6.5, 20), (7.9, 13.6), (3, 9.4), (9.4, 8.8),
        ]
        path.moveTo(*pts[0])
        for x, y in pts[1:]:
            path.lineTo(x, y)
        path.closeSubpath()
        painter.drawPath(path)
    elif icon_kind == "crown":
        path.moveTo(4, 18)
        path.lineTo(4, 8)
        path.lineTo(9, 12)
        path.lineTo(12, 5)
        path.lineTo(15, 12)
        path.lineTo(20, 8)
        path.lineTo(20, 18)
        path.closeSubpath()
        painter.drawPath(path)
    else:  # trophy / medal default
        painter.drawRect(QRectF(6, 4, 12, 9))
        painter.drawLine(QPointF(12, 13), QPointF(12, 18))
        painter.drawLine(QPointF(7, 19), QPointF(17, 19))

    painter.restore()
