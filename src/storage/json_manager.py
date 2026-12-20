"""JSON persistence manager for data.json (with seamless v1 -> v2 schema migration)."""

from __future__ import annotations

import copy
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime
from hashlib import blake2b
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from typing import Any, Iterator

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from src.models.achievement import AchievementUnlockRecord
from src.models.daily_quest import DailyCompletionRecord, DailyQuest
from src.models.language import DEFAULT_LANGUAGE, LANGUAGES, normalize_language
from src.models.player import Player
from src.models.quest import Quest, QuestHistoryRecord, is_strict_int

SCHEMA_VERSION: int = 2
SUPPORTED_SCHEMA_VERSIONS: tuple[int, ...] = (1, 2)


def _default_data_file() -> Path:
    if getattr(sys, "frozen", False):
        roaming_dir = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return roaming_dir / "badQuester" / "data.json"
    return Path(__file__).resolve().parents[2] / "data.json"


DEFAULT_DATA_FILE: Path = _default_data_file()


class StorageError(Exception):
    """Base exception for JSON storage operations."""


class CorruptedDataError(StorageError):
    """Raised when the JSON file cannot be decoded as valid UTF-8 JSON."""


class DataValidationError(StorageError):
    """Raised when JSON data violates schema or data integrity rules."""


@dataclass
class AppData:
    """In-memory typed representation of the complete data.json payload."""

    player: Player
    quests: list[Quest] = field(default_factory=list)
    quest_history: list[QuestHistoryRecord] = field(default_factory=list)
    daily_quests: list[DailyQuest] = field(default_factory=list)
    daily_completions: list[DailyCompletionRecord] = field(default_factory=list)
    achievements: list[AchievementUnlockRecord] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION
    settings: dict[str, Any] = field(default_factory=lambda: {"language": DEFAULT_LANGUAGE})
    # Local optimistic concurrency metadata, deliberately outside the JSON schema.
    _origin: tuple[Path, bytes] | None = field(default=None, init=False, compare=False, repr=False)

    @classmethod
    def create_default(
        cls,
        player_name: str = "Player",
        now: datetime | None = None,
    ) -> AppData:
        """Build a valid initial AppData structure for first-time initialization."""
        return cls(
            schema_version=SCHEMA_VERSION,
            player=Player.create_default(name=player_name, now=now),
            quests=[],
            quest_history=[],
            daily_quests=[],
            daily_completions=[],
            achievements=[],
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the complete application state to a JSON-ready dictionary."""
        return {
            "schema_version": SCHEMA_VERSION,
            "player": self.player.to_dict(),
            "quests": [quest.to_dict() for quest in self.quests],
            "quest_history": [record.to_dict() for record in self.quest_history],
            "daily_quests": [dq.to_dict() for dq in self.daily_quests],
            "daily_completions": [dc.to_dict() for dc in self.daily_completions],
            "achievements": [ach.to_dict() for ach in self.achievements],
            **({"settings": copy.deepcopy(self.settings)} if self.settings else {}),
        }


@contextmanager
def _writer_lock(target: Path) -> Iterator[None]:
    # Keep the sidecar in place so waiters always lock the same file across replaces.
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.with_name(f".{target.name}.lock").open("a+b") as lock:
            if os.name == "nt":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                yield
            finally:
                if os.name == "nt":
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(lock, fcntl.LOCK_UN)
    except OSError as exc:
        raise StorageError(f"Unable to lock '{target}': {exc}") from exc


class JsonManager:
    """Sole storage manager responsible for loading, validating, and saving data.json."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        self.file_path: Path = Path(file_path) if file_path is not None else _default_data_file()
        self._write_revision: int = 0
        self._cached_digest: bytes | None = None
        self._cached_data: AppData | None = None
        self._theme_parent: bytes | None = None
        self._cached_length = 0
        self._collection_json: str | None = None

    def _cache_validated(self, data: AppData, digest: bytes, length: int) -> None:
        """Remember which revision can safely reuse all non-theme data."""
        previous = self._cached_data
        self._collection_json = None
        self._theme_parent = None
        if previous is not None and previous.player.theme_preference != data.player.theme_preference:
            player = replace(previous.player, theme_preference=data.player.theme_preference)
            if replace(previous, player=player) == data:
                self._theme_parent = self._cached_digest
        self._cached_length = length
        self._cached_digest = digest
        self._cached_data = copy.deepcopy(data)

    def theme_only_change(self, before: tuple[object, ...], after: tuple[object, ...]) -> bool:
        """Require both content digests to match the validated transition."""
        return (
            self._theme_parent is not None and self._cached_digest is not None
            and len(before) == len(after) == 3
            and before[1] == int.from_bytes(self._theme_parent, "big")
            and after[1] == int.from_bytes(self._cached_digest, "big")
        )

    def load_revision(self) -> tuple[AppData, tuple[int, int, int]]:
        """Return the validated snapshot and its identity without another disk read."""
        data = self.load()
        assert self._cached_digest is not None
        return data, (self._write_revision, int.from_bytes(self._cached_digest, "big"), self._cached_length)

    def _stat_signature(self) -> tuple[int, int, int]:
        st = self.file_path.stat()
        return st.st_ino, st.st_mtime_ns, st.st_size

    @staticmethod
    def _digest(text: str) -> bytes:
        return blake2b(text.encode("utf-8"), digest_size=16).digest()

    def _read_snapshot(self) -> tuple[str, bytes]:
        """Bind a revision to the bytes read, even for timestamp-preserving edits."""
        for _ in range(3):
            try:
                before = self._stat_signature()
                text = self.file_path.read_text(encoding="utf-8")
                if before == self._stat_signature():
                    return text, self._digest(text)
            except UnicodeDecodeError as exc:
                raise CorruptedDataError(
                    f"Data file '{self.file_path.name}' is not valid UTF-8 text."
                ) from exc
            except OSError as exc:
                raise StorageError(f"Unable to read data file '{self.file_path}': {exc}") from exc
        raise StorageError("The save file keeps changing. Please try again.")

    def get_state_token(self) -> tuple[int, int, int]:
        """Include content identity so a preserved timestamp cannot mask an edit."""
        try:
            text, digest = self._read_snapshot()
        except StorageError:
            return self._write_revision, 0, 0
        return self._write_revision, int.from_bytes(digest, "big"), len(text)

    def exists(self) -> bool:
        """Return True if the target JSON data file exists on disk."""
        return self.file_path.exists()

    def initialize_if_missing(
        self,
        player_name: str = "Player",
        now: datetime | None = None,
    ) -> bool:
        """Create data.json with default data if it does not exist.

        Returns True if a new file was created, or False if it already existed.
        """
        if self.file_path.exists():
            return False
        default_data = AppData.create_default(player_name=player_name, now=now)
        with _writer_lock(self.file_path):
            if self.file_path.exists():
                return False
            self._save_locked(default_data)
            return True

    def load(self) -> AppData:
        """Load and validate data.json, creating an initial file if missing.

        Never overwrites an existing corrupted or invalid file.
        """
        if not self.file_path.exists():
            self.initialize_if_missing()

        raw_text, digest = self._read_snapshot()
        if digest == self._cached_digest and self._cached_data is not None:
            return copy.deepcopy(self._cached_data)

        if not raw_text.strip():
            self._cached_digest = None
            self._cached_data = None
            raise CorruptedDataError(
                f"Data file '{self.file_path.name}' is empty or corrupted."
            )

        try:
            raw_data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            self._cached_digest = None
            self._cached_data = None
            raise CorruptedDataError(
                f"Data file '{self.file_path.name}' contains invalid JSON "
                f"(line {exc.lineno}, column {exc.colno})."
            ) from exc

        validated = self.validate_dict(raw_data)
        validated._origin = (self.file_path, digest)
        self._cache_validated(validated, digest, len(raw_text))
        return validated

    def try_update_display(self, *, theme: str | None = None, language: str | None = None) -> Player | None:
        """Reuse validated collections on large saves. Fall back on a cache miss."""
        cached = self._cached_data
        if cached is None or self._cached_length < 100_000:
            return None
        with _writer_lock(self.file_path):
            if cached is not self._cached_data or self._read_snapshot()[1] != self._cached_digest:
                return None
            player = replace(cached.player, theme_preference=theme) if theme is not None else cached.player
            settings = copy.deepcopy(cached.settings)
            if language is not None:
                if language not in LANGUAGES:
                    raise ValueError("Unsupported language.")
                if settings.get("language") == language and theme is None:
                    return copy.deepcopy(player)
                settings["language"] = language
            if self._collection_json is None:
                payload = cached.to_dict()
                del payload["player"]
                payload.pop("settings", None)
                # Compose two independently encoded objects, never edit user JSON.
                self._collection_json = json.dumps(payload, ensure_ascii=False)[1:]
            prefix = json.dumps({"player": player.to_dict(), "settings": settings}, ensure_ascii=False)
            serialized = prefix[:-1] + ", " + self._collection_json + "\n"
            self._atomic_write(self.file_path, serialized)
            self._write_revision += 1
            self._theme_parent = self._cached_digest if settings == cached.settings else None
            self._cached_digest = self._digest(serialized)
            self._cached_length = len(serialized)
            cached._origin = (self.file_path, self._cached_digest)
            cached.player = player
            cached.settings = settings
            return copy.deepcopy(player)

    def save(self, data: AppData | dict[str, Any]) -> None:
        """Validate data and atomically persist it to data.json in UTF-8."""
        with _writer_lock(self.file_path):
            self._save_locked(data)

    def _save_locked(self, data: AppData | dict[str, Any]) -> None:
        payload = data.to_dict() if isinstance(data, AppData) else data
        validated = self.validate_dict(payload)
        serialized = json.dumps(validated.to_dict(), indent=2, ensure_ascii=False) + "\n"
        if isinstance(data, AppData) and data._origin and data._origin[0] == self.file_path:
            if self._read_snapshot()[1] != data._origin[1]:
                raise StorageError("The save file changed elsewhere. Reload and retry.")
        self._atomic_write(self.file_path, serialized)
        self._write_revision += 1
        digest = self._digest(serialized)
        validated._origin = (self.file_path, digest)
        if isinstance(data, AppData):
            data._origin = validated._origin
        self._cache_validated(validated, digest, len(serialized))

    def export(self, destination: Path | str) -> Path:
        """Validate current data and export a copy to the given destination path."""
        current_data = self.load()
        dest_path = Path(destination)
        serialized = json.dumps(current_data.to_dict(), indent=2, ensure_ascii=False) + "\n"
        with _writer_lock(dest_path):
            self._atomic_write(dest_path, serialized)
        return dest_path

    def reset(
        self,
        player_name: str = "Player",
        now: datetime | None = None,
    ) -> AppData:
        """Reset data.json to a clean initial application state."""
        fresh_data = AppData.create_default(player_name=player_name, now=now)
        self.save(fresh_data)
        return fresh_data

    @staticmethod
    def validate_dict(raw_data: Any) -> AppData:
        """Validate raw JSON dictionary against schema (v1 or v2) and data integrity rules."""
        if not isinstance(raw_data, dict):
            raise DataValidationError("Root JSON structure must be an object.")

        required_top_keys = (
            "schema_version",
            "player",
            "quests",
            "quest_history",
            "daily_quests",
            "daily_completions",
        )
        for key in required_top_keys:
            if key not in raw_data:
                raise DataValidationError(f"Missing required top-level key '{key}'.")

        schema_version = raw_data["schema_version"]
        if not is_strict_int(schema_version) or schema_version not in SUPPORTED_SCHEMA_VERSIONS:
            raise DataValidationError(
                f"Unsupported or invalid 'schema_version': {schema_version!r} "
                f"(supported: {SUPPORTED_SCHEMA_VERSIONS})."
            )

        if schema_version >= 2 and "achievements" not in raw_data:
            raise DataValidationError("Missing required top-level key 'achievements'.")

        try:
            player = Player.from_dict(raw_data["player"])
        except ValueError as exc:
            raise DataValidationError(f"Invalid player data: {exc}") from exc

        for list_key in ("quests", "quest_history", "daily_quests", "daily_completions"):
            if not isinstance(raw_data[list_key], list):
                raise DataValidationError(f"'{list_key}' must be a JSON array.")

        raw_achievements = raw_data.get("achievements", [])
        if not isinstance(raw_achievements, list):
            raise DataValidationError("'achievements' must be a JSON array.")

        seen_entity_ids: set[str] = set()

        def register_entity_id(entity_id: str, collection_name: str) -> None:
            if entity_id in seen_entity_ids:
                raise DataValidationError(
                    f"Duplicate identifier {entity_id!r} found in '{collection_name}'."
                )
            seen_entity_ids.add(entity_id)

        quests: list[Quest] = []
        active_quest_ids: set[str] = set()
        for index, item in enumerate(raw_data["quests"]):
            try:
                quest = Quest.from_dict(item)
            except ValueError as exc:
                raise DataValidationError(f"Invalid quest at index {index}: {exc}") from exc
            register_entity_id(quest.id, "quests")
            active_quest_ids.add(quest.id)
            quests.append(quest)

        daily_quests: list[DailyQuest] = []
        daily_quest_ids: set[str] = set()
        for index, item in enumerate(raw_data["daily_quests"]):
            try:
                daily_quest = DailyQuest.from_dict(item)
            except ValueError as exc:
                raise DataValidationError(
                    f"Invalid daily quest at index {index}: {exc}"
                ) from exc
            register_entity_id(daily_quest.id, "daily_quests")
            daily_quest_ids.add(daily_quest.id)
            daily_quests.append(daily_quest)

        quest_history: list[QuestHistoryRecord] = []
        completed_normal_quest_ids: set[str] = set()
        for index, item in enumerate(raw_data["quest_history"]):
            try:
                record = QuestHistoryRecord.from_dict(item)
            except ValueError as exc:
                raise DataValidationError(
                    f"Invalid quest history record at index {index}: {exc}"
                ) from exc
            register_entity_id(record.id, "quest_history")
            if record.quest_id in active_quest_ids:
                raise DataValidationError(
                    f"Completed quest {record.quest_id!r} cannot remain in active 'quests'."
                )
            if record.quest_id in daily_quest_ids:
                raise DataValidationError(
                    f"Quest history 'quest_id' {record.quest_id!r} conflicts with a daily quest ID."
                )
            if record.quest_id in completed_normal_quest_ids:
                raise DataValidationError(
                    f"Normal quest {record.quest_id!r} appears more than once in 'quest_history'."
                )
            completed_normal_quest_ids.add(record.quest_id)
            quest_history.append(record)

        daily_completions: list[DailyCompletionRecord] = []
        seen_daily_date_pairs: set[tuple[str, str]] = set()
        for index, item in enumerate(raw_data["daily_completions"]):
            try:
                completion = DailyCompletionRecord.from_dict(item)
            except ValueError as exc:
                raise DataValidationError(
                    f"Invalid daily completion at index {index}: {exc}"
                ) from exc
            register_entity_id(completion.id, "daily_completions")
            if completion.daily_quest_id not in daily_quest_ids:
                raise DataValidationError(
                    f"Daily completion {completion.id!r} references unknown "
                    f"daily_quest_id {completion.daily_quest_id!r}."
                )
            pair = (completion.daily_quest_id, completion.completed_date)
            if pair in seen_daily_date_pairs:
                raise DataValidationError(
                    f"Duplicate daily completion for quest {completion.daily_quest_id!r} "
                    f"on date {completion.completed_date!r}."
                )
            seen_daily_date_pairs.add(pair)
            daily_completions.append(completion)

        achievements: list[AchievementUnlockRecord] = []
        seen_achievement_ids: set[str] = set()
        for index, item in enumerate(raw_achievements):
            try:
                ach = AchievementUnlockRecord.from_dict(item)
            except ValueError as exc:
                raise DataValidationError(
                    f"Invalid achievement record at index {index}: {exc}"
                ) from exc
            register_entity_id(ach.id, "achievements")
            if ach.achievement_id in seen_achievement_ids:
                raise DataValidationError(
                    f"Duplicate unlock record for achievement {ach.achievement_id!r}."
                )
            seen_achievement_ids.add(ach.achievement_id)
            achievements.append(ach)

        settings = raw_data.get("settings", {})
        if not isinstance(settings, dict):
            raise DataValidationError("'settings' must be an object.")
        if not isinstance(settings.get("auto_archive_monthly_quests", True), bool):
            raise DataValidationError("'auto_archive_monthly_quests' must be a boolean.")
        month = settings.get("last_monthly_archive_month")
        if month is not None:
            try:
                if not isinstance(month, str) or len(month) != 7:
                    raise ValueError
                parsed = datetime.strptime(month, "%Y-%m")
                if parsed.date().isoformat()[:7] != month:
                    raise ValueError
            except ValueError as exc:
                raise DataValidationError("'last_monthly_archive_month' must be YYYY-MM.") from exc

        return AppData(
            schema_version=SCHEMA_VERSION,
            settings={**copy.deepcopy(settings), "language": normalize_language(settings.get("language"))},
            player=player,
            quests=quests,
            quest_history=quest_history,
            daily_quests=daily_quests,
            daily_completions=daily_completions,
            achievements=achievements,
        )

    @staticmethod
    def _atomic_write(target_path: Path, content: str) -> None:
        """Write UTF-8 text atomically via a temporary sibling file."""
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageError(
                f"Unable to create directory '{target_path.parent}': {exc}"
            ) from exc

        tmp_path = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", delete=False,
                dir=target_path.parent, prefix=f".{target_path.name}.", suffix=".tmp",
            ) as handle:
                tmp_path = Path(handle.name)
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, target_path)
        except OSError as exc:
            if tmp_path is not None:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
            raise StorageError(f"Failed to save data to '{target_path}': {exc}") from exc
