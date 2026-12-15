"""Phase 9 — End-to-End Integration, Architecture Isolation, Invalid Ops, and Recovery Tests."""

from __future__ import annotations

import ast
from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import unittest

import main as app_entry
from src.services import (
    QuestNotFoundError,
    QuestService,
    QuestValidationError,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage import JsonManager
from src.ui.app import BadQuesterApp
from src.ui.screens import QuestFormScreen

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestPhase9ArchitectureAndRecovery(unittest.TestCase):
    """Audits strict 3-layer boundaries, full lifecycle restart recovery, and error resilience."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_strict_architecture_layer_isolation(self) -> None:
        """Verify strict layer boundaries across backend, ui_shared, ui (Tk), and ui_qt (PySide6)."""

        def imported_modules(py_file: Path) -> set[str]:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            mods: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        mods.add(alias.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods.add(node.module)
            return mods

        def violates(mod: str, forbidden: str) -> bool:
            return mod == forbidden or mod.startswith(f"{forbidden}.")

        layer_rules: list[tuple[tuple[str, ...], tuple[str, ...], bool]] = [
            # (folders_under_src, forbidden_prefixes, must_exist)
            (
                ("services", "models", "storage"),
                ("tkinter", "PySide6", "shiboken6", "src.ui", "src.ui_qt", "src.ui_shared"),
                True,
            ),
            (
                ("ui_shared",),
                ("tkinter", "PySide6", "shiboken6", "src.ui", "src.ui_qt", "src.storage", "json"),
                True,
            ),
            (
                ("ui",),
                ("PySide6", "shiboken6", "src.ui_qt", "src.storage", "json"),
                True,
            ),
            (
                ("ui_qt",),
                (
                    "tkinter",
                    "src.ui",
                    "src.storage",
                    "json",
                    "PySide6.QtMultimedia",
                    "PySide6.QtMultimediaWidgets",
                ),
                False,  # Created in Phase 0b; checked automatically once present
            ),
        ]

        for folders, forbidden_prefixes, must_exist in layer_rules:
            for folder in folders:
                layer_dir = PROJECT_ROOT / "src" / folder
                if not layer_dir.exists():
                    if must_exist:
                        self.fail(f"Expected architecture layer directory missing: {layer_dir}")
                    continue
                py_files = list(layer_dir.rglob("*.py"))
                self.assertTrue(
                    py_files,
                    f"Architecture layer directory contains no Python files: {layer_dir}",
                )
                for py_file in py_files:
                    imports = imported_modules(py_file)
                    for mod in imports:
                        for prefix in forbidden_prefixes:
                            self.assertFalse(
                                violates(mod, prefix),
                                f"Architecture violation in {py_file}: "
                                f"layer 'src/{folder}' imported forbidden module {mod!r}",
                            )

    def test_startup_backup_corruption_protection_and_recovery(self) -> None:
        """Test main() first-run initialization, multi-day lifecycle, corruption protection, and recovery."""
        # 1. First run creates data.json and launches cleanly
        exit_code = app_entry.main(data_file=self.data_path, run_loop=False)
        self.assertEqual(exit_code, 0)
        self.assertTrue(self.data_path.exists())

        # 2. Populate multi-day quests, completions, and export backup
        storage = JsonManager(self.data_path)
        qs = QuestService(storage)
        qs.update_player_name("Operator Zero")

        q1 = qs.create_quest("Phase 1", "Programming", "Hard", now=datetime(2026, 12, 5, 9, 0))
        q2 = qs.create_quest("Phase 2", "Programming", "Hard", now=datetime(2026, 12, 6, 9, 0))
        q_active = qs.create_quest("Future Goal", "Education", "Medium", now=datetime(2026, 12, 7, 9, 0))
        dq = qs.create_daily_quest("Daily Review", "Reading", "Medium", now=datetime(2026, 12, 5, 8, 0))

        qs.complete_quest(q1.id, now=datetime(2026, 12, 5, 18, 0))
        qs.complete_daily_quest(dq.id, now=datetime(2026, 12, 5, 19, 0))
        qs.complete_quest(q2.id, now=datetime(2026, 12, 6, 18, 0))
        qs.complete_daily_quest(dq.id, now=datetime(2026, 12, 7, 10, 0))

        backup_path = Path(self._tmp_dir.name) / "recovery_backup.json"
        qs.export_data(backup_path)

        # 3. Corrupt data.json on disk -> main() refuses to overwrite it and reports clear error
        corrupted_payload = "<<<CORRUPTED DISK SECTOR>>>"
        self.data_path.write_text(corrupted_payload, encoding="utf-8")

        captured_errors: list[tuple[str, str]] = []
        bad_exit = app_entry.main(
            data_file=self.data_path,
            error_callback=lambda title, body: captured_errors.append((title, body)),
            run_loop=False,
        )
        self.assertEqual(bad_exit, 1)
        self.assertEqual(len(captured_errors), 1)
        self.assertIn("NOT overwritten", captured_errors[0][1])
        self.assertEqual(self.data_path.read_text(encoding="utf-8"), corrupted_payload)

        # 4. Restore from exported backup and verify full application restart preserves all progress
        shutil.copyfile(backup_path, self.data_path)
        recovered_exit = app_entry.main(data_file=self.data_path, run_loop=False)
        self.assertEqual(recovered_exit, 0)

        recovered_stats = StatisticsService(JsonManager(self.data_path)).get_statistics_summary(
            today="2026-12-07"
        )
        self.assertEqual(QuestService(JsonManager(self.data_path)).get_player().name, "Operator Zero")
        # XP: 50 + 25 + 50 + 25 = 150 -> Level 2
        self.assertEqual(recovered_stats.level_progress.total_xp, 150)
        self.assertEqual(recovered_stats.level_progress.current_level, 2)
        # Streak: Dec 5, Dec 6, Dec 7 -> 3 days
        self.assertEqual(recovered_stats.streak.current_streak, 3)
        self.assertEqual(recovered_stats.streak.longest_streak, 3)
        self.assertEqual(recovered_stats.active_normal_quests_count, 1)
        self.assertEqual(
            QuestService(JsonManager(self.data_path)).get_active_quests()[0].id,
            q_active.id,
        )

    def test_invalid_operations_and_repeated_ui_validation_resilience(self) -> None:
        """Verify invalid cross-entity operations and runtime storage errors are handled safely."""
        storage = JsonManager(self.data_path)
        qs = QuestService(storage)
        xps = XPService(storage)
        sts = StreakService(storage)
        stats = StatisticsService(storage)

        q = qs.create_quest("Normal Mission", "Personal", "Easy")
        dq = qs.create_daily_quest("Daily Mission", "Health", "Easy")

        # Cross-type & missing-ID rejections
        with self.assertRaises(QuestNotFoundError):
            qs.complete_quest(dq.id)
        with self.assertRaises(QuestNotFoundError):
            qs.complete_daily_quest(q.id)
        with self.assertRaises(QuestNotFoundError):
            qs.edit_quest("q_nonexistent", "Title", "Personal", "Easy")
        with self.assertRaises(QuestNotFoundError):
            qs.hide_history_record("qh_nonexistent")
        with self.assertRaises(QuestNotFoundError):
            qs.is_daily_quest_completed_on("dq_nonexistent")
        with self.assertRaises(QuestValidationError):
            qs.get_active_quests(category="NotACategory")
        with self.assertRaises(QuestValidationError):
            qs.get_daily_quests(difficulty="Impossible")

        # UI repeated form validation errors & runtime corruption safety
        app = BadQuesterApp(
            quest_service=qs,
            xp_service=xps,
            streak_service=sts,
            statistics_service=stats,
        )
        try:
            app.navigate("quest_form", mode="create", quest_type="Normal")
            form: QuestFormScreen = app.screens["quest_form"]  # type: ignore[assignment]

            # Multiple consecutive invalid submissions pack error banner cleanly without crashing
            form.title_var.set("")
            form._handle_save()
            form.title_var.set("    ")
            form._handle_save()
            self.assertIn("VALIDATION ERROR", form.error_label.cget("text"))  # type: ignore[union-attr]

            # Simulate mid-session file corruption: completing quest shows ERROR toast instead of crashing
            self.data_path.write_text("{broken_mid_session", encoding="utf-8")
            ok = app.complete_normal_quest_action(q.id)
            self.assertFalse(ok)
            self.assertIn("ERROR //", app._toast_label.cget("text"))
            self.assertEqual(self.data_path.read_text(encoding="utf-8"), "{broken_mid_session")
        finally:
            if app.winfo_exists():
                app.destroy()


if __name__ == "__main__":
    unittest.main()
