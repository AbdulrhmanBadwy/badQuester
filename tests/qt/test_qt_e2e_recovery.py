"""Phase 9 Qt port: E2E startup, corruption safety, backup recovery, and UI validation resilience."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import unittest

import main as app_entry
from src.services import (
    QuestNotFoundError,
    QuestService,
    QuestValidationError,
    StatisticsService,
)
from src.storage import JsonManager
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase

if HAS_PYSIDE6:
    from src.ui_qt.components import NeoButton
    from src.ui_qt.screens import QuestFormScreen


class TestQtE2EAndRecovery(QtAppTestCase):
    """Port of Phase 9 E2E resilience & recovery checks against the default PySide6 UI."""

    def test_invalid_operations_and_repeated_ui_validation_resilience(self) -> None:
        """Cross-entity rejections, repeated UI invalid submissions, and mid-session corruption safety."""
        q = self.quest_service.create_quest("Normal Mission", "Personal", "Easy")
        dq = self.quest_service.create_daily_quest("Daily Mission", "Health", "Easy")

        # Cross-type & missing-ID service rejections
        with self.assertRaises(QuestNotFoundError):
            self.quest_service.complete_quest(dq.id)
        with self.assertRaises(QuestNotFoundError):
            self.quest_service.complete_daily_quest(q.id)
        with self.assertRaises(QuestNotFoundError):
            self.quest_service.edit_quest("q_nonexistent", "Title", "Personal", "Easy")
        with self.assertRaises(QuestNotFoundError):
            self.quest_service.hide_history_record("qh_nonexistent")
        with self.assertRaises(QuestNotFoundError):
            self.quest_service.is_daily_quest_completed_on("dq_nonexistent")
        with self.assertRaises(QuestValidationError):
            self.quest_service.get_active_quests(category="NotACategory")
        with self.assertRaises(QuestValidationError):
            self.quest_service.get_daily_quests(difficulty="Impossible")

        # Navigate to Create Quest form and submit invalid inputs repeatedly via real button clicks
        self.app.navigate("quest_form", mode="create", quest_type="Normal")
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        self.assertIsNotNone(form.title_edit)
        self.assertIsNotNone(form.error_label)

        save_btn = next(
            b
            for b in form.findChildren(NeoButton)
            if "CREATE" in b.text().upper() or "SAVE" in b.text().upper()
        )

        form.title_edit.setText("")  # type: ignore[union-attr]
        save_btn.click()
        self.qapp.processEvents()
        self.assertIn("VALIDATION ERROR", form.error_label.text())  # type: ignore[union-attr]

        form.title_edit.setText("    ")  # type: ignore[union-attr]
        save_btn.click()
        self.qapp.processEvents()
        self.assertIn("VALIDATION ERROR", form.error_label.text())  # type: ignore[union-attr]

        # Simulate mid-session disk corruption: completing a quest shows ERROR toast & preserves bytes
        corrupted = "{broken_mid_session"
        self.data_path.write_text(corrupted, encoding="utf-8")
        ok = self.app.complete_normal_quest_action(q.id)
        self.qapp.processEvents()
        self.assertFalse(ok)
        self.assertIn("ERROR //", self.app.toast.text)
        self.assertEqual(self.data_path.read_text(encoding="utf-8"), corrupted)

    def test_default_main_uses_qt_and_recovers_from_corruption_via_backup(self) -> None:
        """Default main() (no --ui flag) launches Qt, guards corrupted saves, and restores backups."""
        self.assertEqual(app_entry.DEFAULT_UI, "qt")
        fresh_path = Path(self._tmp_dir.name) / "default_qt_data.json"

        # 1. First run creates data.json via default Qt path
        rc = app_entry.main(data_file=fresh_path, run_loop=False)
        self.assertEqual(rc, 0)
        self.assertTrue(fresh_path.exists())

        # 2. Populate progress & export backup
        storage = JsonManager(fresh_path)
        qs = QuestService(storage)
        qs.update_player_name("Qt Operator")
        q1 = qs.create_quest("Cutover Mission 1", "Programming", "Hard", now=datetime(2026, 12, 5, 9, 0))
        q2 = qs.create_quest("Cutover Mission 2", "Programming", "Hard", now=datetime(2026, 12, 6, 9, 0))
        dq = qs.create_daily_quest("Daily Check", "Reading", "Medium", now=datetime(2026, 12, 5, 8, 0))
        qs.complete_quest(q1.id, now=datetime(2026, 12, 5, 18, 0))
        qs.complete_daily_quest(dq.id, now=datetime(2026, 12, 5, 19, 0))
        qs.complete_quest(q2.id, now=datetime(2026, 12, 6, 18, 0))
        qs.complete_daily_quest(dq.id, now=datetime(2026, 12, 7, 10, 0))

        backup_path = Path(self._tmp_dir.name) / "qt_recovery_backup.json"
        qs.export_data(backup_path)

        # 3. Corrupt file -> default main() refuses to overwrite & invokes error_callback
        bad_payload = "<<<CORRUPTED_QT_SECTOR>>>"
        fresh_path.write_text(bad_payload, encoding="utf-8")
        errors: list[tuple[str, str]] = []
        bad_rc = app_entry.main(
            data_file=fresh_path,
            error_callback=lambda t, b: errors.append((t, b)),
            run_loop=False,
        )
        self.assertEqual(bad_rc, 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("NOT overwritten", errors[0][1])
        self.assertEqual(fresh_path.read_text(encoding="utf-8"), bad_payload)

        # 4. Restore backup -> default main() boots cleanly & preserves all progress
        shutil.copyfile(backup_path, fresh_path)
        self.assertEqual(app_entry.main(data_file=fresh_path, run_loop=False), 0)

        recovered = StatisticsService(JsonManager(fresh_path)).get_statistics_summary(today="2026-12-07")
        self.assertEqual(QuestService(JsonManager(fresh_path)).get_player().name, "Qt Operator")
        self.assertEqual(recovered.level_progress.total_xp, 150)
        self.assertEqual(recovered.level_progress.current_level, 2)
        self.assertEqual(recovered.streak.current_streak, 3)


if __name__ == "__main__":
    unittest.main()
