"""Language compatibility and catalog contracts."""

import json
from pathlib import Path
import tempfile
import unittest

from src.services.quest_service import QuestService, QuestValidationError
from src.storage.json_manager import AppData, JsonManager
from src.ui_shared import i18n


class TestLanguage(unittest.TestCase):
    def test_legacy_load_is_read_only_and_preference_preserves_other_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.json"
            for version in (1, 2):
                for code in (None, "ar", "en", "unknown", ["ar"]):
                    with self.subTest(version=version, code=code):
                        raw = AppData.create_default("Ali علي").to_dict()
                        raw["schema_version"] = version
                        if version == 1:
                            del raw["achievements"]
                        if code is None:
                            del raw["settings"]
                        else:
                            raw["settings"] = {"language": code, "auto_archive_monthly_quests": False,
                                               "other": {"keep": True}}
                        original = json.dumps(raw).encode()
                        path.write_bytes(original)
                        service = QuestService(JsonManager(path))
                        expected = "ar" if code == "ar" else "en"
                        self.assertEqual(service.get_language(), expected)
                        self.assertEqual(path.read_bytes(), original)
                        with self.assertRaises(QuestValidationError):
                            service.set_language("invalid")
                        self.assertEqual(path.read_bytes(), original)
                        new = "en" if expected == "ar" else "ar"
                        service.set_language(new)
                        saved = JsonManager(path).load()
                        self.assertEqual(saved.settings, {**raw.get("settings", {}), "language": new})
                        self.assertEqual(saved.player.name, "Ali علي")
                        self.assertEqual(json.loads(path.read_bytes())["settings"], saved.settings)

    def test_bilingual_catalog_keys_and_all_forty_medals(self) -> None:
        self.assertEqual(i18n.en.SHELL.keys(), i18n.ar.SHELL.keys())
        self.assertEqual(i18n.quests_en.TEMPLATES.keys(), i18n.quests_ar.TEMPLATES.keys())
        self.assertEqual(i18n.overview_en.TEMPLATES.keys(), i18n.overview_ar.TEMPLATES.keys())
        self.assertEqual(i18n.achievements_en.TEXT.keys(), i18n.achievements_ar.TEXT.keys())
        medals = i18n.achievements_en.ACHIEVEMENTS
        self.assertEqual(len(medals), 40)
        self.assertEqual(medals.keys(), i18n.achievements_ar.ACHIEVEMENTS.keys())
        for key, values in medals.items():
            self.assertTrue(all(values))
            self.assertNotEqual(values, i18n.achievements_ar.ACHIEVEMENTS[key])
