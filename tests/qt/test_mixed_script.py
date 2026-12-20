"""Mixed-script editing and shaped font regression checks."""
from tests.qt.harness import QtAppTestCase
from PySide6.QtGui import QTextLayout, QFont
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from src.ui_qt.components.inputs import NeoLineEdit, NeoPlainTextEdit
from src.ui_qt.theme.fonts import QtFonts


class TestMixedScript(QtAppTestCase):
    def test_paragraph_direction(self) -> None:
        from src.ui_shared.formatting import paragraph_direction
        self.assertEqual(paragraph_direction("123 · مُراجعة API", False), "rtl")
        self.assertEqual(paragraph_direction("2026 API مراجعة", True), "ltr")
        self.assertEqual(paragraph_direction("123", True), "rtl")

    def test_user_fonts_and_native_editing(self) -> None:
        text = r"Review مُرَاجَعَةُ API v2 C:\Projects\main.py 2026-12-20"
        for language in ("en", "ar"):
            self.app.apply_language(language)
            for role in ("headline_sm", "label_md", "mono_sm", "body_md"):
                font = QtFonts.content(role)
                self.assertEqual(font.letterSpacingType(), QFont.SpacingType.AbsoluteSpacing)
                self.assertEqual(font.letterSpacing(), 0)
                layout = QTextLayout(text, font)
                layout.beginLayout()
                layout.createLine().setLineWidth(1500)
                layout.endLayout()
                runs = layout.glyphRuns(7, len("مُرَاجَعَةُ"))
                self.assertTrue(runs)
                for run in runs:
                    self.assertEqual(run.rawFont().familyName().strip(), "Palestine")
                    self.assertNotIn(0, run.glyphIndexes())
            line = NeoLineEdit(text)
            memo = NeoPlainTextEdit(text)
            for editor in (line, memo):
                editor.ensurePolished()
                self.assertEqual(editor.font().letterSpacing(), 0)
                editor.selectAll()
                self.assertEqual(editor.selectedText() if editor is line else editor.textCursor().selectedText(), text)
                QTest.keyClick(editor, Qt.Key.Key_Backspace)
                editor.undo()
                self.assertEqual(editor.text() if editor is line else editor.toPlainText(), text)
                editor.deleteLater()
