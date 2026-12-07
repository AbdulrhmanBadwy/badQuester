"""Player data representation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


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
    """Represents the single player's stored profile data.

    Derived stats (Total XP, Level, Streaks, completion counts) are calculated
    dynamically from completion history rather than stored on Player.
    """

    name: str
    created_at: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Player 'name' must be a non-empty string.")
        self.name = self.name.strip()
        self.created_at = validate_iso_datetime(self.created_at, "created_at")

    @classmethod
    def create_default(cls, name: str = "Player", now: datetime | None = None) -> Player:
        """Create a new Player profile initialized with local system time."""
        return cls(name=name, created_at=format_local_datetime(now))

    @classmethod
    def from_dict(cls, data: Any) -> Player:
        """Deserialize and validate a Player from a JSON dictionary."""
        if not isinstance(data, dict):
            raise ValueError("Player data must be a JSON object.")
        if "name" not in data:
            raise ValueError("Player data is missing required field 'name'.")
        if "created_at" not in data:
            raise ValueError("Player data is missing required field 'created_at'.")
        return cls(
            name=data["name"],
            created_at=data["created_at"],
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the Player to a JSON-compatible dictionary."""
        return {
            "name": self.name,
            "created_at": self.created_at,
        }
