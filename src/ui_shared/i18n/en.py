"""English UI vocabulary. Stored keys and user input are never translated."""

from .ar import ascii_digits

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")
LABELS = {
    "dashboard": "Dashboard", "quests": "My Quests", "timeline": "Timeline & Calendar",
    "quest_form": "Quest Editor", "quest_details": "Quest Details", "statistics": "Statistics",
    "achievements": "Achievements", "settings": "Settings",
}
COMMA = ","
SHELL = {
    "resume_draft": "Resume Quest Draft", "discard_draft": "Discard",
    "discard_title": "Discard quest draft?", "discard_warning": "Your unsaved changes will be lost.",
    "language": "Language", "language_saved": "Language changed to English.",
    "monogram": "BQ", "app_name": "badQuester", "command_center": "COMMAND CENTER",
    "cut": "Cut", "copy": "Copy", "paste": "Paste", "select_all": "Select all",
    "confirmation_required": "Confirmation required", "operator_level": "Level {level}",
    "streak": "{days} day streak", "system_online": "System online",
    "streak_risk": "Streak at risk ({days} days)", "player": "Player",
    "warning": "Warning",
    "done": "Done", "something_wrong": "Something went wrong", "level_up": "Level up", "update": "Update",
    "next_medal": "Next medal", "dismiss_notification": "Dismiss notification",
    "monthly_error": "Monthly update failed", "refresh_error": "Could not refresh your data",
    "reload_error": "Could not reload your data", "achievement_error": "Could not update achievements",
    "data_updated": "Data updated", "external_change": "Save changed elsewhere. Your unsaved edits are still here.",
    "monthly_cleanup": "Monthly cleanup · {date}",
    "archive_summary": "Archived {count} · {completed} completed, {unfinished} unfinished. Daily quests unchanged.",
    "startup_error": "Could not load data",
    "save_preserved": "Your existing save was not overwritten. Keep a safe backup before restarting.",
    "close": "Close", "cancel": "Cancel", "confirm": "Confirm", "save": "Save", "delete": "Delete",
    "back": "Back", "next": "Next", "previous": "Previous", "notifications": "Notifications",
    "no_notifications": "No new notifications", "archive": "Archive", "restore": "Restore",
    "new_quest": "New quest", "level": "Level", "xp": "XP", "daily_briefing": "Daily briefing",
    "due": "Due", "overdue": "Overdue", "due_today": "Due today", "one_day_left": "One day left",
    "morning": "Good morning", "afternoon": "Good afternoon", "evening": "Good evening",
    "quest_completed": "Quest completed", "subtask_completed": "Subtask completed",
    "subtasks_completed": "All subtasks completed", "subtask_reopened": "Subtask reopened",
    "daily_completed": "Daily quest completed", "badge_unlocked": "Badge unlocked",
    "level_reached": "You reached level {level}", "xp_total": "{xp} total",
    "active_quests": "{count} active", "overdue_quests": "{count} overdue",
    "due_within_day": "{count} due within 24 hours",
}


def label(key: str) -> str:
    return LABELS.get(key, key)


def digits(value: object) -> str:
    return str(value)


def number(value: int) -> str:
    return f"{value:,}"


def quest_count(value: int) -> str:
    return "1 quest" if value == 1 else f"{number(value)} quests"


def error_text(exc: Exception) -> str:
    message = str(exc).lower()
    if "changed" in message or "replaced" in message:
        return "Data changed elsewhere. Copy your draft and reopen the quest before saving."
    if "title" in message:
        return "Enter a valid title."
    if "deadline" in message or "date" in message:
        return "Check the start date and deadline."
    if isinstance(exc, OSError) or "save" in message or "write" in message:
        return "Could not save. Check free space and write permissions."
    return "Could not complete the operation. Check your data and try again."


def storage_error_text(exc: Exception) -> str:
    return f"{error_text(exc)}\n\n{SHELL['save_preserved']}"
