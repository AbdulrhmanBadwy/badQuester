"""Google Stitch 'QUEST Neo-Brutalist Productivity Center' design tokens for Tkinter.

UI-agnostic tokens, ThemePalette, formatting helpers, and asset resolution live in
`src.ui_shared` and are re-exported here for backward compatibility.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont

from src.ui_shared.assets import resolve_asset_path
from src.ui_shared.formatting import (
    difficulty_badge_variant,
    format_deadline_caption,
    format_editorial_date,
    format_header_dateline,
    format_short_month_day,
    format_xp,
    greeting_for_time,
    player_initials,
)
from src.ui_shared.palette import ThemePalette, get_input_bg, get_main_bg
from src.ui_shared.tokens import (
    BADGE_STYLES,
    BORDER_RADIUS,
    BORDER_WIDTH,
    BUTTON_VARIANTS,
    CARD_BG,
    CARD_SHADOW_OFFSET,
    CONTROL_SHADOW_OFFSET,
    CREAM_BG,
    ERROR_BG,
    ERROR_RED,
    INK,
    MAIN_BG,
    MODAL_BACKDROP_BG,
    MUTED_INK,
    ON_ERROR_BG,
    ON_ERROR_RED,
    ON_INK,
    ON_PRIMARY_YELLOW,
    ON_SECONDARY_BLUE,
    ON_SUCCESS_BG,
    PAPER_BG,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SECONDARY_BLUE,
    SIDEBAR_WIDTH,
    SUCCESS_BG,
    SUCCESS_GREEN,
)
from src.ui_shared.typography import (
    DEFAULT_BODY_FAMILY,
    DEFAULT_HEADLINE_FAMILY,
    DEFAULT_MONO_FAMILY,
    resolve_families,
)


class ThemeFonts:
    """Tkinter font adapter resolving Stitch font families via `ui_shared.typography`."""

    _initialized: bool = False
    headline_family: str = DEFAULT_HEADLINE_FAMILY
    body_family: str = DEFAULT_BODY_FAMILY
    mono_family: str = DEFAULT_MONO_FAMILY

    @classmethod
    def init_for_root(cls, root: tk.Misc) -> None:
        """Inspect available OS font families once a Tk root exists."""
        if cls._initialized:
            return
        try:
            available = tkfont.families(root)
        except tk.TclError:
            return

        resolved = resolve_families(available)
        cls.headline_family = resolved.headline
        cls.body_family = resolved.body
        cls.mono_family = resolved.mono
        cls._initialized = True

    @classmethod
    def display_lg(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 22, "bold")

    @classmethod
    def headline_lg(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 18, "bold")

    @classmethod
    def headline_md(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 14, "bold")

    @classmethod
    def headline_sm(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 12, "bold")

    @classmethod
    def label_eyebrow(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 9, "bold")

    @classmethod
    def label_md(cls) -> tuple[str, int, str]:
        return (cls.body_family, 10, "bold")

    @classmethod
    def body_lg(cls) -> tuple[str, int]:
        return (cls.body_family, 11)

    @classmethod
    def body_md(cls) -> tuple[str, int]:
        return (cls.body_family, 10)

    @classmethod
    def body_sm(cls) -> tuple[str, int]:
        return (cls.body_family, 9)

    @classmethod
    def body_sm_strike(cls) -> tuple[str, int, str]:
        return (cls.body_family, 10, "overstrike")

    @classmethod
    def mono_lg(cls) -> tuple[str, int, str]:
        return (cls.mono_family, 20, "bold")

    @classmethod
    def mono_md(cls) -> tuple[str, int, str]:
        return (cls.mono_family, 12, "bold")

    @classmethod
    def mono_sm(cls) -> tuple[str, int, str]:
        return (cls.mono_family, 9, "bold")


__all__ = [
    "BADGE_STYLES",
    "BORDER_RADIUS",
    "BORDER_WIDTH",
    "BUTTON_VARIANTS",
    "CARD_BG",
    "CARD_SHADOW_OFFSET",
    "CONTROL_SHADOW_OFFSET",
    "CREAM_BG",
    "ERROR_BG",
    "ERROR_RED",
    "INK",
    "MAIN_BG",
    "MODAL_BACKDROP_BG",
    "MUTED_INK",
    "ON_ERROR_BG",
    "ON_ERROR_RED",
    "ON_INK",
    "ON_PRIMARY_YELLOW",
    "ON_SECONDARY_BLUE",
    "ON_SUCCESS_BG",
    "PAPER_BG",
    "PRIMARY_YELLOW",
    "SECONDARY_BG",
    "SECONDARY_BLUE",
    "SIDEBAR_WIDTH",
    "SUCCESS_BG",
    "SUCCESS_GREEN",
    "ThemeFonts",
    "ThemePalette",
    "difficulty_badge_variant",
    "format_deadline_caption",
    "format_editorial_date",
    "format_header_dateline",
    "format_short_month_day",
    "format_xp",
    "get_input_bg",
    "get_main_bg",
    "greeting_for_time",
    "player_initials",
    "resolve_asset_path",
]
