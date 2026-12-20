"""Tests for QFileSystemWatcher live reload and Adjustment 3a quest_form preservation guard."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from src.storage import JsonManager
from tests.qt.harness import QtAppTestCase, pump_until


class TestQtLiveReload(QtAppTestCase):
    """Verifies external data.json writes trigger debounced reload & protect unsaved quest_form."""

    enable_file_watcher: bool = True

    def test_external_theme_only_preserves_pages_scroll_filters_and_draft(self) -> None:
        self.app.show()
        self.app.navigate("quests")
        quests = self.app.screens["quests"]
        quests.search_edit.setText("Review مراجعة")
        self.app.navigate("settings")
        settings = self.app.screens["settings"]
        settings.name_edit.setText("Draft سارة")
        self.qapp.processEvents()
        scroll = settings.scroll.verticalScrollBar()
        scroll.setValue(scroll.maximum())
        position = scroll.value()
        self.assertGreater(position, 0)
        external = JsonManager(self.data_path)
        with (patch.object(settings, "refresh", wraps=settings.refresh) as refresh,
              patch.object(self.app.router, "invalidate_all") as invalidate,
              patch.object(self.app.screens["dashboard"], "refresh") as dashboard):
            for mode in ("dark", "light"):
                data = external.load()
                data.player.theme_preference = mode
                external.save(data)
                before = self.data_path.read_bytes()
                self.assertTrue(pump_until(lambda: self.app.theme_manager.mode == mode, timeout_s=2))
                self.assertEqual(self.data_path.read_bytes(), before)
                self.assertEqual(scroll.value(), position)
                self.assertEqual(settings.name_edit.text(), "Draft سارة")
                self.assertEqual(quests.search_edit.text(), "Review مراجعة")
                self.assertEqual(self.app.dashboard_snapshot().player.theme_preference, mode)
            self.app.navigate("dashboard")
            dashboard.assert_not_called()
            refresh.assert_not_called()
            invalidate.assert_not_called()

    def test_combined_language_theme_and_quest_change_keeps_form(self) -> None:
        from src.services import QuestService

        self.app.navigate("quest_form")
        form = self.app.screens["quest_form"]
        form.title_edit.setText("API مراجعة")
        external = QuestService(JsonManager(self.data_path))
        quest = external.create_quest("New task", "Reading", "Easy")
        external.set_language("en")
        external.update_preferences(theme_preference="dark")
        self.app._on_external_data_changed()
        self.assertFalse(self.app.isRightToLeft())
        self.assertEqual(self.app.theme_manager.mode, "dark")
        self.assertEqual(form.title_edit.text(), "API مراجعة")
        self.assertIn(quest.id, [item.id for item in self.app.dashboard_snapshot().active])

    def test_navigation_before_debounce_applies_external_theme(self) -> None:
        external = JsonManager(self.data_path)
        data = external.load()
        data.player.theme_preference = "dark"
        external.save(data)
        self.app.navigate("settings")
        self.assertEqual(self.app.theme_manager.mode, "dark")
        self.assertEqual(self.app._last_state_token, self.quest_service.get_state_token())

    def test_external_write_refreshes_header_and_active_screen(self) -> None:
        self.app.navigate("dashboard")
        self.qapp.processEvents()

        # Simulate an external writer (e.g., future local MCP server) updating data.json
        external_storage = JsonManager(self.data_path)
        data = external_storage.load()
        data.player.name = "MCP Synced Operator"
        external_storage.save(data)

        updated = pump_until(
            lambda: self.app.chip_name_label.text() == "MCP Synced Operator",
            timeout_s=2.0,
        )
        self.assertTrue(updated, "Expected live reload to update header chip from external save")
        self.assertEqual(self.app.avatar_label.text(), "MO")

    def test_external_write_on_quest_form_preserves_unsaved_inputs_and_shows_toast(self) -> None:
        self.app.navigate("quest_form")
        self.qapp.processEvents()

        form_screen = self.app.screens["quest_form"]
        form_screen.title_edit.setText("مسودة Synthetic 42")
        form_screen.description_edit.setPlainText("تفاصيل غير محفوظة\nAPI v2")
        refresh_calls: list[int] = []
        orig_refresh = form_screen.refresh

        def tracked_refresh() -> None:
            refresh_calls.append(1)
            orig_refresh()

        form_screen.refresh = tracked_refresh  # type: ignore[method-assign]

        external_storage = JsonManager(self.data_path)
        data = external_storage.load()
        data.player.name = "External Agent"
        external_storage.save(data)

        updated = pump_until(
            lambda: self.app.chip_name_label.text() == "External Agent",
            timeout_s=2.0,
        )
        self.assertTrue(updated, "Expected shell status to refresh even while on quest_form")
        # Adjustment 3a: quest_form.refresh() MUST NOT be called, and a non-destructive toast appears
        self.assertEqual(refresh_calls, [])
        self.assertEqual(
            self.app.toast.text,
            "حُدّثت البيانات\nتغيّر ملف الحفظ خارجيًا. تعديلاتك غير المحفوظة ما زالت هنا.",
        )
        self.assertEqual(form_screen.title_edit.text(), "مسودة Synthetic 42")
        self.assertEqual(form_screen.description_edit.toPlainText(), "تفاصيل غير محفوظة\nAPI v2")


if __name__ == "__main__":
    unittest.main()
