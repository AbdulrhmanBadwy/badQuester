"""Runtime Light / Dark theme palette controller shared across UI frameworks."""

from __future__ import annotations

from src.ui_shared.tokens import CREAM_BG, DARK_BG, SECONDARY_BG


class ThemePalette:
    """Runtime theme mode switcher ('light' vs 'dark' from Stitch Settings)."""

    _mode: str = "light"

    @classmethod
    def mode(cls) -> str:
        return cls._mode

    @classmethod
    def set_mode(cls, mode: str) -> None:
        cls._mode = "dark" if str(mode).lower() == "dark" else "light"

    @classmethod
    def main_bg(cls) -> str:
        return DARK_BG if cls._mode == "dark" else CREAM_BG

    @classmethod
    def input_bg(cls) -> str:
        return SECONDARY_BG if cls._mode == "dark" else CREAM_BG


def get_main_bg() -> str:
    """Return active page canvas background (#FAF7F0 light or #121216 dark)."""
    return ThemePalette.main_bg()


def get_input_bg() -> str:
    """Return subtle input field background matching active theme mode."""
    return ThemePalette.input_bg()
