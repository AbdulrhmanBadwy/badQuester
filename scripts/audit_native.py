"""Synthetic Windows Qt benchmarks. Run as python -m scripts.audit_native."""
import argparse
import ctypes
from dataclasses import replace
from datetime import datetime, timedelta
import gc
import math
from pathlib import Path
import statistics
import tempfile
from time import perf_counter
from unittest.mock import patch

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, qVersion
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QWidget

from src.models.quest import Quest, QuestHistoryRecord
from src.services import AchievementService, QuestService, StatisticsService, StreakService, XPService
from src.storage.json_manager import AppData, JsonManager
from src.ui_qt.app import QtBadQuesterApp
from src.ui_qt.localization import configure_application
from src.ui_qt.theme import ThemeManager
from tests.qt.test_arabic_timeline import SAT, DAY, entry, CalendarGrid, GanttChart


def report(label: str, samples: list[float]) -> None:
    values = sorted(samples)
    print(label, len(values), *(round(x, 2) for x in (
        statistics.median(values), values[math.ceil(.95*len(values))-1],
        values[math.ceil(.99*len(values))-1], max(values))), flush=True)


def drain() -> None:
    QApplication.processEvents()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QApplication.processEvents()


def footprint(window: QWidget) -> tuple[int, int, float, float]:
    drain()
    gc.collect()
    drain()
    # PROCESS_MEMORY_COUNTERS_EX, two DWORDs followed by nine SIZE_Ts.
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint32), ("faults", ctypes.c_uint32),
                    ("sizes", ctypes.c_size_t * 9)]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError()
    return (len(window.findChildren(QObject)), len(QApplication.allWidgets()),
            round(counters.sizes[1]/2**20, 2), round(counters.sizes[8]/2**20, 2))


def seed(count: int, history: int) -> AppData:
    now = datetime.now() - timedelta(days=45)
    data = AppData.create_default("Sarah سارة", now=now)
    data.player.sound_enabled = False
    for i in range(count + history):
        quest = Quest.create(f"Review مراجعة API {i}", "Reading", "Easy", now=now)
        quest.id = f"synthetic_{i}"
        if i < count:
            data.quests.append(quest)
        else:
            data.quest_history.append(QuestHistoryRecord.from_quest(
                quest, record_id=f"completed_{i}", completed_at=now+timedelta(days=i % 40)))
    return data


def start(path: Path, *, prepare_audio: bool = False) -> QtBadQuesterApp:
    storage = JsonManager(path)
    start_time = perf_counter()
    with patch.object(storage, "load", wraps=storage.load) as loads:
        configure_application(QApplication.instance(), storage.load().settings["language"])
        window = QtBadQuesterApp(QuestService(storage), XPService(storage), StreakService(storage),
                                 StatisticsService(storage), AchievementService(storage),
                                 data_file_path=path, enable_file_watcher=False, prepare_audio=prepare_audio)
        window.show()
        drain()
        print("startup ms loads", round((perf_counter()-start_time)*1000, 2), loads.call_count, flush=True)
    return window


def switches(window: QtBadQuesterApp, cycles: int) -> None:
    for name in ("quests", "statistics", "achievements", "timeline", "settings"):
        window.navigate(name)
        drain()
    settings = window.screens["settings"]
    previews: list[float] = []
    preview = window.preview_theme

    def timed_preview(mode: str) -> None:
        preview(mode)
        previews.append((perf_counter() - t) * 1000)

    for kind, pair in (("theme", ("dark", "light")), ("language", ("ar", "en"))):
        times = []
        for i in range(cycles+1):
            for target in pair:
                t = perf_counter()
                if kind == "theme":
                    with patch.object(window, "preview_theme", timed_preview):
                        settings._handle_theme_change(target)
                    assert window.theme_manager.mode == target
                else:
                    combo = settings.language_combo
                    combo.setCurrentIndex(combo.findData(target))
                    assert window.isRightToLeft() == (target == "ar")
                drain()
                if i:
                    times.append((perf_counter()-t)*1000)
            if i in (0, 10, 25, 50, 75, cycles):
                print(kind, i, footprint(window), flush=True)
        report(kind, times)
        if kind == "theme":
            assert len(previews) == 2 * (cycles + 1)
            report("theme-repaint", previews[2:])


def frames(app: QApplication, language: str) -> None:
    configure_application(app, language)
    ThemeManager.instance().apply("dark", force=True)
    entries = [replace(entry(), source_id=str(i)) for i in range(500)]
    for canvas in (CalendarGrid(entries, SAT, SAT+6*DAY, SAT, SAT), GanttChart(entries, SAT, SAT)):
        host = QWidget()
        host.resize(1050, 680)
        canvas.setParent(host)
        canvas.resize(host.width(), canvas.height())
        host.show()
        drain()
        rect, span = canvas.bars[0]
        for action in ("paint", "move", "left", "right"):
            points = []
            if action != "paint":
                origin = rect.center()
                if action != "move":
                    origin.setX(rect.right()-2 if (action == "left") == canvas.isRightToLeft() else rect.left()+2)
                assert canvas.operation(origin, rect, span) == action
                left = Qt.MouseButton.LeftButton
                def send(kind: QEvent.Type, pos: QPoint) -> None:
                    event = QMouseEvent(kind, pos.toPointF(), canvas.mapToGlobal(pos).toPointF(),
                                        left if kind == QEvent.Type.MouseButtonPress else Qt.MouseButton.NoButton,
                                        left, Qt.KeyboardModifier.NoModifier)
                    app.sendEvent(canvas, event)
                send(QEvent.Type.MouseButtonPress, origin)
                for index in ((0, 1) if action == "left" else (5, 6)):
                    if isinstance(canvas, CalendarGrid):
                        x = canvas.cells[SAT+index*DAY].center().x()
                    else:
                        x = sum(canvas.column_bounds(index))//2
                    points.append(QPoint(x, origin.y()))
            times = []
            for i in range(105):
                t = perf_counter()
                if points:
                    send(QEvent.Type.MouseMove, points[i % 2])
                    assert canvas.proposal and canvas._preview_bars
                else:
                    canvas.update()
                app.processEvents()
                if i >= 5:
                    times.append((perf_counter()-t)*1000)
            report(f"{language} {type(canvas).__name__} {action}", times)
            canvas.cancel_drag()
        host.close()
        host.deleteLater()
        drain()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycles", type=int, default=100)
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    app = QApplication([])
    assert app.platformName() == "windows"
    print(qVersion(), app.platformName(), "ms median p95 p99 max", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        for count, history in ([(500, 5000), (2000, 20000)] if args.stress else [(50, 0)]):
            print("fixture", count, history, flush=True)
            path = Path(folder)/f"synthetic-{count}.json"
            JsonManager(path).save(seed(count, history))
            window = start(path)
            switches(window, args.cycles)
            window.close()
            window.deleteLater()
            drain()
    if not args.stress:
        for language in ("en", "ar"):
            frames(app, language)


if __name__ == "__main__":
    main()
