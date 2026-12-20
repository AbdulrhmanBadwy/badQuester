"""Static Neo-Brutalist & performance design contract checks for `src/ui_qt/`."""

from __future__ import annotations

import ast
from importlib.util import resolve_name
from pathlib import Path
import re
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UI_QT_DIR = PROJECT_ROOT / "src" / "ui_qt"

_NONZERO_RADIUS_RE = re.compile(r"border-radius\s*:\s*[1-9]")
_WIN_ID_RE = re.compile(r"\.winId\s*\(")


class TestQtDesignContract(unittest.TestCase):
    """Enforces hard Neo-Brutalist & performance invariants across all `src/ui_qt/` files."""

    def test_three_layer_import_isolation(self) -> None:
        backend = ("PySide6", "shiboken6", "tkinter", "_tkinter", "src.ui", "src.ui_qt", "src.ui_shared")
        rules = {
            "ui_qt": ("src.storage", "json", "tkinter", "_tkinter", "src.ui"),
            "ui_shared": ("src.storage", "json", "PySide6", "shiboken6", "tkinter", "_tkinter", "src.ui", "src.ui_qt"),
            "models": backend,
            "services": backend,
            "storage": backend,
        }
        for layer, forbidden in rules.items():
            files = list((PROJECT_ROOT / "src" / layer).rglob("*.py"))
            self.assertTrue(files, layer)
            for path in files:
                package = ".".join(path.parent.relative_to(PROJECT_ROOT).parts)
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
                    if isinstance(node, ast.ImportFrom):
                        module = resolve_name("." * node.level + (node.module or ""), package)
                        names = [f"{module}.{alias.name}" for alias in node.names]
                    elif isinstance(node, ast.Import):
                        names = [alias.name for alias in node.names]
                    else:
                        continue
                    for name in names:
                        for prefix in forbidden:
                            if name == prefix or name.startswith(prefix + "."):
                                self.fail(f"{path}:{node.lineno}: forbidden import {name}")

    def test_qt_only_sources_registry_and_bundle_exclusions(self) -> None:
        from src.ui_shared.screens import SCREEN_NAMES, SCREEN_REGISTRY

        self.assertFalse(list((PROJECT_ROOT / "src" / "ui").rglob("*.py")))
        self.assertEqual(len(SCREEN_NAMES), 8)
        self.assertEqual(len(set(SCREEN_NAMES)), 8)
        self.assertEqual(sum(spec.key == "timeline" for spec in SCREEN_REGISTRY), 1)
        self.assertFalse((UI_QT_DIR / "registry.py").exists())

        tree = ast.parse((PROJECT_ROOT / "badQuester.spec").read_text(encoding="utf-8"))
        excludes = next(
            ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "EXCLUDES" for target in node.targets)
        )
        self.assertTrue({"tkinter", "_tkinter", "tcl", "tk"}.issubset(excludes))

    def test_no_drop_shadow_effects_qtmultimedia_rounded_corners_or_winid(self) -> None:
        py_files = list(UI_QT_DIR.rglob("*.py"))
        self.assertTrue(py_files, "Expected Python files under src/ui_qt/")

        for py_file in py_files:
            src = py_file.read_text(encoding="utf-8")
            self.assertNotIn(
                "QGraphicsDropShadowEffect",
                src,
                f"Forbidden QGraphicsDropShadowEffect in {py_file}",
            )
            self.assertNotIn(
                "setGraphicsEffect",
                src,
                f"Forbidden setGraphicsEffect in {py_file}",
            )
            self.assertNotIn(
                "QtMultimedia",
                src,
                f"Forbidden QtMultimedia in {py_file} (must use WinMM SoundManager)",
            )
            self.assertNotIn(
                "QSoundEffect",
                src,
                f"Forbidden QSoundEffect in {py_file}",
            )
            self.assertNotIn(
                "QMediaPlayer",
                src,
                f"Forbidden QMediaPlayer in {py_file}",
            )
            self.assertIsNone(
                _NONZERO_RADIUS_RE.search(src),
                f"Forbidden non-zero border-radius in {py_file}",
            )
            self.assertIsNone(
                _WIN_ID_RE.search(src),
                f"Forbidden .winId() native HWND allocation in {py_file}",
            )


if __name__ == "__main__":
    unittest.main()
