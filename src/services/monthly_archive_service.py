"""Monthly archive decisions for normal quests, independent of UI and file I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from src.models.quest import Quest
from src.storage.json_manager import AppData


@dataclass(frozen=True)
class MonthlyArchiveSettings:
    enabled: bool
    last_month: str | None

    @classmethod
    def from_data(cls, data: AppData) -> MonthlyArchiveSettings:
        return cls(
            data.settings.get("auto_archive_monthly_quests", True),
            data.settings.get("last_monthly_archive_month"),
        )


@dataclass(frozen=True)
class MonthlyArchive:
    month: str
    unfinished_ids: frozenset[str]
    completed_ids: frozenset[str]

    @property
    def count(self) -> int:
        return len(self.unfinished_ids) + len(self.completed_ids)


def _belongs_to_prior_month(quest: Quest, first: date) -> bool:
    if datetime.fromisoformat(quest.created_at).date() >= first:
        return False
    if quest.start_date and date.fromisoformat(quest.start_date) >= first:
        return False
    if quest.deadline:
        return date.fromisoformat(quest.deadline) < first
    return True


def plan_monthly_archive(data: AppData, today: date) -> MonthlyArchive | None:
    """None skips the write. An empty plan still records the processed month."""
    first = date(today.year, today.month, 1)
    month = first.isoformat()[:7]
    settings = MonthlyArchiveSettings.from_data(data)
    if not settings.enabled or (settings.last_month and settings.last_month >= month):
        return None

    # Daily quests and check-ins have their own collections and never participate.
    return MonthlyArchive(
        month,
        frozenset(q.id for q in data.quests
                  if not q.is_archived and _belongs_to_prior_month(q, first)),
        frozenset(r.id for r in data.quest_history
                  if not r.is_archived and datetime.fromisoformat(r.completed_at).date() < first),
    )
