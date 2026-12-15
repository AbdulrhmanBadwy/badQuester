"""Static Neo-Brutalist & performance design contract checks for `src/ui_qt/`."""

from __future__ import annotations

from pathlib import Path
import re
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UI_QT_DIR = PROJECT_ROOT / "src" / "ui_qt"

_NONZERO_RADIUS_RE = re.compile(r"border-radius\s*:\s*[1-9]")
_WIN_ID_RE = re.compile(r"\.winId\s*\(")


class TestQtDesignContract(unittest.TestCase):
    """Enforces hard Neo-Brutalist & performance invariants across all `src/ui_qt/` files."""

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
