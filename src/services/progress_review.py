"""Read-only progress insights from a single saved snapshot."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from src.models.quest import DIFFICULTY_XP, QUEST_CATEGORIES, Quest
from src.storage.json_manager import AppData

WEEKDAYS = ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri")


@dataclass(frozen=True)
class Performance:
    name: str
    finished: int
    open_count: int
    overdue: int
    stale: int
    share: float | None

    @property
    def rate(self) -> float | None:
        total = self.finished + self.open_count
        return self.finished / total if total else None


@dataclass(frozen=True)
class Habit:
    quest_id: str
    title: str
    done: int
    opportunities: int
    pending: bool

    @property
    def misses(self) -> int:
        return self.opportunities - self.done

    @property
    def rate(self) -> float | None:
        return self.done / self.opportunities if self.opportunities else None


@dataclass(frozen=True)
class Discipline:
    on_time: int
    late: int
    overdue: int
    stale: int

    @property
    def rate(self) -> float | None:
        total = self.on_time + self.late
        return self.on_time / total if total else None


@dataclass(frozen=True)
class ProgressDay:
    day: date
    quests: int
    xp: int
    active: bool


@dataclass(frozen=True)
class FocusQuest:
    quest_id: str
    quest_type: str
    title: str
    reason: str
    reason_key: str = ""


@dataclass(frozen=True)
class ProgressReview:
    days: tuple[ProgressDay, ...]
    focus: FocusQuest | None
    categories: tuple[Performance, ...]
    difficulties: tuple[Performance, ...]
    strongest: Performance | None
    neglected: Performance | None
    discipline: Discipline
    best_habit: Habit | None
    missed_habit: Habit | None
    rhythm: tuple[int, ...]
    peak: tuple[str, ...]
    quiet: tuple[str, ...]
    hard_note: str
    strength: str
    bottleneck: str

    @property
    def comparisons(self) -> list[tuple[str, int, int]]:
        """Each row compares the latest seven calendar days with the preceding seven."""
        current, prior = self.days[-7:], self.days[-14:-7]
        return [
            ("Active days", sum(d.active for d in current), sum(d.active for d in prior)),
            ("Quests finished", sum(d.quests for d in current), sum(d.quests for d in prior)),
            ("XP earned", sum(d.xp for d in current), sum(d.xp for d in prior)),
        ]


def _habits(data: AppData, today: date) -> list[Habit]:
    logged: dict[str, set[date]] = defaultdict(set)
    for record in data.daily_completions:
        logged[record.daily_quest_id].add(date.fromisoformat(record.completed_date))
    habits = []
    for quest in data.daily_quests:
        if not quest.is_active:
            continue
        created = datetime.fromisoformat(quest.created_at).date()
        start = max(created, today - timedelta(days=27))
        if start > today:
            continue
        dates = logged[quest.id]
        pending = today not in dates
        done = sum(start <= day <= today for day in dates)
        opportunities = (today - start).days + int(not pending)
        habits.append(Habit(quest.id, quest.title, done, opportunities, pending))
    return habits


def _focus(
    quests: list[Quest], habits: list[Habit], stale: set[str], today: date,
    neglected: Performance | None,
) -> FocusQuest | None:
    urgent = min(quests, key=lambda q: (q.deadline or "9999-12-31", _opened(q)), default=None)
    if urgent and urgent.urgency_state(today) in ("overdue", "due_soon"):
        reason = {0: "Due today", 1: "Due tomorrow"}.get(urgent.days_until_deadline(today), "Overdue")
        key = {0: "due_today", 1: "due_tomorrow"}.get(urgent.days_until_deadline(today), "overdue")
        return FocusQuest(urgent.id, "Normal", urgent.title, reason, key)
    oldest = min((q for q in quests if q.id in stale), key=_opened, default=None)
    if oldest:
        return FocusQuest(oldest.id, "Normal", oldest.title, "Open over 7 days", "stale")
    pending = max((h for h in habits if h.pending), key=lambda h: h.misses, default=None)
    if pending:
        return FocusQuest(pending.quest_id, "Daily", pending.title, "Daily routine", "daily")
    if neglected:
        target = min((q for q in quests if q.category == neglected.name), key=_opened)
        return FocusQuest(target.id, "Normal", target.title, target.category, "category")
    if urgent:
        return FocusQuest(urgent.id, "Normal", urgent.title, "Open quest", "open")
    return None


def _opened(quest: Quest) -> date:
    created = datetime.fromisoformat(quest.created_at).date()
    return max(created, date.fromisoformat(quest.start_date)) if quest.start_date else created


def build_review(
    data: AppData, today: date, counts: Counter[date], xp: Counter[date], active: set[date],
) -> ProgressReview:
    """Use completed and available normal quests for rates, with daily habits scored separately."""
    days = tuple(
        ProgressDay(day, counts[day], xp[day], day in active)
        for day in (today - timedelta(days=i) for i in reversed(range(28)))
    )
    quests = [q for q in data.quests if not q.is_archived and _opened(q) <= today]
    finished = [q for q in data.quest_history if datetime.fromisoformat(q.completed_at).date() <= today]
    overdue = {q.id for q in quests if q.urgency_state(today) == "overdue"}
    stale = {q.id for q in quests if (today - _opened(q)).days > 7}
    dated = [q for q in finished if q.deadline]
    on_time = sum(q.completed_on_time for q in dated)
    discipline = Discipline(on_time, len(dated) - on_time, len(overdue), len(stale))

    def profile(field: str, names: tuple[str, ...]) -> tuple[Performance, ...]:
        done = Counter(getattr(q, field) for q in finished)
        rows = []
        for name in names:
            ids = {q.id for q in quests if getattr(q, field) == name}
            rows.append(Performance(
                name, done[name], len(ids), len(ids & overdue), len(ids & stale),
                done[name] / len(finished) if finished else None,
            ))
        return tuple(rows)

    categories = profile("category", QUEST_CATEGORIES)
    difficulties = profile("difficulty", tuple(DIFFICULTY_XP))
    strongest = max((p for p in categories if p.finished),
                    key=lambda p: (p.rate, p.finished), default=None)
    neglected = max(
        (p for p in categories if p.open_count and
         (p.overdue or p.stale or (strongest and p.rate < strongest.rate))),
        key=lambda p: (p.overdue, p.stale, 1 - p.rate, p.open_count), default=None,
    )
    hard = next(p for p in difficulties if p.name == "Hard")
    hard_note = ""
    if hard.stale or hard.overdue:
        hard_note = f"Hard quests needing attention · {hard.overdue} overdue, {hard.stale} open over 7 days."
    elif hard.open_count and not hard.finished and finished:
        hard_note = f"Hard quests open · {hard.open_count}. All finishes so far are Easy or Medium."
    elif not hard.open_count and not hard.finished and len(finished) >= 3:
        hard_note = f"No hard quests among {len(finished)} finishes."

    habits = _habits(data, today)
    best = max((h for h in habits if h.done), key=lambda h: (h.rate, h.done), default=None)
    missed = max((h for h in habits if h.misses), key=lambda h: (h.misses, -h.rate), default=None)
    strength = "Not enough data yet"
    if best and (not strongest or (best.rate, best.done) > (strongest.rate, strongest.finished)):
        strength = f"{best.title} · {best.done}/{best.opportunities} days"
    elif strongest:
        strength = f"{strongest.name} · {strongest.finished}/{strongest.finished + strongest.open_count} finished"

    bottleneck = "No overdue or stale quests" if finished or quests or best else "Not enough data yet"
    if overdue:
        bottleneck = f"{len(overdue)} overdue " + ("quest" if len(overdue) == 1 else "quests")
    elif stale:
        bottleneck = f"{len(stale)} open over 7 days"
    elif missed:
        bottleneck = f"{missed.title} · missed on {missed.misses} of {missed.opportunities} days"
    elif neglected and strongest and neglected.rate < strongest.rate:
        bottleneck = f"{neglected.name} · {neglected.open_count} still open"

    totals = Counter()
    for point in days:
        totals[(point.day.weekday() + 2) % 7] += point.quests
    rhythm = tuple(totals[i] for i in range(7))
    peak = quiet = ()
    if (sum(bool(d.quests) for d in days) >= 2 and max(rhythm) != min(rhythm)
            and any(d <= today - timedelta(days=13) for d in counts)):
        peak = tuple(name for name, n in zip(WEEKDAYS, rhythm) if n == max(rhythm))
        quiet = tuple(name for name, n in zip(WEEKDAYS, rhythm) if n == min(rhythm))
    return ProgressReview(
        days=days, focus=_focus(quests, habits, stale, today, neglected),
        categories=categories, difficulties=difficulties,
        strongest=strongest, neglected=neglected, discipline=discipline,
        best_habit=best, missed_habit=missed, rhythm=rhythm, peak=peak, quiet=quiet,
        hard_note=hard_note, strength=strength, bottleneck=bottleneck,
    )
