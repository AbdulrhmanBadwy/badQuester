"""Isolated typography tests using widgets or synthetic in-memory saves only."""

from __future__ import annotations

import re
from pathlib import Path
import unittest
from unittest.mock import MagicMock, Mock, patch

from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication
from src.ui_shared.typography import FONT_ROLES, normalize_family, resolve_families

if HAS_PYSIDE6:
    from PySide6.QtCore import QCoreApplication, QEvent, QRect, QRectF, Qt
    from PySide6.QtGui import QFont, QFontDatabase, QImage, QPainter, QRawFont, QTextLayout, QTextOption
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    from src.ui_qt.components.badge import NeoBadge
    from src.ui_qt.components.bar_chart import NeoBarChart
    from src.ui_qt.components.button import NeoButton
    from src.ui_qt.components.inputs import AutoGrowPlainTextEdit, NeoLineEdit, NeoPlainTextEdit
    from src.ui_qt.components.quest_card import _BadgeStrip
    from src.ui_qt.components.tabs import _NeoTabButton
    from src.ui_qt.painting.text import draw_text, ink_bounds, text_height, text_origin
    from src.ui_qt.theme.fonts import QtFonts
    from src.ui_qt.theme.qss import (
        build_combo_input_qss, build_line_input_qss, build_qss, build_static_shell_qss,
    )


