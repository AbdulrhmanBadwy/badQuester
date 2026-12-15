"""Runtime Cream / Paper theme palette controller shared across UI frameworks."""

from __future__ import annotations

from src.ui_shared.tokens import CREAM_BG, PAPER_BG, SECONDARY_BG


class ThemePalette:
    """Runtime theme mode switcher ('cream' vs 'paper' from Stitch Settings)."""

    _mode: str = "cream"

    @classmethod
    def mode(cls) -> str:
        return cls._mode

    @classmethod
    def set_mode(cls, mode: str) -> None:
        cls._mode = "paper" if str(mode).lower() == "paper" else "cream"

    @classmethod
    def main_bg(cls) -> str:
        return PAPER_BG if cls._mode == "paper" else CREAM_BG

    @classmethod
    def input_bg(cls) -> str:
        return SECONDARY_BG if cls._mode == "paper" else CREAM_BG


def get_main_bg() -> str:
    """Return active page canvas background (#FAF7F0 cream or #FFFFFF paper)."""
    return ThemePalette.main_bg()


def get_input_bg() -> str:
    """Return subtle input field background matching active theme mode."""
    return ThemePalette.input_bg()
