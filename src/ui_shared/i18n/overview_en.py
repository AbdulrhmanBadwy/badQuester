"""English dashboard, statistics and chart copy."""

from .en import label, number, WEEKDAYS, quest_count
from .quests_en import text

TEMPLATES = {
    "welcome": "Welcome back, {0}. Turn your goals into quests and your quests into progress.",
    "level": "Level {0}", "next_level": "{0} XP to level {1}", "xp_progress": "{0} / {1} XP",
    "percent": "{0}%", "best": "Best: {0}", "week_xp": "+{0} this week",
    "completion_rate": "{0} completed · {1}% completion", "mission_xp": "Quests: {0} XP",
    "badge_xp": "Badges: +{0} XP", "active_quests": "Active quests ({0})", "progress": "Progress: {0}%",
    "subtasks": "Subtasks: {0} of {1}", "view_active": "View all active quests ({0}) →",
    "done": "{0} of {1} done", "daily_done": "Done · +{0} XP", "daily_complete": "Complete +{0}",
    "to_level": "{0}% to level {1}", "total": "Total: {0}", "peak_xp": "Peak: {0} XP",
    "daily_quests": "Daily quests: {0} of {1}", "active_days": "Active days: {0} of 28",
    "day_info": "{0} / {1} / {2} XP", "versus": "{0} vs {1}",
    "rhythm": "Most finishes · {0} ({1})\nFewest · {2} ({3})",
    "habit": "{0} of {1} days · {2}% complete", "missed_habit": "{0} days missed · {1}% complete",
    "ratio": "{0}/{1}", "named": "{0} / {1}", "discipline": "On time · {0} ({1}%)     Late · {2} ({3}%)",
    "backlog": "Overdue: {0} · Open over 7 days: {1}", "activity": "Completed {0} quest · {1} · {2}.",
    "hard_attention": "Hard quests needing attention · {0} overdue, {1} open over 7 days.",
    "hard_open": "{0} open hard quests. All completions so far are easy or medium.",
    "no_hard": "No hard quests among {0} completions.", "strength_habit": "{0} · {1} of {2} days",
    "strength_category": "{0} · {1} of {2} completed", "overdue": "{0} overdue quests",
    "stale": "{0} open for over 7 days", "bottleneck_habit": "{0} · {1} of {2} days missed",
    "open_category": "{0} · {1} still open", "week": "Week of {0}",
}


def template(key: str, *values: object) -> str:
    return TEMPLATES[key].format(*(number(v) if isinstance(v, int) else v for v in values))


def days(value: int) -> str:
    return "1 day" if value == 1 else f"{number(value)} days"


def weekday(key: str) -> str:
    return next((name for name in WEEKDAYS if name[:3] == key.title()), key)


def short_weekday(name: str) -> str:
    return name[:1]


def focus_reason(focus: object) -> str:
    return focus.reason


def strength(review: object) -> str:
    best, strongest = review.best_habit, review.strongest
    if best and (not strongest or (best.rate, best.done) > (strongest.rate, strongest.finished)):
        return template('strength_habit', best.title, best.done, best.opportunities)
    if strongest:
        return template('strength_category', label(strongest.name), strongest.finished,
                        strongest.finished + strongest.open_count)
    return text('Not enough data yet')


def bottleneck(review: object) -> str:
    stats, missed = review.discipline, review.missed_habit
    if stats.overdue:
        return template('overdue', stats.overdue)
    if stats.stale:
        return template('stale', stats.stale)
    if missed:
        return template('bottleneck_habit', missed.title, missed.misses, missed.opportunities)
    if review.neglected and review.strongest and review.neglected.rate < review.strongest.rate:
        return template('open_category', label(review.neglected.name), review.neglected.open_count)
    if any(p.finished or p.open_count for p in review.categories) or review.best_habit:
        return 'No overdue or stale quests'
    return text('Not enough data yet')


def hard_note(review: object) -> str:
    hard = next(p for p in review.difficulties if p.name == 'Hard')
    finished = sum(p.finished for p in review.difficulties)
    if hard.stale or hard.overdue:
        return template('hard_attention', hard.overdue, hard.stale)
    if hard.open_count and not hard.finished and finished:
        return template('hard_open', hard.open_count)
    if not hard.open_count and not hard.finished and finished >= 3:
        return template('no_hard', finished)
    return ''


def activity_description(item: object) -> str:
    return template('activity', label(item.quest_type), label(item.difficulty), label(item.category))
