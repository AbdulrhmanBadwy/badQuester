"""Exercise worker backpressure without accessing a real audio device."""
from pathlib import Path
from threading import Event, get_ident
import unittest
from unittest.mock import patch

from src.ui_shared.sound import SoundManager


class TestAudioWorker(unittest.TestCase):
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
