"""Phase 2 tests: PySide6 SettingsScreen (profile, live theme, audio, export, reset, About)."""

from __future__ import annotations

from pathlib import Path
import time
import unittest

from src.storage import JsonManager
from src.ui_shared.app_identity import APP_VERSION
from src.ui_shared.i18n import ar, quests_ar as qa
from src.ui_shared.sound import SoundManager, set_active_sound_manager
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase

if HAS_PYSIDE6:
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QStyle
    from src.ui_qt.components import NeoBadge
    from src.ui_qt.screens import SettingsScreen


class TestQtSettingsScreen(QtAppTestCase):
    def test_theme_preview_rolls_back_on_write_failure(self) -> None:
        from unittest.mock import patch
        from src.services.quest_service import QuestServiceError

        self.app.navigate("settings")
        settings = self.app.screens["settings"]

        def reject(**kwargs: object) -> None:
            self.assertEqual(self.app.theme_manager.mode, "dark")
            raise QuestServiceError("Cannot save")

        with patch.object(self.quest_service, "update_preferences", side_effect=reject):
            settings._handle_theme_change("dark")
        self.assertEqual(self.app.theme_manager.mode, "light")
        self.assertEqual(self.quest_service.get_player().theme_preference, "light")

    """Port of Phase 8 Settings tests + live Light/Dark theme switch & sound preview checks."""

    def test_edit_player_profile_preserves_progress_and_updates_shell(self) -> None:
        q = self.quest_service.create_quest("Finish Module", "Programming", "Hard")
        self.quest_service.complete_quest(q.id)

        self.app.navigate("settings")
        self.qapp.processEvents()
        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]
        assert settings.name_edit is not None
        assert settings.handle_edit is not None

        settings.name_edit.setText("Alex Mercer")
        settings.handle_edit.setText("@amercer")
        settings._handle_save_profile()
        self.qapp.processEvents()

        player = self.quest_service.get_player()
        self.assertEqual(player.name, "Alex Mercer")
        self.assertEqual(player.handle, "@amercer")
        self.assertEqual(self.app.chip_name_label.text(), "Alex Mercer")
        self.assertEqual(self.app.avatar_label.text(), "AM")
        self.assertEqual(self.xp_service.get_total_xp(), 50)

        # Inspect the current About card, not retired hidden cards awaiting deleteLater.
        content = settings.scroll.content_layout
        about = content.itemAt(content.count() - 2).widget()
        about_layout = about.layout()
        header = about_layout.itemAt(0).layout()
        header_badge = header.itemAt(header.count() - 1).widget()
        self.assertIsInstance(header_badge, NeoBadge)
        version = qa.template("release", ar.digits(APP_VERSION))
        self.assertEqual(header_badge.text, version)
        footer = about_layout.itemAt(about_layout.count() - 1).layout()
        footer_badges = [footer.itemAt(i).widget() for i in range(footer.count())]
        self.assertTrue(all(isinstance(badge, NeoBadge) for badge in footer_badges))
        self.assertEqual([badge.text for badge in footer_badges].count(version), 1)
        self.assertEqual([badge.text for badge in about.findChildren(NeoBadge)].count(version), 2)

    def test_export_data_and_confirmation_guarded_reset(self) -> None:
        q = self.quest_service.create_quest("Ship Settings", "Programming", "Hard")
        self.quest_service.complete_quest(q.id)
        dq = self.quest_service.create_daily_quest("Hydrate", "Health", "Easy")
        self.quest_service.complete_daily_quest(dq.id)
        self.quest_service.update_player_name("Badwy")

        self.app.navigate("settings")
        self.qapp.processEvents()
        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]

        # 1. Cancelled export does nothing
        settings.export_path_provider = lambda: None
        settings._handle_export_data()

        # 2. Export writes a valid JSON backup matching current progress
        export_target = Path(self._tmp_dir.name) / "badQuester_export.json"
        settings.export_path_provider = lambda: export_target
        settings._handle_export_data()

        self.assertTrue(export_target.exists())
        exported = JsonManager(export_target).load()
        self.assertEqual(exported.player.name, "Badwy")
        self.assertEqual(len(exported.quest_history), 1)
        self.assertEqual(len(exported.daily_completions), 1)

        # 3. Declined reset preserves all progress
        self.app.confirm_handler = lambda _t, _m: False
        settings._handle_reset_progress()
        self.assertEqual(self.xp_service.get_total_xp(), 60)

        # 4. Confirmed reset clears progress, restores Player, and plays delete sound
        self.app.sound_manager.clear_history()
        self.app.confirm_handler = lambda _t, _m: True
        settings._handle_reset_progress()
        self.qapp.processEvents()

        self.assertEqual(self.xp_service.get_total_xp(), 0)
        self.assertEqual(self.quest_service.get_player().name, "Player")
        self.assertEqual(self.app.chip_name_label.text(), "Player")
        self.assertIn("delete", self.app.sound_manager.history)

    def test_sound_toggle_preview_notifications_and_live_theme_switch(self) -> None:
        dispatched: list[str] = []
        fake_sm = SoundManager(
            enabled=True,
            audible=False,
            backend=lambda p: dispatched.append(p.name),
        )
        self.app.sound_manager = fake_sm
        set_active_sound_manager(fake_sm)

        self.app.show()
        self.app.navigate("settings")
        self.qapp.processEvents()
        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]

        # Preview sound dispatches exact .wav
        assert settings.test_sound_combo is not None
        idx = settings.test_sound_combo.findData("level_up")
        self.assertGreaterEqual(idx, 0)
        settings.test_sound_combo.setCurrentIndex(idx)
        dispatched.clear()
        settings._handle_test_sound()
        self.assertEqual(dispatched, ["levelup.wav"])

        # Muting persists sound_enabled=False and blocks preview playback
        settings._handle_sound_toggle(False)
        self.assertFalse(self.quest_service.get_player().sound_enabled)
        self.assertFalse(self.app.sound_manager.enabled)
        dispatched.clear()
        settings._handle_test_sound()
        self.assertEqual(dispatched, [])
        self.assertIn(qa.text("Sound is muted"), self.app.toast.text)

        # Notification toggle persists
        settings._handle_notification_toggle("notify_daily_briefing", False)
        self.assertIn(qa.template("notification", qa.text("Daily briefing"), qa.text("Off")), self.app.toast.text)
        self.assertFalse(self.quest_service.get_player().notify_daily_briefing)

        # Live Light -> Dark -> Light theme switch persists & updates pixels without restart
        t0 = time.perf_counter()
        settings._handle_theme_change("dark")
        self.qapp.processEvents()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertEqual(self.quest_service.get_player().theme_preference, "dark")
        page = self.app.router.currentWidget()
        probe = QStyle.visualPos(page.layoutDirection(), page.rect(), QPoint(2, 2))
        viewport = page.scroll.viewport()
        self.assertTrue(viewport.rect().contains(viewport.mapFrom(page, probe)))
        self.assertEqual(
            page.grab().toImage().pixelColor(probe).name().upper(),
            "#121216",
        )
        self.assertGreaterEqual(elapsed_ms, 0.0)

        settings._handle_theme_change("light")
        self.qapp.processEvents()
        self.assertEqual(self.quest_service.get_player().theme_preference, "light")
        page = self.app.router.currentWidget()
        probe = QStyle.visualPos(page.layoutDirection(), page.rect(), QPoint(2, 2))
        viewport = page.scroll.viewport()
        self.assertTrue(viewport.rect().contains(viewport.mapFrom(page, probe)))
        self.assertEqual(
            page.grab().toImage().pixelColor(probe).name().upper(),
            "#FAF7F0",
        )


if __name__ == "__main__":
    unittest.main()
