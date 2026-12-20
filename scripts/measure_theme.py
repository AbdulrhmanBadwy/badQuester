"""Run with python -m scripts.measure_theme. Uses the isolated Qt test harness."""
from time import perf_counter
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import tracemalloc

from tests.qt.harness import QtAppTestCase, ensure_qapplication
from PySide6.QtCore import QObject, QEvent
from src.storage import JsonManager
from src.models.player import VALID_THEME_PREFERENCES


def main() -> None:
    qt = ensure_qapplication()
    case = QtAppTestCase()
    original = JsonManager.load
    start = perf_counter()
    with patch.object(JsonManager, "load", autospec=True, side_effect=original) as loads:
        case.setUp()
        case.app.show()
        qt.processEvents()
        print("warm shell ms", round((perf_counter()-start)*1000, 2), "loads", loads.call_count)
    try:
        with TemporaryDirectory() as folder:
            print("captures", folder)
            for language in ("en", "ar"):
                case.app.apply_language(language)
                for screen in ("dashboard", "quests", "statistics", "settings", "timeline", "achievements"):
                    case.app.navigate(screen)
                    qt.processEvents()
                    assert case.app.grab().save(str(Path(folder) / f"{language}-{screen}.png"))
        tracemalloc.start()
        for mode in reversed(VALID_THEME_PREFERENCES):
            case.quest_service.update_preferences(theme_preference=mode)
            start = perf_counter()
            case.app.apply_theme_preference(mode)
            qt.processEvents()
            elapsed = (perf_counter()-start)*1000
            qt.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            print(mode, round(elapsed, 2), "ms", len(case.app.findChildren(QObject)),
                  "objects", tracemalloc.get_traced_memory(), "Python bytes")
        tracemalloc.stop()
    finally:
        case.tearDown()


if __name__ == "__main__":
    main()
