"""Canonical screen registry shared across Tk and PySide6 shells.

Adding future screens (e.g. Calendar / Timeline) requires adding a single
ScreenSpec entry here so sidebar navigation and routing stay in lockstep.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScreenSpec:
    """Metadata describing a registered application screen."""

    key: str
    nav_key: str
    label: str
    icon_kind: str | None = None
    in_sidebar: bool = False


SCREEN_REGISTRY: tuple[ScreenSpec, ...] = (
    ScreenSpec("dashboard", "dashboard", "Dashboard", "dashboard", in_sidebar=True),
    ScreenSpec("quests", "quests", "My Quests", "quests", in_sidebar=True),
    ScreenSpec("quest_form", "quests", "Quest Form", None, in_sidebar=False),
    ScreenSpec("quest_details", "quests", "Quest Details", None, in_sidebar=False),
    ScreenSpec("statistics", "statistics", "Statistics", "statistics", in_sidebar=True),
    ScreenSpec("achievements", "achievements", "Achievements", "achievements", in_sidebar=True),
    ScreenSpec("settings", "settings", "Settings", "settings", in_sidebar=True),
)

SCREEN_NAMES: tuple[str, ...] = tuple(spec.key for spec in SCREEN_REGISTRY)

SIDEBAR_NAV_SPECS: tuple[ScreenSpec, ...] = tuple(
    spec for spec in SCREEN_REGISTRY if spec.in_sidebar
)

SCREEN_TO_NAV_KEY: dict[str, str] = {
    spec.key: spec.nav_key for spec in SCREEN_REGISTRY
}
