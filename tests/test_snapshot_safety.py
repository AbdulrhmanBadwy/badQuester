"""External revisions, three-way editing and archive boundaries."""
from datetime import date, datetime
import multiprocessing
from multiprocessing.connection import Connection
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.services import QuestService, QuestServiceError
from src.storage import JsonManager, StorageError


def _competing_save(path: Path, pipe: Connection) -> None:
    store = JsonManager(path)
    data = store.load()
    data.player.name = "Second"
    pipe.send("ready")
    try:
        store.save(data)
    except StorageError as exc:
        pipe.send(str(exc))
    else:
        pipe.send("saved")


class TestSnapshotSafety(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "save.json"
        self.store = JsonManager(self.path)
        self.store.reset()
        self.service = QuestService(self.store)

    def test_writer_cannot_commit_between_revision_check_and_replace(self) -> None:
        context = multiprocessing.get_context("spawn")
        reader, writer = context.Pipe(duplex=False)
        self.addCleanup(reader.close)
        self.addCleanup(writer.close)
        child = context.Process(target=_competing_save, args=(self.path, writer))
        write = self.store._atomic_write

        def paused_write(path: Path, content: str) -> None:
            child.start()
            self.addCleanup(child.join, 12)
            self.assertTrue(reader.poll(10))
            self.assertEqual(reader.recv(), "ready")
            self.assertFalse(reader.poll(0.5), "Second writer bypassed the first writer's lock")
            write(path, content)

        data = self.store.load()
        data.player.name = "First"
        with patch.object(self.store, "_atomic_write", paused_write):
            self.store.save(data)
        self.assertTrue(reader.poll(12))
        self.assertIn("changed elsewhere", reader.recv())
        child.join(5)
        self.assertEqual(child.exitcode, 0)
        self.assertEqual(JsonManager(self.path).load().player.name, "First")

    def test_failed_replace_cleans_temp_and_releases_lock(self) -> None:
        data = self.store.load()
        with patch("os.replace", side_effect=OSError("disk full")) as replace:
            for _ in range(2):
                with self.assertRaises(StorageError):
                    self.store.save(data)
        paths = {call.args[0] for call in replace.call_args_list}
        self.assertEqual(len(paths), 2)
        for path in paths:
            self.assertEqual(path.parent, self.path.parent)
            self.assertFalse(path.exists())
        JsonManager(self.path).save(data)

    def test_rename_preserves_concurrent_completion_and_xp(self) -> None:
        q = self.service.create_quest("Read", "Reading", "Easy", subtask_titles=["One", "Two"])
        other = QuestService(JsonManager(self.path))
        _, done, xp = other.toggle_subtask(q.id, q.subtasks[0].id)
        self.service.edit_quest(q.id, q.title, q.category, q.difficulty,
                                original=q, subtask_titles=["First", "Two"])
        saved = other.get_quest(q.id).subtasks[0]
        self.assertEqual((saved.id, saved.title), (done.id, "First"))
        self.assertTrue(saved.is_completed)
        self.assertEqual(saved.completed_at, done.completed_at)
        self.assertEqual(saved.xp_share, xp)

    def test_resplit_cannot_silently_change_concurrently_earned_xp(self) -> None:
        q = self.service.create_quest("Read", "Reading", "Easy", subtask_titles=["One", "Two"])
        first, second = q.subtasks
        other = QuestService(JsonManager(self.path))
        _, done, _ = other.toggle_subtask(q.id, first.id)
        with self.assertRaisesRegex(QuestServiceError, "changed elsewhere"):
            self.service.edit_quest(q.id, q.title, q.category, q.difficulty, original=q,
                                    subtask_titles=["One", "Two", "Three"],
                                    subtask_ids=[first.id, second.id, None])
        self.assertEqual(other.get_quest(q.id).subtasks, [done, second])

    def test_delete_conflicts_with_completion_and_rename_conflicts_with_delete(self) -> None:
        q = self.service.create_quest("Read", "Reading", "Easy", subtask_titles=["One", "Two"])
        first, second = q.subtasks
        other = QuestService(JsonManager(self.path))
        other.toggle_subtask(q.id, first.id)
        with self.assertRaisesRegex(QuestServiceError, "changed elsewhere"):
            self.service.edit_quest(q.id, q.title, q.category, q.difficulty, original=q,
                                    subtask_titles=["Two"], subtask_ids=[second.id])
        self.assertTrue(other.get_quest(q.id).subtasks[0].is_completed)
        other.edit_quest(q.id, q.title, q.category, q.difficulty,
                         subtask_titles=["Two"], subtask_ids=[second.id])
        with self.assertRaisesRegex(QuestServiceError, "changed elsewhere"):
            self.service.edit_quest(q.id, q.title, q.category, q.difficulty, original=q,
                                    subtask_titles=["First", "Two"], subtask_ids=[first.id, second.id])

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
