"""Quest management service for normal quests, subtasks, timelines, daily quests, and profile."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Sequence

from src.models import (
    DIFFICULTY_XP,
    DailyCompletionRecord,
    DailyQuest,
    Player,
    Quest,
    QuestHistoryRecord,
    Subtask,
    allocate_subtask_xp,
    build_subtasks_for_quest,
    generate_id,
    validate_iso_date,
)
from src.models.player import format_local_datetime
from src.models.quest import (
    validate_category,
    validate_difficulty,
    validate_non_empty_str,
    validate_optional_iso_date,
)
from src.services.monthly_archive_service import (
    MonthlyArchive,
    MonthlyArchiveSettings,
    plan_monthly_archive,
)
from src.models.language import LANGUAGES
from src.storage.json_manager import AppData, JsonManager, StorageError

_UNSET = object()


class QuestServiceError(Exception):
    """Base exception for quest management business rule violations."""


class QuestNotFoundError(QuestServiceError):
    """Raised when a requested quest, subtask, or history record does not exist."""


class QuestValidationError(QuestServiceError):
    """Raised when user-supplied quest or profile input fails validation."""


class InvalidQuestOperationError(QuestServiceError):
    """Raised when an operation violates quest lifecycle or completion rules."""


class QuestService:
    """Implements business rules for normal quests, subtasks, daily quests, and history."""

    def __init__(self, storage: JsonManager | None = None) -> None:
        self._storage: JsonManager = storage if storage is not None else JsonManager()

    def get_state_token(self) -> tuple[int, int, int]:
        """Return the storage revision token so UI screens can skip redundant rebuilds."""
        return self._storage.get_state_token()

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
        """Collect all used entity and historical IDs to prevent collisions."""
        ids: set[str] = set()
        for q in data.quests:
            ids.add(q.id)
            for st in q.subtasks:
                ids.add(st.id)
        for qh in data.quest_history:
            ids.add(qh.id)
            ids.add(qh.quest_id)
            for st in qh.subtasks:
                ids.add(st.id)
        for dq in data.daily_quests:
            ids.add(dq.id)
        for dc in data.daily_completions:
            ids.add(dc.id)
        for ach in data.achievements:
            ids.add(ach.id)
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
        start_date: str | None = None,
        deadline: str | None = None,
    ) -> tuple[str, str, str, str, str | None, str | None]:
        """Validate common quest fields and timeline dates."""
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
            clean_start = validate_optional_iso_date(start_date, "start_date")
            clean_deadline = validate_optional_iso_date(deadline, "deadline")
            if clean_start is not None and clean_deadline is not None:
                if date.fromisoformat(clean_deadline) < date.fromisoformat(clean_start):
                    raise ValueError("Deadline cannot be earlier than Start Date.")
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        return (
            clean_title,
            clean_category,
            clean_difficulty,
            clean_description,
            clean_start,
            clean_deadline,
        )

    # ------------------------------------------------------------------
    # Player Profile, Preferences & Data Management Helpers
    # ------------------------------------------------------------------

    def get_player(self) -> Player:
        """Return the current Player profile."""
        return self._load_data().player

    def update_player_name(self, new_name: str) -> Player:
        """Update the player's display name while preserving handle, role, and preferences."""
        try:
            clean_name = validate_non_empty_str(new_name, "name")
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc

        data = self._load_data()
        curr = data.player
        data.player = Player(
            name=clean_name,
            created_at=curr.created_at,
            handle=curr.handle,
            role_title=curr.role_title,
            email=curr.email,
            theme_preference=curr.theme_preference,
            notify_daily_briefing=curr.notify_daily_briefing,
            notify_streak_alert=curr.notify_streak_alert,
            notify_xp_milestone=curr.notify_xp_milestone,
            sound_enabled=curr.sound_enabled,
        )
        self._save_data(data)
        return data.player

    def update_player_profile(
        self,
        name: str,
        handle: str | None = None,
        role_title: str | None = None,
        email: str | None = None,
    ) -> Player:
        """Update operator identity fields without altering quests, XP, or streaks."""
        data = self._load_data()
        curr = data.player
        try:
            updated = Player(
                name=name,
                created_at=curr.created_at,
                handle=curr.handle if handle is None else handle,
                role_title=curr.role_title if role_title is None else role_title,
                email=curr.email if email is None else email,
                theme_preference=curr.theme_preference,
                notify_daily_briefing=curr.notify_daily_briefing,
                notify_streak_alert=curr.notify_streak_alert,
                notify_xp_milestone=curr.notify_xp_milestone,
                sound_enabled=curr.sound_enabled,
            )
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        data.player = updated
        self._save_data(data)
        return updated

    def update_preferences(
        self,
        *,
        theme_preference: str | None = None,
        notify_daily_briefing: bool | None = None,
        notify_streak_alert: bool | None = None,
        notify_xp_milestone: bool | None = None,
        sound_enabled: bool | None = None,
    ) -> Player:
        """Update theme, audio, or notification preferences on the stored Player profile."""
        if (theme_preference is not None and isinstance(self._storage, JsonManager)
                and all(value is None for value in (
                    notify_daily_briefing, notify_streak_alert, notify_xp_milestone, sound_enabled,
                ))):
            try:
                player = self._storage.try_update_display(theme=theme_preference)
                if player is not None:
                    return player
            except ValueError as exc:
                raise QuestValidationError(str(exc)) from exc
            except StorageError as exc:
                raise QuestServiceError(str(exc)) from exc
        data = self._load_data()
        curr = data.player
        try:
            updated = Player(
                name=curr.name,
                created_at=curr.created_at,
                handle=curr.handle,
                role_title=curr.role_title,
                email=curr.email,
                theme_preference=(
                    curr.theme_preference if theme_preference is None else theme_preference
                ),
                notify_daily_briefing=(
                    curr.notify_daily_briefing
                    if notify_daily_briefing is None
                    else notify_daily_briefing
                ),
                notify_streak_alert=(
                    curr.notify_streak_alert
                    if notify_streak_alert is None
                    else notify_streak_alert
                ),
                notify_xp_milestone=(
                    curr.notify_xp_milestone
                    if notify_xp_milestone is None
                    else notify_xp_milestone
                ),
                sound_enabled=(
                    curr.sound_enabled if sound_enabled is None else sound_enabled
                ),
            )
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        data.player = updated
        self._save_data(data)
        return updated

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
        """Reset all quests, history, achievements, and profile to a fresh initial state."""
        try:
            clean_name = validate_non_empty_str(player_name, "player_name")
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        try:
            return self._storage.reset(player_name=clean_name, now=now)
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    # ------------------------------------------------------------------
    # Normal Quest, Subtask, Timeline & Archive Operations
    # ------------------------------------------------------------------

    def create_quest(
        self,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        now: datetime | None = None,
        start_date: str | None = None,
        deadline: str | None = None,
        subtask_titles: Sequence[str] | None = None,
    ) -> Quest:
        """Create, validate, and persist a new active normal quest."""
        (
            clean_title,
            clean_cat,
            clean_diff,
            clean_desc,
            clean_start,
            clean_deadline,
        ) = self._validate_quest_fields(
            title=title,
            category=category,
            difficulty=difficulty,
            description=description,
            start_date=start_date,
            deadline=deadline,
        )
        data = self._load_data()
        try:
            quest = Quest.create(
                title=clean_title,
                description=clean_desc,
                category=clean_cat,
                difficulty=clean_diff,
                quest_id=self._next_unique_id("q", data),
                now=now,
                start_date=clean_start,
                deadline=clean_deadline,
                subtask_titles=subtask_titles,
            )
        except ValueError as exc:
            raise QuestValidationError(str(exc)) from exc
        data.quests.append(quest)
        self._save_data(data)
        return quest

    def get_active_quests(
        self,
        category: str | None = None,
        difficulty: str | None = None,
        include_archived: bool = False,
    ) -> list[Quest]:
        """Return active normal quests (excluding archived by default)."""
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
            if not include_archived and quest.is_archived:
                continue
            if category is not None and quest.category != category:
                continue
            if difficulty is not None and quest.difficulty != difficulty:
                continue
            result.append(quest)
        return result

    def get_archived_quests(
        self,
        category: str | None = None,
        difficulty: str | None = None,
    ) -> list[Quest]:
        """Return archived non-completed normal quests."""
        all_quests = self.get_active_quests(
            category=category,
            difficulty=difficulty,
            include_archived=True,
        )
        return [q for q in all_quests if q.is_archived]

    def get_quest(self, quest_id: str) -> Quest:
        """Retrieve a single normal quest (active or archived) by ID."""
        data = self._load_data()
        for quest in data.quests:
            if quest.id == quest_id:
                return quest
        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    def get_history_record(self, record_or_quest_id: str) -> QuestHistoryRecord:
        """Retrieve a completed normal quest snapshot by history record ID or original quest ID."""
        data = self._load_data()
        for record in data.quest_history:
            if record.id == record_or_quest_id or record.quest_id == record_or_quest_id:
                return record
        raise QuestNotFoundError(f"Completed quest record {record_or_quest_id!r} was not found.")

    def reschedule_quest(
        self,
        quest_id: str,
        *,
        start_date: str | None | object = _UNSET,
        deadline: str | None | object = _UNSET,
    ) -> Quest:
        """Validate a date-only change without reallocating subtask rewards."""
        data = self._load_data()
        if any(quest_id in (r.quest_id, r.id) for r in data.quest_history):
            raise InvalidQuestOperationError("Completed quests cannot be rescheduled.")
        for index, quest in enumerate(data.quests):
            if quest.id != quest_id:
                continue
            if quest.is_archived:
                raise InvalidQuestOperationError("Restore the quest before rescheduling.")
            try:
                updated = replace(
                    quest,
                    start_date=quest.start_date if start_date is _UNSET else start_date,
                    deadline=quest.deadline if deadline is _UNSET else deadline,
                )
            except ValueError as exc:
                raise QuestValidationError(str(exc)) from exc
            if updated != quest:
                data.quests[index] = updated
                self._save_data(data)
            return updated
        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    @staticmethod
    def _merge_subtasks(
        original: Quest, current: Quest, titles: Sequence[str] | None,
        ids: Sequence[str | None] | None, xp: int,
    ) -> list[Subtask]:
        """Merge editor-owned titles with the current completion records."""
        before = {s.id: s for s in original.subtasks}
        latest = {s.id: s for s in current.subtasks}
        titles = titles or []
        if any(not isinstance(title, str) for title in titles):
            raise QuestValidationError("Subtask title must be a string.")
        if ids is None:
            # Older service callers only supply titles. Resolve unchanged rows
            # first and infer a rename only when exactly one pairing remains.
            remaining = list(original.subtasks)
            old_titles = [s.title for s in remaining]
            if list(titles) != old_titles and (
                len(set(old_titles)) != len(old_titles) or len(set(titles)) != len(titles)
            ):
                raise InvalidQuestOperationError("Duplicate titles require explicit subtask IDs.")
            inferred: list[str | None] = []
            for title in titles:
                match = next((s for s in remaining if s.title == title), None)
                inferred.append(match.id if match else None)
                if match:
                    remaining.remove(match)
            if remaining and None in inferred:
                if len(remaining) != 1 or inferred.count(None) != 1:
                    raise InvalidQuestOperationError("Ambiguous subtask edit. Supply subtask IDs.")
                inferred[inferred.index(None)] = remaining[0].id
            ids = inferred
        if len(ids) != len(titles):
            raise QuestValidationError("Each subtask title needs a matching ID or None.")
        rows = [(key, title.strip()) for key, title in zip(ids, titles) if title.strip()]
        keys = [key for key, _ in rows if key is not None]
        if len(set(keys)) != len(keys) or not set(keys) <= before.keys():
            raise QuestValidationError("Duplicate or unknown subtask ID.")

        conflict = "Subtasks changed elsewhere. Reopen the quest to review the latest version."
        renamed = {}
        for key, title in rows:
            if key is None or title == before[key].title:
                continue
            if key not in latest or latest[key].title not in (before[key].title, title):
                raise InvalidQuestOperationError(conflict)
            renamed[key] = title
        for key in before.keys() - set(keys):
            if key in latest and latest[key] != before[key]:
                raise InvalidQuestOperationError(conflict)

        if [key for key, _ in rows] == list(before):
            # Keep remote additions, removals and order when only titles changed locally.
            rows = [(s.id, s.title) for s in current.subtasks]
        elif list(latest) != list(before):
            raise InvalidQuestOperationError(conflict)

        shares = (
            [s.xp_share for s in current.subtasks]
            if xp == current.xp_reward and [key for key, _ in rows] == list(latest)
            else allocate_subtask_xp(xp, len(rows))
        )
        result = []
        for (key, title), share in zip(rows, shares):
            if key is None:
                result.append(Subtask(id=generate_id("st"), title=title, xp_share=share))
            else:
                item = latest[key]
                previous = before.get(key)
                if previous and share != item.xp_share and (
                    previous.is_completed != item.is_completed
                    or previous.completed_at != item.completed_at
                ):
                    raise InvalidQuestOperationError(conflict)
                result.append(replace(item, title=renamed.get(key, item.title), xp_share=share))
        return result

    @staticmethod
    def _merge_edits(
        original: Quest | DailyQuest, current: Quest | DailyQuest, edits: dict[str, Any],
    ) -> dict[str, Any]:
        """Three-way merge the fields the editor actually owns."""
        if original.id != current.id or original.created_at != current.created_at:
            raise InvalidQuestOperationError("This quest was replaced. Reopen it before editing.")
        for name, proposed in edits.items():
            before, latest = getattr(original, name), getattr(current, name)
            if proposed is _UNSET or proposed == before:
                edits[name] = latest
            elif latest != before and proposed != latest:
                raise InvalidQuestOperationError(
                    f"The {name.replace('_', ' ')} changed elsewhere. "
                    "Copy your draft and reopen the quest to review the latest version."
                )
        return edits

    def edit_quest(
        self,
        quest_id: str,
        title: str,
        category: str,
        difficulty: str,
        description: str = "",
        start_date: str | None | object = _UNSET,
        deadline: str | None | object = _UNSET,
        subtask_titles: Sequence[str] | None | object = _UNSET,
        *,
        original: Quest | None = None,
        subtask_ids: Sequence[str | None] | None = None,
    ) -> Quest:
        """Edit an active normal quest and recalculate XP (and subtask split XP) if changed."""
        data = self._load_data()

        if any(record.quest_id == quest_id or record.id == quest_id for record in data.quest_history):
            raise InvalidQuestOperationError("Completed normal quests cannot be edited.")

        for index, existing in enumerate(data.quests):
            if existing.id == quest_id:
                if original is not None:
                    if existing.is_archived != original.is_archived:
                        raise InvalidQuestOperationError("Archive status changed. Reopen the quest.")
                    merged = self._merge_edits(original, existing, {
                        "title": title, "category": category, "difficulty": difficulty,
                        "description": description, "start_date": start_date,
                        "deadline": deadline,
                    })
                    title, category = merged["title"], merged["category"]
                    difficulty, description = merged["difficulty"], merged["description"]
                    start_date, deadline = merged["start_date"], merged["deadline"]
                resolved_start = (
                    existing.start_date if start_date is _UNSET else start_date  # type: ignore[assignment]
                )
                resolved_deadline = (
                    existing.deadline if deadline is _UNSET else deadline  # type: ignore[assignment]
                )
                (
                    clean_title,
                    clean_cat,
                    clean_diff,
                    clean_desc,
                    clean_start,
                    clean_deadline,
                ) = self._validate_quest_fields(
                    title=title,
                    category=category,
                    difficulty=difficulty,
                    description=description,
                    start_date=resolved_start,  # type: ignore[arg-type]
                    deadline=resolved_deadline,  # type: ignore[arg-type]
                )
                new_xp = DIFFICULTY_XP[clean_diff]
                try:
                    if subtask_titles is _UNSET:
                        new_subtasks = self._merge_subtasks(
                            existing, existing, [s.title for s in existing.subtasks],
                            [s.id for s in existing.subtasks], new_xp,
                        )
                    else:
                        new_subtasks = self._merge_subtasks(
                            original or existing, existing, subtask_titles,  # type: ignore[arg-type]
                            subtask_ids, new_xp,
                        )
                    updated = Quest(
                        id=existing.id,
                        title=clean_title,
                        description=clean_desc,
                        category=clean_cat,
                        difficulty=clean_diff,
                        xp_reward=new_xp,
                        created_at=existing.created_at,
                        start_date=clean_start,
                        deadline=clean_deadline,
                        subtasks=new_subtasks,
                        is_archived=existing.is_archived,
                    )
                except ValueError as exc:
                    raise QuestValidationError(str(exc)) from exc
                data.quests[index] = updated
                self._save_data(data)
                return updated

        raise QuestNotFoundError(f"Normal quest {quest_id!r} was not found.")

    def toggle_subtask(
        self,
        quest_id: str,
        subtask_id: str,
        now: datetime | None = None,
        *,
        before_save: Callable[[AppData], None] | None = None,
    ) -> tuple[Quest, Subtask, int]:
        """Toggle a subtask's completion state and return (quest, subtask, signed_xp_delta)."""
        data = self._load_data()
        for index, quest in enumerate(data.quests):
            if quest.id == quest_id:
                if quest.is_archived:
                    raise InvalidQuestOperationError(
                        "Archived quests must be restored before toggling subtasks."
                    )
                for st in quest.subtasks:
                    if st.id == subtask_id:
                        if st.is_completed:
                            st.is_completed = False
                            st.completed_at = None
                            delta = -st.xp_share
                        else:
                            st.is_completed = True
                            st.completed_at = format_local_datetime(now)
                            delta = st.xp_share
                            if all(item.is_completed for item in quest.subtasks):
                                snapshot = QuestHistoryRecord.from_quest(
                                    quest=quest,
                                    record_id=self._next_unique_id("qh", data),
                                    completed_at=now,
                                )
                                del data.quests[index]
                                data.quest_history.append(snapshot)
                        if before_save is not None and st.is_completed:
                            before_save(data)
                        self._save_data(data)
                        return quest, st, delta
                raise QuestNotFoundError(
                    f"Subtask {subtask_id!r} was not found on quest {quest_id!r}."
                )
        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    def theme_only_change(self, before: tuple[object, ...] | None, after: tuple[object, ...]) -> bool:
        """Unknown storage revisions always require an ordinary refresh."""
        return (before is not None and isinstance(self._storage, JsonManager)
                and self._storage.theme_only_change(before, after) is True)

    def reload_preferences(self) -> tuple[Player, str, tuple[int, int, int]]:
        """Read the player and language from one validated revision."""
        try:
            if isinstance(self._storage, JsonManager):
                data, revision = self._storage.load_revision()
            else:
                data, revision = self._load_data(), self.get_state_token()
            return data.player, data.settings["language"], revision
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc

    def get_language(self) -> str:
        return self._load_data().settings["language"]

    def set_language(self, language: str) -> None:
        if language not in LANGUAGES:
            raise QuestValidationError("Unsupported language.")
        try:
            if isinstance(self._storage, JsonManager) and self._storage.try_update_display(language=language):
                return
        except StorageError as exc:
            raise QuestServiceError(str(exc)) from exc
        data = self._load_data()
        if data.settings["language"] != language:
            data.settings["language"] = language
            self._save_data(data)

    def get_monthly_archive_settings(self) -> MonthlyArchiveSettings:
        return MonthlyArchiveSettings.from_data(self._load_data())

    def set_monthly_archive_enabled(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise QuestValidationError("Monthly archiving requires a boolean.")
        data = self._load_data()
        data.settings["auto_archive_monthly_quests"] = enabled
        self._save_data(data)

    def run_monthly_archive(self, today: date | None = None) -> MonthlyArchive | None:
        """Commit flags and the month marker together, including for an empty month."""
        data = self._load_data()
        plan = plan_monthly_archive(data, today or date.today())
        if plan is None:
            return None
        for quest in data.quests:
            if quest.id in plan.unfinished_ids:
                quest.is_archived = True
        for record in data.quest_history:
            if record.id in plan.completed_ids:
                record.is_archived = True
        data.settings.update(
            auto_archive_monthly_quests=True,
            last_monthly_archive_month=plan.month,
        )
        self._save_data(data)
        return plan

    def archive_quest(self, quest_or_record_id: str) -> Quest | QuestHistoryRecord:
        """Archive an active normal quest or a completed history record."""
        data = self._load_data()
        for quest in data.quests:
            if quest.id == quest_or_record_id:
                if quest.is_archived:
                    raise InvalidQuestOperationError(f"Quest {quest.id!r} is already archived.")
                quest.is_archived = True
                self._save_data(data)
                return quest
        for record in data.quest_history:
            if record.id == quest_or_record_id or record.quest_id == quest_or_record_id:
                if record.is_archived:
                    raise InvalidQuestOperationError(f"Record {record.id!r} is already archived.")
                record.is_archived = True
                self._save_data(data)
                return record
        raise QuestNotFoundError(f"Quest or history record {quest_or_record_id!r} was not found.")

    def unarchive_quest(self, quest_or_record_id: str) -> Quest | QuestHistoryRecord:
        """Restore an archived normal quest or history record."""
        data = self._load_data()
        for quest in data.quests:
            if quest.id == quest_or_record_id:
                if not quest.is_archived:
                    return quest
                quest.is_archived = False
                self._save_data(data)
                return quest
        for record in data.quest_history:
            if record.id == quest_or_record_id or record.quest_id == quest_or_record_id:
                if not record.is_archived:
                    return record
                record.is_archived = False
                self._save_data(data)
                return record
        raise QuestNotFoundError(f"Quest or history record {quest_or_record_id!r} was not found.")

    def delete_quest(self, quest_id: str) -> None:
        """Permanently delete an active/archived normal quest without awarding history XP."""
        data = self._load_data()

        if any(record.quest_id == quest_id or record.id == quest_id for record in data.quest_history):
            raise InvalidQuestOperationError(
                "Completed quest history records cannot be deleted; hide or archive them instead."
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
        *,
        before_save: Callable[[AppData], None] | None = None,
    ) -> QuestHistoryRecord:
        """Complete an active normal quest once, moving a snapshot into quest_history."""
        data = self._load_data()

        if any(record.quest_id == quest_id for record in data.quest_history):
            raise InvalidQuestOperationError(
                f"Normal quest {quest_id!r} has already been completed."
            )

        for index, quest in enumerate(data.quests):
            if quest.id == quest_id:
                if quest.is_archived:
                    raise InvalidQuestOperationError(
                        "Archived quests must be restored before completing."
                    )
                snapshot = QuestHistoryRecord.from_quest(
                    quest=quest,
                    record_id=self._next_unique_id("qh", data),
                    completed_at=now,
                )
                del data.quests[index]
                data.quest_history.append(snapshot)
                if before_save is not None:
                    before_save(data)
                self._save_data(data)
                return snapshot

        raise QuestNotFoundError(f"Active normal quest {quest_id!r} was not found.")

    def get_quest_history(
        self,
        include_hidden: bool = False,
        include_archived: bool = False,
    ) -> list[QuestHistoryRecord]:
        """Return completed normal quest snapshots."""
        records = self._load_data().quest_history
        result: list[QuestHistoryRecord] = []
        for record in records:
            if not include_hidden and record.is_hidden:
                continue
            if not include_archived and record.is_archived:
                continue
            result.append(record)
        return result

    def get_archived_history(self) -> list[QuestHistoryRecord]:
        """Return archived (non-hidden) completed normal quest history records."""
        records = self._load_data().quest_history
        return [r for r in records if r.is_archived and not r.is_hidden]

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
        clean_title, clean_cat, clean_diff, clean_desc, _, _ = self._validate_quest_fields(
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
        *,
        original: DailyQuest | None = None,
    ) -> DailyQuest:
        """Edit an active daily quest without altering past completion records."""
        data = self._load_data()

        for index, existing in enumerate(data.daily_quests):
            if existing.id == daily_quest_id:
                if not existing.is_active:
                    raise InvalidQuestOperationError(
                        "Deactivated daily quests cannot be edited unless reactivated."
                    )
                fields = dict(title=title, category=category, difficulty=difficulty, description=description)
                if original is not None:
                    fields = self._merge_edits(original, existing, fields)
                clean_title, clean_cat, clean_diff, clean_desc, _, _ = self._validate_quest_fields(**fields)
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
        *,
        before_save: Callable[[AppData], None] | None = None,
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
        if before_save is not None:
            before_save(data)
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
