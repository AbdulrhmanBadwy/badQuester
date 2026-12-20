"""Localized display formatting; all stored dates, values and enum keys stay canonical."""

from __future__ import annotations

from datetime import date, datetime

from src.ui_shared import i18n


def format_xp(xp_value: int, signed: bool = False) -> str:
    """Format experience with localized digits, grouping and optional positive sign."""
    prefix = "+" if signed and xp_value >= 0 else ""
    return f"{prefix}{i18n.core.number(xp_value)} {i18n.core.SHELL['xp']}"


def format_editorial_date(value: str | date | datetime | None = None) -> str:
    """Display a date or ISO timestamp using localized month names."""
    if value is None:
        target = date.today()
    elif isinstance(value, datetime):
        target = value.date()
    elif isinstance(value, date):
        target = value
    else:
        try:
            if "T" in value or " " in value:
                target = datetime.fromisoformat(value).date()
            else:
                target = date.fromisoformat(value)
        except ValueError:
            return i18n.core.digits(value)
    return f"{i18n.core.digits(target.day)} {i18n.core.MONTHS[target.month - 1]} {i18n.core.digits(target.year)}"


def format_short_month_day(value: str | date | datetime) -> str:
    """Display a date or ISO timestamp as localized day and month."""
    if isinstance(value, datetime):
        target = value.date()
    elif isinstance(value, date):
        target = value
    else:
        try:
            if "T" in value or " " in value:
                target = datetime.fromisoformat(value).date()
            else:
                target = date.fromisoformat(value)
        except ValueError:
            return i18n.core.digits(value)
    return f"{i18n.core.digits(target.day)} {i18n.core.MONTHS[target.month - 1]}"


def format_deadline_caption(
    deadline: str | None,
    today: date | None = None,
) -> tuple[str, str]:
    """Return (caption_text, urgency_state) for an active quest's deadline."""
    if not deadline:
        return "", "none"
    ref = today if today is not None else date.today()
    try:
        due = date.fromisoformat(deadline)
    except ValueError:
        return f"{i18n.core.SHELL['due']} {i18n.core.digits(deadline)}", "scheduled"

    short_due = format_short_month_day(due)
    days_left = (due - ref).days
    if days_left < 0:
        return f"{i18n.core.SHELL['overdue']} · {short_due}", "overdue"
    if days_left == 0:
        return f"{i18n.core.SHELL['due_today']} · {short_due}", "due_soon"
    if days_left == 1:
        return f"{i18n.core.SHELL['one_day_left']} · {short_due}", "due_soon"
    return f"{i18n.core.SHELL['due']} {short_due}", "scheduled"


def format_header_dateline(now: datetime | None = None) -> str:
    """Format the shell dateline in the active language without OS-locale dependencies."""
    target = now if now is not None else datetime.now()
    return f"{i18n.core.WEEKDAYS[target.weekday()]}{i18n.core.COMMA} {format_editorial_date(target)} · {i18n.core.SHELL['command_center']}"


def greeting_for_time(player_name: str, now: datetime | None = None) -> str:
    """Build a time-of-day greeting, preserving the player's exact name."""
    target = now if now is not None else datetime.now()
    hour = target.hour
    if hour < 12:
        salutation = i18n.core.SHELL['morning']
    elif hour < 18:
        salutation = i18n.core.SHELL['afternoon']
    else:
        salutation = i18n.core.SHELL['evening']
    return f"{salutation}{i18n.core.COMMA} {player_name}"


def player_initials(player_name: str) -> str:
    """Extract 1–2 initials without changing the player's letter case."""
    parts = [part for part in player_name.strip().split() if part]
    if not parts:
        return i18n.core.SHELL['monogram']
    if len(parts) == 1:
        return parts[0][:2]
    return parts[0][0] + parts[-1][0]


def difficulty_badge_variant(difficulty: str) -> str:
    """Map quest difficulty to a Stitch semantic badge variant."""
    mapping = {
        "Hard": "error",
        "Medium": "yellow",
        "Easy": "neutral",
    }
    return mapping.get(difficulty, "neutral")


def paragraph_direction(text: str, rtl: bool) -> str:
    """Pick the first strong direction for rich text without changing the input."""
    from unicodedata import bidirectional

    for char in text:
        kind = bidirectional(char)
        if kind in ("R", "AL"):
            return "rtl"
        if kind == "L":
            return "ltr"
    return "rtl" if rtl else "ltr"
