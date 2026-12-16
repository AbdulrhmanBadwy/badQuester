"""External revisions, three-way editing and archive boundaries."""
from datetime import date, datetime
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.services import QuestService, QuestServiceError
from src.storage import JsonManager, StorageError


class TestSnapshotSafety(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "save.json"
        self.store = JsonManager(self.path)
        self.store.reset()
        self.service = QuestService(self.store)

    def test_replacement_during_read_retries(self) -> None:
        read = Path.read_text
        replacement = self.path.with_suffix(".next")
        JsonManager(replacement).reset(player_name="Updated")

        def swap(path: Path, **kwargs: str) -> str:
            text = read(path, **kwargs)
            if replacement.exists():
                os.replace(replacement, path)
            return text

        with patch.object(Path, "read_text", swap):
            self.assertEqual(self.store.load().player.name, "Updated")
        self.service.create_quest("Keep", "Reading", "Easy")
        self.assertEqual(JsonManager(self.path).load().player.name, "Updated")

    def test_same_size_timestamp_and_stale_save(self) -> None:
        old = self.store.load()
        token = self.store.get_state_token()
        stat = self.path.stat()
        self.path.write_bytes(self.path.read_bytes().replace(b'"Player"', b'"Editor"'))
        os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertNotEqual(token, self.store.get_state_token())
        self.assertEqual(self.store.load().player.name, "Editor")
        with self.assertRaises(StorageError):
            self.store.save(old)
        self.assertEqual(JsonManager(self.path).load().player.name, "Editor")

    def test_daily_merge_and_conflict(self) -> None:
        q = self.service.create_daily_quest("Read", "Reading", "Easy")
        other = QuestService(JsonManager(self.path))
        other.edit_daily_quest(q.id, "Read", "Reading", "Hard")
        saved = self.service.edit_daily_quest(q.id, "Book", "Reading", "Easy", original=q)
        self.assertEqual((saved.title, saved.difficulty), ("Book", "Hard"))
        with self.assertRaisesRegex(QuestServiceError, "title changed"):
            self.service.edit_daily_quest(q.id, "New", "Reading", "Easy", original=q)

    def test_current_creation_and_repeat_restore(self) -> None:
        q = self.service.create_quest("Read", "Reading", "Easy", now=datetime(2026, 1, 1),
                                      deadline="2025-12-31")
        self.assertEqual(self.service.run_monthly_archive(date(2026, 1, 2)).count, 0)
        for item in (q, self.service.complete_quest(
            self.service.create_quest("Other", "Other", "Easy").id,
        )):
            self.service.archive_quest(item.id)
            self.service.unarchive_quest(item.id)
            token = self.store.get_state_token()
            self.assertFalse(self.service.unarchive_quest(item.id).is_archived)
            self.assertEqual(token, self.store.get_state_token())
