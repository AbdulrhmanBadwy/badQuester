"""Immutable projections of scheduled normal quests and visible history."""
from __future__ import annotations

from calendar import SATURDAY, monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable

from src.models import Quest, QuestHistoryRecord
from src.services.quest_service import QuestService

DAY = timedelta(days=1)


@dataclass(frozen=True)
class TimelineEntry:
    source_id: str
    quest_type: str
    title: str
    category: str
    difficulty: str
    xp: int
    description: str
    start: date | None
    deadline: date | None
    completed: date | None
    progress: int
    status: str

    @property
    def first(self) -> date:
        return self.start or self.deadline or self.completed

    @property
    def last(self) -> date:
        return self.deadline or self.first

    def shifted(self, days: int) -> tuple[date | None, date | None]:
        delta = days * DAY
        return (self.start + delta if self.start else None,
                self.deadline + delta if self.deadline else None)

    def resized(self, edge: str, days: int) -> tuple[date, date]:
        if edge == "left":
            return min(self.first + days * DAY, self.last), self.last
        if edge == "right":
            return self.first, max(self.last + days * DAY, self.first)
        raise ValueError("Unknown resize edge")


@dataclass(frozen=True)
class Span:
    entry: TimelineEntry
    first: date
    last: date
    marker: bool = False

    @property
    def continues_left(self) -> bool:
        return not self.marker and self.first > self.entry.first

    @property
    def continues_right(self) -> bool:
        return not self.marker and self.last < self.entry.last


class TimelineService:
    def __init__(self, quests: QuestService) -> None:
        self.quests = quests

    @staticmethod
    def project(q: Quest | QuestHistoryRecord, today: date) -> TimelineEntry:
        start = date.fromisoformat(q.start_date) if q.start_date else None
        due = date.fromisoformat(q.deadline) if q.deadline else None
        if isinstance(q, QuestHistoryRecord):
            completed = date.fromisoformat(q.completed_at[:10])
            status, xp, progress = "Completed", q.xp_awarded, 100
        else:
            completed = None
            status = "Overdue" if due and due < today else "Active"
            xp = q.xp_reward
            progress = 100 * sum(s.is_completed for s in q.subtasks) // max(1, len(q.subtasks))
        return TimelineEntry(
            q.id, "History" if completed else "Normal", q.title, q.category, q.difficulty,
            xp, q.description, start, due, completed, progress, status,
        )

    def entries(self, today: date, category: str | None = None) -> list[TimelineEntry]:
        pending = [q for q in self.quests.get_active_quests(category) if q.start_date or q.deadline]
        history = [r for r in self.quests.get_quest_history() if not category or r.category == category]
        return sorted((self.project(q, today) for q in pending + history),
                      key=lambda e: (e.first, e.last, e.title.casefold(), e.source_id))

    @staticmethod
    def week(day: date) -> tuple[date, date]:
        saturday = day - ((day.weekday() - SATURDAY) % 7) * DAY
        return saturday, saturday + 6 * DAY

    @classmethod
    def month(cls, day: date) -> tuple[date, date]:
        last = day.replace(day=monthrange(day.year, day.month)[1])
        return cls.week(day.replace(day=1))[0], cls.week(last)[1]

    @staticmethod
    def spans(entries: Iterable[TimelineEntry], first: date, last: date) -> list[Span]:
        result = []
        for e in entries:
            if e.first <= last and e.last >= first:
                result.append(Span(e, max(first, e.first), min(last, e.last)))
            if e.completed and first <= e.completed <= last and not e.first <= e.completed <= e.last:
                result.append(Span(e, e.completed, e.completed, True))
        return sorted(result, key=lambda s: (s.first if s.marker else s.entry.first,
                                              s.entry.title.casefold(), s.entry.source_id))

    @classmethod
    def by_date(cls, entries: Iterable[TimelineEntry], first: date, last: date) -> dict[date, list[TimelineEntry]]:
        result = {}
        for span in cls.spans(entries, first, last):
            for i in range((span.last - span.first).days + 1):
                result.setdefault(span.first + i * DAY, []).append(span.entry)
        return result

    @classmethod
    def day_groups(cls, entries: list[TimelineEntry], day: date, today: date) -> dict[str, list[TimelineEntry]]:
        groups = {"Overdue": [], "Due Today": [], "In Progress / Scheduled": [], "Completed": []}
        for e in entries:
            if not e.completed and e.deadline and e.deadline < day <= today:
                groups["Overdue"].append(e)
            elif e.first <= day <= e.last or e.completed == day:
                key = "Completed" if e.completed else "Due Today" if e.deadline == day else "In Progress / Scheduled"
                groups[key].append(e)
        return groups
