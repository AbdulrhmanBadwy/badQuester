"""Tests for main.py --ui / BADQUESTER_UI switch, lazy imports, AUMID order, and --smoke."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import main as app_entry

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestMainUISwitch(unittest.TestCase):
    """Verify UI backend resolution precedence, lazy import isolation, and Qt smoke mode."""

    def test_resolve_ui_precedence_and_validation(self) -> None:
        self.assertEqual(app_entry.DEFAULT_UI, "qt")
        self.assertEqual(app_entry.resolve_ui(env={}), "qt")
        self.assertEqual(app_entry.resolve_ui(env={"BADQUESTER_UI": "qt"}), "qt")
        self.assertEqual(
            app_entry.resolve_ui(cli_ui="tk", env={"BADQUESTER_UI": "qt"}),
            "tk",
        )
        self.assertEqual(
            app_entry.resolve_ui(explicit="qt", cli_ui="tk", env={"BADQUESTER_UI": "tk"}),
            "qt",
        )
        with self.assertRaises(ValueError):
            app_entry.resolve_ui(explicit="gtk")

    def test_tk_path_never_imports_pyside6(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_path = Path(tmp) / "data.json"
            probe = (
                "import sys, main; "
                f"rc = main.main(data_file=r'{data_path}', run_loop=False, ui='tk'); "
                "assert rc == 0, f'Expected 0, got {rc}'; "
                "bad = [m for m in sys.modules if m == 'PySide6' or m.startswith('PySide6.') "
                "or m == 'src.ui_qt' or m.startswith('src.ui_qt.')]; "
                "assert not bad, f'Tk path imported Qt modules: {bad}'"
            )
            proc = subprocess.run(
                [sys.executable, "-c", probe],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)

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
                    "boot.QtBadQuesterApp = TracedWindow",
                    "import main",
                    f"rc = main.main(argv=['--ui', 'qt', '--smoke', '--data-file', r'{data_path}'])",
                    "assert rc == 0, f'Expected 0, got {rc}'",
                    "assert order[:2] == [('aumid', 'AbdulrhmanBadwy.badQuester'), ('qapp', None)], f'Bad order: {order}'",
                    "bad = [m for m in sys.modules if m == 'tkinter' or m.startswith('tkinter.') or m == 'src.ui' or m.startswith('src.ui.')]",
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
