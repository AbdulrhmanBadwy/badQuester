"""Tests for the Qt-only launcher, lazy imports, startup order, and --smoke."""

from __future__ import annotations

import os
import inspect
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import main as app_entry

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestMainQtLauncher(unittest.TestCase):
    """Verify the Qt-only entry point, lazy import isolation, and smoke mode."""

    def test_arguments_are_qt_only(self) -> None:
        args = app_entry._parse_args(["--smoke", "--data-file", "synthetic.json"])
        self.assertTrue(args.smoke)
        self.assertEqual(args.data_file, "synthetic.json")
        self.assertFalse(hasattr(args, "ui"))
        self.assertNotIn("ui", inspect.signature(app_entry.main).parameters)
        self.assertFalse(hasattr(app_entry, "resolve_ui"))

    def test_bootstrap_controls_storage_load_smoke_and_single_instance(self) -> None:
        # Mock storage so this contract test cannot access a real save.
        storage = MagicMock()
        storage.file_path = Path("synthetic.json")
        storage.load.return_value.settings = {"language": "ar"}
        with patch.object(app_entry, "JsonManager", return_value=storage) as manager, patch(
            "src.ui_qt.bootstrap.run_qt", return_value=0
        ) as run_qt, patch.dict(os.environ, {"BADQUESTER_UI": "tk"}):
            for run_loop, smoke in ((True, False), (False, False), (True, True)):
                storage.load.reset_mock()
                # Old shortcuts must still reach Qt and honor the explicit save path.
                argv = ["--ui", "tk", "--data-file", "synthetic.json"]
                if smoke:
                    argv.append("--smoke")
                self.assertEqual(app_entry.main(argv=argv, run_loop=run_loop), 0)
                run_qt.assert_called_once()
                manager.assert_called_with(file_path="synthetic.json")
                storage.load.assert_not_called()
                kwargs = run_qt.call_args.kwargs
                self.assertEqual(kwargs["run_loop"], run_loop and not smoke)
                self.assertEqual(kwargs["single_instance"], run_loop and not smoke)
                self.assertEqual(kwargs["smoke"], smoke)
                self.assertEqual(kwargs["load_startup"](), ("ar", None))
                storage.load.assert_called_once_with()
                run_qt.reset_mock()

    def test_storage_error_is_deferred_and_formatted_for_qt(self) -> None:
        storage = MagicMock()
        storage.load.side_effect = app_entry.StorageError("synthetic corruption")
        callback = MagicMock()
        with patch.object(app_entry, "JsonManager", return_value=storage), patch(
            "src.ui_qt.bootstrap.run_qt", return_value=1
        ) as run_qt:
            self.assertEqual(app_entry.main(data_file="synthetic.json", error_callback=callback, run_loop=False), 1)
            storage.load.assert_not_called()
            kwargs = run_qt.call_args.kwargs
            self.assertIs(kwargs["error_callback"], callback)
            self.assertNotIn("synthetic corruption", kwargs["load_startup"]()[1])
            self.assertIn("save was not overwritten", kwargs["load_startup"]()[1])

    def test_qt_path_never_imports_tkinter_and_sets_aumid_before_qapplication(self) -> None:
        try:
            import PySide6  # noqa: F401
        except ImportError:
            self.skipTest("PySide6 not installed")

        with tempfile.TemporaryDirectory() as tmp:
            data_path = Path(tmp) / "data.json"
            probe = "\n".join(
                [
                    "import sys",
                    "order = []",
                    "import src.ui_qt.bootstrap as boot",
                    "orig_aumid = boot.set_app_user_model_id",
                    "orig_qapp = boot.QApplication",
                    "def traced_aumid(aumid='AbdulrhmanBadwy.badQuester'):",
                    "    order.append(('aumid', aumid))",
                    "    return orig_aumid(aumid)",
                    "class TracedQApp(orig_qapp):",
                    "    def __init__(self, *a, **kw):",
                    "        order.append(('qapp', None))",
                    "        super().__init__(*a, **kw)",
                    "boot.set_app_user_model_id = traced_aumid",
                    "boot.QApplication = TracedQApp",
                    "class TracedWindow(boot.QtBadQuesterApp):",
                    "    def __init__(self, *args, **kwargs):",
                    "        super().__init__(*args, **kwargs)",
                    "        loaded = {m.split('.')[-1] for m in sys.modules if m.startswith('src.ui_qt.screens.')}",
                    "        assert loaded == {'base', 'dashboard'}, loaded",
                    "        assert self._modal is None",
                    "        from PySide6.QtGui import QTextLayout",
                    "        from src.ui_qt.theme import QtFonts",
                    "        layout = QTextLayout('العربية', QtFonts.body_md())",
                    "        layout.beginLayout()",
                    "        layout.createLine()",
                    "        layout.endLayout()",
                    "        runs = layout.glyphRuns()",
                    "        assert runs and all(all(r.glyphIndexes()) for r in runs)",
                    "boot.QtBadQuesterApp = TracedWindow",
                    "import main",
                    f"rc = main.main(argv=['--smoke', '--data-file', r'{data_path}'])",
                    "assert rc == 0, f'Expected 0, got {rc}'",
                    "assert order[:2] == [('aumid', 'AbdulrhmanBadwy.badQuester'), ('qapp', None)], f'Bad order: {order}'",
                    "bad = [m for m in sys.modules if m == '_tkinter' or m == 'tkinter' or m.startswith('tkinter.') or m == 'src.ui' or m.startswith('src.ui.')]",
                    "assert not bad, f'Qt path imported Tk modules: {bad}'",
                ]
            )
            env = os.environ.copy()
            env["QT_QPA_PLATFORM"] = "offscreen"
            proc = subprocess.run(
                [sys.executable, "-c", probe],
                cwd=str(PROJECT_ROOT),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)


if __name__ == "__main__":
    unittest.main()
