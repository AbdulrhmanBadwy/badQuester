"""Quest management service for normal quests, daily quests, and player profile."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from src.models import (
    DIFFICULTY_XP,
    DailyCompletionRecord,
    DailyQuest,
    Player,
    Quest,
    QuestHistoryRecord,
    generate_id,
    validate_iso_date,
)
from src.models.quest import validate_category, validate_difficulty, validate_non_empty_str
from src.storage.json_manager import AppData, JsonManager, StorageError


class QuestServiceError(Exception):
    """Base exception for quest management business rule violations."""


class QuestNotFoundError(QuestServiceError):
    """Raised when a requested quest or history record does not exist."""


class QuestValidationError(QuestServiceError):
    """Raised when user-supplied quest or profile input fails validation."""


class InvalidQuestOperationError(QuestServiceError):
    """Raised when an operation violates quest lifecycle or completion rules."""


class QuestService:
    """Implements business rules for normal quests, daily quests, and history."""

    def __init__(self, storage: JsonManager | None = None) -> None:
        self._storage: JsonManager = storage if storage is not None else JsonManager()

    def _load_data(self) -> AppData:
        """Load validated AppData from storage, translating StorageError to QuestServiceError."""
        try:
            return self._storage.load()
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    def _save_data(self, payload: AppData) -> None:
        """Persist validated AppData to storage, translating StorageError to QuestServiceError."""
        try:
            self._storage.save(payload)
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _collect_all_ids(data: AppData) -> set[str]:
        """Collect all used entity and historical quest IDs to prevent collisions."""
        ids: set[str] = set()
        for q in data.quests:
            ids.add(q.id)
        for qh in data.quest_history:
            ids.add(qh.id)
            ids.add(qh.quest_id)
        for dq in data.daily_quests:
            ids.add(dq.id)
        for dc in data.daily_completions:
            ids.add(dc.id)
        return ids

    @classmethod
    def _next_unique_id(cls, prefix: str, data: AppData) -> str:
        """Generate an entity ID guaranteed not to collide with existing records."""
        existing = cls._collect_all_ids(data)
        candidate = generate_id(prefix)
        while candidate in existing:
            candidate = generate_id(prefix)
        return candidate

    @staticmethod
    def _resolve_local_date_str(target_date: date | str | None = None) -> str:
        """Normalize a date, YYYY-MM-DD string, or None (today) into YYYY-MM-DD."""
        if target_date is None:
            return date.today().isoformat()
        if isinstance(target_date, datetime):
            return target_date.date().isoformat()
        if isinstance(target_date, date):
            return target_date.isoformat()
        try:
            return validate_iso_date(target_date, "target_date")
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc

    @staticmethod
    def _validate_quest_fields(
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
    ) -> tuple[str, str, str, str]:
        """Validate common quest fields and return normalized values."""
        try:
            clean_title = validate_non_empty_str(title, "title")
            if description is None:
                clean_description = ""
            elif not isinstance(description, str):
                raise ValueError("'description' must be a string.")
            else:
                clean_description = description
            clean_category = validate_category(category)
            clean_difficulty = validate_difficulty(difficulty)
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        return clean_title, clean_category, clean_difficulty, clean_description

    # ------------------------------------------------------------------
    # Player & Data Management Helpers
    # ------------------------------------------------------------------

    def get_player(self) -> Player:
        """Return the current Player profile."""
        return self._load_data().player

    def update_player_name(self, new_name: str) -> Player:
        """Update the player's display name without affecting quests, XP, or streaks."""
        try:
            clean_name = validate_non_empty_str(new_name, "name")
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc

        data = self._load_data()
        data.player = Player(name=clean_name, created_at=data.player.created_at)
        self._save_data(data)
        return data.player

    def export_data(self, destination: Path | str) -> Path:
        """Export a validated copy of data.json to destination."""
        try:
            return self._storage.export(destination)
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    def reset_progress(
        self,
        player_name: str = "Player",
        now: datetime | None = None,
    ) -> AppData:
        """Reset all quests, history, and profile to a fresh initial state."""
        try:
            clean_name = validate_non_empty_str(player_name, "player_name")
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        try:
            return self._storage.reset(player_name=clean_name, now=now)
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    # ------------------------------------------------------------------
    # Normal Quest Operations
    # ------------------------------------------------------------------

    def create_quest(
        self,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        now: datetime | None = None,
    ) -> Quest:
        """Create, validate, and persist a new active normal quest."""
        clean_title, clean_cat, clean_diff, clean_desc = self._validate_quest_fields(
            title=title,
            category=category,
            difficulty=difficulty,
            description=description,
        )
        data = self._load_data()
        quest = Quest.create(
            title=clean_title,
            description=clean_desc,
            category=clean_cat,
            difficulty=clean_diff,
            quest_id=self._next_unique_id("q", data),
            now=now,
        )
        data.quests.append(quest)
        self._save_data(data)
        return quest

    def get_active_quests(
        self,
        category: str | None = None,
        difficulty: str | None = None,
    ) -> list[Quest]:
        """Return active normal quests, optionally filtered by category/difficulty."""
        if category is not None:
            try:
                validate_category(category)
            except ValueError as exc:
                raise QuestValidationError(str(exc)) from exc
        if difficulty is not None:
            try:
                validate_difficulty(difficulty)
            except ValueError as exc:
                raise QuestValidationError(str(exc)) from exc

        quests = self._load_data().quests
        result: list[Quest] = []
        for quest in quests:
            if category is not None and quest.category != category:
                continue
            if difficulty is not None and quest.difficulty != difficulty:
                continue
            result.append(quest)
        return result

    def get_quest(self, quest_id: str) -> Quest:
        """Retrieve a single active normal quest by ID."""
        data = self._load_data()
        for quest in data.quests:
            if quest.id == quest_id:
                return quest
        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    def edit_quest(
        self,
        quest_id: str,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
    ) -> Quest:
        """Edit an active normal quest and recalculate XP if difficulty changed."""
        clean_title, clean_cat, clean_diff, clean_desc = self._validate_quest_fields(
            title=title,
            category=category,
            difficulty=difficulty,
            description=description,
        )
        data = self._load_data()

        if any(record.quest_id == quest_id or record.id == quest_id for record in data.quest_history):
            raise InvalidQuestOperationError("Completed normal quests cannot be edited.")

        for index, existing in enumerate(data.quests):
            if existing.id == quest_id:
                updated = Quest(
                    id=existing.id,
                    title=clean_title,
                    description=clean_desc,
                    category=clean_cat,
                    difficulty=clean_diff,
                    xp_reward=DIFFICULTY_XP[clean_diff],
                    created_at=existing.created_at,
                )
                data.quests[index] = updated
                self._save_data(data)
                return updated

        raise QuestNotFoundError(f"Normal quest {quest_id!r} was not found.")

    def delete_quest(self, quest_id: str) -> None:
        """Permanently delete an active normal quest without awarding XP."""
        data = self._load_data()

        if any(record.quest_id == quest_id or record.id == quest_id for record in data.quest_history):
            raise InvalidQuestOperationError(
                "Completed quest history records cannot be deleted; hide them from visible history instead."
            )

        for index, existing in enumerate(data.quests):
            if existing.id == quest_id:
                del data.quests[index]
                self._save_data(data)
                return

        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    def complete_quest(
        self,
        quest_id: str,
        now: datetime | None = None,
    ) -> QuestHistoryRecord:
        """Complete an active normal quest once, moving a snapshot into quest_history."""
        data = self._load_data()

        if any(record.quest_id == quest_id for record in data.quest_history):
            raise InvalidQuestOperationError(
                f"Normal quest {quest_id!r} has already been completed."
            )

        for index, quest in enumerate(data.quests):
            if quest.id == quest_id:
                snapshot = QuestHistoryRecord.from_quest(
                    quest=quest,
                    record_id=self._next_unique_id("qh", data),
                    completed_at=now,
                )
                del data.quests[index]
                data.quest_history.append(snapshot)
                self._save_data(data)
                return snapshot

        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    def get_quest_history(self, include_hidden: bool = False) -> list[QuestHistoryRecord]:
        """Return completed normal quest snapshots.

        Pass include_hidden=False for UI history display, or include_hidden=True
        for XP, streak, and statistics calculations.
        """
        records = self._load_data().quest_history
        if include_hidden:
            return list(records)
        return [record for record in records if not record.is_hidden]

    def hide_history_record(self, record_id: str) -> QuestHistoryRecord:
        """Hide a completed normal quest from visible UI history while preserving XP/data."""
        data = self._load_data()
        for record in data.quest_history:
            if record.id == record_id:
                record.is_hidden = True
                self._save_data(data)
                return record
        raise QuestNotFoundError(f"Quest history record {record_id!r} was not found.")

    # ------------------------------------------------------------------
    # Daily Quest Operations
    # ------------------------------------------------------------------

    def create_daily_quest(
        self,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        now: datetime | None = None,
    ) -> DailyQuest:
        """Create, validate, and persist a new active recurring daily quest."""
        clean_title, clean_cat, clean_diff, clean_desc = self._validate_quest_fields(
            title=title,
            category=category,
            difficulty=difficulty,
            description=description,
        )
        data = self._load_data()
        daily_quest = DailyQuest.create(
            title=clean_title,
            description=clean_desc,
            category=clean_cat,
            difficulty=clean_diff,
            quest_id=self._next_unique_id("dq", data),
            is_active=True,
            now=now,
        )
        data.daily_quests.append(daily_quest)
        self._save_data(data)
        return daily_quest

    def get_daily_quests(
        self,
        include_inactive: bool = False,
        category: str | None = None,
        difficulty: str | None = None,
        completed_today: bool | None = None,
        today: date | str | None = None,
    ) -> list[DailyQuest]:
        """Return daily quests with optional status, category, difficulty, and date filters."""
        if category is not None:
            try:
                validate_category(category)
            except ValueError as exc:
                raise QuestValidationError(str(exc)) from exc
        if difficulty is not None:
            try:
                validate_difficulty(difficulty)
            except ValueError as exc:
                raise QuestValidationError(str(exc)) from exc

        data = self._load_data()
        completed_ids_today: set[str] = set()
        if completed_today is not None:
            target_date_str = self._resolve_local_date_str(today)
            completed_ids_today = {
                dc.daily_quest_id
                for dc in data.daily_completions
                if dc.completed_date == target_date_str
            }

        result: list[DailyQuest] = []
        for dq in data.daily_quests:
            if not include_inactive and not dq.is_active:
                continue
            if category is not None and dq.category != category:
                continue
            if difficulty is not None and dq.difficulty != difficulty:
                continue
            if completed_today is not None:
                is_done = dq.id in completed_ids_today
                if is_done != completed_today:
                    continue
            result.append(dq)
        return result

    def get_daily_quest(self, daily_quest_id: str) -> DailyQuest:
        """Retrieve a daily quest (active or inactive) by ID."""
        data = self._load_data()
        for dq in data.daily_quests:
            if dq.id == daily_quest_id:
                return dq
        raise QuestNotFoundError(f"Daily quest {daily_quest_id!r} was not found.")

    def is_daily_quest_completed_on(
        self,
        daily_quest_id: str,
        target_date: date | str | None = None,
    ) -> bool:
        """Return True if the daily quest has been completed on target_date (default today)."""
        target_date_str = self._resolve_local_date_str(target_date)
        data = self._load_data()
        if not any(dq.id == daily_quest_id for dq in data.daily_quests):
            raise QuestNotFoundError(f"Daily quest {daily_quest_id!r} was not found.")
        return any(
            dc.daily_quest_id == daily_quest_id and dc.completed_date == target_date_str
            for dc in data.daily_completions
        )

    def get_completed_daily_quest_ids(
        self,
        target_date: date | str | None = None,
    ) -> set[str]:
        """Return the set of daily quest IDs completed on target_date (default today)."""
        target_date_str = self._resolve_local_date_str(target_date)
        data = self._load_data()
        return {
            dc.daily_quest_id
            for dc in data.daily_completions
            if dc.completed_date == target_date_str
        }

    def edit_daily_quest(
        self,
        daily_quest_id: str,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
    ) -> DailyQuest:
        """Edit an active daily quest without altering past completion records."""
        clean_title, clean_cat, clean_diff, clean_desc = self._validate_quest_fields(
            title=title,
            category=category,
            difficulty=difficulty,
            description=description,
        )
        data = self._load_data()

        for index, existing in enumerate(data.daily_quests):
            if existing.id == daily_quest_id:
                if not existing.is_active:
                    raise InvalidQuestOperationError(
                        "Deactivated daily quests cannot be edited unless reactivated."
                    )
                updated = DailyQuest(
                    id=existing.id,
                    title=clean_title,
                    description=clean_desc,
                    category=clean_cat,
                    difficulty=clean_diff,
                    xp_reward=DIFFICULTY_XP[clean_diff],
                    is_active=True,
                    created_at=existing.created_at,
                )
                data.daily_quests[index] = updated
                self._save_data(data)
                return updated

        raise QuestNotFoundError(f"Daily quest {daily_quest_id!r} was not found.")

    def deactivate_daily_quest(self, daily_quest_id: str) -> DailyQuest:
        """Deactivate an active daily quest while preserving its completion history."""
        data = self._load_data()
        for dq in data.daily_quests:
            if dq.id == daily_quest_id:
                if not dq.is_active:
                    raise InvalidQuestOperationError(
                        f"Daily quest {daily_quest_id!r} is already deactivated."
                    )
                dq.is_active = False
                self._save_data(data)
                return dq
        raise QuestNotFoundError(f"Daily quest {daily_quest_id!r} was not found.")

    def reactivate_daily_quest(self, daily_quest_id: str) -> DailyQuest:
        """Reactivate a previously deactivated daily quest."""
        data = self._load_data()
        for dq in data.daily_quests:
            if dq.id == daily_quest_id:
                if dq.is_active:
                    raise InvalidQuestOperationError(
                        f"Daily quest {daily_quest_id!r} is already active."
                    )
                dq.is_active = True
                self._save_data(data)
                return dq
        raise QuestNotFoundError(f"Daily quest {daily_quest_id!r} was not found.")

    def complete_daily_quest(
        self,
        daily_quest_id: str,
        now: datetime | None = None,
    ) -> DailyCompletionRecord:
        """Complete an active daily quest once for the local calendar date of `now`."""
        data = self._load_data()
        target_quest: DailyQuest | None = None
        for dq in data.daily_quests:
            if dq.id == daily_quest_id:
                target_quest = dq
                break

        if target_quest is None:
            raise QuestNotFoundError(f"Daily quest {daily_quest_id!r} was not found.")

        if not target_quest.is_active:
            raise InvalidQuestOperationError(
                "Deactivated daily quests cannot be completed."
            )

        completion_dt = (now if now is not None else datetime.now()).replace(microsecond=0)
        completion_date_str = completion_dt.date().isoformat()

        if any(
            dc.daily_quest_id == daily_quest_id and dc.completed_date == completion_date_str
            for dc in data.daily_completions
        ):
            raise InvalidQuestOperationError(
                f"Daily quest {daily_quest_id!r} has already been completed on {completion_date_str}."
            )

        record = DailyCompletionRecord.create(
            daily_quest=target_quest,
            record_id=self._next_unique_id("dc", data),
            now=completion_dt,
        )
        data.daily_completions.append(record)
        self._save_data(data)
        return record

    def get_daily_completions(
        self,
        daily_quest_id: str | None = None,
        completed_date: date | str | None = None,
    ) -> list[DailyCompletionRecord]:
        """Return daily completion records, optionally filtered by quest ID or date."""
        date_filter = (
            self._resolve_local_date_str(completed_date)
            if completed_date is not None
            else None
        )
        records = self._load_data().daily_completions
        result: list[DailyCompletionRecord] = []
        for record in records:
            if daily_quest_id is not None and record.daily_quest_id != daily_quest_id:
                continue
            if date_filter is not None and record.completed_date != date_filter:
                continue
            result.append(record)
        return result
