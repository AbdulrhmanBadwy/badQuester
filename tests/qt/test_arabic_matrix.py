"""Final Arabic acceptance matrix; synthetic storage only, never a save file."""

from copy import deepcopy
from datetime import date, datetime, time, timedelta
import os
from pathlib import Path
from time import monotonic
import unittest
from unittest.mock import Mock, patch

from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication

if HAS_PYSIDE6:
    from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QTimer
    from PySide6.QtWidgets import QAbstractScrollArea, QLabel, QLineEdit, QPlainTextEdit, QWidget

    from src.models.achievement import ACHIEVEMENT_BY_ID, AchievementUnlockRecord
    from src.models.daily_quest import DailyCompletionRecord, DailyQuest
    from src.models.quest import Quest, QuestHistoryRecord
    from src.services import AchievementService, QuestService, StatisticsService, StreakService, XPService
    from src.storage.json_manager import AppData, JsonManager
    from src.ui_qt.app import QtBadQuesterApp
    from src.ui_shared.screens import SCREEN_NAMES


SIZES = ((820, 600), (1024, 720), (1280, 800), (1366, 768),
         (1440, 900), (1600, 900), (1920, 1080))
PROFILE = "سارة أحمد aLi 42"
TITLE = "مراجعة وتوثيق API v2 للإصدار الجديد"
DESCRIPTION = "اختبار النص العربي مع API v2 وعميل iOS 17.\nمراجعة الأمثلة ثم نشر الدليل يوم ٢٧."


