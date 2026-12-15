"""Bundled OFL Stitch font registration and QFont factory for PySide6."""

from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase

from src.ui_shared.assets import resolve_font_paths
from src.ui_shared.typography import (
    BODY_FALLBACKS,
    DEFAULT_BODY_FAMILY,
    DEFAULT_HEADLINE_FAMILY,
    DEFAULT_MONO_FAMILY,
    FONT_ROLES,
    HEADLINE_FALLBACKS,
    MONO_FALLBACKS,
    resolve_families,
)


def _qt_weight(css_weight: int) -> QFont.Weight:
    if css_weight >= 800:
        return QFont.Weight.ExtraBold
    if css_weight >= 700:
        return QFont.Weight.Bold
    if css_weight >= 600:
        return QFont.Weight.DemiBold
    if css_weight >= 500:
        return QFont.Weight.Medium
    return QFont.Weight.Normal


class QtFonts:
    """Loads bundled OFL Stitch `.ttf` fonts and builds cached QFont instances per role."""

    _initialized: bool = False
    _loaded_font_ids: list[int] = []
    headline_family: str = DEFAULT_HEADLINE_FAMILY
    body_family: str = DEFAULT_BODY_FAMILY
    mono_family: str = DEFAULT_MONO_FAMILY
    _role_cache: dict[str, QFont] = {}

    @classmethod
    def init_fonts(cls) -> None:
        """Register bundled `assets/fonts/*.ttf` via QFontDatabase and resolve families."""
        if cls._initialized:
            return

        bundled_families: list[str] = []
        for font_path in resolve_font_paths():
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            if font_id >= 0:
                cls._loaded_font_ids.append(font_id)
                bundled_families.extend(QFontDatabase.applicationFontFamilies(font_id))

        resolved = resolve_families(bundled_families)
        # Only enumerate all OS DirectWrite fonts (~350 ms cold cost) if a bundled face is missing
        if (
            resolved.headline.lower() != HEADLINE_FALLBACKS[0].lower()
            or resolved.body.lower() != BODY_FALLBACKS[0].lower()
            or resolved.mono.lower() != MONO_FALLBACKS[0].lower()
        ):
            resolved = resolve_families(QFontDatabase.families())
        cls.headline_family = resolved.headline
        cls.body_family = resolved.body
        cls.mono_family = resolved.mono
        cls._role_cache.clear()
        cls._initialized = True

    @classmethod
    def family_for_group(cls, group: str) -> str:
        if group == "headline":
            return cls.headline_family
        if group == "mono":
            return cls.mono_family
        return cls.body_family

    @classmethod
    def get(cls, role_name: str) -> QFont:
        """Return a QFont matching a canonical `FONT_ROLES` key."""
        if not cls._initialized:
            cls.init_fonts()
        cached = cls._role_cache.get(role_name)
        if cached is not None:
            return QFont(cached)

        role = FONT_ROLES[role_name]
        font = QFont(cls.family_for_group(role.family_group))
        font.setPixelSize(role.px_size)
        font.setWeight(_qt_weight(role.weight))
        if role.letter_spacing_px != 0.0:
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, role.letter_spacing_px)
        if role.overstrike:
            font.setStrikeOut(True)
        cls._role_cache[role_name] = font
        return QFont(font)

    @classmethod
    def display_lg(cls) -> QFont:
        return cls.get("display_lg")

    @classmethod
    def headline_lg(cls) -> QFont:
        return cls.get("headline_lg")

    @classmethod
    def headline_md(cls) -> QFont:
        return cls.get("headline_md")

    @classmethod
    def headline_sm(cls) -> QFont:
        return cls.get("headline_sm")

    @classmethod
    def label_eyebrow(cls) -> QFont:
        return cls.get("label_eyebrow")

    @classmethod
    def label_md(cls) -> QFont:
        return cls.get("label_md")

    @classmethod
    def body_lg(cls) -> QFont:
        return cls.get("body_lg")

    @classmethod
    def body_md(cls) -> QFont:
        return cls.get("body_md")

    @classmethod
    def body_sm(cls) -> QFont:
        return cls.get("body_sm")

    @classmethod
    def body_sm_strike(cls) -> QFont:
        return cls.get("body_sm_strike")

    @classmethod
    def mono_lg(cls) -> QFont:
        return cls.get("mono_lg")

    @classmethod
    def mono_md(cls) -> QFont:
        return cls.get("mono_md")

    @classmethod
    def mono_sm(cls) -> QFont:
        return cls.get("mono_sm")
