"""Achievement catalog definitions and unlock persistence models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from src.models.player import format_local_datetime, validate_iso_datetime
from src.models.quest import generate_id, is_strict_int, validate_non_empty_str


@dataclass(frozen=True)
class AchievementDefinition:
    """Static metadata describing a single unlockable milestone badge."""

    id: str
    title: str
    description: str
    requirement_text: str
    xp_reward: int
    metric_key: str
    target_value: int
    unit_label: str
    icon_kind: str
    tier: int

    @property
    def track(self) -> str:
        return TRACK_NAMES[self.metric_key]

    @property
    def rank(self) -> str:
        return RANKS[self.tier]


RANKS = ("Bronze", "Silver", "Gold", "Diamond", "Legendary")
RANK_REWARDS = (25, 50, 100, 200, 400)
TRACK_NAMES = {
    "best_streak": "Iron Streak",
    "total_completions": "Quest Hunter",
    "hard_completions": "Deep Worker",
    "on_time_deadlines": "Deadline Master",
    "completed_subtasks": "Tactical Breakdown",
    "mission_xp": "XP Collector",
    "level": "System Architect",
    "daily_discipline": "Daily Discipline",
}


def _advanced(
    metric: str, icon: str, unit: str, requirement: str, milestones: tuple[tuple[int, str], ...],
) -> tuple[AchievementDefinition, ...]:
    """Generate the upper ranks of a track, preserving the original lower ranks."""
    return tuple(
        AchievementDefinition(
            id=f"{metric}_{target}", title=title, description=requirement.format(target),
            requirement_text=requirement.format(target), xp_reward=RANK_REWARDS[tier],
            metric_key=metric, target_value=target, unit_label=unit, icon_kind=icon, tier=tier,
        )
        for tier, (target, title) in enumerate(milestones, start=len(RANKS) - len(milestones))
    )


ACHIEVEMENT_CATALOG: tuple[AchievementDefinition, ...] = (
    AchievementDefinition(
        id="iron_streak_1",
        title="IRON STREAK I",
        description="Maintain an active quest streak for 3 consecutive days.",
        requirement_text="Reach a 3-day consecutive active streak.",
        xp_reward=25,
        metric_key="best_streak",
        target_value=3,
        unit_label="DAYS",
        icon_kind="flame",
        tier=0,
    ),
    AchievementDefinition(
        id="iron_streak_2",
        title="IRON STREAK II",
        description="Maintain an active quest streak for 7 consecutive days.",
        requirement_text="Reach a 7-day consecutive active streak.",
        xp_reward=50,
        metric_key="best_streak",
        target_value=7,
        unit_label="DAYS",
        icon_kind="flame",
        tier=1,
    ),
    AchievementDefinition(
        id="iron_streak_3",
        title="IRON STREAK III",
        description="Maintain an active quest streak for 14 consecutive days.",
        requirement_text="Reach a 14-day consecutive active streak.",
        xp_reward=100,
        metric_key="best_streak",
        target_value=14,
        unit_label="DAYS",
        icon_kind="flame",
        tier=2,
    ),
    AchievementDefinition(
        id="unstoppable_30",
        title="UNSTOPPABLE",
        description="Command 30 consecutive active mission days without breaking discipline.",
        requirement_text="Reach a 30-day consecutive active streak.",
        xp_reward=200,
        metric_key="best_streak",
        target_value=30,
        unit_label="DAYS",
        icon_kind="shield",
        tier=3,
    ),
    AchievementDefinition(
        id="field_operative",
        title="FIELD OPERATIVE",
        description="Complete 5 total quests across normal missions and daily habits.",
        requirement_text="Complete 5 total quests across any category.",
        xp_reward=25,
        metric_key="total_completions",
        target_value=5,
        unit_label="QUESTS",
        icon_kind="target",
        tier=0,
    ),
    AchievementDefinition(
        id="vanguard_25",
        title="VANGUARD",
        description="Complete 25 total quests across all mission categories.",
        requirement_text="Complete 25 total quests across all categories.",
        xp_reward=75,
        metric_key="total_completions",
        target_value=25,
        unit_label="QUESTS",
        icon_kind="target",
        tier=1,
    ),
    AchievementDefinition(
        id="centurion",
        title="CENTURION",
        description="Complete 100 total quests across all categories.",
        requirement_text="Complete 100 total quests across all categories.",
        xp_reward=200,
        metric_key="total_completions",
        target_value=100,
        unit_label="QUESTS",
        icon_kind="crown",
        tier=2,
    ),
    AchievementDefinition(
        id="deep_worker",
        title="DEEP WORKER",
        description="Complete 10 Hard-difficulty quests across any category.",
        requirement_text="Complete 10 Hard-difficulty quests.",
        xp_reward=75,
        metric_key="hard_completions",
        target_value=10,
        unit_label="HARD QUESTS",
        icon_kind="zap",
        tier=0,
    ),
    AchievementDefinition(
        id="zero_overdue",
        title="ZERO OVERDUE",
        description="Finish 3 deadline-scheduled quests on or before their deadline.",
        requirement_text="Complete 3 scheduled quests on or before deadline.",
        xp_reward=40,
        metric_key="on_time_deadlines",
        target_value=3,
        unit_label="ON-TIME",
        icon_kind="clock",
        tier=0,
    ),
    AchievementDefinition(
        id="subtask_tactician",
        title="TACTICAL BREAKDOWN",
        description="Check off 10 subtasks across structured multi-step missions.",
        requirement_text="Complete 10 subtasks across missions.",
        xp_reward=40,
        metric_key="completed_subtasks",
        target_value=10,
        unit_label="SUBTASKS",
        icon_kind="check",
        tier=0,
    ),
    AchievementDefinition(
        id="first_500_xp",
        title="FIRST 500 XP",
        description="Accumulate 500 mission XP across completed quests and daily check-ins.",
        requirement_text="Earn 500 mission XP from quests and dailies.",
        xp_reward=50,
        metric_key="mission_xp",
        target_value=500,
        unit_label="XP",
        icon_kind="star",
        tier=0,
    ),
    AchievementDefinition(
        id="system_architect",
        title="SYSTEM ARCHITECT",
        description="Ascend to Operator Level 20 through sustained tactical execution.",
        requirement_text="Reach Operator Level 20 (1,900+ XP).",
        xp_reward=200,
        metric_key="level",
        target_value=20,
        unit_label="LEVEL",
        icon_kind="cpu",
        tier=0,
    ),
    *_advanced("best_streak", "flame", "DAYS", "Stay active for {:,} consecutive days.", (
        (100, "ETERNAL FLAME"),
    )),
    *_advanced("total_completions", "target", "QUESTS", "Complete {:,} normal or daily quests.", (
        (500, "PATHFINDER"), (1000, "QUEST LEGEND"),
    )),
    *_advanced("hard_completions", "zap", "HARD QUESTS", "Complete {:,} Hard quests.", (
        (30, "FOCUS MODE"), (75, "LIMIT BREAKER"), (150, "TITAN"), (300, "APEX HUNTER"),
    )),
    *_advanced("on_time_deadlines", "clock", "ON-TIME", "Finish {:,} quests by their deadlines.", (
        (15, "RIGHT ON TIME"), (50, "PACESETTER"), (150, "CLOCKWORK"), (300, "TIME LORD"),
    )),
    *_advanced("completed_subtasks", "check", "SUBTASKS", "Complete {:,} subtasks.", (
        (50, "STEP BY STEP"), (150, "STRATEGIST"), (500, "MASTERMIND"), (1000, "GRANDMASTER"),
    )),
    *_advanced("mission_xp", "star", "XP", "Earn {:,} mission XP, excluding badge bonuses.", (
        (2500, "RISING STAR"), (10000, "SUPERNOVA"), (25000, "PULSAR"), (50000, "COSMIC FORCE"),
    )),
    *_advanced("level", "cpu", "LEVEL", "Reach Operator Level {:,}.", (
        (50, "COMMANDER"), (100, "CENTURION PRIME"), (250, "OVERLORD"), (500, "TRANSCENDENT"),
    )),
    *_advanced("daily_discipline", "shield", "DAYS", "Finish 3+ normal or daily quests each day for {} consecutive days.", (
        (3, "HAT TRICK"), (7, "STEADY RHYTHM"), (14, "FULL STRIDE"), (30, "IRON WILL"), (90, "RELENTLESS"),
    )),
)

ACHIEVEMENT_BY_ID: dict[str, AchievementDefinition] = {
    defn.id: defn for defn in ACHIEVEMENT_CATALOG
}


@dataclass
class AchievementUnlockRecord:
    """Persisted record of an unlocked achievement and its bonus XP award."""

    id: str
    achievement_id: str
    unlocked_at: str
    xp_awarded: int

    def __post_init__(self) -> None:
        self.id = validate_non_empty_str(self.id, "id")
        self.achievement_id = validate_non_empty_str(self.achievement_id, "achievement_id")
        if self.achievement_id not in ACHIEVEMENT_BY_ID:
            raise ValueError(f"Unknown 'achievement_id': {self.achievement_id!r}.")
        defn = ACHIEVEMENT_BY_ID[self.achievement_id]
        if not is_strict_int(self.xp_awarded) or self.xp_awarded != defn.xp_reward:
            raise ValueError(
                f"'xp_awarded' ({self.xp_awarded!r}) does not match achievement "
                f"{self.achievement_id!r} reward (expected {defn.xp_reward})."
            )
        self.unlocked_at = validate_iso_datetime(self.unlocked_at, "unlocked_at")

    @classmethod
    def create(
        cls,
        definition: AchievementDefinition,
        record_id: str | None = None,
        now: datetime | None = None,
    ) -> AchievementUnlockRecord:
        return cls(
            id=record_id if record_id is not None else generate_id("ach"),
            achievement_id=definition.id,
            unlocked_at=format_local_datetime(now),
            xp_awarded=definition.xp_reward,
        )

    @classmethod
    def from_dict(cls, data: Any) -> AchievementUnlockRecord:
        if not isinstance(data, dict):
            raise ValueError("Achievement unlock record must be a JSON object.")
        for req in ("id", "achievement_id", "unlocked_at", "xp_awarded"):
            if req not in data:
                raise ValueError(f"Achievement record is missing required field '{req}'.")
        return cls(
            id=data["id"],
            achievement_id=data["achievement_id"],
            unlocked_at=data["unlocked_at"],
            xp_awarded=data["xp_awarded"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "achievement_id": self.achievement_id,
            "unlocked_at": self.unlocked_at,
            "xp_awarded": self.xp_awarded,
        }
