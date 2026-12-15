"""Editorial formatting helpers (Google Stitch voice & content strategy)."""

from __future__ import annotations

from datetime import date, datetime


def format_xp(xp_value: int, signed: bool = False) -> str:
    """Format XP with comma separators and XP suffix (e.g., '12,450 XP' or '+25 XP')."""
    prefix = "+" if signed and xp_value >= 0 else ""
    return f"{prefix}{xp_value:,} XP"


def format_editorial_date(value: str | date | datetime | None = None) -> str:
    """Format a date or ISO timestamp as uppercase editorial text (e.g., 'DEC 07, 2026')."""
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
            return str(value).upper()
    return target.strftime("%b %d, %Y").upper()


def format_short_month_day(value: str | date | datetime) -> str:
    """Format a date or ISO timestamp as short uppercase month/day (e.g., 'DEC 06')."""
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
            return str(value).upper()
    return target.strftime("%b %d").upper()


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
        return f"DUE {deadline.upper()}", "scheduled"

    short_due = due.strftime("%b %d").upper()
    days_left = (due - ref).days
    if days_left < 0:
        return f"OVERDUE · {short_due}", "overdue"
    if days_left == 0:
        return f"DUE TODAY · {short_due}", "due_soon"
    if days_left == 1:
        return f"1D LEFT · {short_due}", "due_soon"
    return f"DUE {short_due}", "scheduled"


def format_header_dateline(now: datetime | None = None) -> str:
    """Format top header dateline (e.g., 'MON, DEC 07, 2026 · COMMAND CENTER')."""
    target = now if now is not None else datetime.now()
    return f"{target.strftime('%a, %b %d, %Y').upper()} · COMMAND CENTER"


def greeting_for_time(player_name: str, now: datetime | None = None) -> str:
    """Build Stitch tactical time-of-day greeting (e.g., 'GOOD AFTERNOON, PLAYER')."""
    target = now if now is not None else datetime.now()
    hour = target.hour
    if hour < 12:
        salutation = "GOOD MORNING"
    elif hour < 18:
        salutation = "GOOD AFTERNOON"
    else:
        salutation = "GOOD EVENING"
    return f"{salutation}, {player_name.upper()}"


def player_initials(player_name: str) -> str:
    """Extract 1–2 uppercase initials for the top-right operator avatar chip."""
    parts = [part for part in player_name.strip().split() if part]
    if not parts:
        return "OP"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def difficulty_badge_variant(difficulty: str) -> str:
    """Map quest difficulty to a Stitch semantic badge variant."""
    mapping = {
        "Hard": "error",
        "Medium": "yellow",
        "Easy": "neutral",
    }
    return mapping.get(difficulty, "neutral")
