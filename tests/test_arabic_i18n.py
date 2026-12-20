"""Arabic presentation contracts, using only synthetic in-memory domain values."""

from datetime import date, datetime
from pathlib import Path
import ast
import unittest

from src.models.achievement import ACHIEVEMENT_CATALOG, TRACK_NAMES, AchievementUnlockRecord
from src.models.quest import DIFFICULTY_XP, QUEST_CATEGORIES, Quest
from src.ui_shared.app_identity import APP_NAME, APP_MUTEX_NAME, APP_USER_MODEL_ID
from src.ui_shared.formatting import (
    format_deadline_caption, format_editorial_date, format_header_dateline,
    format_short_month_day, format_xp, greeting_for_time,
)
from src.ui_shared.i18n.ar import (
    LABELS, MONTHS, WEEKDAYS, ascii_digits, digits, error_text, label, number,
    plural_form, quest_count,
)
from src.ui_shared.i18n.achievements_ar import (
    ACHIEVEMENTS, RANKS, TRACKS, UNITS, achievement_description,
    achievement_requirement, achievement_title, encouragement_text,
)
from src.ui_shared.screens import SCREEN_REGISTRY


def setUpModule() -> None:
    from src.ui_shared import i18n
    previous = i18n.language
    i18n.set_language("ar")
    unittest.addModuleCleanup(i18n.set_language, previous)


