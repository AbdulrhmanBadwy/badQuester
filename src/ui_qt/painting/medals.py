"""Reusable high-resolution medal artwork. Only the fill clip changes with progress."""

from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPixmapCache, QPolygon

from src.ui_qt.painting.icons import draw_achievement_icon
from src.ui_shared.tokens import CARD_BG, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG

METALS = ("#E59A63", "#C1CBD6", PRIMARY_YELLOW, "#60D9FF", "#BD94FF")


def _art(tier: int, icon: str, gray: bool) -> QPixmap:
    key = f"badquester/medal/{ThemePalette.mode()}/{tier}/{icon}/{gray}"
    cached = QPixmapCache.find(key)
    if cached is not None:
        return cached
    pixmap = QPixmap(192, 192)
    pixmap.fill(Qt.GlobalColor.transparent)
    with QPainter(pixmap) as p:
        p.scale(3, 3)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        colors = ThemePalette.colors()
        ink = colors.muted if gray else colors.on_bright
        metal = QColor(colors.secondary if gray else colors.tiers[tier])
        p.setPen(QPen(QColor(ink), 2.5))
        p.setBrush(metal.darker(120))
        p.drawPolygon(QPolygon([QPoint(x, y) for x, y in (
            (20, 35), (44, 35), (49, 60), (32, 53), (15, 60),
        )]))
        if tier >= 3:
            for flip in (1, -1):
                p.setBrush(metal)
                p.drawPolygon(QPolygon([QPoint(32 + flip * x, y) for x, y in (
                    (15, 22), (31, 16), (28, 27), (24, 28), (25, 33), (16, 38),
                )]))
        p.setBrush(metal)
        p.drawEllipse(QPoint(32, 29), 21, 21)
        if tier >= 1:
            p.setBrush(metal.lighter(128))
            p.setPen(QPen(QColor(ink), 1.5))
            p.drawEllipse(QPoint(32, 29), 16, 16)
        draw_achievement_icon(p, QRect(20, 17, 24, 24), icon, ink)
        if tier >= 2:
            p.setBrush(QColor(colors.card if gray else colors.yellow))
            draw_achievement_icon(p, QRect(22, 40, 20, 20), "star", ink)
        if tier == 4:
            p.drawPolygon(QPolygon([QPoint(x, y) for x, y in (
                (19, 3), (27, 9), (32, 1), (37, 9), (45, 3), (42, 14), (22, 14),
            )]))
    QPixmapCache.insert(key, pixmap)
    return pixmap


def draw_medal(p: QPainter, rect: QRect, tier: int, icon: str, percent: float = 100) -> None:
    p.save()
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if percent < 100:
        p.drawPixmap(rect, _art(tier, icon, True))
        p.setClipRect(rect.adjusted(0, round(rect.height() * (1 - percent / 100)), 0, 0),
                      Qt.ClipOperation.IntersectClip)
    if percent > 0:
        p.drawPixmap(rect, _art(tier, icon, False))
    p.restore()
