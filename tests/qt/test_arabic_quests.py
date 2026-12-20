"""Arabic presentation and canonical roundtrips using synthetic temporary saves only."""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services import QuestServiceError
from src.ui_shared.i18n import ar, quests_ar as qa
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, ensure_qapplication

if HAS_PYSIDE6:
    from PySide6.QtCore import Qt
    from src.ui_qt.components import NeoComboBox
    from src.ui_qt.components.quest_card import QuestCard, _BadgeStrip, _ProgressMetaRow


class TestArabicQuestCopy(unittest.TestCase):
    def test_templates_format_numbers_without_changing_user_text(self) -> None:
        title = "قراءة API v2 — ۱۲ صفحة و٣ خطوات"
        self.assertIn(title, qa.template("delete_title", title))
        self.assertEqual(qa.template("xp", 1250), "+١٬٢٥٠ نقطة خبرة")
        self.assertEqual(qa.template("subtasks", 1, 3), "الخطوات: ١ من ٣")
        self.assertEqual(qa.ltr("D:/نسخة 12.json"), "\u2066D:/نسخة 12.json\u2069")

    def test_catalog_has_no_framework_or_persistence_dependencies(self) -> None:
        source = Path(qa.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imports = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertEqual(imports, ["src.ui_shared.i18n.ar"])
        self.assertFalse(any(isinstance(node, ast.Import) for node in ast.walk(tree)))


@unittest.skipUnless(HAS_PYSIDE6, "PySide6-Essentials is not installed")
class TestArabicQuestWidgets(unittest.TestCase):
    def setUp(self) -> None:
        self.qapp = ensure_qapplication()

    def test_combo_labels_are_arabic_but_data_roundtrips_canonically(self) -> None:
        combo = NeoComboBox([])
        self.addCleanup(combo.deleteLater)
        values = [*QUEST_CATEGORIES, *DIFFICULTY_XP, "Newest", "Available Today"]
        qa.combo_items(combo, values)
        for key in values:
            combo.setCurrentIndex(combo.findData(key))
            self.assertEqual(combo.currentData(), key)
            self.assertEqual(combo.currentText(), qa.text(key))
            self.assertNotEqual(combo.currentText(), key)

    def test_form_date_boundary_and_reflow_without_persistence(self) -> None:
        from src.ui_qt.screens.quest_form import QuestFormScreen

        app = MagicMock()
        app.SCREEN_NAMES = ("quests", "quest_details", "quest_form")
        app.current_screen_name = "none"
        form = QuestFormScreen(app)
        self.addCleanup(form.deleteLater)
        form.on_show(mode="create", quest_type="Normal")
        title = "مهمة API v2 و١٢ و۱۲"
        description = "نص عربي ١٢ مع ASCII 12\nسطر آخر"
        form.title_edit.setText(title)
        form.description_edit.setPlainText(description)
        form.category_combo.setCurrentIndex(form.category_combo.findData("Reading"))
        form.difficulty_combo.setCurrentIndex(form.difficulty_combo.findData("Hard"))
        form.start_date_edit.setText("٢٠٢٦-١٢-١٠")
        form.deadline_edit.setText("۲۰۲۶-۱۲-۲۰")
        form.add_subtask_row("خطوة ١ API v2")
        form.refresh(viewport_width=480)
        self.assertEqual(form.category_combo.currentData(), "Reading")
        self.assertEqual(form.difficulty_combo.currentData(), "Hard")
        self.assertEqual(form.start_date_edit.text(), "٢٠٢٦-١٢-١٠")
        self.assertEqual(form.xp_preview_label.text(), qa.template("xp", 50))
        form._handle_save()
        app.quest_service.create_quest.assert_called_once_with(
            title=title, description=description, category="Reading", difficulty="Hard",
            start_date="2026-12-10", deadline="2026-12-20", subtask_titles=["خطوة ١ API v2"],
        )
        form._handle_clear()
        self.assertEqual(form.difficulty_combo.currentData(), "Medium")
        self.assertEqual(form.title_edit.text(), "")
        self.assertEqual(form.subtask_inputs, [])

    def test_settings_profile_and_sound_reflow_without_persistence(self) -> None:
        from src.models.player import Player
        from src.ui_qt.screens.settings import SettingsScreen

        app = MagicMock()
        app.current_screen_name = "none"
        app.quest_service.get_player.return_value = Player.create_default("قارئ ١٢")
        app.quest_service.get_monthly_archive_settings.return_value = SimpleNamespace(enabled=True, last_month="2026-01")
        app.statistics_service.get_statistics_summary.return_value = SimpleNamespace(
            level_progress=SimpleNamespace(current_level=2, total_xp=125),
            streak=SimpleNamespace(current_streak=3),
        )
        app.dashboard_snapshot.return_value = SimpleNamespace(
            player=app.quest_service.get_player.return_value,
            summary=app.statistics_service.get_statistics_summary.return_value,
            monthly=app.quest_service.get_monthly_archive_settings.return_value,
            language="ar",
        )
        settings = SettingsScreen(app)
        self.addCleanup(settings.deleteLater)
        settings.on_show()
        settings.name_edit.setText("اسم API v2 و١٢")
        settings.email_edit.setText("reader12@example.test")
        settings.test_sound_combo.setCurrentIndex(settings.test_sound_combo.findData("level_up"))
        settings.refresh(viewport_width=480)
        self.assertEqual(settings.name_edit.text(), "اسم API v2 و١٢")
        self.assertEqual(settings.email_edit.text(), "reader12@example.test")
        self.assertEqual(settings.email_edit.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        self.assertEqual(settings.test_sound_combo.currentData(), "level_up")
        settings._handle_test_sound()
        app.sound_manager.play.assert_called_once_with("level_up")
        self.assertEqual(settings._selected_preview_sound(), (qa.text("Level Up"), "level_up"))
        app.quest_service.update_player_profile.side_effect = QuestServiceError("private C:/secret")
        settings._handle_save_profile()
        app.quest_service.update_player_profile.assert_called_once_with(
            name="اسم API v2 و١٢", handle="@operator", role_title="Tactical Architect",
            email="reader12@example.test",
        )
        self.assertNotIn("secret", app.show_toast.call_args.args[0])
        self.assertEqual(settings.name_edit.text(), "اسم API v2 و١٢")

    def test_painted_strips_and_card_actions_follow_rtl(self) -> None:
        strip = _BadgeStrip([("Easy", "yellow"), ("Programming", "neutral")])
        self.addCleanup(strip.deleteLater)
        strip.resize(300, strip.heightForWidth(300))
        strip.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        ltr = strip.grab().toImage()
        strip.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl = strip.grab().toImage()
        # First badge's yellow interior moves to the right without mirroring its text.
        self.assertEqual(ltr.pixelColor(3, 3), rtl.pixelColor(296, 3))
        self.assertEqual(strip._badges[0][0], ar.label("Easy"))
        self.assertIn(ar.label("Programming"), strip.accessibleName())
        meta = _ProgressMetaRow(qa.template("percent_complete", 25), "موعدها اليوم", True)
        self.addCleanup(meta.deleteLater)
        meta.resize(180, meta.sizeHint().height())
        self.assertFalse(meta.grab().isNull())
        card = QuestCard(title="مهمة API v2", category="Reading", difficulty="Hard", xp_value=50,
                         actions=[("OPEN ->", "secondary", lambda: None, True)])
        self.addCleanup(card.deleteLater)
        self.assertTrue(card.isRightToLeft())
        self.assertEqual(card.title_label.accessibleName(), "مهمة API v2")
        self.assertEqual(card.action_buttons[0].text(), qa.text("OPEN ->"))


class TestArabicQuestRoundtrip(QtAppTestCase):
    def test_arabic_normal_draft_dates_edit_and_details_preserve_canonical_data(self) -> None:
        self.app.navigate("quest_form", mode="create", quest_type="Normal")
        form = self.app.screens["quest_form"]
        title = "قراءة API v2 — ۱۲ صفحة و٣ خطوات"
        description = "وصف عربي ١٢ وPersian ۱۲ وASCII 12\nسطر ثانٍ"
        step = "خطوة أولى ١ — API v2"
        form.title_edit.setText(title)
        form.description_edit.setPlainText(description)
        form.category_combo.setCurrentIndex(form.category_combo.findData("Reading"))
        form.difficulty_combo.setCurrentIndex(form.difficulty_combo.findData("Hard"))
        form.start_date_edit.setText("٢٠٢٦-١٢-١٠")
        form.deadline_edit.setText("۲۰۲۶-۱۲-۲۰")
        form.add_subtask_row(step)
        # Reflow must preserve both typed date digits and canonical selections.
        form.refresh(viewport_width=480)
        self.assertEqual(form.title_edit.text(), title)
        self.assertEqual(form.description_edit.toPlainText(), description)
        self.assertEqual(form.start_date_edit.text(), "٢٠٢٦-١٢-١٠")
        self.assertEqual(form.category_combo.currentData(), "Reading")
        self.assertEqual(form.difficulty_combo.currentData(), "Hard")
        self.assertEqual(form.xp_preview_label.text(), qa.template("xp", 50))
        form._handle_save()
        quest = self.quest_service.get_active_quests()[0]
        self.assertEqual((quest.title, quest.description), (title, description))
        self.assertEqual((quest.category, quest.difficulty, quest.xp_reward), ("Reading", "Hard", 50))
        self.assertEqual((quest.start_date, quest.deadline), ("2026-12-10", "2026-12-20"))
        self.assertEqual(quest.subtasks[0].title, step)
        subtask_id = quest.subtasks[0].id
        self.app.navigate("quest_form", mode="edit", quest_type="Normal", quest_id=quest.id)
        self.assertEqual(form.category_combo.currentText(), ar.label("Reading"))
        self.assertEqual(form.difficulty_combo.currentData(), "Hard")
        form._handle_save()
        self.assertEqual(self.quest_service.get_quest(quest.id).subtasks[0].id, subtask_id)
        self.app.navigate("quest_details", quest_type="Normal", quest_id=quest.id)
        details = self.app.screens["quest_details"]
        from src.ui_qt.components.quest_card import QuestTitle
        self.assertEqual(details.findChild(QuestTitle).accessibleName(), title)
        self.assertEqual(details.subtask_rows[0].title_label.text(), step)

    def test_daily_filters_sort_and_cache_use_canonical_values(self) -> None:
        daily = self.quest_service.create_daily_quest("مشْي ١٢ دقيقة", "Health", "Easy")
        self.app.navigate("quests", tab="daily")
        screen = self.app.screens["quests"]
        screen.category_combo.setCurrentIndex(screen.category_combo.findData("Health"))
        screen.difficulty_combo.setCurrentIndex(screen.difficulty_combo.findData("Easy"))
        screen.sort_combo.setCurrentIndex(screen.sort_combo.findData("XP Reward"))
        self.assertEqual(screen._selected_category(), "Health")
        self.assertEqual(screen._selected_difficulty(), "Easy")
        screen.category_combo.setItemText(screen.category_combo.currentIndex(), "الصحة — تسمية عرض بديلة")
        self.assertEqual(screen._selected_category(), "Health")
        self.assertEqual(screen.cache_key()[-4:], ("Health", "Easy", "All Statuses", "XP Reward"))
        self.assertEqual(screen.rendered_cards[0].title_label.accessibleName(), daily.title)
        screen.daily_status_combo.setCurrentIndex(screen.daily_status_combo.findData("Completed Today"))
        self.assertEqual(screen.rendered_cards, [])
        self.quest_service.complete_daily_quest(daily.id)
        screen.refresh()
        self.assertEqual(len(screen.rendered_cards), 1)
        self.app.navigate("quest_form", mode="edit", quest_type="Daily", quest_id=daily.id)
        form = self.app.screens["quest_form"]
        form.refresh(viewport_width=480)
        form._handle_save()
        self.assertEqual(self.quest_service.get_daily_quest(daily.id).title, daily.title)

    def test_settings_draft_audio_export_and_safe_errors(self) -> None:
        self.app.navigate("settings")
        settings = self.app.screens["settings"]
        settings.name_edit.setText("قارئ ١٢ و12")
        settings.email_edit.setText("reader12@example.test")
        settings.test_sound_combo.setCurrentIndex(settings.test_sound_combo.findData("level_up"))
        settings.refresh(viewport_width=480)
        self.assertEqual(settings.name_edit.text(), "قارئ ١٢ و12")
        self.assertEqual(settings.email_edit.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        self.assertEqual(settings.test_sound_combo.currentData(), "level_up")
        self.assertEqual(settings._selected_preview_sound(), (qa.text("Level Up"), "level_up"))
        settings._handle_save_profile()
        self.assertEqual(self.quest_service.get_player().name, "قارئ ١٢ و12")
        settings._handle_theme_change("dark")
        self.assertEqual(self.quest_service.get_player().theme_preference, "dark")
        target = Path(self._tmp_dir.name) / "نسخة 12.json"
        settings.export_path_provider = lambda: target
        settings._handle_export_data()
        self.assertTrue(target.exists())
        self.assertIn(qa.ltr(target.name), self.app.toast.text)
        with patch.object(self.quest_service, "update_player_profile", side_effect=QuestServiceError("private path C:/secret")):
            settings._handle_save_profile()
        self.assertNotIn("secret", self.app.toast.text)
        self.assertIn(ar.error_text(QuestServiceError("private path C:/secret")), self.app.toast.text)


if __name__ == "__main__":
    unittest.main()
