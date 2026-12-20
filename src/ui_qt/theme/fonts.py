"""Bilingual bundled fonts and cached QFont factory."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase, QRawFont
from PySide6.QtWidgets import QApplication

from src.ui_shared.assets import resolve_asset_path
from src.ui_shared.typography import (
    ARABIC_FALLBACKS,
    DEFAULT_BODY_FAMILY,
    DEFAULT_HEADLINE_FAMILY,
    DEFAULT_MONO_FAMILY,
    FONT_ROLES, ENGLISH_ROLES, STITCH_FONTS, ResolvedFontFamilies,
    normalize_family,
    resolve_families,
)


class QtFonts:
    """Register bundled faces once and preserve Qt’s exact family spelling."""

    language = "en"
    _english: ResolvedFontFamilies | None = None
    _arabic: ResolvedFontFamilies | None = None
    _initialized: bool = False
    _loaded_font_ids: list[int] = []
    headline_family: str = DEFAULT_HEADLINE_FAMILY
    body_family: str = DEFAULT_BODY_FAMILY
    mono_family: str = DEFAULT_MONO_FAMILY
    _role_cache: dict[str, QFont] = {}
    _latin_family: str | None = None
    _symbol_family: str | None = None

    @classmethod
    def init_fonts(cls) -> None:
        if not cls._initialized:
            cls.set_language(cls.language)

    @classmethod
    def set_language(cls, language: str) -> None:
        """Register each font once and discard role copies when the language changes."""
        if cls._initialized and cls.language == language:
            return
        # The language picker and user-authored text can contain Arabic even
        # on the first English launch, before Qt knows any system fonts.
        if language not in ("en", "ar"):
            raise ValueError("Unsupported language")
        if cls._arabic is None:
            cls._arabic = cls._register_arabic()
        if language == "en":
            if cls._english is None:
                families = {}
                for group, filename in STITCH_FONTS.items():
                    path = resolve_asset_path("fonts", filename)
                    font_id = QFontDatabase.addApplicationFont(str(path))
                    names = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
                    if not names:
                        raise RuntimeError(f"Cannot register bundled font {filename}")
                    cls._loaded_font_ids.append(font_id)
                    families[group] = names[0]
                cls._english = ResolvedFontFamilies(**families)
            resolved = cls._english
        else:
            resolved = cls._arabic
        cls.language = language
        cls.headline_family = resolved.headline
        cls.body_family = resolved.body
        cls.mono_family = resolved.mono
        cls._role_cache.clear()
        cls._initialized = True

    @classmethod
    def _register_arabic(cls) -> ResolvedFontFamilies:
        """Keep applicationFontFamilies spelling, including trailing spaces."""

        bundled_families: list[str] = []
        font_paths = [resolve_asset_path("fonts", "Palestine-Regular.otf")]
        # Also works with offscreen plugins that cannot enumerate per-user fonts.
        local_appdata = os.environ.get("LOCALAPPDATA")
        if local_appdata:
            font_paths.append(Path(local_appdata) / "Microsoft/Windows/Fonts/Palestine-Regular.otf")
        for font_path in font_paths:
            if not font_path.is_file():
                continue
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            if font_id >= 0:
                cls._loaded_font_ids.append(font_id)
                bundled_families.extend(QFontDatabase.applicationFontFamilies(font_id))
                if any(normalize_family(name) == "palestine" for name in bundled_families):
                    break

        resolved = resolve_families(bundled_families)
        # Avoid cold DirectWrite enumeration when a known face registered successfully.
        if not any(normalize_family(name) == "palestine" for name in bundled_families):
            available = list(QFontDatabase.families())
            usable = {normalize_family(name) for name in ARABIC_FALLBACKS}
            # Windows offscreen can expose no system families. Register an installed
            # Arabic-capable face in-process only; never copy a Windows font asset.
            windows_dir = os.environ.get("WINDIR")
            if windows_dir and not any(normalize_family(name) in usable for name in available):
                for filename in ("arial.ttf", "tahoma.ttf"):
                    system_font = Path(windows_dir) / "Fonts" / filename
                    if not system_font.is_file():
                        continue
                    font_id = QFontDatabase.addApplicationFont(str(system_font))
                    if font_id >= 0:
                        cls._loaded_font_ids.append(font_id)
                        available.extend(QFontDatabase.applicationFontFamilies(font_id))
                        if any(normalize_family(name) in usable for name in available):
                            break
            resolved = resolve_families(available)
        cls._latin_family = None
        cls._symbol_family = None
        if normalize_family(resolved.body) == "palestine":
            cls._register_palestine_companions()
        return resolved

    @classmethod
    def _register_palestine_companions(cls) -> None:
        """Bypass Palestine's mapped but empty Latin outlines, without stealing Arabic."""
        windows_dir = os.environ.get("WINDIR")
        # Only installed fonts are registered: none are copied or redistributed.
        for filename in ("verdana.ttf", "consola.ttf", "lucon.ttf", "arial.ttf"):
            if cls._latin_family is not None and filename != "arial.ttf":
                continue
            if not windows_dir:
                break
            path = Path(windows_dir) / "Fonts" / filename
            if not path.is_file():
                continue
            font_id = QFontDatabase.addApplicationFont(str(path))
            if font_id < 0:
                continue
            cls._loaded_font_ids.append(font_id)
            families = QFontDatabase.applicationFontFamilies(font_id)
            if filename == "arial.ttf":
                cls._symbol_family = next(iter(families), None)
            elif cls._latin_family is None:
                raw = QRawFont(str(path), 16)
                if cls._is_latin_only(raw):
                    cls._latin_family = raw.familyName()
        if cls._latin_family is None:
            # Non-Windows / missing files: probe known faces, not the whole database.
            for family in ("Verdana", "Consolas", "Lucida Console", "DejaVu Sans Mono"):
                font = QFont()
                font.setFamily(family)
                raw = QRawFont.fromFont(font)
                if normalize_family(raw.familyName()) == normalize_family(family) and cls._is_latin_only(raw):
                    cls._latin_family = raw.familyName()
                    break

    @staticmethod
    def _is_latin_only(raw: QRawFont) -> bool:
        if not raw.isValid() or any(raw.supportsCharacter(c) for c in range(0x600, 0x700)):
            return False
        glyphs = raw.glyphIndexesForString("API/sara_dev@example.invalid0123456789")
        return bool(glyphs) and all(g and not raw.pathForGlyph(g).isEmpty() for g in glyphs)

    @classmethod
    def families_for_group(cls, group: str = "body") -> list[str]:
        family = cls.family_for_group(group)
        if cls.language == "en" and cls._arabic is not None:
            return [family, cls._arabic.body]
        if normalize_family(family) != "palestine":
            return [family]
        return [name for name in (cls._latin_family, family, cls._symbol_family) if name]

    @classmethod
    def qss_families(cls, group: str = "body") -> str:
        return '\", \"'.join(cls.families_for_group(group))

    @classmethod
    def apply_default(cls, app: QApplication) -> None:
        """Set inherited fonts too, including native dialogs and test widgets."""
        app.setFont(cls.body_md())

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

        role = (ENGLISH_ROLES if cls.language == "en" else FONT_ROLES)[role_name]
        font = QFont()
        # Preserve Qt's exact Palestine spelling, including its trailing space.
        font.setFamilies(cls.families_for_group(role.family_group))
        font.setPixelSize(role.px_size)
        font.setWeight(QFont.Weight(role.weight))
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, role.letter_spacing_px)
        if role.overstrike:
            font.setStrikeOut(True)
        cls._role_cache[role_name] = font
        return QFont(font)

    @classmethod
    def content(cls, role_name: str) -> QFont:
        """Keep joining and original case intact even before the first Arabic keystroke."""
        font = cls.get(role_name)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.0)
        return font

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
