"""English quest and settings labels and templates."""

from .en import label, number

COPY = {
    "settings_prefix": "Profile &", "settings_accent": "Settings",
    "theme_active": "Active", "theme_select": "Select",
    "sound_files_hint": "Sound effects use the bundled WAV files.",
}
TEMPLATES = {
    "all_count": "All ({0})", "active_count": "Active ({0})", "daily_count": "Daily ({0})",
    "completed_count": "Completed ({0})", "archived_count": "Archived ({0})",
    "percent_complete": "{0}% complete", "subtasks": "Subtasks: {0} of {1}", "done_count": "{0} of {1} done",
    "xp": "+{0} XP", "percent": "{0}%", "delete_title": "Delete “{0}”?",
    "delete_body": "Permanently delete “{0}”? You will earn no XP for this quest.",
    "pause_title": "Pause “{0}”?", "pause_body": "Pause “{0}”? History, streaks and XP will be preserved.",
    "hide_body": "Hide “{0}” from completed quests? Your XP, level, streak and statistics will be preserved.",
    "hidden": "{0} · XP unchanged.", "back": "← Back to {0}", "difficulty": "Difficulty: {0}",
    "reward": "Reward: {0}", "start": "Start: {0}", "created": "Created: {0}", "timeline": "Timeline · {0}",
    "projection_split": "Subtasks earned +{0} XP. Finish for +{1} XP ({2} total · level {3}).",
    "projection": "Finish for +{0} XP ({1} total · level {2}).",
    "awarded": "Quest complete · +{0} XP awarded", "total": "Total: {0}", "earned": "Earned: {0}",
    "per_day": "{0} / day", "available": "Available today. Earn +{0} XP and keep your streak.",
    "days": "{0} days", "editor": "Edit quest · {0}", "locked": "{0} quest (type locked while editing)",
    "id": "ID: {0}", "split": "{0} subtasks · XP split: [{1}] = +{2} total.",
    "save_error": "Could not save the quest. Your draft is still here.\n{0}",
    "date_order": "Choose a deadline on or after {0} or change the start date.",
    "invalid_date": "Enter a valid {0} in YYYY-MM-DD format, e.g. 2026-12-15.",
    "account_created": "Account created: {0} ({1})", "processed": "Last processed: {0}",
    "reset_summary": "Permanently erase {0}, your {1}-day streak, achievements and all quests. This cannot be undone.",
    "release": "Release {0}", "level": "Level {0}", "notification": "{0} · {1}",
    "reset_warning": "Permanently erase all progress for {0} (level {1})?\nCurrent streak: {2} / Best: {3}\nActive quests: {4}, completions: {5}, medals: {6}\nExport a backup first. This cannot be undone.",
    "card_progress": "Progress: {0}%", "completed": "Completed: {0}", "subtask_name": "Subtask {0}",
    "remove_subtask": "Remove subtask {0}", "backup_name": "badQuester_backup_{0}.json",
}


def text(key: str) -> str:
    return COPY.get(key, label(key))


def template(key: str, *values: object) -> str:
    return TEMPLATES[key].format(*(number(v) if isinstance(v, int) else v for v in values))


def ltr(value: str) -> str:
    return value


def combo_items(combo: object, values: object) -> None:
    for value in values:
        combo.addItem(text(value), value)
