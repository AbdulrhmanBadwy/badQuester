"""Immutable application palettes shared by styles and custom painting."""
from dataclasses import dataclass

from src.ui_shared import tokens as t


@dataclass(frozen=True)
class Colors:
    main: str
    sidebar: str
    card: str
    secondary: str
    field: str
    ink: str
    muted: str
    border: str
    shadow: str
    blue: str
    blue_bg: str
    green: str
    success_bg: str
    red: str
    error_bg: str
    tiers: tuple[str, ...]
    grid: str
    on_blue: str
    on_red: str
    yellow: str = t.PRIMARY_YELLOW
    on_bright: str = t.INK


LIGHT = Colors(
    t.CREAM_BG, t.CARD_BG, t.CARD_BG, t.SECONDARY_BG, t.CREAM_BG,
    t.INK, t.MUTED_INK, t.INK, t.INK, t.SECONDARY_BLUE, "#DBEAFE",
    t.SUCCESS_GREEN, t.SUCCESS_BG, t.ERROR_RED, t.ERROR_BG,
    ("#E59A63", "#C1CBD6", t.PRIMARY_YELLOW, "#60D9FF", "#BD94FF"),
    t.GRAPH_GRID_COLOR, t.ON_SECONDARY_BLUE, t.ON_ERROR_RED,
)
DARK = Colors(
    t.DARK_BG, "#16161B", "#1C1C22", "#26262E", "#26262E",
    "#F5F5F0", "#A3A3AD", "#E8E6DF", "#000000", "#3B82F6", "#172554",
    "#22C55E", "#143322", "#EF4444", "#3B1518",
    ("#CD7F32", "#CBD5E1", "#FFD400", "#38BDF8", "#C084FC"),
    "#0FE8E6DF", t.INK, t.INK,
)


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
    def colors(cls, mode: str | None = None) -> Colors:
        return DARK if (cls._mode if mode is None else mode) == "dark" else LIGHT

    @classmethod
    def main_bg(cls) -> str:
        return cls.colors().main

    @classmethod
    def input_bg(cls) -> str:
        return cls.colors().field


def get_main_bg() -> str:
    """Return active page canvas background (#FAF7F0 light or #121216 dark)."""
    return ThemePalette.main_bg()


def get_input_bg() -> str:
    """Return subtle input field background matching active theme mode."""
    return ThemePalette.input_bg()