@unittest.skipUnless(HAS_PYSIDE6, "PySide6 is not installed")
class TestArabicMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qapp = ensure_qapplication()

    def setUp(self) -> None:
        today = date.today()
        now = datetime.combine(today, time(12))
        old = now - timedelta(days=35)
        data = AppData.create_default(PROFILE, now=old)
        data.player.role_title = "مهندسة Research Lead 7"
        data.player.handle = "@sara_demo"
        data.player.email = "sara@example.invalid"
        data.player.sound_enabled = False
        for index in range(9):
            quest = Quest.create(
                TITLE if index == 0 else f"خطة القراءة والتطوير رقم {index} · Sprint {index}",
                ("Programming", "Reading", "Education")[index % 3],
                ("Hard", "Medium", "Easy")[index % 3], now=old,
                description=DESCRIPTION,
                start_date=(today - timedelta(days=3)).isoformat(),
                deadline=(today + timedelta(days=index - 1)).isoformat(),
                subtask_titles=["قراءة المتطلبات API v2", "تجربة الأمثلة 123 ثم مراجعة النتائج"],
            )
            quest.id = f"q_matrix_{index:02d}"
            for subindex, subtask in enumerate(quest.subtasks):
                subtask.id = f"st_matrix_{index:02d}_{subindex}"
            data.quests.append(quest)
        self.quest_id = data.quests[0].id
        daily = DailyQuest.create("قراءة يومية · Read iOS 17", "Reading", "Easy", now=old)
        daily.id = "dq_matrix_01"
        data.daily_quests = [daily]
        for index, offset in enumerate((0, 1, 3, 7, 14)):
            stamp = now - timedelta(days=offset)
            completion = DailyCompletionRecord.create(daily, now=stamp)
            completion.id = f"dc_matrix_{index:02d}"
            data.daily_completions.append(completion)
            completed = Quest.create("نشر دليل المستخدم Release 2", "Programming", "Medium", now=old)
            completed.id = f"q_done_{index:02d}"
            record = QuestHistoryRecord.from_quest(completed, completed_at=stamp)
            record.id = f"h_matrix_{index:02d}"
            data.quest_history.append(record)
        data.achievements = [AchievementUnlockRecord.create(ACHIEVEMENT_BY_ID["field_operative"], now=now)]

        # A strict storage double cannot resolve, stat, read or write any save path.
        self.storage = Mock(spec_set=JsonManager)
        self.storage.load.side_effect = lambda: deepcopy(data)
        self.storage.get_state_token.return_value = (1, 1, 1)
        for method in ("save", "export", "reset", "initialize_if_missing"):
            getattr(self.storage, method).side_effect = AssertionError(f"Unexpected storage {method}")
        self.no_disk_storage = patch.object(JsonManager, "__init__", side_effect=AssertionError("Disk storage forbidden"))
        self.no_disk_storage.start()
        self.addCleanup(self.no_disk_storage.stop)
        self.window = QtBadQuesterApp(
            QuestService(self.storage), XPService(self.storage), StreakService(self.storage),
            StatisticsService(self.storage), AchievementService(self.storage),
            data_file_path=None, enable_file_watcher=False,
        )
        self.window.show()

    def tearDown(self) -> None:
        if hasattr(self, "window"):
            self.window.close()
            self.window.deleteLater()
            self.qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            self.qapp.processEvents()
        self.storage.save.assert_not_called()
        self.storage.export.assert_not_called()
        self.storage.reset.assert_not_called()
        self.storage.initialize_if_missing.assert_not_called()

    def settle(self) -> None:
        """Drain posted layouts and await real reflow/batch completion, without sleeps."""
        deadline = monotonic() + 5
        previous = None
        stable = 0
        while monotonic() < deadline:
            self.qapp.processEvents()
            self.qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            screen = self.window.screens[self.window.current_screen_name]
            scroll = screen.scroll
            pending = any(timer.isActive() for timer in screen.findChildren(QTimer))
            pending |= bool(getattr(screen, "_pending_batch_state", None))
            signature = (self.window.size(), scroll.viewport().size(), scroll.content.size(),
                         scroll.content.minimumSizeHint(), scroll.verticalScrollBar().maximum())
            stable = stable + 1 if not pending and signature == previous else 0
            if stable >= 3:
                return
            previous = signature
        self.fail(f"Reflow did not settle: {self.window.current_screen_name}, {previous}")

    def assert_page_geometry(self, name: str, width: int, height: int) -> None:
        window = self.window
        screen = window.screens[name]
        scroll = screen.scroll
        content = scroll.content
        viewport = scroll.viewport()
        self.assertEqual(window.size(), QSize(width, height), "Requested window size was silently expanded")
        expected = Qt.LayoutDirection.RightToLeft if self.language == "ar" else Qt.LayoutDirection.LeftToRight
        self.assertEqual(window.layoutDirection(), expected)
        self.assertEqual(screen.layoutDirection(), expected)
        sidebar = window.sidebar
        left = window.router.mapTo(window.centralWidget(), QPoint(0, 0))
        if self.language == "ar":
            self.assertGreaterEqual(sidebar.x(), left.x() + window.router.width())
        else:
            self.assertLessEqual(sidebar.x() + sidebar.width(), left.x())
        self.assertTrue(window.centralWidget().rect().contains(sidebar.geometry()))
        self.assertEqual(screen.size(), window.router.size())
        self.assertGreater(viewport.width(), 0)
        self.assertEqual(content.width(), viewport.width(), "Horizontal content overflow")
        self.assertLessEqual(content.minimumSizeHint().width(), viewport.width(), "Minimum hint overflow")
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
        vertical = scroll.verticalScrollBar()
        self.assertEqual(vertical.maximum(), max(0, content.height() - viewport.height()))
        self.assertEqual(vertical.pageStep(), viewport.height())
        for area in screen.findChildren(QAbstractScrollArea):
            if area.isVisible():
                self.assertEqual(area.horizontalScrollBar().maximum(), 0,
                                 f"Nested horizontal overflow: {type(area).__name__} {area.objectName()}")
        for index in range(scroll.content_layout.count()):
            child = scroll.content_layout.itemAt(index).widget()
            if child is not None and child.isVisible():
                self.assertTrue(content.rect().contains(child.geometry()),
                                f"Content child outside canvas: {type(child).__name__} {child.geometry()}")
        # Visit the bottom as well: a disabled horizontal bar must not hide wide content.
        vertical.setValue(vertical.maximum())
        self.qapp.processEvents()
        self.assertEqual(vertical.value(), vertical.maximum())
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
        vertical.setValue(0)

    def assert_user_content(self, name: str) -> None:
        self.assertEqual(self.window.chip_name_label.text(), PROFILE)
        screen = self.window.screens[name]
        strings = []
        for widget in screen.findChildren(QWidget):
            if isinstance(widget, (QLabel, QLineEdit)):
                strings.append(widget.text())
            elif isinstance(widget, QPlainTextEdit):
                strings.append(widget.toPlainText())
            else:
                text = getattr(widget, "text", None)
                if isinstance(text, str):
                    strings.append(text)
        text = "\n".join(strings)
        if self.language == "ar":
            self.assertRegex(text, "[\u0600-\u06ff]", "Page has no Arabic content")
        else:
            self.assertRegex(text, "[a-zA-Z]", "Page has no English content")
        if name in ("dashboard", "quests", "quest_form", "quest_details", "statistics"):
            self.assertIn(TITLE, text, "Mixed-language quest content was lost or transformed")
        if name in ("quest_form", "quest_details"):
            self.assertIn(DESCRIPTION, text)
        if name == "settings":
            self.assertIn(PROFILE, text)

    def assert_overlays(self) -> None:
        before = self.window.router.geometry()
        self.window.show_toast(TITLE + "\n٢٧ ديسمبر ٢٠٢٦ · API v2", title="تم تحديث المهمة", duration_ms=0)
        self.qapp.processEvents()
        toast = self.window.toast
        self.assertTrue(toast.isVisible())
        self.assertTrue(self.window.centralWidget().rect().contains(toast.geometry()))
        self.assertEqual(toast.x(), 24 if self.language == "ar" else toast.parentWidget().width() - toast.width() - 24)
        self.assertEqual(self.window.centralWidget().rect().bottom() - toast.geometry().bottom(), 24)
        self.assertEqual(self.window.router.geometry(), before, "Toast shifted page layout")
        self.window.hide_toast()
        if self.window.current_screen_name == "settings":
            modal = self.window.modal
            modal.show_modal("تأكيد مراجعة API v2", "هذه بيانات اختبار فقط؛ لن يتم حفظ أي تغييرات.")
            self.qapp.processEvents()
            self.assertEqual(modal.geometry(), self.window.rect())
            self.assertTrue(modal.rect().contains(modal.card.geometry()))
            for button in (modal.cancel_btn, modal.confirm_btn):
                point = button.mapTo(modal, QPoint(0, 0))
                self.assertTrue(modal.card.geometry().contains(point))
                self.assertTrue(modal.card.geometry().contains(point + QPoint(button.width() - 1, button.height() - 1)))
            modal.cancel()

    def test_all_eight_pages_both_themes_and_seven_exact_sizes(self) -> None:
        self.assertEqual(set(SCREEN_NAMES), {"dashboard", "quests", "quest_form", "quest_details",
                                             "timeline", "statistics", "achievements", "settings"})
        for language in ("en", "ar"):
            self.language = language
            self.window.apply_language(language)
            self.check_themes()

    def check_themes(self) -> None:
        for theme in ("cream", "paper"):
            self.window.apply_theme_preference(theme)
            self.assertEqual(self.window.theme_manager.mode, theme)
            for width, height in SIZES:
                self.window.resize(width, height)
                for name in SCREEN_NAMES:
                    with self.subTest(language=self.language, theme=theme, size=(width, height), screen=name):
                        context = {"quest_id": self.quest_id, "quest_type": "Normal"} if name in (
                            "quest_form", "quest_details") else {}
                        if name == "quest_form":
                            context["mode"] = "edit"
                        self.window.navigate(name, **context)
                        self.settle()
                        self.assert_page_geometry(name, width, height)
                        self.assert_user_content(name)
                        self.assert_overlays()


