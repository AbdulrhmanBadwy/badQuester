"""Run with python -m scripts.audit_audio on Windows. Plays real sounds."""
from collections.abc import Callable
from pathlib import Path
from typing import Any
from tempfile import TemporaryDirectory
from time import perf_counter as clock, sleep
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from scripts.audit_native import drain, seed, start
from src.storage import JsonManager
from src.ui_qt.components.button import NeoButton
from src.ui_shared import sound


def main() -> None:
    app = QApplication([])
    assert app.platformName() == "windows"
    with TemporaryDirectory() as folder:
        path = Path(folder) / "fixture.json"
        data = seed(3, 0)
        data.player.sound_enabled = True
        JsonManager(path).save(data)
        writes, submits, resets = [], [], []
        original = sound._WinMMPersistentPlayer.__init__
        submit = sound._AudioWorker.submit

        def setup(device: sound._WinMMPersistentPlayer) -> None:
            original(device)
            api = device._winmm
            write, reset = api.waveOutWrite, api.waveOutReset

            def record(handle: Any, header: Any, size: int) -> int:
                now = clock()
                rc = write(handle, header, size)
                if header._obj.dwBufferLength != 1764:
                    writes.append((now, rc, header._obj))
                return rc

            def monitor(handle: Any) -> int:
                if writes and not writes[-1][2].dwFlags & 1:
                    resets.append(clock())
                return reset(handle)

            api.waveOutWrite = record
            api.waveOutReset = monitor

        def dispatch(worker: sound._AudioWorker, wav: Path) -> None:
            submit(worker, wav)
            submits.append((clock(), wav.name))

        def measure(name: str, action: Callable[[], object], interval: float = .15) -> None:
            a, b = len(submits), len(writes)
            t = clock()
            action()
            drain()
            sleep(max(0, interval - (clock()-t)))
            print(name, [(f, round(1000*(s-t), 3)) for s, f in submits[a:]],
                  [(round(1000*(s-t), 3), rc) for s, rc, _ in writes[b:]], flush=True)

            assert len(submits) - a == int(name != "muted"), name
            assert len(writes) - b == int(name not in ("muted", "trailing")), name

        def click(widget: QWidget) -> None:
            QTest.mouseClick(widget, Qt.MouseButton.LeftButton)

        with patch.object(sound._WinMMPersistentPlayer, "__init__", setup), patch.object(
                sound._AudioWorker, "submit", dispatch):
            window = start(path, prepare_audio=True)
            manager = window.sound_manager
            button = NeoButton("Click")
            button.show()
            drain()
            worker = manager._worker
            measure("cold", lambda: click(button), .7)
            service = window.quest_service
            quest = service.create_quest("Review مراجعة", "Reading", "Easy", subtask_titles=["A", "B"])
            window.navigate("quests")
            page = window.screens["quests"]
            drain()
            measure("warm", lambda: click(button))
            for i in range(20):
                measure("rapid", lambda: click(button), (.08, .1, .125, .15)[i % 4])
            print("rapid resets during playback", len(resets))
            assert not resets, "Click playback interrupted"
            measure("tab", lambda: click(page.tabs._buttons["daily"]))
            measure("subtask", lambda: window.toggle_subtask_action(quest.id, quest.subtasks[0].id))
            sleep(4)
            measure("complete", lambda: window.complete_normal_quest_action("synthetic_0"))
            sleep(4)
            measure("archive", lambda: page._handle_archive("synthetic_1"), 2.3)
            with patch.object(window, "confirm_action", return_value=True):
                measure("delete", lambda: page._handle_delete_normal("synthetic_2", "Review"), 2.3)
            window.navigate("settings")
            settings = window.screens["settings"]
            measure("theme", lambda: settings._handle_theme_change("dark"))
            combo = settings.language_combo
            measure("language", lambda: combo.setCurrentIndex(combo.findData("ar")))
            for kind in ("error", "quest_complete", "level_up", "achievement_unlock"):
                manager.reset_priority_lock()
                measure(kind, lambda: manager.play(kind), sound.SOUND_SLOTS[kind][2]+.08)
                n = len(resets)
                measure("trailing", lambda: click(button))
                print(kind, "cutoffs", len(resets)-n)
                assert len(resets) == n, kind
                sleep(2.4)
            settings._handle_sound_toggle(False)
            assert not JsonManager(path).load().player.sound_enabled
            measure("muted", lambda: click(button))
            measure("enable", lambda: settings._handle_sound_toggle(True))
            assert JsonManager(path).load().player.sound_enabled
            t = clock()
            window.close()
            worker.thread.join(2)
            print("shutdown ms", round((clock()-t)*1000, 3), "alive", worker.thread.is_alive())
            assert not worker.thread.is_alive() and writes and all(rc == 0 for _, rc, _ in writes)


if __name__ == "__main__":
    main()
