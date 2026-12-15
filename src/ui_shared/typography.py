"""Framework-agnostic typography specifications and font family resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

HEADLINE_FALLBACKS: tuple[str, ...] = ("Space Grotesk", "Segoe UI", "Arial")
BODY_FALLBACKS: tuple[str, ...] = ("Plus Jakarta Sans", "Segoe UI", "Arial")
MONO_FALLBACKS: tuple[str, ...] = ("JetBrains Mono", "Cascadia Mono", "Consolas", "Courier New")

DEFAULT_HEADLINE_FAMILY: str = "Segoe UI"
DEFAULT_BODY_FAMILY: str = "Segoe UI"
DEFAULT_MONO_FAMILY: str = "Consolas"


@dataclass(frozen=True)
class ResolvedFontFamilies:
    """Resolved OS/bundled font family names for the 3 Stitch typography groups."""

    headline: str = DEFAULT_HEADLINE_FAMILY
    body: str = DEFAULT_BODY_FAMILY
    mono: str = DEFAULT_MONO_FAMILY


@dataclass(frozen=True)
class FontRole:
    """Typography token mapping Stitch manifest values and Tk/Qt metrics."""

    id: str
    family_group: str  # "headline" | "body" | "mono"
    tk_size_pt: int
    px_size: int
    weight: int
    line_height_px: int
    letter_spacing_px: float = 0.0
    overstrike: bool = False

    @property
    def is_bold(self) -> bool:
        return self.weight >= 600


FONT_ROLES: dict[str, FontRole] = {
    "display_lg": FontRole(
        id="display-lg",
        family_group="headline",
        tk_size_pt=22,
        px_size=40,
        weight=800,
        line_height_px=44,
        letter_spacing_px=-1.0,
    ),
    "headline_lg": FontRole(
        id="headline-lg",
        family_group="headline",
        tk_size_pt=18,
        px_size=30,
        weight=700,
        line_height_px=36,
        letter_spacing_px=-0.75,
    ),
    "headline_md": FontRole(
        id="headline-md",
        family_group="headline",
        tk_size_pt=14,
        px_size=22,
        weight=700,
        line_height_px=28,
        letter_spacing_px=-0.5,
    ),
    "headline_sm": FontRole(
        id="headline-sm",
        family_group="headline",
        tk_size_pt=12,
        px_size=18,
        weight=700,
        line_height_px=24,
        letter_spacing_px=-0.25,
    ),
    "label_eyebrow": FontRole(
        id="label-eyebrow",
        family_group="headline",
        tk_size_pt=9,
        px_size=11,
        weight=700,
        line_height_px=16,
        letter_spacing_px=1.5,
    ),
    "label_md": FontRole(
        id="label-md",
        family_group="body",
        tk_size_pt=10,
        px_size=13,
        weight=700,
        line_height_px=18,
        letter_spacing_px=0.25,
    ),
    "body_lg": FontRole(
        id="body-lg",
        family_group="body",
        tk_size_pt=11,
        px_size=16,
        weight=500,
        line_height_px=24,
        letter_spacing_px=0.0,
    ),
    "body_md": FontRole(
        id="body-md",
        family_group="body",
        tk_size_pt=10,
        px_size=14,
        weight=400,
        line_height_px=21,
        letter_spacing_px=0.0,
    ),
    "body_sm": FontRole(
        id="body-sm",
        family_group="body",
        tk_size_pt=9,
        px_size=12,
        weight=500,
        line_height_px=18,
        letter_spacing_px=0.0,
    ),
    "body_sm_strike": FontRole(
        id="body-sm-strike",
        family_group="body",
        tk_size_pt=10,
        px_size=14,
        weight=400,
        line_height_px=21,
        letter_spacing_px=0.0,
        overstrike=True,
    ),
    "mono_lg": FontRole(
        id="mono-lg",
        family_group="mono",
        tk_size_pt=20,
        px_size=28,
        weight=700,
        line_height_px=32,
        letter_spacing_px=-0.5,
    ),
    "mono_md": FontRole(
        id="mono-md",
        family_group="mono",
        tk_size_pt=12,
        px_size=16,
        weight=700,
        line_height_px=22,
        letter_spacing_px=0.0,
    ),
    "mono_sm": FontRole(
        id="mono-sm",
        family_group="mono",
        tk_size_pt=9,
        px_size=12,
        weight=600,
        line_height_px=16,
        letter_spacing_px=0.25,
    ),
}


def resolve_families(available: Iterable[str]) -> ResolvedFontFamilies:
    """Resolve headline, body, and mono font families from available system/bundled fonts."""
    lookup = {name.lower(): name for name in available}

    headline = DEFAULT_HEADLINE_FAMILY
    for candidate in HEADLINE_FALLBACKS:
        if candidate.lower() in lookup:
            headline = lookup[candidate.lower()]
            break

    body = DEFAULT_BODY_FAMILY
    for candidate in BODY_FALLBACKS:
        if candidate.lower() in lookup:
            body = lookup[candidate.lower()]
            break

    mono = DEFAULT_MONO_FAMILY
    for candidate in MONO_FALLBACKS:
        if candidate.lower() in lookup:
            mono = lookup[candidate.lower()]
            break

    return ResolvedFontFamilies(headline=headline, body=body, mono=mono)
