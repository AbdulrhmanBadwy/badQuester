"""Cached QPixmap and QIcon asset loaders for PySide6."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QLabel, QWidget

from src.ui_shared.assets import resolve_asset_path

_PIXMAP_CACHE: dict[tuple[str, int, int, int], QPixmap] = {}
_ICON_CACHE: dict[str, QIcon] = {}


def clear_asset_cache() -> None:
    """Clear cached QPixmaps and QIcons (primarily for tests)."""
    _PIXMAP_CACHE.clear()
    _ICON_CACHE.clear()


def load_icon(*parts: str) -> QIcon:
    """Load and cache a QIcon from `assets/<parts>`."""
    key = "/".join(parts)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached
    path = resolve_asset_path(*parts)
    icon = QIcon(str(path)) if path.is_file() else QIcon()
    _ICON_CACHE[key] = icon
    return icon


def load_pixmap(
    *parts: str,
    width: int = 0,
    height: int = 0,
    dpr: float = 1.0,
) -> QPixmap:
    """Load and cache a smoothly scaled QPixmap from `assets/<parts>`."""
    scale_key = max(100, int(round(dpr * 100)))
    key = ("/".join(parts), width, height, scale_key)
    cached = _PIXMAP_CACHE.get(key)
    if cached is not None:
        return cached

    path = resolve_asset_path(*parts)
    if not path.is_file():
        empty = QPixmap()
        _PIXMAP_CACHE[key] = empty
        return empty

    raw = QPixmap(str(path))
    if raw.isNull():
        _PIXMAP_CACHE[key] = raw
        return raw

    if width > 0 and height > 0:
        target_w = max(1, int(round(width * dpr)))
        target_h = max(1, int(round(height * dpr)))
        scaled = raw.scaled(
            target_w,
            target_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        scaled.setDevicePixelRatio(max(1.0, dpr))
        _PIXMAP_CACHE[key] = scaled
        return scaled

    _PIXMAP_CACHE[key] = raw
    return raw


def brand_emblem(parent: QWidget, size: int) -> QLabel:
    """Display the original BQ artwork without translating or mirroring it."""
    label = QLabel(parent)
    label.setObjectName("brandEmblem")
    label.setAccessibleName("BQ")
    label.setFixedSize(size, size)
    label.setPixmap(load_pixmap("icons", "badquester.png", width=size, height=size,
                                dpr=parent.devicePixelRatioF()))
    return label
