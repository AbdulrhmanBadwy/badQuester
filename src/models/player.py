"""Player data representation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

VALID_THEME_PREFERENCES: tuple[str, ...] = ("light", "dark")


def format_local_datetime(dt: datetime | None = None) -> str:
    """Return a local ISO-8601 timestamp string without microseconds."""
    target = dt if dt is not None else datetime.now()
    return target.replace(microsecond=0).isoformat()


def validate_iso_datetime(value: Any, field_name: str) -> str:
    """Validate that value is an ISO-8601 datetime string (not date-only)."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{field_name}' must be a non-empty datetime string.")
    if "T" not in value and " " not in value:
        raise ValueError(f"'{field_name}' must include both date and time.")
    try:
        datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"'{field_name}' is not a valid ISO datetime: {value!r}") from exc
    return value


@dataclass
class Player:
    """Represents the single player's stored profile data and operator preferences.

    Derived stats (Total XP, Level, Streaks, completion counts) are calculated
    dynamically from completion history rather than stored on Player.
    """

    name: str
    created_at: str
    handle: str = "@operator"
    role_title: str = "Tactical Architect"
    email: str = ""
    theme_preference: str = "light"
    notify_daily_briefing: bool = True
    notify_streak_alert: bool = True
    notify_xp_milestone: bool = True
    sound_enabled: bool = True

    def __post_init__(self) -> None:
        if self.theme_preference in ('cream', 'paper'):
            self.theme_preference = 'light'
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Player 'name' must be a non-empty string.")
        self.name = self.name.strip()
        self.created_at = validate_iso_datetime(self.created_at, "created_at")

        if not isinstance(self.handle, str):
            raise ValueError("Player 'handle' must be a string.")
        clean_handle = self.handle.strip()
        if clean_handle and not clean_handle.startswith("@"):
            clean_handle = f"@{clean_handle}"
        self.handle = clean_handle

        if not isinstance(self.role_title, str):
            raise ValueError("Player 'role_title' must be a string.")
        self.role_title = self.role_title.strip()

        if not isinstance(self.email, str):
            raise ValueError("Player 'email' must be a string.")
        self.email = self.email.strip()

        if (
            not isinstance(self.theme_preference, str)
            or self.theme_preference not in VALID_THEME_PREFERENCES
        ):
            allowed = ", ".join(VALID_THEME_PREFERENCES)
            raise ValueError(
                f"Invalid 'theme_preference' {self.theme_preference!r}. Must be one of: {allowed}."
            )

        for bool_field in (
            "notify_daily_briefing",
            "notify_streak_alert",
            "notify_xp_milestone",
            "sound_enabled",
        ):
            if not isinstance(getattr(self, bool_field), bool):
                raise ValueError(f"Player '{bool_field}' must be a boolean.")

    @classmethod
    def create_default(cls, name: str = "Player", now: datetime | None = None) -> Player:
        """Create a new Player profile initialized with local system time."""
        return cls(name=name, created_at=format_local_datetime(now))

    @classmethod
    def from_dict(cls, data: Any) -> Player:
        """Deserialize and validate a Player from a JSON dictionary (v1 and v2 compatible)."""
        if not isinstance(data, dict):
            raise ValueError("Player data must be a JSON object.")
        if "name" not in data:
            raise ValueError("Player data is missing required field 'name'.")
        if "created_at" not in data:
            raise ValueError("Player data is missing required field 'created_at'.")
        return cls(
            name=data["name"],
            created_at=data["created_at"],
            handle=data.get("handle", "@operator"),
            role_title=data.get("role_title", "Tactical Architect"),
            email=data.get("email", ""),
            theme_preference=data.get("theme_preference", "light"),
            notify_daily_briefing=data.get("notify_daily_briefing", True),
            notify_streak_alert=data.get("notify_streak_alert", True),
            notify_xp_milestone=data.get("notify_xp_milestone", True),
            sound_enabled=data.get("sound_enabled", True),
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the Player to a JSON-compatible dictionary."""
        return {
            "name": self.name,
            "created_at": self.created_at,
            "handle": self.handle,
            "role_title": self.role_title,
            "email": self.email,
            "theme_preference": self.theme_preference,
            "notify_daily_briefing": self.notify_daily_briefing,
            "notify_streak_alert": self.notify_streak_alert,
            "notify_xp_milestone": self.notify_xp_milestone,
            "sound_enabled": self.sound_enabled,
        }
