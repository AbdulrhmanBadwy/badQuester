"""Canonical screen registry for application navigation and routing.

Adding future screens requires adding a single
ScreenSpec entry here so sidebar navigation and routing stay in lockstep.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.ui_shared import i18n


@dataclass(frozen=True)
class ScreenSpec:
    """Metadata describing a registered application screen."""

    key: str
    nav_key: str
    icon_kind: str | None = None
    in_sidebar: bool = False

    @property
    def label(self) -> str:
        return i18n.core.label(self.key)


SCREEN_REGISTRY: tuple[ScreenSpec, ...] = (
    ScreenSpec("dashboard", "dashboard", "dashboard", in_sidebar=True),
    ScreenSpec("quests", "quests", "quests", in_sidebar=True),
    ScreenSpec("timeline", "timeline", "calendar", in_sidebar=True),
    ScreenSpec("quest_form", "quests", None, in_sidebar=False),
    ScreenSpec("quest_details", "quests", None, in_sidebar=False),
    ScreenSpec("statistics", "statistics", "statistics", in_sidebar=True),
    ScreenSpec("achievements", "achievements", "achievements", in_sidebar=True),
    ScreenSpec("settings", "settings", "settings", in_sidebar=True),
)

SCREEN_NAMES: tuple[str, ...] = tuple(spec.key for spec in SCREEN_REGISTRY)

SIDEBAR_NAV_SPECS: tuple[ScreenSpec, ...] = tuple(
    spec for spec in SCREEN_REGISTRY if spec.in_sidebar
)

SCREEN_TO_NAV_KEY: dict[str, str] = {
    spec.key: spec.nav_key for spec in SCREEN_REGISTRY
}
