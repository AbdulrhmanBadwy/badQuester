"""Native appearance/geometry audit. Run python -m scripts.audit_matrix on Windows."""
from collections import Counter
import os
import unittest

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QLineEdit, QPlainTextEdit, QComboBox

from src.ui_shared.palette import ThemePalette
from tests.qt import test_arabic_matrix as matrix
from tests.test_palette import luminance


def ratio(a: str, b: str) -> float:
    low, high = sorted((luminance(a), luminance(b)))
    return (high + .05) / (low + .05)


class NativeMatrix(matrix.TestArabicMatrix):
    pages = 0
    samples = 0
    minimum = 99.0
    violations = Counter()

    def setUp(self) -> None:
        # Keep the primary mixed title intact and add a long unbroken second title.
        from unittest.mock import patch
        original = matrix.Quest.create

        def create(title: str, *args: object, **kwargs: object) -> matrix.Quest:
            if title.endswith("Sprint 1"):
                title = "تَجْرِبَة " + "W" * 115 + " API v2"
            return original(title, *args, **kwargs)

        with patch.object(matrix.Quest, "create", side_effect=create):
            super().setUp()
        self.window.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.window.show()
        print("platform", self.qapp.platformName(), "scheme", self.qapp.styleHints().colorScheme(),
              "DPR", self.window.devicePixelRatioF(), flush=True)

    def audit_label(self, widget: QLabel, root: object, image: object) -> None:
        if not widget.text() or not widget.isVisible() or widget.width() < 4:
            return
        origin = widget.mapTo(root, QPoint())
        scale = image.devicePixelRatio()
        points = [QPoint(round((origin.x()+widget.width()*i/10)*scale),
                         round((origin.y()+widget.height()*j/10)*scale))
                  for i in range(1, 10) for j in (1, 3, 6, 9)]
        pixels = Counter(image.pixelColor(p).name() for p in points if image.rect().contains(p))
        if not pixels:
            return
        bg = pixels.most_common(1)[0][0]
        fg = widget.palette().windowText().color().name()
        font = widget.font()
        large = font.pixelSize() >= (19 if font.bold() else 24)
        score = ratio(fg, bg)
        cls = type(self)
        cls.minimum = min(cls.minimum, score)
        cls.samples += 1
        if score < (3 if large else 4.5):
            cls.violations[(self.window.current_screen_name, fg, bg, widget.text()[:18])] += 1

    def assert_page_geometry(self, name: str, width: int, height: int) -> None:
        super().assert_page_geometry(name, width, height)
        colors = ThemePalette.colors()
        page = self.window.screens[name]
        self.assertEqual(page.scroll.viewport().grab().toImage().pixelColor(2, 2), QColor(colors.main))
        for root in (page.scroll.content, self.window.header, self.window.sidebar):
            image = root.grab().toImage()
            for widget in root.findChildren(QLabel):
                self.audit_label(widget, root, image)
        for widget in page.findChildren(matrix.QWidget):
            if isinstance(widget, (QLineEdit, QPlainTextEdit, QComboBox)) and widget.isVisible():
                p = widget.palette()
                self.assertGreaterEqual(ratio(p.text().color().name(), p.base().color().name()), 4.5)
                self.assertGreaterEqual(ratio(p.highlightedText().color().name(), p.highlight().color().name()), 4.5)
        type(self).pages += 1


if __name__ == "__main__":
    app = matrix.ensure_qapplication()
    scheme = os.environ.get("BQ_SCHEME")
    if scheme:
        app.styleHints().setColorScheme(getattr(Qt.ColorScheme, scheme))
        app.processEvents()
    from tests.qt.test_mixed_script import TestMixedScript
    from tests.qt.test_qt_quest_details import TestQtQuestDetailsScreen

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativeMatrix)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestMixedScript))
    suite.addTest(TestQtQuestDetailsScreen("test_compact_english_timeline_dates_fit"))
    result = unittest.TextTestRunner().run(suite)
    print("Pages", NativeMatrix.pages, "samples", NativeMatrix.samples, "minimum", NativeMatrix.minimum)
    print("Review", ascii(NativeMatrix.violations.most_common(30)))
    raise SystemExit(int(not result.wasSuccessful() or bool(NativeMatrix.violations)))