class TestArabicI18n(unittest.TestCase):
    def test_shared_actions_preserve_behavior_and_localize_feedback_in_memory(self) -> None:
        from copy import deepcopy
        from unittest.mock import Mock
        from src.services import AchievementService, QuestService, StatisticsService, XPService
        from src.storage.json_manager import AppData, JsonManager
        from src.ui_shared.actions import QuestActions

        data = AppData.create_default("Synthetic Player")
        revision = 0
        storage = Mock(spec=JsonManager)

        def save(payload):
            nonlocal data, revision
            data = deepcopy(payload)
            revision += 1

        storage.load.side_effect = lambda: deepcopy(data)
        storage.save.side_effect = save
        storage.get_state_token.side_effect = lambda: (revision, revision, 1)
        service = QuestService(storage)
        actions = QuestActions(service, XPService(storage), AchievementService(storage), StatisticsService(storage))
        for index in range(5):
            quest = service.create_quest(f"Synthetic API {index}", "Programming", "Hard")
            outcome = actions.complete_normal(quest.id)
            self.assertTrue(outcome.ok)
            self.assertIn(f"Synthetic API {index}", outcome.toast)
            self.assertIn("نقطة خبرة", outcome.toast)
            if index == 1:
                self.assertEqual(outcome.sound, "level_up")
                self.assertIn("المستوى ٢", outcome.toast)
        self.assertIn("field_operative", outcome.unlock_ids)
        self.assertIn("عميل ميداني", outcome.toast)
        self.assertEqual(outcome.sound, "achievement_unlock")
        quest = service.create_quest("Synthetic steps", "Health", "Easy", subtask_titles=["Step A", "Step B"])
        checked = actions.toggle_subtask(quest.id, quest.subtasks[0].id)
        self.assertTrue(checked.ok)
        self.assertEqual(checked.sound, "subtask_complete")
        unchecked = actions.toggle_subtask(quest.id, quest.subtasks[0].id)
        self.assertTrue(unchecked.ok)
        self.assertIn("أُعيد فتح", unchecked.toast)
        actions.toggle_subtask(quest.id, quest.subtasks[0].id)
        auto = actions.toggle_subtask(quest.id, quest.subtasks[1].id)
        self.assertTrue(auto.ok)
        self.assertIn("اكتملت جميع المهام الفرعية", auto.toast)
        daily = service.create_daily_quest("Synthetic habit", "Health", "Easy")
        self.assertIn("اكتملت المهمة اليومية", actions.complete_daily(daily.id).toast)
        missing = actions.complete_normal("synthetic_missing")
        self.assertFalse(missing.ok)
        self.assertEqual(missing.toast_kind, "error")
        self.assertNotRegex(missing.toast, r"[A-Za-z]")
        service.create_quest("Synthetic overdue", "Reading", "Easy", deadline="2020-01-01")
        briefing = actions.startup_briefing()
        self.assertIsNotNone(briefing)
        self.assertIn("متأخرة", briefing.toast)
        self.assertEqual(briefing.toast_kind, "error")
        for quest in data.quests:
            self.assertIn(quest.category, QUEST_CATEGORIES)
            self.assertIn(quest.difficulty, DIFFICULTY_XP)

    def test_all_40_exact_catalog_ids_have_individual_arabic_copy(self) -> None:
        ids = {item.id for item in ACHIEVEMENT_CATALOG}
        self.assertEqual(len(ids), 40)
        self.assertEqual(set(ACHIEVEMENTS), ids)
        self.assertEqual(len({achievement_title(key) for key in ids}), 40)
        for definition in ACHIEVEMENT_CATALOG:
            for text in (achievement_title(definition.id), achievement_description(definition.id),
                         achievement_requirement(definition.id)):
                with self.subTest(achievement=definition.id, text=text):
                    self.assertRegex(text, r"[\u0600-\u06ff]")
                    self.assertNotRegex(text, r"[A-Za-z0-9]")
            self.assertNotEqual(achievement_title(definition.id), definition.title)
        self.assertEqual(achievement_title("future_badge"), "future_badge")

    def test_eight_tracks_five_ranks_and_units(self) -> None:
        self.assertEqual(len(TRACKS), 8)
        self.assertEqual(set(TRACKS), set(TRACK_NAMES))
        self.assertEqual(set(UNITS), set(TRACK_NAMES))
        self.assertEqual(len(RANKS), 5)
        for metric in TRACKS:
            self.assertEqual({d.tier for d in ACHIEVEMENT_CATALOG if d.metric_key == metric}, set(range(5)))
            for tier in range(5):
                text = encouragement_text(metric, 7, 80, tier, None, True)
                self.assertIn(RANKS[tier], text)
                self.assertNotRegex(text, r"[A-Za-z0-9]")

    def test_prompts_cover_streak_today_pending_and_complete(self) -> None:
        for metric, remaining, today, has_next in (
            ("best_streak", 7, 1, True), ("daily_discipline", 7, 2, True),
            ("best_streak", 7, 0, True), ("mission_xp", 0, None, True),
            ("level", 0, None, False),
        ):
            text = encouragement_text(metric, remaining, 50, 2, today, has_next)
            self.assertRegex(text, r"[\u0600-\u06ff]")
            self.assertNotRegex(text, r"[A-Za-z0-9]")

    def test_digits_preserve_words_names_and_punctuation(self) -> None:
        self.assertEqual(digits("API v2 / أحمد 10.5%"), "API v٢ / أحمد ١٠.٥%")
        self.assertEqual(digits(None), "None")
        self.assertEqual(ascii_digits("٠١٢٣٤٥٦٧٨٩ ۰۱۲۳۴۵۶۷۸۹ API"), "0123456789 0123456789 API")
        self.assertEqual(number(1234567), "١٬٢٣٤٬٥٦٧")
        self.assertEqual(number(-2500), "-٢٬٥٠٠")
        self.assertEqual(number(0), "٠")

    def test_every_canonical_enum_maps_without_changing_unknown_values(self) -> None:
        values = (*QUEST_CATEGORIES, *DIFFICULTY_XP, "Active", "Completed", "Pending", "Overdue",
                  "Archived", "Normal", "Daily", "cream", "paper")
        for value in values:
            with self.subTest(value=value):
                self.assertIn(value, LABELS)
                self.assertNotEqual(label(value), value)
                self.assertNotRegex(label(value), r"[A-Za-z]")
        self.assertEqual(label("My custom name 42"), "My custom name 42")

    def test_arabic_plural_categories(self) -> None:
        forms = ("zero", "one", "two", "few", "many", "other")
        for count, expected in ((0, "zero"), (1, "one"), (2, "two"), (3, "few"),
                                (10, "few"), (11, "many"), (99, "many"), (100, "other"),
                                (103, "few"), (111, "many")):
            self.assertEqual(plural_form(count, forms), expected)
        self.assertEqual(quest_count(3), "٣ مهام")

    def test_calendar_and_formatting_keep_semantic_state_keys(self) -> None:
        self.assertEqual((len(WEEKDAYS), len(MONTHS)), (7, 12))
        self.assertEqual(format_editorial_date("2026-12-07"), "٧ ديسمبر ٢٠٢٦")
        self.assertEqual(format_short_month_day("2026-12-06T12:00:00"), "٦ ديسمبر")
        self.assertEqual(format_xp(12450), "١٢٬٤٥٠ نقطة خبرة")
        self.assertEqual(format_xp(25, signed=True), "+٢٥ نقطة خبرة")
        self.assertEqual(format_xp(-25, signed=True), "-٢٥ نقطة خبرة")
        for day, state in ((6, "overdue"), (7, "due_soon"), (8, "due_soon"), (12, "scheduled")):
            text, key = format_deadline_caption(f"2026-12-{day:02d}", date(2026, 12, 7))
            self.assertEqual(key, state)
            self.assertNotRegex(text, r"[A-Za-z0-9]")
        self.assertEqual(format_deadline_caption(None), ("", "none"))
        self.assertIn("الاثنين", format_header_dateline(datetime(2026, 12, 7)))

    def test_greeting_preserves_user_name_exactly(self) -> None:
        for hour in (8, 14, 20):
            self.assertTrue(greeting_for_time("aLi أحمد 42", datetime(2026, 12, 7, hour)).endswith("aLi أحمد 42"))

    def test_safe_errors_are_arabic_without_raw_details(self) -> None:
        for exc in (PermissionError("secret/path"), FileNotFoundError("secret/path"),
                    ValueError("invalid json at secret/path"), ValueError("bad date"),
                    RuntimeError("already completed"), RuntimeError("bad title"),
                    OSError("disk full"), Exception("secret/path traceback")):
            text = error_text(exc)
            self.assertRegex(text, r"[\u0600-\u06ff]")
            self.assertNotRegex(text, r"[A-Za-z]")
            self.assertNotIn("secret", text)
        self.assertNotEqual(error_text(PermissionError()), error_text(FileNotFoundError()))

    def test_disk_full_errors_advise_freeing_space_even_when_storage_wraps_them(self) -> None:
        from src.storage import StorageError

        expected = "تعذّر حفظ البيانات لأن القرص ممتلئ. حرّر مساحة ثم أعد المحاولة."
        for exc in (StorageError("disk full"), StorageError("Unable to write synthetic.json: disk full"),
                    OSError(28, "No space left on device"), RuntimeError("not enough space")):
            with self.subTest(error=type(exc).__name__, detail=str(exc)):
                self.assertEqual(error_text(exc), expected)

    def test_edit_conflicts_identify_the_field_and_preserve_draft_guidance(self) -> None:
        from src.services import InvalidQuestOperationError

        cases = {
            "The title changed elsewhere.": "تغيّر عنوان المهمة في مكان آخر.",
            "The start date changed elsewhere.": "تغيّر تاريخ البدء في مكان آخر.",
            "The deadline changed elsewhere.": "تغيّر الموعد النهائي في مكان آخر.",
            "Subtasks changed elsewhere.": "تغيّرت المهام الفرعية في مكان آخر.",
            "The description changed elsewhere.": "تغيّر وصف المهمة في مكان آخر.",
            "The category changed elsewhere.": "تغيّرت فئة المهمة في مكان آخر.",
            "The difficulty changed elsewhere.": "تغيّرت صعوبة المهمة في مكان آخر.",
            "Archive status changed.": "تغيّرت حالة أرشفة المهمة في مكان آخر.",
            "This quest was replaced.": "استُبدلت هذه المهمة بنسخة أخرى.",
            "The unknown field changed elsewhere.": "تغيّرت بيانات المهمة في مكان آخر.",
        }
        messages = set()
        for detail, reason in cases.items():
            with self.subTest(detail=detail):
                raw = detail + " Copy your draft and reopen the quest. private/title/date.json"
                exc = InvalidQuestOperationError(raw)
                message = error_text(exc)
                self.assertTrue(message.startswith(reason), message)
                self.assertIn("لم تُحفظ تعديلاتك المتعارضة", message)
                self.assertIn("ما زالت مسودتك هنا", message)
                self.assertIn("انسخها ثم أعد فتح المهمة", message)
                self.assertNotIn("أدخل عنوانًا غير فارغ", message)
                self.assertNotRegex(message, r"[A-Za-z]")
                self.assertEqual(str(exc), raw)
                messages.add(message)
        self.assertEqual(len(messages), len(cases))

    def test_title_and_date_validation_remain_distinct_from_edit_conflicts(self) -> None:
        self.assertEqual(error_text(ValueError("title must be non-empty")), "أدخل عنوانًا غير فارغ.")
        self.assertEqual(error_text(ValueError("invalid deadline date")), "تحقّق من التاريخ والموعد المحدد.")

    def test_no_translated_schema_keys_or_enum_values_are_persisted(self) -> None:
        quest = Quest.create("Synthetic API 42", "Programming", "Hard", now=datetime(2026, 12, 7))
        before = quest.to_dict()
        label(quest.category)
        label(quest.difficulty)
        format_xp(quest.xp_reward)
        self.assertEqual(quest.to_dict(), before)
        self.assertEqual(before['category'], "Programming")
        self.assertEqual(before['difficulty'], "Hard")
        self.assertEqual(before['title'], "Synthetic API 42")
        for definition in ACHIEVEMENT_CATALOG:
            record = AchievementUnlockRecord.create(definition, now=datetime(2026, 12, 7))
            payload = record.to_dict()
            self.assertEqual(set(payload), {"id", "achievement_id", "unlocked_at", "xp_awarded"})
            self.assertEqual(payload['achievement_id'], definition.id)
            self.assertEqual(AchievementUnlockRecord.from_dict(payload), record)
        for key in before:
            self.assertTrue(key.isascii())

    def test_shell_identity_and_navigation_keys_stay_stable(self) -> None:
        self.assertEqual(APP_NAME, "badQuester")
        self.assertEqual(APP_USER_MODEL_ID, "AbdulrhmanBadwy.badQuester")
        self.assertEqual(APP_MUTEX_NAME, "AbdulrhmanBadwy.badQuester.Mutex")
        for spec in SCREEN_REGISTRY:
            self.assertTrue(spec.key.isascii())
            self.assertTrue(spec.nav_key.isascii())
            self.assertNotRegex(spec.label, r"[A-Za-z]")

    def test_resource_modules_have_no_qt_or_storage_imports(self) -> None:
        directory = Path(__file__).resolve().parents[1] / "src" / "ui_shared" / "i18n"
        for path in directory.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    modules = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                    for module in modules:
                        self.assertNotIn("PySide", module)
                        self.assertNotIn("storage", module)
                        self.assertNotIn("services", module)


if __name__ == "__main__":
    unittest.main()
