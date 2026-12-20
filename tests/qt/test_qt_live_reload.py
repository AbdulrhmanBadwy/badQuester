"""Tests for QFileSystemWatcher live reload and Adjustment 3a quest_form preservation guard."""

from __future__ import annotations

import unittest

from src.storage import JsonManager
from tests.qt.harness import QtAppTestCase, pump_until


class TestQtLiveReload(QtAppTestCase):
    """Verifies external data.json writes trigger debounced reload & protect unsaved quest_form."""

    enable_file_watcher: bool = True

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