@unittest.skipUnless(HAS_PYSIDE6, "PySide6 is not installed")
class TestCaptureDemoSafety(unittest.TestCase):
    def test_explicit_protected_paths_are_rejected_without_any_file_access(self) -> None:
        from scripts import capture_qt_screens as capture

        # Neither root is a real save location; do not inspect the real APPDATA or save.
        root = Path(os.path.abspath("matrix-synthetic-root"))
        roaming = root / "synthetic-roaming"
        candidates = (root / "data.json", root / "child" / ".." / "data.json",
                      roaming / "badQuester" / "data.json",
                      roaming / "badQuester" / "child" / ".." / "data.json")
        with (patch.object(capture, "REPO_ROOT", root),
              patch.dict(os.environ, {"APPDATA": str(roaming)}),
              patch.object(Path, "resolve", side_effect=AssertionError("No symlink resolution")),
              patch.object(Path, "stat", side_effect=AssertionError("No file probing")),
              patch.object(Path, "open", side_effect=AssertionError("No file opening")),
              patch.object(Path, "mkdir") as mkdir,
              patch.object(capture, "JsonManager") as storage,
              patch.object(capture.tempfile, "TemporaryDirectory") as temporary):
            for candidate in candidates:
                with self.subTest(path=str(candidate)):
                    with self.assertRaisesRegex(ValueError, "isolated synthetic save"):
                        capture.main(["--data-file", str(candidate), "--out", str(root / "screens")])
            self.assertEqual(capture.isolated_data_path(str(root / "synthetic.json")), root / "synthetic.json")
            mkdir.assert_not_called()
            storage.assert_not_called()
            temporary.assert_not_called()

    def test_demo_fixture_is_populated_using_only_in_memory_storage(self) -> None:
        from scripts import capture_qt_screens as capture

        state = []
        storage = Mock(spec_set=JsonManager)
        storage.initialize_if_missing.side_effect = lambda **kwargs: state.append(AppData.create_default(**kwargs))
        storage.load.side_effect = lambda: deepcopy(state[0])

        def save(data: AppData) -> None:
            state[0] = deepcopy(data)

        storage.save.side_effect = save
        with patch.object(JsonManager, "__init__", side_effect=AssertionError("Disk storage forbidden")):
            selected_id = capture.seed_demo(storage)
        data = state[0]
        self.assertEqual(data.player.name, "سارة أحمد")
        self.assertIn("API", data.player.role_title)
        self.assertTrue(data.quests and data.quest_history and data.daily_quests and data.daily_completions)
        self.assertTrue(data.achievements)
        self.assertEqual([quest.id for quest in data.quests],
                         [f"q_{index:08d}" for index in range(1, len(data.quests) + 1)])
        selected = next(quest for quest in data.quests if quest.id == selected_id)
        self.assertIn("API v2", selected.title)
        self.assertIn("Retry-After", selected.description)
        self.assertGreaterEqual(len(selected.subtasks), 2)
        self.assertTrue(selected.start_date and selected.deadline)
        self.assertTrue(all(quest.created_at == data.player.created_at for quest in data.quests))
        self.assertTrue(capture.parse_args(["--seed-demo", "--out", "synthetic-output"]).seed_demo)
        self.assertIsNone(capture.parse_args(["--out", "synthetic-output"]).data_file)


if __name__ == "__main__":
    unittest.main()
