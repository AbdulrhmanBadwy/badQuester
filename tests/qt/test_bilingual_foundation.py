"""Phase 2 startup, font registration and Settings persistence."""

import json
from unittest.mock import patch

from tests.qt.harness import QtAppTestCase
from src.services.quest_service import QuestServiceError


class TestBilingualFoundation(QtAppTestCase):
    language = "en"

    def test_selector_persists_codes_and_rolls_back_on_write_failure(self) -> None:
        self.app.navigate("settings")
        combo = self.app.screens["settings"].language_combo
        self.assertEqual(combo.currentData(), "en")
        self.assertEqual([combo.itemText(i) for i in range(2)], ["English", "العربية"])
        before = json.loads(self.data_path.read_bytes())
        combo.setCurrentIndex(combo.findData("ar"))
        before["settings"]["language"] = "ar"
        self.assertEqual(json.loads(self.data_path.read_bytes()), before)
        with patch.object(self.quest_service, "set_language", side_effect=QuestServiceError("write failed")):
            combo.setCurrentIndex(combo.findData("en"))
        self.assertEqual(combo.currentData(), "ar")
        self.assertEqual(json.loads(self.data_path.read_bytes()), before)

    def test_saved_language_configures_startup_before_window_creation(self) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QFont, QFontDatabase
        from src.ui_qt import bootstrap
        from src.ui_qt.localization import configure_application
        from src.ui_qt.theme.fonts import QtFonts
        from src.ui_shared import i18n
        from src.ui_shared.typography import ENGLISH_ROLES, FONT_ROLES
        from src.ui_shared.assets import resolve_asset_path
        import main

        self.addCleanup(configure_application, self.qapp, "ar")
        for code in ("en", "ar"):
            with self.subTest(code=code):
                self.quest_service.set_language(code)
                original = self.data_path.read_bytes()
                with patch.object(bootstrap, "QtBadQuesterApp", wraps=bootstrap.QtBadQuesterApp) as factory:
                    self.assertEqual(main.main(data_file=self.data_path, run_loop=False), 0)
                    factory.assert_called_once()
                self.assertEqual(self.data_path.read_bytes(), original)
                self.assertEqual(i18n.language, code)
                self.assertEqual(self.qapp.applicationName(), "badQuester" if code == "en" else "المتخاذل")
                self.assertEqual(self.qapp.layoutDirection(), Qt.LayoutDirection.LeftToRight if code == "en"
                                 else Qt.LayoutDirection.RightToLeft)
                if code == "en":
                    self.assertEqual((QtFonts.headline_family, QtFonts.body_family, QtFonts.mono_family),
                                     ("Space Grotesk", "Plus Jakarta Sans", "JetBrains Mono"))
                    self.assertFalse(hasattr(self.qapp, "_arabic_translator"))
                elif resolve_asset_path("fonts", "Palestine-Regular.otf").is_file():
                    registered = [name for fid in QtFonts._loaded_font_ids
                                  for name in QFontDatabase.applicationFontFamilies(fid)
                                  if name.strip().lower() == "palestine"]
                    self.assertIn(QtFonts.body_family, registered)
                for name, role in (ENGLISH_ROLES if code == "en" else FONT_ROLES).items():
                    font = QtFonts.get(name)
                    self.assertEqual(font.pixelSize(), role.px_size)
                    self.assertEqual(font.letterSpacingType(), QFont.SpacingType.AbsoluteSpacing)
                    self.assertEqual(font.letterSpacing(), role.letter_spacing_px)
                    self.assertEqual(font.weight(), role.weight)
                    if code == "ar":
                        self.assertFalse(font.bold())
                        self.assertEqual(font.weight(), 400)
                        self.assertEqual(font.letterSpacing(), 0.0)
