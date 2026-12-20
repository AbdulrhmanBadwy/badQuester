"""Unit tests for the shared Project Sound System."""

from __future__ import annotations

import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from src.models import Player
from src.ui_shared import resolve_asset_path
from src.ui_shared.sound import SOUND_FILES, SoundManager, load_trimmed_pcm_44k_stereo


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


if __name__ == "__main__":
    unittest.main()
