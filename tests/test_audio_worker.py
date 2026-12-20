"""Exercise worker backpressure without accessing a real audio device."""
from pathlib import Path
from threading import Event, get_ident
import unittest
from unittest.mock import Mock, patch

from src.ui_shared.sound import SoundManager, _short_click, _WinMMPersistentPlayer


class TestAudioWorker(unittest.TestCase):
    def test_click_fades_to_silence_before_next_press(self) -> None:
        pcm = _short_click(b"\xff\x3f" * 10000)
        self.assertEqual(len(pcm), 2205 * 4)
        self.assertEqual(pcm[-4:], bytes(4))
        self.assertEqual(pcm[:4], b"\xff\x3f" * 2)

    def test_trailing_click_cannot_reset_queued_semantic_buffer(self) -> None:
        player = _WinMMPersistentPlayer()
        player._winmm = Mock()
        player._hwo = 1
        player._active_header = Mock(dwFlags=0x10)
        with patch.object(type(player), "is_supported", True):
            self.assertTrue(player.play(SoundManager().sound_path("click")))
        player._winmm.waveOutReset.assert_not_called()
        player._winmm.waveOutWrite.assert_not_called()

    def test_slow_device_isolated_and_mute_drops_pending_effects(self) -> None:
        playing, resume, closed = Event(), Event(), Event()
        threads = set()

        def play(path: Path) -> bool:
            threads.add(get_ident())
            playing.set()
            resume.wait(3)
            return True

        with (
            patch("src.ui_shared.sound.sys.platform", "win32"),
            patch("src.ui_shared.sound._winsound", None),
            patch("src.ui_shared.sound._WinMMPersistentPlayer") as factory,
        ):
            device = factory.return_value
            device.play.side_effect = play
            device.warmup.side_effect = lambda path: threads.add(get_ident())
            device.close.side_effect = closed.set
            manager = SoundManager(audible=True)
            worker = manager._worker
            try:
                self.assertTrue(manager.play("click"))
                self.assertTrue(playing.wait(2))
                for _ in range(100):
                    self.assertTrue(manager.play("click"))
                self.assertEqual(len(worker._pending), worker.CAPACITY)
                manager.set_enabled(False)
                self.assertFalse(worker._pending)
                self.assertFalse(manager.play("click"))
                self.assertEqual(threads, {worker.thread.ident})
                self.assertNotIn(get_ident(), threads)
            finally:
                manager.close()
                resume.set()
                worker.thread.join(3)
            self.assertTrue(closed.is_set())
            self.assertFalse(worker.thread.is_alive())
            device.play.assert_called_once()
            device.purge.assert_called_once()
