"""Unit and UI integration tests for the 7-slot Neo-Brutalist Project Sound System."""

from __future__ import annotations

import math
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
import wave

from src.models import Player
from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage import JsonManager
from src.ui.app import BadQuesterApp
from src.ui.components import BrutalistButton
from src.ui.screens import (
    DashboardScreen,
    QuestDetailsScreen,
    QuestFormScreen,
    QuestsScreen,
    SettingsScreen,
    StatisticsScreen,
)
from src.ui.sound import SOUND_FILES, SoundManager, load_trimmed_pcm_44k_stereo
from src.ui.theme import resolve_asset_path


class TestSoundAssetsAndManager(unittest.TestCase):
    """Verifies bundled .wav integrity, priority protection, aliases, mute state, and missing-file safety."""

    def test_all_eight_project_wav_files_exist_and_are_valid_pcm(self) -> None:
        sounds_dir = resolve_asset_path("sounds")
        self.assertEqual(len(SOUND_FILES), 8)
        self.assertEqual(list(sounds_dir.glob("*.mp3")), [])

        for slot, filename in SOUND_FILES.items():
            wav_path = sounds_dir / filename
            with self.subTest(slot=slot, filename=filename):
                self.assertTrue(wav_path.is_file(), f"Missing sound file: {wav_path}")
                with wave.open(str(wav_path), "rb") as wf:
                    ch = wf.getnchannels()
                    self.assertIn(ch, (1, 2))
                    self.assertEqual(wf.getsampwidth(), 2)  # 16-bit PCM
                    self.assertEqual(wf.getframerate(), 44100)
                    nframes = wf.getnframes()
                    # >= 100 ms (>= 4410 frames) so Windows WinMM/WASAPI never drops short async buffers
                    self.assertGreaterEqual(nframes, 4410)
                    samples = struct.unpack(f"<{nframes * ch}h", wf.readframes(nframes))
                    peak = max(abs(s) for s in samples)
                    rms = math.sqrt(sum(s * s for s in samples) / len(samples))
                    post_wakeup_peak = max(abs(s) for s in samples[int(44100 * 0.014) * ch :])
                    self.assertGreaterEqual(peak, 10000)
                    self.assertGreaterEqual(rms, 1500.0)
                    self.assertGreaterEqual(post_wakeup_peak, 10000)

    def test_player_sound_enabled_backward_compatibility_and_validation(self) -> None:
        legacy_v1 = {"name": "Operator", "created_at": "2026-12-07T10:00:00"}
        loaded = Player.from_dict(legacy_v1)
        self.assertTrue(loaded.sound_enabled)

        muted = Player(
            name="SilentOp",
            created_at="2026-12-07T10:00:00",
            sound_enabled=False,
        )
        self.assertFalse(Player.from_dict(muted.to_dict()).sound_enabled)

        with self.assertRaises(ValueError):
            Player(
                name="BadFlag",
                created_at="2026-12-07T10:00:00",
                sound_enabled="yes",  # type: ignore[arg-type]
            )

    def test_priority_lock_aliases_mute_and_missing_file_safety(self) -> None:
        now = [100.0]
        dispatched: list[str] = []

        mgr = SoundManager(
            enabled=True,
            audible=False,
            backend=lambda path: dispatched.append(path.name),
            clock=lambda: now[0],
        )

        # 1. Button click -> level_up -> achievement_unlock (escalating priorities 1 -> 5 -> 6 all play)
        self.assertTrue(mgr.play("click"))
        self.assertTrue(mgr.play("level_up"))
        self.assertTrue(mgr.play("achievement_unlock"))
        self.assertEqual(
            dispatched,
            ["click.wav", "levelup.wav", "new_achievement_gain.wav"],
        )

        # 2. A low-priority click 0.3s into achievement_unlock's 1.60s lock is suppressed
        now[0] = 100.30
        self.assertFalse(mgr.play("click"))
        self.assertEqual(len(dispatched), 3)

        # 3. After lock expires (101.70s), click and backward-compatible aliases play normally
        now[0] = 101.70
        self.assertTrue(mgr.play("click"))
        self.assertEqual(dispatched[-1], "click.wav")

        self.assertTrue(mgr.play("subtask_check"))
        self.assertEqual(dispatched[-1], "subtask_complete.wav")
        self.assertEqual(mgr.history[-1], "subtask_complete")

        now[0] = 103.00
        self.assertTrue(mgr.play("delete_error"))
        self.assertEqual(dispatched[-1], "error.wav")
        self.assertEqual(mgr.history[-1], "error")

        # 4. Mute blocks all playback
        mgr.set_enabled(False)
        self.assertFalse(mgr.play("quest_complete"))

        # 5. Missing .wav directory fails safely without raising
        with tempfile.TemporaryDirectory() as empty_dir:
            missing_mgr = SoundManager(
                enabled=True,
                audible=False,
                sounds_dir=Path(empty_dir),
            )
            self.assertFalse(missing_mgr.play("click"))
            self.assertFalse(missing_mgr.play("unknown_slot"))

    def test_trimmed_pcm_preloader_eliminates_leading_preroll_and_normalizes_mono(self) -> None:
        sounds_dir = resolve_asset_path("sounds")
        for slot, filename in SOUND_FILES.items():
            wav_path = sounds_dir / filename
            with self.subTest(slot=slot):
                with wave.open(str(wav_path), "rb") as wf:
                    raw_len = wf.getnframes() * wf.getnchannels() * wf.getsampwidth()
                trimmed = load_trimmed_pcm_44k_stereo(wav_path)
                self.assertIsNotNone(trimmed)
                assert trimmed is not None
                self.assertEqual(len(trimmed) % 4, 0)
                self.assertLess(len(trimmed), raw_len)
                # First audible onset (>= 900) now arrives within the 44-frame (~1 ms) lead-in!
                first_window = struct.unpack(f"<{min(len(trimmed) // 2, 100)}h", trimmed[:200])
                self.assertGreaterEqual(max(abs(s) for s in first_window), 900)

        # Verify mono 44.1 kHz WAV with 100 ms leading silence is converted to stereo & trimmed
        with tempfile.TemporaryDirectory() as tmp_dir:
            mono_path = Path(tmp_dir) / "mono_test.wav"
            silent_frames = [0] * 4410
            tone_frames = [12000 if (i % 40) < 20 else -12000 for i in range(2205)]
            all_mono = silent_frames + tone_frames
            with wave.open(str(mono_path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(44100)
                wf.writeframes(struct.pack(f"<{len(all_mono)}h", *all_mono))

            trimmed_mono = load_trimmed_pcm_44k_stereo(mono_path)
            self.assertIsNotNone(trimmed_mono)
            assert trimmed_mono is not None
            # Expected: (44 lead-in + 2205 tone) stereo frames * 4 bytes = 8996 bytes
            self.assertEqual(len(trimmed_mono), (44 + 2205) * 4)


class TestUISoundIntegration(unittest.TestCase):
    """Verifies all 7 semantic sounds fire on UI actions and Settings toggle persists mute state."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self._tmp_dir.name) / "data.json"
        self.storage = JsonManager(self.data_path)
        self.qs = QuestService(self.storage)
        self.xps = XPService(self.storage)
        self.sts = StreakService(self.storage)
        self.stats = StatisticsService(self.storage)
        self.achs = AchievementService(self.storage)

        self.app = BadQuesterApp(
            quest_service=self.qs,
            xp_service=self.xps,
            streak_service=self.sts,
            statistics_service=self.stats,
            achievement_service=self.achs,
            confirm_handler=lambda _t, _m: True,
        )
        self.app.update_idletasks()

    def tearDown(self) -> None:
        if self.app.winfo_exists():
            self.app.destroy()
        self._tmp_dir.cleanup()

    def test_all_seven_semantic_sounds_across_error_delete_subtask_complete_levelup_and_achievement(
        self,
    ) -> None:
        sm = self.app.sound_manager
        self.assertFalse(sm.audible)  # Silent in headless unit tests

        # 1. Validation error plays 'error' (error.wav)
        self.app.navigate("quest_form", mode="create", quest_type="Normal")
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        sm.clear_history()
        sm.reset_priority_lock()
        form.title_var.set("   ")
        form._handle_save()
        self.assertIn("error", sm.history)

        # 1a. CLEAR FORM button plays 'delete' instead of 'click'
        form.title_var.set("Draft To Clear")
        sm.clear_history()
        sm.reset_priority_lock()
        assert form.clear_button is not None
        form.clear_button.invoke()
        self.assertEqual(form.title_var.get(), "")
        self.assertEqual(sm.history, ["delete"])

        # 1b. Creating Normal and Daily quests via QuestFormScreen plays 'create_task' (editing does not)
        sm.clear_history()
        sm.reset_priority_lock()
        form.title_var.set("Created Normal Task")
        form._handle_save()
        self.assertEqual(sm.history[-1], "create_task")

        self.app.navigate("quest_form", mode="create", quest_type="Daily")
        sm.clear_history()
        sm.reset_priority_lock()
        form.title_var.set("Created Daily Habit")
        form._handle_save()
        self.assertEqual(sm.history[-1], "create_task")

        created_normal = self.qs.get_active_quests()[0]
        self.app.navigate(
            "quest_form", mode="edit", quest_type="Normal", quest_id=created_normal.id
        )
        sm.clear_history()
        sm.reset_priority_lock()
        form.title_var.set("Edited Normal Task")
        form._handle_save()
        self.assertNotIn("create_task", sm.history)
        self.qs.delete_quest(created_normal.id)

        # 2. Quest deletion plays 'delete' (delete.wav)
        doomed = self.qs.create_quest(
            title="Scrap Mission",
            category="Personal",
            difficulty="Easy",
        )
        self.app.navigate(
            "quest_details", quest_type="Normal", quest_id=doomed.id, return_to="quests"
        )
        details: QuestDetailsScreen = self.app.screens["quest_details"]  # type: ignore[assignment]
        sm.clear_history()
        sm.reset_priority_lock()
        details._delete_normal(doomed.id, doomed.title)
        self.assertIn("delete", sm.history)

        # 3. Subtask check plays 'subtask_complete'; uncheck plays 'click'
        q1 = self.qs.create_quest(
            title="Audio Subtask Mission",
            category="Programming",
            difficulty="Hard",  # 50 XP -> [25, 25]
            subtask_titles=["Step A", "Step B"],
        )
        q2 = self.qs.create_quest(
            title="Level Two Push",
            category="Programming",
            difficulty="Hard",  # +50 XP -> 100 XP = Level 2!
        )

        self.app.navigate("quest_details", quest_type="Normal", quest_id=q1.id, return_to="quests")
        sm.clear_history()
        sm.reset_priority_lock()
        details._toggle_subtask(q1.id, q1.subtasks[0].id)
        self.assertEqual(sm.history[-1], "subtask_complete")

        sm.clear_history()
        sm.reset_priority_lock()
        details._toggle_subtask(q1.id, q1.subtasks[0].id)
        self.assertEqual(sm.history[-1], "click")

        # 4. Checking off the final remaining subtask on q1 auto-completes q1 -> plays 'quest_complete' & switches Details to History
        details._toggle_subtask(q1.id, q1.subtasks[0].id)
        self.assertEqual(details.quest_type, "Normal")

        sm.clear_history()
        sm.reset_priority_lock()
        details._toggle_subtask(q1.id, q1.subtasks[1].id)
        self.assertEqual(sm.history[-1], "quest_complete")
        self.assertEqual(details.quest_type, "History")
        self.assertEqual(self.xps.get_total_xp(), 50)

        # 5. Completing q2 reaches 100 XP (Level 2, 2nd completion -> no badge yet) plays 'level_up'
        sm.clear_history()
        sm.reset_priority_lock()
        self.app.complete_normal_quest_action(q2.id)
        self.assertEqual(sm.history[-1], "level_up")

        # 6. Completing quests #3, #4, and #5 (Easy = +10 XP each -> 130 XP, still Level 2, unlocks 5-quest badge!)
        for idx in (3, 4, 5):
            qi = self.qs.create_quest(
                title=f"Milestone Quest {idx}",
                category="Education",
                difficulty="Easy",
            )
            sm.clear_history()
            sm.reset_priority_lock()
            self.app.complete_normal_quest_action(qi.id)
        self.assertEqual(sm.history[-1], "achievement_unlock")

        # 7. Settings audio toggle & default Test Sound button
        self.app.navigate("settings")
        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]

        sm.clear_history()
        sm.reset_priority_lock()
        settings.test_sound_button.invoke()
        self.assertEqual(sm.history, ["click", "quest_complete"])

        # Mute sounds via Settings toggle -> persisted to data.json & blocks playback
        settings._handle_sound_toggle(False)
        self.assertFalse(self.qs.get_player().sound_enabled)
        self.assertFalse(sm.enabled)

        sm.clear_history()
        self.assertFalse(sm.play("click"))
        self.assertEqual(sm.history, [])

    def test_click_hooks_on_shell_screens_theme_cards_and_seven_slot_preview(self) -> None:
        sm = self.app.sound_manager

        # 1. Shell & Sidebar brand click hooks
        sm.clear_history()
        sm.reset_priority_lock()
        self.app._on_profile_chip_click()
        self.assertEqual(self.app.current_screen_name, "settings")
        self.assertEqual(sm.history, ["click"])

        sm.clear_history()
        self.app._on_toast_dismiss()
        self.assertEqual(sm.history, ["click"])

        sm.clear_history()
        self.app.sidebar._handle_brand_click()
        self.assertEqual(self.app.current_screen_name, "dashboard")
        self.assertEqual(sm.history, ["click"])

        # 2. Dashboard, Statistics & Quests combobox click hooks
        dashboard: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]
        sm.clear_history()
        dashboard._toggle_feed_mode()
        self.assertEqual(sm.history, ["click"])

        self.app.navigate("statistics")
        statistics: StatisticsScreen = self.app.screens["statistics"]  # type: ignore[assignment]
        sm.clear_history()
        statistics._toggle_timeline_mode()
        self.assertEqual(sm.history, ["click"])

        self.app.navigate("quests")
        quests: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
        sm.clear_history()
        quests._on_filter_combo_selected()
        self.assertEqual(sm.history, ["click"])

        # 3. Settings Theme card click + all 7 preview slots (including UI Click right after New Achievement)
        self.app.navigate("settings")
        settings: SettingsScreen = self.app.screens["settings"]  # type: ignore[assignment]

        sm.clear_history()
        settings._handle_theme_change("paper")
        self.assertEqual(sm.history, ["click"])

        preview_order = [
            ("Quest Complete", "quest_complete"),
            ("Create Task / Quest", "create_task"),
            ("New Achievement", "achievement_unlock"),
            ("UI Click", "click"),
            ("Level Up", "level_up"),
            ("Subtask Complete", "subtask_complete"),
            ("Delete / Reset", "delete"),
            ("Validation / Error", "error"),
        ]
        for label, expected_slot in preview_order:
            with self.subTest(preview_label=label, expected_slot=expected_slot):
                sm.clear_history()
                settings.test_sound_label_var.set(label)
                settings.test_sound_button.invoke()
                self.assertEqual(sm.history[-1], expected_slot)
                if expected_slot == "click":
                    self.assertEqual(sm.history, ["click"])

        # Also verify UI Click preview from idle (no active lock) dispatches click exactly once
        sm.reset_priority_lock()
        sm.clear_history()
        settings.test_sound_label_var.set("UI Click")
        settings.test_sound_button.invoke()
        self.assertEqual(sm.history, ["click"])

    def test_brutalist_button_plays_click_on_press_without_duplicate_on_release(self) -> None:
        sm = self.app.sound_manager
        sm.reset_priority_lock()
        sm.clear_history()

        fired: list[str] = []
        host = self.app.screens["dashboard"].scroll.content
        btn = BrutalistButton(
            host,
            text="Instant Click",
            command=lambda: fired.append("clicked"),
        )
        btn.pack()
        self.app.update()

        # Mouse press plays 'click' immediately before release
        btn._on_press(SimpleNamespace())  # type: ignore[arg-type]
        self.assertEqual(sm.history, ["click"])
        self.assertEqual(fired, [])

        # Releasing inside runs command without playing a second 'click'
        btn._on_release(SimpleNamespace(widget=btn._label, x=5, y=5))  # type: ignore[arg-type]
        self.assertEqual(fired, ["clicked"])
        self.assertEqual(sm.history, ["click"])

        # Destructive release-gated sound ('delete') only plays on confirmed inside release
        sm.clear_history()
        del_btn = BrutalistButton(
            host,
            text="Destructive",
            command=lambda: fired.append("deleted"),
            click_sound="delete",
        )
        del_btn.pack()
        self.app.update()

        del_btn._on_press(SimpleNamespace())  # type: ignore[arg-type]
        self.assertEqual(sm.history, [])
        del_btn._on_release(SimpleNamespace(widget=del_btn._label, x=-20, y=-20))  # type: ignore[arg-type]
        self.assertEqual(sm.history, [])
        self.assertEqual(fired, ["clicked"])

        del_btn._on_press(SimpleNamespace())  # type: ignore[arg-type]
        del_btn._on_release(SimpleNamespace(widget=del_btn._label, x=5, y=5))  # type: ignore[arg-type]
        self.assertEqual(sm.history, ["delete"])
        self.assertEqual(fired, ["clicked", "deleted"])


if __name__ == "__main__":
    unittest.main()
