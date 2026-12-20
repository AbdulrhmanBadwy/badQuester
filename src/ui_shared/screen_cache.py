"""Framework-agnostic shell and screen cache token builders."""

from __future__ import annotations

from datetime import date, datetime

from src.ui_shared import i18n
from src.ui_shared.palette import ThemePalette


def build_shell_cache_token(
    state_token: tuple[object, ...],
    *,
    now: datetime | None = None,
    theme_mode: str | None = None,
) -> tuple[object, ...]:
    """Build O(1) cache token for the persistent shell header and sidebar.

    Always evaluates `ThemePalette.mode()` as a string value so theme changes
    automatically invalidate cached tokens.
    """
    current_time = now if now is not None else datetime.now()
    resolved_theme = theme_mode if theme_mode is not None else ThemePalette.mode()
    return (
        state_token,
        resolved_theme,
        current_time.date().isoformat(),
        current_time.hour >= 21,
    )


def build_screen_cache_token(
    state_token: tuple[object, ...],
    extra: tuple[object, ...],
    *,
    today: date | None = None,
    theme_mode: str | None = None,
) -> tuple[object, ...]:
    """Build O(1) cache token for a screen given storage token and screen-specific keys."""
    current_day = today if today is not None else date.today()
    resolved_theme = theme_mode if theme_mode is not None else ThemePalette.mode()
    return (
        state_token,
        resolved_theme,
        current_day.isoformat(),
        i18n.language,
        extra,
    )
