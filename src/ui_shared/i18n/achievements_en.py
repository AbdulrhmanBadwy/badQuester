"""Use canonical English medal definitions without copying the model catalog."""

from src.models.achievement import ACHIEVEMENT_CATALOG, TRACK_NAMES as TRACKS, RANKS
from .en import number, quest_count

ACHIEVEMENTS = {d.id: (d.title, d.description, d.requirement_text) for d in ACHIEVEMENT_CATALOG}
UNITS = {d.metric_key: d.unit_label for d in ACHIEVEMENT_CATALOG}
TEXT = {
    "next_achievement": "Next achievement", "view_track": "View track", "archive": "Milestone archive",
    "your": "Your", "achievements": "Achievements", "unlocked": "Unlocked", "bonus": "Bonus XP",
    "next_milestone": "Next milestone", "view_quests": "View quests", "complete": "Legendary · All tracks complete!",
    "all": "All", "progress": "In progress", "completed": "Completed", "near": "Within reach",
    "empty": "No tracks match this filter yet.", "details": "Details", "earned": "Earned", "locked": "Locked",
    "next": "Next", "done": "Done", "best": "Best", "level": "Level", "legendary_complete": "Legendary · Complete",
    "all_medals": "All five medals earned!", "pending": "Target reached! Your medal awaits.",
    "today_done": "Daily goal met. Come back tomorrow!", "keep_streak": "Finish a quest or subtask to keep your streak.",
    "today_remaining": "Complete {count} more today.", "remaining": "{lead} {count} {unit} to {rank}.",
    "earned_date": "Earned on {date}", "unlocks": "New achievements", "close": "Close achievements",
}

LEGACY_LABELS = {
    "NEXT MILESTONE": TEXT['next_milestone'], "NEXT ACHIEVEMENT": TEXT['next_achievement'],
    "VIEW QUESTS": TEXT['view_quests'], "VIEW TRACK": TEXT['view_track'], "DETAILS": TEXT['details'],
}


def achievement_title(achievement_id: str) -> str:
    return ACHIEVEMENTS.get(achievement_id, (achievement_id, "", ""))[0]


def achievement_description(achievement_id: str) -> str:
    return ACHIEVEMENTS.get(achievement_id, ("", "", ""))[1]


def achievement_requirement(achievement_id: str) -> str:
    return ACHIEVEMENTS.get(achievement_id, ("", "", ""))[2]


def encouragement_text(metric: str, remaining: int, percentage: float, rank: int,
                       today_remaining: int | None, has_next: bool) -> str:
    if not has_next:
        return TEXT["all_medals"]
    if not remaining:
        return TEXT["pending"]
    if today_remaining is not None:
        if not today_remaining:
            return TEXT["today_done"]
        if metric == "best_streak":
            return TEXT["keep_streak"]
        return TEXT["today_remaining"].format(count=quest_count(today_remaining))
    lead = "Almost there!" if percentage >= 75 else "Keep going!"
    return TEXT["remaining"].format(lead=lead, count=number(remaining), unit=UNITS[metric], rank=RANKS[rank])
