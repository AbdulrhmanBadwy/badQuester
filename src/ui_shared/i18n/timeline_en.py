"""English Timeline vocabulary and dates."""

from datetime import date
from .en import MONTHS, WEEKDAYS, digits, number

COPY = {
    "today": "Today", "all": "All", "schedule": "Schedule quest", "new": "Schedule new quest",
    "title": "Quest title *", "title_hint": "Quest title", "category": "Category", "difficulty": "Difficulty",
    "start": "Start date", "deadline": "Deadline *", "reward": "XP reward", "cancel": "Cancel",
    "close": "Close", "preview": "Quest preview", "empty_description": "No description.",
    "title_required": "Enter a quest title before scheduling.", "deadline_required": "Enter a YYYY-MM-DD deadline.",
    "date_overflow": "Deadline is outside the supported range.",
    "before_range": "Week starts before the earliest supported date.",
    "after_range": "This period exceeds the last supported date.",
    "scheduled": "Quest scheduled", "moved": "Quest moved", "duration_updated": "Duration updated",
    "start_updated": "Start date updated", "due_updated": "Deadline updated", "created": "Quest created",
    "starts": "Starts", "due": "Due", "empty_day": "No quests scheduled for this day",
    "stale": "Check the latest dates and drag again.", "stale_title": "Schedule changed elsewhere",
    "update_failed": "Schedule update failed", "mission": "Quest schedule", "timeline": "Timeline",
    "calendar": "& Calendar", "subtitle": "Track quest deadlines, schedules and overdue alerts.",
    "subtitle_short": "Plan quests and track deadlines.", "quest_reward": "Quest / Reward",
    "window": "15-day window", "empty_window": "No quests in this period",
    "delete_body": "Permanently delete this quest? No XP will be awarded.",
    "delete_confirm": "Delete quest", "destructive": "This cannot be undone", "deleted": "Quest deleted",
    "previous": "Previous period", "next": "Next period",
}


def text(key: str) -> str:
    return COPY.get(key, key)


def date_text(value: date | None, *, year: bool = True, weekday: bool = False) -> str:
    if value is None:
        return "—"
    result = f"{digits(value.day)} {MONTHS[value.month - 1]}"
    if year:
        result += f" {digits(value.year)}"
    return f"{WEEKDAYS[value.weekday()]}, {result}" if weekday else result


def month_text(value: date) -> str:
    return f"{MONTHS[value.month - 1]} {digits(value.year)}"


def date_range(first: date, last: date) -> str:
    return f"{date_text(first)} – {date_text(last)}"


def duration(days: int) -> str:
    return "Duration: 1 day" if days == 1 else f"Duration: {number(days)} days"


def xp(value: int) -> str:
    return f"+{number(value)} XP"


def percent(value: int) -> str:
    return f"{value}%"


def progress(value: int) -> str:
    return f"Progress: {percent(value)}"


def more(value: int) -> str:
    return f"+{number(value)} more"


def scheduled_count(value: int) -> str:
    return f"Scheduled quests: {number(value)}"


def dates(start: date | None, deadline: date | None, completed: date | None = None) -> str:
    result = f"Start: {date_text(start)}\nDeadline: {date_text(deadline)}"
    return result + (f"\nCompleted: {date_text(completed)}" if completed else "")


def week_title(first: date) -> str:
    return f"Week of {date_text(first)}"


def month_title(selected: date) -> str:
    return f"{month_text(selected)} calendar"


def today_title(today: date) -> str:
    return f"Today: {date_text(today, year=False)}"


def window_title(first: date, last: date) -> str:
    return f"Upcoming schedule ({date_range(first, last)})"


def delete_title(title: str) -> str:
    return f'Delete “{title}”?'