@unittest.skipUnless(HAS_PYSIDE6, "PySide6-Essentials is not installed")
class TestArabicFonts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qapp = ensure_qapplication()
        QtFonts.apply_default(cls.qapp)

    def require_palestine(self) -> None:
        if normalize_family(QtFonts.body_family) != "palestine":
            self.skipTest("Palestine is neither locally available nor installed")

    def test_normalization_preserves_exact_trailing_space(self) -> None:
        families = resolve_families(["Arial", "Palestine "])
        self.assertEqual(normalize_family(" Palestine "), "palestine")
        self.assertEqual((families.headline, families.body, families.mono), ("Palestine ",) * 3)
        self.assertEqual(resolve_families(["Noto Naskh Arabic", "Arial"]).body, "Noto Naskh Arabic")
        self.assertEqual(resolve_families([]).body, "Arial")

    def test_real_registration_and_exact_family(self) -> None:
        self.require_palestine()
        self.assertIn(QtFonts.body_family, QFontDatabase.families())
        registered = [family for fid in QtFonts._loaded_font_ids
                      for family in QFontDatabase.applicationFontFamilies(fid)]
        if registered:
            self.assertIn("Palestine ", registered)
        self.assertIn(QtFonts.body_family, QtFonts.body_md().families())
        self.assertEqual(QFontDatabase.weight(QtFonts.body_family, "Regular"), QFont.Weight.Normal)

    def test_all_roles_and_application_default_are_regular_zero_absolute_spacing(self) -> None:
        for name, role in FONT_ROLES.items():
            with self.subTest(role=name):
                font = QtFonts.get(name)
                self.assertIn(QtFonts.body_family, font.families())
                self.assertEqual(font.weight(), QFont.Weight.Normal)
                self.assertEqual(role.weight, 400)
                self.assertEqual(font.letterSpacingType(), QFont.SpacingType.AbsoluteSpacing)
                self.assertEqual(font.letterSpacing(), 0.0)
                self.assertEqual(role.letter_spacing_px, 0.0)
                self.assertEqual(font.strikeOut(), role.overstrike)
                self.assertEqual(font.pixelSize(), role.px_size)
                font.setPixelSize(99)
                self.assertEqual(QtFonts.get(name).pixelSize(), role.px_size)
        self.assertEqual(self.qapp.font(), QtFonts.body_md())
        chart = NeoBarChart([])
        self.assertEqual(chart._emphasis_font.weight(), QFont.Weight.Normal)
        chart.deleteLater()

    def test_registration_is_cached(self) -> None:
        with patch("src.ui_qt.theme.fonts.QFontDatabase") as database:
            QtFonts.init_fonts()
            QtFonts.body_md()
            database.addApplicationFont.assert_not_called()
            database.families.assert_not_called()

    def test_missing_or_rejected_local_font_uses_arabic_fallback(self) -> None:
        for present in (False, True):
            with self.subTest(local_file=present):
                class IsolatedFonts(QtFonts):
                    _arabic = None
                    _initialized = False
                    _loaded_font_ids = []
                    _role_cache = {}

                path = Mock()
                path.is_file.return_value = present
                with patch("src.ui_qt.theme.fonts.resolve_asset_path", return_value=path), \
                     patch("src.ui_qt.theme.fonts.os.environ", {}), \
                     patch("src.ui_qt.theme.fonts.QFontDatabase") as database:
                    database.addApplicationFont.return_value = -1
                    database.families.return_value = ["Arial", "Noto Sans Arabic"]
                    IsolatedFonts.set_language("ar")
                    self.assertEqual(IsolatedFonts.body_family, "Noto Sans Arabic")
                    self.assertEqual(IsolatedFonts._loaded_font_ids, [])

    def test_successful_local_registration_avoids_system_enumeration(self) -> None:
        class IsolatedFonts(QtFonts):
            _arabic = None
            _initialized = False
            _loaded_font_ids = []
            _role_cache = {}

        path = Mock()
        path.is_file.return_value = True
        with patch("src.ui_qt.theme.fonts.resolve_asset_path", return_value=path) as resolver, \
             patch("src.ui_qt.theme.fonts.QFontDatabase") as database, \
             patch.object(IsolatedFonts, "_register_palestine_companions"):
            database.addApplicationFont.return_value = 42
            database.applicationFontFamilies.return_value = ["Palestine "]
            IsolatedFonts.set_language("ar")
            resolver.assert_called_once_with("fonts", "Palestine-Regular.otf")
            database.families.assert_not_called()
            self.assertEqual(IsolatedFonts.body_family, "Palestine ")
            self.assertEqual(IsolatedFonts._loaded_font_ids, [42])

    def test_installed_face_registers_when_local_asset_is_missing(self) -> None:
        class IsolatedFonts(QtFonts):
            _arabic = None
            _initialized = False
            _loaded_font_ids = []
            _role_cache = {}

        local = Mock()
        local.is_file.return_value = False
        installed_root = MagicMock()
        installed = installed_root.__truediv__.return_value
        installed.is_file.return_value = True
        with patch("src.ui_qt.theme.fonts.resolve_asset_path", return_value=local), \
             patch("src.ui_qt.theme.fonts.Path", return_value=installed_root), \
             patch("src.ui_qt.theme.fonts.os.environ", {"LOCALAPPDATA": "synthetic-user-fonts"}), \
             patch("src.ui_qt.theme.fonts.QFontDatabase") as database, \
             patch.object(IsolatedFonts, "_register_palestine_companions"):
            database.addApplicationFont.return_value = 43
            database.applicationFontFamilies.return_value = ["Palestine "]
            IsolatedFonts.set_language("ar")
            database.addApplicationFont.assert_called_once_with(str(installed))
            database.families.assert_not_called()
            self.assertEqual(IsolatedFonts.body_family, "Palestine ")

    def test_qss_and_subtemplates_use_regular_zero_tracking(self) -> None:
        for build in (build_qss, build_static_shell_qss, build_line_input_qss, build_combo_input_qss):
            with self.subTest(builder=build.__name__):
                qss = build()
                self.assertIn('font-family: "' + QtFonts.qss_families() + '"', qss)
                self.assertIn("letter-spacing: 0px;", qss)
                self.assertTrue(all(weight == "400" for weight in re.findall(r"font-weight:\s*(\d+)", qss)))
                self.assertTrue(all(value.strip() == "0px" for value in re.findall(r"letter-spacing:\s*([^;]+)", qss)))

    def test_arabic_letters_join_as_initial_medial_final(self) -> None:
        self.require_palestine()
        layout = QTextLayout("ببب", QtFonts.body_md())
        layout.beginLayout()
        layout.createLine().setLineWidth(200)
        layout.endLayout()
        glyphs = [glyph for run in layout.glyphRuns() for glyph in run.glyphIndexes()]
        self.assertEqual(len(glyphs), 3)
        self.assertNotIn(0, glyphs)
        self.assertEqual(len(set(glyphs)), 3)
        self.assertTrue(all(normalize_family(run.rawFont().familyName()) == "palestine"
                            for run in layout.glyphRuns()))

    def assert_visible_runs(self, text, font, expected_family=None):
        layout = QTextLayout(text, font)
        layout.beginLayout()
        layout.createLine().setLineWidth(1200)
        layout.endLayout()
        runs = layout.glyphRuns()
        self.assertTrue(runs, text)
        for run in runs:
            raw = run.rawFont()
            if expected_family:
                self.assertEqual(normalize_family(raw.familyName()), expected_family, text)
            self.assertTrue(run.glyphIndexes(), text)
            for glyph in run.glyphIndexes():
                self.assertNotEqual(glyph, 0, text)
                self.assertFalse(raw.pathForGlyph(glyph).isEmpty(), (text, raw.familyName(), glyph))
        if text == "ببب":
            glyphs = [g for run in runs for g in run.glyphIndexes()]
            self.assertEqual(len(glyphs), 3)
            self.assertEqual(len(set(glyphs)), 3, "Arabic must have initial, medial and final forms")
        return runs

    def test_missing_verdana_only_allows_verified_latin_only_primary(self) -> None:
        self.require_palestine()

        class IsolatedFonts(QtFonts):
            _arabic = None
            _loaded_font_ids = []
            _latin_family = None
            _symbol_family = None

        original = Path.is_file
        with patch.object(Path, "is_file", lambda path: path.name != "verdana.ttf" and original(path)):
            IsolatedFonts._register_palestine_companions()
        if IsolatedFonts._latin_family:
            font = QFont()
            font.setFamily(IsolatedFonts._latin_family)
            self.assertTrue(QtFonts._is_latin_only(QRawFont.fromFont(font)))
        self.assertNotEqual(IsolatedFonts._latin_family, "Arial")
        font = QFont()
        font.setFamilies(IsolatedFonts.families_for_group())
        self.assert_visible_runs("ببب", font, "palestine")
        self.assert_visible_runs("٠١٢٣٤٥٦٧٨٩", font, "palestine")
        if IsolatedFonts._latin_family:
            self.assert_visible_runs("API/sara_dev@example.invalid", font)

    def test_banner_text_uses_same_visible_fallback_and_pure_arabic(self) -> None:
        from scripts import generate_installer_assets as assets

        self.require_palestine()
        assets._ensure_qt_and_fonts()
        font = assets._make_pixel_font(QtFonts.body_family, 24)
        self.assert_visible_runs("API/sara_dev@example.invalid", font)
        self.assert_visible_runs("+←→()", font)
        self.assert_visible_runs("المتخاذل", font, "palestine")

    def test_actual_glyph_runs_have_visible_latin_arabic_digits_and_symbols(self) -> None:
        self.require_palestine()
        for name in FONT_ROLES:
            font = QtFonts.get(name)
            with self.subTest(role=name):
                self.assert_visible_runs("API/sara_dev@example.invalid", font)
                self.assert_visible_runs("٠١٢٣٤٥٦٧٨٩", font, "palestine")
                self.assert_visible_runs("ببب", font, "palestine")
                self.assert_visible_runs("المتخاذل", font, "palestine")
                self.assert_visible_runs("+←→()", font)
        self.assert_visible_runs("API/sara_dev@example.invalid", self.qapp.font())

    def test_styled_widgets_use_actual_fallback_runs(self) -> None:
        self.require_palestine()
        parent = QWidget()
        parent.setStyleSheet(build_static_shell_qss())
        widgets = [QLabel("", parent), NeoLineEdit(parent=parent), NeoPlainTextEdit(parent=parent),
                   NeoButton("API", parent)]
        for widget in widgets:
            widget.ensurePolished()
            for text, family in (("API/sara_dev@example.invalid", None), ("+←→()", None),
                                 ("ببب", "palestine"), ("المتخاذل", "palestine"),
                                 ("٠١٢٣٤٥٦٧٨٩", "palestine")):
                with self.subTest(widget=type(widget).__name__, text=text):
                    self.assert_visible_runs(text, widget.font(), family)
        parent.deleteLater()

    def test_rtl_header_eyebrow_is_above_right_edge_of_title(self) -> None:
        from src.ui_qt.components.page_header import NeoPageHeader

        parent = QWidget()
        parent.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        header = NeoPageHeader("إعدادات النظام", "ملفك", "وإعداداتك", parent,
                               cta_text="حفظ")
        for width in (420, 960):
            header.resize(width, header.sizeHint().height())
            parent.show()
            header.show()
            self.qapp.processEvents()
            eyebrow = header.eyebrow_widget.geometry()
            title = header.headline_widget.geometry()
            self.assertLess(eyebrow.bottom(), title.top())
            self.assertLessEqual(abs(eyebrow.right() - title.right()), 1)
        parent.close()
        parent.deleteLater()

    def test_plain_editor_paragraphs_follow_content_direction(self) -> None:
        for editor_type in (NeoPlainTextEdit, AutoGrowPlainTextEdit):
            editor = editor_type("العربية متصلة\n2026-11-29\nsara_dev@example.invalid")
            editor.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            editor.resize(600, 200)
            editor.show()
            self.qapp.processEvents()
            block = editor.document().firstBlock()
            for rtl in (True, False, False):
                line = block.layout().lineAt(0)
                rect = line.naturalTextRect()
                if rtl:
                    self.assertGreater(rect.left(), 200)
                    self.assertGreater(line.cursorToX(0)[0], line.cursorToX(len(block.text()))[0])
                else:
                    self.assertLess(line.cursorToX(0)[0], line.cursorToX(len(block.text()))[0])
                block = block.next()
            editor.close()
            editor.deleteLater()

    def test_diacritic_ink_is_centered_and_not_clipped(self) -> None:
        self.require_palestine()
        text = "بِسْمِ اللَّهِ مُحَمَّدٌ"
        for name in FONT_ROLES:
            with self.subTest(role=name):
                font = QtFonts.get(name)
                area = QRect(10, 10, 380, text_height(font, text) + 6)
                origin = text_origin(font, area, Qt.AlignmentFlag.AlignCenter, text)
                ink = ink_bounds(font, text).translated(origin)
                self.assertTrue(QRectF(area).contains(ink))
                self.assertAlmostEqual(ink.center().y(), QRectF(area).center().y())
                images = []
                for clipped in (False, True):
                    image = QImage(400, area.height() + 20, QImage.Format.Format_ARGB32_Premultiplied)
                    image.fill(Qt.GlobalColor.transparent)
                    with QPainter(image) as painter:
                        painter.setFont(font)
                        painter.setPen(Qt.GlobalColor.black)
                        if clipped:
                            draw_text(painter, area, Qt.AlignmentFlag.AlignCenter, text)
                        else:
                            painter.drawText(origin, text)
                    images.append(image)
                self.assertEqual(images[0], images[1], "The available text area clipped ink")
                self.assertTrue(any(images[0].pixelColor(x, y).alpha()
                                    for y in range(images[0].height()) for x in range(400)))

    def test_mixed_fallback_runs_are_never_horizontally_clipped(self) -> None:
        self.require_palestine()
        font = QtFonts.mono_sm()
        for sample in ("منجز · +١٠ نقطة خبرة", "المهام النشطة (٢)", "مكتمل ٦٧٪"):
            with self.subTest(sample=sample):
                badge = NeoBadge(sample)
                area = QRect(12, 8, badge.sizeHint().width() - 16, text_height(font, sample) + 4)
                images = []
                for alignment in (Qt.AlignmentFlag.AlignCenter, Qt.AlignmentFlag.AlignRight):
                    pair = []
                    for clipped in (False, True):
                        image = QImage(area.right() + 40, area.bottom() + 16,
                                       QImage.Format.Format_ARGB32_Premultiplied)
                        image.fill(Qt.GlobalColor.transparent)
                        with QPainter(image) as painter:
                            painter.setFont(font)
                            painter.setPen(Qt.GlobalColor.black)
                            if clipped:
                                draw_text(painter, area, alignment, sample)
                            else:
                                painter.drawText(text_origin(font, area, alignment, sample), sample)
                        pair.append(image)
                    images.append(pair)
                for unclipped, clipped_img in images:
                    self.assertEqual(unclipped, clipped_img, f"Clipped mixed-font run: {sample}")
                badge.deleteLater()

    def test_controls_reserve_marked_ink_without_oversizing(self) -> None:
        text = "بِسْمِ اللَّهِ"
        widgets = [NeoBadge(text), NeoButton(text), _NeoTabButton("test", text, first=True)]
        for widget in widgets:
            with self.subTest(widget=type(widget).__name__):
                hint = widget.sizeHint()
                self.assertGreaterEqual(hint.height() - 4, ink_bounds(widget.font(), text).height())
                self.assertLess(hint.height(), 60)
                widget.resize(hint)
                self.assertFalse(widget.grab().isNull())
                widget.deleteLater()
        strip = _BadgeStrip([(text, "yellow")] * 3)
        self.assertGreater(strip.heightForWidth(strip.minimumSizeHint().width()), strip.sizeHint().height())
        strip.deleteLater()

    def test_arabic_wrapping_in_labels_and_editors(self) -> None:
        self.require_palestine()
        text = "بِسْمِ اللَّهِ العربية متصلة " * 12
        label = QLabel(text)
        label.setFont(QtFonts.body_md())
        label.setWordWrap(True)
        self.assertGreater(label.heightForWidth(140), label.heightForWidth(420))
        for editor_type in (NeoPlainTextEdit, AutoGrowPlainTextEdit):
            editor = editor_type(text)
            editor.resize(160, 100)
            editor.show()
            self.qapp.processEvents()
            self.assertEqual(editor.wordWrapMode(), QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            block = editor.document().firstBlock()
            self.assertGreater(block.layout().lineCount(), 1)
            self.assertEqual(editor.toPlainText(), text)
            editor.close()
            editor.deleteLater()
        line = NeoLineEdit("بِسْمِ اللَّهِ")
        self.assertGreaterEqual(line.textMargins().top(), 2)
        line.deleteLater()
        label.deleteLater()

    def test_autogrow_measures_actual_layout_at_scaled_sizes_and_widths(self) -> None:
        for px in (14, 18, 21):
            for width in (320, 640, 320):
                for count in (1, 2, 5, 10):
                    with self.subTest(px=px, width=width, lines=count):
                        text = "\n".join("Study gypqj بِسْمِ اللَّهِ" for _ in range(count))
                        editor = AutoGrowPlainTextEdit(text, max_lines=30)
                        editor.setStyleSheet(editor.styleSheet().replace("font-size: 14px", f"font-size: {px}px"))
                        editor.setFixedWidth(width)
                        editor.show()
                        self.qapp.processEvents()
                        self.assertEqual(editor.font().pixelSize(), px)
                        last = editor.document().lastBlock()
                        bottom = editor.blockBoundingGeometry(last).translated(editor.contentOffset()).bottom()
                        self.assertGreaterEqual(editor.viewport().height() + 0.5, bottom)
                        editor.close()
                        editor.deleteLater()
        editor = AutoGrowPlainTextEdit("Study the code gypqj " * 8, max_lines=30)
        editor.show()
        heights = []
        for width in (320, 640, 320):
            editor.setFixedWidth(width)
            self.qapp.processEvents()
            bottom = editor.blockBoundingGeometry(editor.document().lastBlock()).translated(editor.contentOffset()).bottom()
            self.assertGreaterEqual(editor.viewport().height() + 0.5, bottom)
            heights.append(editor.height())
        self.assertGreater(heights[0], heights[1])
        self.assertEqual(heights[0], heights[2])
        editor.close()
        editor.deleteLater()

    def test_achievement_captions_keep_full_wrapped_height(self) -> None:
        from src.models.achievement import ACHIEVEMENT_CATALOG, TRACK_NAMES
        from src.services.achievement_service import AchievementStatus, AchievementTrackStatus
        from src.ui_qt.components.achievement_cards import TrackCard, TrackDialog

        original_qss = self.qapp.styleSheet()
        self.addCleanup(self.qapp.setStyleSheet, original_qss)
        self.qapp.setStyleSheet(build_static_shell_qss())
        parent = QWidget()
        parent_layout = QVBoxLayout(parent)
        parent_layout.addStretch(1)
        parent.resize(820, 600)
        parent.show()
        for metric in TRACK_NAMES:
            ranks = tuple(AchievementStatus(d, False, None, 0, 0, d.target_value, 0.0)
                          for d in ACHIEVEMENT_CATALOG if d.metric_key == metric)
            current = 4 if metric == "total_completions" else 1 if metric == "level" else 0
            track = AchievementTrackStatus(metric, ranks, current, current, None)
            for featured in ("", "NEXT ACHIEVEMENT"):
                card = TrackCard(track, lambda: None, {}, parent=parent, featured=featured,
                                 action="VIEW TRACK" if featured else "DETAILS")
                parent_layout.insertWidget(0, card)
                for width in (240, 320, 420, 240):
                    card.setFixedWidth(width)
                    card.show()
                    self.qapp.processEvents()
                    # Exercise the enclosing stack's height-for-width allocation,
                    # not adjustSize(), which hides too-small layout requests.
                    minimum = card.minimumSizeHint().height()
                    self.assertGreaterEqual(card.heightForWidth(width), minimum, (metric, width, featured))
                    self.assertGreaterEqual(card.height(), minimum, (metric, width, featured))
                    self.assertGreaterEqual(card.height(), card.heightForWidth(width), (metric, width, featured))
                    for label in card.findChildren(QLabel):
                        self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()),
                                                (metric, width, label.text()))
                parent_layout.removeWidget(card)
                card.close()
                card.deleteLater()
            dialog = TrackDialog(parent, track)
            dialog.open()
            self.qapp.processEvents()
            for label in dialog.findChildren(QLabel):
                self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()), label.text())
            dialog.reject()
        parent.close()
        parent.deleteLater()

    def test_exact_dark_palette_achievement_scenario_with_in_memory_save(self) -> None:
        from copy import deepcopy
        from src.services import AchievementService, QuestService, StatisticsService, StreakService, XPService
        from src.storage.json_manager import AppData, JsonManager
        from src.ui_qt.app import QtBadQuesterApp
        from tests.qt.test_qt_achievements import TestQtAchievementsScreen

        class MemorySave:
            """Only the service load/save/revision interface; never opens a file."""

            def __init__(self):
                self.data = AppData.create_default()
                self.revision = 0

            def load(self):
                return deepcopy(self.data)

            def save(self, data):
                self.data = JsonManager.validate_dict(data.to_dict())
                self.revision += 1

            def get_state_token(self):
                return self.revision, 0, 0

        case = TestQtAchievementsScreen("test_dark_palette_compact_tracks_detail_and_notification")

        def set_up_memory():
            case.qapp = self.qapp
            case.storage = MemorySave()
            case.quest_service = QuestService(case.storage)
            case.xp_service = XPService(case.storage)
            case.streak_service = StreakService(case.storage)
            case.stats_service = StatisticsService(case.storage)
            case.achievement_service = AchievementService(case.storage)
            case.app = QtBadQuesterApp(
                quest_service=case.quest_service, xp_service=case.xp_service,
                streak_service=case.streak_service, statistics_service=case.stats_service,
                achievement_service=case.achievement_service, enable_file_watcher=False,
            )
            self.qapp.processEvents()

        case.setUp = set_up_memory
        result = unittest.TestResult()
        case.run(result)  # Run the unchanged, exact reviewed test and its teardown.
        self.assertFalse(result.skipped)
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)

    def test_deferred_delete_never_accesses_destroyed_track_card(self) -> None:
        from src.models.achievement import ACHIEVEMENT_CATALOG
        from src.services.achievement_service import AchievementStatus, AchievementTrackStatus
        from src.ui_qt.components.achievement_cards import TrackCard
        from shiboken6 import isValid

        ranks = tuple(AchievementStatus(d, False, None, 0, 0, d.target_value, 0.0)
                      for d in ACHIEVEMENT_CATALOG if d.metric_key == "total_completions")
        parent = QWidget()
        card = TrackCard(AchievementTrackStatus("total_completions", ranks, 4, 4, None),
                         lambda: None, {}, parent=parent)
        card.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertFalse(isValid(card))
        parent.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def test_caption_minimum_adapts_to_header_width_without_clipping(self) -> None:
        from src.ui_qt.components.achievement_cards import caption

        label = caption("TACTICAL BREAKDOWN · Complete subtasks to earn the next medal", QtFonts.headline_md())
        label.show()
        heights = []
        for width in (120, 420, 120):
            label.resize(width, 1)  # Simulate a compact row allocating too little height.
            self.qapp.processEvents()
            self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
            self.assertGreaterEqual(label.minimumHeight(), label.heightForWidth(label.width()))
            heights.append(label.minimumHeight())
        self.assertGreater(heights[0], heights[1])
        self.assertEqual(heights[0], heights[2])
        label.close()
        label.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


if __name__ == "__main__":
    unittest.main()
