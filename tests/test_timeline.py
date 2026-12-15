from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from src.services.quest_service import InvalidQuestOperationError, QuestNotFoundError, QuestService, QuestValidationError
from src.services.timeline_service import DAY, TimelineService
from src.storage import JsonManager

TODAY = date(2024, 2, 29)


class TestTimeline(TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.storage = JsonManager(Path(tmp.name) / "data.json")
        self.q = QuestService(self.storage)
        self.t = TimelineService(self.q)

    def test_intervals_and_bounded_expansion(self) -> None:
        self.q.create_quest("Span", "Health", "Easy", start_date="2023-12-31", deadline="2024-03-01")
        self.q.create_quest("Two", "Other", "Hard", start_date="2024-02-29", deadline="2024-03-01")
        self.q.create_quest("None", "Other", "Easy")
        self.q.create_daily_quest("Daily", "Other", "Easy")
        archived = self.q.create_quest("Old", "Other", "Easy", deadline=str(TODAY))
        self.q.archive_quest(archived.id)
        entries = self.t.entries(TODAY)
        self.assertEqual(len(entries), 2)
        self.assertEqual(len(self.t.entries(TODAY, "Health")), 1)
        self.assertEqual(self.t.month(TODAY), (date(2024, 1, 27), date(2024, 3, 1)))
        self.assertEqual(self.t.week(date(2025, 1, 1))[0], date(2024, 12, 28))
        days = self.t.by_date(entries, TODAY - 20 * DAY, TODAY + DAY)
        self.assertEqual(len(days), 22)
        self.assertEqual(days[TODAY], days[TODAY + DAY])
        self.assertEqual(len(days[TODAY]), 2)
        span = self.t.spans(entries, TODAY, TODAY)[0]
        self.assertTrue(span.continues_left and span.continues_right)

    def test_friday_saturday_split_across_year(self) -> None:
        friday = date(2027, 1, 1)
        saturday = friday + DAY
        self.assertEqual(self.t.week(friday), (date(2026, 12, 26), friday))
        self.assertEqual(self.t.week(saturday), (saturday, date(2027, 1, 8)))
        self.assertEqual(self.t.month(date(2026, 12, 1)), (date(2026, 11, 28), friday))
        self.q.create_quest("Split", "Health", "Easy", start_date=str(friday), deadline=str(saturday))
        entries = self.t.entries(friday)
        self.assertTrue(self.t.spans(entries, *self.t.week(friday))[0].continues_right)
        self.assertTrue(self.t.spans(entries, *self.t.week(saturday))[0].continues_left)

    def test_history_markers_and_visibility(self) -> None:
        for delta in (0, 2, None):
            q = self.q.create_quest(str(delta), "Other", "Medium",
                                    deadline=str(TODAY + delta * DAY) if delta is not None else None)
            rec = self.q.complete_quest(q.id, datetime(2024, 2, 29))
        entries = self.t.entries(TODAY)
        spans = self.t.spans(entries, TODAY, TODAY + 2 * DAY)
        self.assertEqual(len(spans), 4)
        self.assertEqual(len({s.entry.source_id for s in spans}), 3)
        self.assertTrue(all(e.progress == 100 for e in entries))
        self.q.hide_history_record(rec.id)
        self.assertEqual(len(self.t.entries(TODAY)), 2)

    def test_day_carryover_and_single_dates(self) -> None:
        self.q.create_quest("Start", "Reading", "Easy", start_date=str(TODAY))
        self.q.create_quest("Due", "Reading", "Easy", deadline=str(TODAY))
        self.q.create_quest("Late", "Reading", "Easy", deadline=str(TODAY - DAY))
        entries = self.t.entries(TODAY)
        self.assertEqual([len(g) for g in self.t.day_groups(entries, TODAY, TODAY).values()], [1, 1, 1, 0])
        self.assertFalse(any(self.t.day_groups(entries, TODAY + DAY, TODAY).values()))
        self.assertEqual({e.shifted(1) for e in entries if e.first == TODAY},
                         {(TODAY + DAY, None), (None, TODAY + DAY)})

    def test_date_only_save_preserves_progress_and_rejects_invalid_changes(self) -> None:
        q = self.q.create_quest("Test", "Reading", "Hard", "desc", start_date=str(TODAY),
                                deadline=str(TODAY + DAY), subtask_titles=["A", "B"])
        changed, _, _ = self.q.toggle_subtask(q.id, q.subtasks[0].id)
        self.assertEqual(self.t.entries(TODAY)[0].progress, 50)
        with patch.object(self.storage, "save", wraps=self.storage.save) as save:
            self.q.reschedule_quest(q.id, start_date=str(TODAY))
            for bad in ("invalid", str(TODAY - DAY)):
                with self.assertRaises(QuestValidationError):
                    self.q.reschedule_quest(q.id, deadline=bad)
            with self.assertRaises(QuestNotFoundError):
                self.q.reschedule_quest("missing")
            save.assert_not_called()
            result = self.q.reschedule_quest(q.id, deadline=None)
            changed.deadline = None
            self.assertEqual(result, changed)
            save.assert_called_once()
        self.q.archive_quest(q.id)
        with self.assertRaises(InvalidQuestOperationError):
            self.q.reschedule_quest(q.id, start_date=None)
        self.q.unarchive_quest(q.id)
        self.q.complete_quest(q.id)
        with patch.object(self.storage, "save") as save:
            with self.assertRaises(InvalidQuestOperationError):
                self.q.reschedule_quest(q.id)
            save.assert_not_called()
