"""Mixed-script editing and shaped font regression checks."""
from tests.qt.harness import QtAppTestCase
from PySide6.QtGui import QFont, QFontDatabase, QTextLayout
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from src.ui_qt.components.inputs import NeoLineEdit, NeoPlainTextEdit
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.typography import resolve_families


class TestMixedScript(QtAppTestCase):
    def test_paragraph_direction(self) -> None:
        from src.ui_shared.formatting import paragraph_direction
        self.assertEqual(paragraph_direction("123 · مُراجعة API", False), "rtl")
        self.assertEqual(paragraph_direction("2026 API مراجعة", True), "ltr")
        self.assertEqual(paragraph_direction("123", True), "rtl")

    def test_user_fonts_and_native_editing(self) -> None:
        # Resolve independently of the active UI language. Palestine takes priority
        # when registered, including Qt's spelling with a trailing space.
        expected_family = resolve_families(QFontDatabase.families()).body.strip()
        arabic = "مُرَاجَعَةُ ببب"
        text = rf"Review {arabic} API v2 C:\Projects\main.py 2026-12-20"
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
                for word in arabic.split():
                    with self.subTest(language=language, role=role, word=word):
                        runs = layout.glyphRuns(text.index(word), len(word))
                        self.assertTrue(runs)
                        for run in runs:
                            self.assertEqual(run.rawFont().familyName().strip(), expected_family)
                            self.assertTrue(run.glyphIndexes())
                            self.assertNotIn(0, run.glyphIndexes())
                        if word == "ببب":
                            glyphs = [g for run in runs for g in run.glyphIndexes()]
                            # Arial can share a glyph between initial and medial forms.
                            isolated = runs[0].rawFont().glyphIndexesForString(word)
                            self.assertEqual(len(glyphs), len(word))
                            self.assertNotEqual(glyphs, list(isolated), "Arabic letters did not join")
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
