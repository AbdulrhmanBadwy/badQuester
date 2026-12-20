"""Framework-independent Stitch and Palestine Regular typography and family resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

# Use the same Arabic-capable family for headings, prose, and numbers. These
# names are preferences, not assertions about what is installed on a machine.
ARABIC_FALLBACKS: tuple[str, ...] = (
    "Palestine", "Noto Sans Arabic", "Noto Naskh Arabic", "Segoe UI", "Tahoma", "Arial",
)
HEADLINE_FALLBACKS = BODY_FALLBACKS = MONO_FALLBACKS = ARABIC_FALLBACKS
DEFAULT_HEADLINE_FAMILY = DEFAULT_BODY_FAMILY = DEFAULT_MONO_FAMILY = "Arial"


def normalize_family(name: str) -> str:
    """Compare names without losing the exact family string returned by Qt."""
    return name.strip().casefold()


@dataclass(frozen=True)
class ResolvedFontFamilies:
    """Exact family names for the three semantic typography groups."""

    headline: str = DEFAULT_HEADLINE_FAMILY
    body: str = DEFAULT_BODY_FAMILY
    mono: str = DEFAULT_MONO_FAMILY


@dataclass(frozen=True)
class FontRole:
    """Language-specific role metrics; group names remain stable for callers."""

    id: str
    family_group: str
    px_size: int
    weight: int
    line_height_px: int
    letter_spacing_px: float = 0.0
    overstrike: bool = False

    @property
    def is_bold(self) -> bool:
        return self.weight >= 600


STITCH_FONTS = {
    "headline": "SpaceGrotesk[wght].ttf",
    "body": "PlusJakartaSans[wght].ttf",
    "mono": "JetBrainsMono[wght].ttf",
}

ENGLISH_ROLES = {
    "display_lg": FontRole("display-lg", "headline", 40, 800, 44, -1.0),
    "headline_lg": FontRole("headline-lg", "headline", 30, 700, 36, -0.75),
    "headline_md": FontRole("headline-md", "headline", 22, 700, 28, -0.5),
    "headline_sm": FontRole("headline-sm", "headline", 18, 700, 24, -0.25),
    "label_eyebrow": FontRole("label-eyebrow", "headline", 11, 700, 16, 1.5),
    "label_md": FontRole("label-md", "body", 13, 700, 18, 0.25),
    "body_lg": FontRole("body-lg", "body", 16, 500, 24),
    "body_md": FontRole("body-md", "body", 14, 400, 21),
    "body_sm": FontRole("body-sm", "body", 12, 500, 18),
    "body_sm_strike": FontRole("body-sm-strike", "body", 14, 400, 21, overstrike=True),
    "mono_lg": FontRole("mono-lg", "mono", 28, 700, 32, -0.5),
    "mono_md": FontRole("mono-md", "mono", 16, 700, 22),
    "mono_sm": FontRole("mono-sm", "mono", 12, 600, 16, 0.25),
}

# Keep the established size hierarchy, with breathing room for Arabic marks.
# No synthetic weights or tracking: either can damage the intended letterforms.
FONT_ROLES: dict[str, FontRole] = {
    "display_lg": FontRole("display-lg", "headline", 40, 400, 52),
    "headline_lg": FontRole("headline-lg", "headline", 30, 400, 40),
    "headline_md": FontRole("headline-md", "headline", 22, 400, 30),
    "headline_sm": FontRole("headline-sm", "headline", 18, 400, 26),
    "label_eyebrow": FontRole("label-eyebrow", "headline", 11, 400, 17),
    "label_md": FontRole("label-md", "body", 13, 400, 20),
    "body_lg": FontRole("body-lg", "body", 16, 400, 24),
    "body_md": FontRole("body-md", "body", 14, 400, 22),
    "body_sm": FontRole("body-sm", "body", 12, 400, 19),
    "body_sm_strike": FontRole("body-sm-strike", "body", 14, 400, 22, overstrike=True),
    "mono_lg": FontRole("mono-lg", "mono", 28, 400, 38),
    "mono_md": FontRole("mono-md", "mono", 16, 400, 24),
    "mono_sm": FontRole("mono-sm", "mono", 12, 400, 19),
}


def resolve_families(available: Iterable[str]) -> ResolvedFontFamilies:
    """Prefer Palestine, preserving its exact spelling (including trailing space)."""
    lookup = {normalize_family(name): name for name in available}
    family = next(
        (lookup[normalize_family(candidate)] for candidate in ARABIC_FALLBACKS
         if normalize_family(candidate) in lookup),
        DEFAULT_BODY_FAMILY,
    )
    return ResolvedFontFamilies(headline=family, body=family, mono=family)
