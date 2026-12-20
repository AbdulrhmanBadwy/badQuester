"""Run with .venv/Scripts/python.exe scripts/capture_timeline.py from the repo."""
from __future__ import annotations

from datetime import date, datetime
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from src.services import AchievementService, QuestService, StatisticsService, StreakService, XPService
from src.storage import JsonManager
from src.ui_qt.app import QtBadQuesterApp
from src.ui_qt.localization import configure_arabic_application
from src.ui_shared.formatting import format_header_dateline, greeting_for_time

OUTPUT = ROOT / "build" / "timeline-verification"
NOW = datetime(2026, 12, 3, 14)
SELECTED = date(2026, 12, 1)


class FixtureDate(date):
    @classmethod
    def today(cls) -> date:
        return NOW.date()


def seed(service: QuestService) -> None:
    for title, category, level, start, end in (
        ("API rate limiter", "Programming", "Hard", "2026-11-28", "2026-12-06"),
        ("Tempo run", "Health", "Medium", "2026-12-01", "2026-12-02"),
        ("Inbox triage", "Personal", "Easy", None, "2026-12-01"),
        ("Read chapter 4", "Reading", "Easy", "2026-12-04", "2026-12-05"),
        ("Design audit", "Education", "Medium", "2026-12-05", "2026-12-08"),
        ("Deploy telemetry", "Programming", "Hard", "2026-12-09", "2026-12-11"),
        ("Roadmap sync", "Other", "Easy", None, "2026-12-14"),
        ("Component kit", "Programming", "Hard", "2026-12-12", "2026-12-18"),
    ):
        q = service.create_quest(
            title, category, level, "Document retry behavior and test burst traffic.",
            now=datetime(2026, 11, 22), start_date=start, deadline=end,
            subtask_titles=["Draft", "Review"] if title.startswith("API") else None,
        )
        if q.subtasks:
            service.toggle_subtask(q.id, q.subtasks[0].id, now=NOW)
        if title == "Inbox triage":
            service.complete_quest(q.id, now=NOW)


def capture(widget: QWidget, name: str) -> None:
    QTest.qWait(110)
    pixmap = widget.grab()
    if not pixmap.save(str(OUTPUT / f"{name}.png")):
        raise OSError(name)
    if name.endswith(("820", "1280")):
        pixmap.scaledToWidth(440, Qt.TransformationMode.SmoothTransformation).save(
            str(OUTPUT / "review" / f"{name}.png")
        )


def run(path: Path) -> None:
    storage = JsonManager(path)
    storage.initialize_if_missing(now=datetime(2026, 11, 1))
    service = QuestService(storage)
    seed(service)
    window = QtBadQuesterApp(service, XPService(storage), StreakService(storage),
                             StatisticsService(storage), AchievementService(storage),
                             enable_file_watcher=False)
    window.show()
    window.navigate("timeline")
    screen = window.screens["timeline"]
    window.sidebar.streak_label.setText("1D STREAK")
    window.header.dateline_label.setText(format_header_dateline(NOW))
    window.header.greeting_label.setText(greeting_for_time("Player", NOW))
    for mode in ("paper", "cream"):
        window.apply_theme_preference(mode)
        for width, height in ((820, 600), (1280, 800)):
            window.resize(width, height)
            for view in screen.VIEWS:
                screen.select(view, NOW.date() if view == "Day" else SELECTED)
                capture(window, f"{mode}-{view.lower()}-{width}")
            screen.select("Month", SELECTED)
            screen.schedule()
            screen.dialog.title.setText("Review sprint notes")
            screen.dialog.difficulty.setCurrentText("Medium")
            screen.dialog.submit.setFocus()
            capture(window, f"{mode}-quick-schedule-{width}")
            if mode == "cream" and width == 1280:
                capture(window, "quick-schedule")
            screen.dialog.reject()
            screen.preview(screen.entries[0])
            capture(window, f"{mode}-quest-preview-{width}")
            if mode == "cream" and width == 1280:
                capture(window, "quest-preview")
            screen.dialog.reject()
    for view in ("Month", "Gantt"):
        screen.select(view, SELECTED)
        QTest.qWait(120)
        canvas = screen.grid or screen.chart
        box = canvas.bars[0][0]
        if screen.grid:
            origin = box.center()
            target = canvas.cells[date(2026, 12, 8)].center()
        else:
            origin = QPoint(box.right() - 2, box.center().y())
            target = origin + QPoint(120, 0)
        QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=origin)
        QTest.mouseMove(canvas, target)
        assert canvas.proposal
        capture(canvas, "drag" if screen.grid else "resize")
        QTest.keyClick(canvas, Qt.Key.Key_Escape)
        QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=target)
    window.close()


if __name__ == "__main__":
    app = QApplication([])
    configure_arabic_application(app)
    (OUTPUT / "review").mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp, patch("src.ui_qt.screens.timeline.date", FixtureDate):
        run(Path(tmp) / "fixture.json")
