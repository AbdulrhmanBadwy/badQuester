"""Dev tool: capture offscreen PNG screenshots of PySide6 screens for visual parity review."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from PySide6.QtCore import QEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from src.services import (  # noqa: E402
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage import JsonManager  # noqa: E402
from src.ui_qt.app import QtBadQuesterApp  # noqa: E402
from src.ui_qt.theme import QtFonts  # noqa: E402
from src.ui_shared.screens import SCREEN_NAMES  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture offscreen PNGs of badQuester Qt screens.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--seed-demo", action="store_true", help="Use an isolated demo workspace.")
    source.add_argument(
        "--data-file",
        default=None,
        help="Path to a data.json copy (if omitted, uses a temp copy of repo data.json).",
    )
    parser.add_argument(
        "--screens",
        default="achievements,settings,statistics",
        help="Comma-separated screen keys or 'all'.",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Output directory for captured PNG screenshots.",
    )
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=800)
    parser.add_argument("--theme", choices=("cream", "paper"), default=None)
    return parser.parse_args(argv)


def seed_demo(storage: JsonManager) -> str:
    """Keep the displayed ID and account timestamp stable across same-day captures."""
    today = date.today()
    storage.initialize_if_missing(now=datetime.combine(today, datetime.min.time()))
    service = QuestService(storage)
    done = service.create_quest("Publish release notes", "Programming", "Easy")
    service.complete_quest(done.id)
    service.create_daily_quest("Review the issue queue", "Programming", "Easy")
    service.create_quest(
        "Review API documentation", "Programming", "Medium",
        deadline=(today - timedelta(days=2)).isoformat(),
        subtask_titles=["Review examples", "Check links"],
    )
    quest = service.create_quest(
        "Ship API v2 Rate Limiter", "Programming", "Hard",
        description="Protect the public API and document retry behavior for clients.",
        deadline=(today + timedelta(days=7)).isoformat(),
        subtask_titles=["Study the Research (gypqj)", "Test burst traffic\nVerify retry headers"],
    )
    demo = storage.load()
    selected = next(item for item in demo.quests if item.id == quest.id)
    for index, item in enumerate(demo.quests, start=1):
        item.created_at = demo.player.created_at
        item.id = f"q_{index:08d}"
    storage.save(demo)
    return selected.id


def settle(window: QtBadQuesterApp, app: QApplication) -> None:
    """Wait for deferred layout, responsive reflow and progressive card creation."""
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        screen = window.screens[window.current_screen_name]
        if not screen.scroll._resize_timer.isActive() and not getattr(screen, "_pending_batch_state", None):
            app.processEvents()
            if not screen.scroll._resize_timer.isActive():
                return
        time.sleep(0.005)
    raise TimeoutError(f"Layout did not settle on {window.current_screen_name}")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.screens.strip().lower() == "all":
        requested = list(SCREEN_NAMES)
    else:
        requested = [s.strip() for s in args.screens.split(",") if s.strip()]

    for name in requested:
        if name not in SCREEN_NAMES:
            raise ValueError(f"Unknown screen {name!r}. Valid: {', '.join(SCREEN_NAMES)}")

    tmp_ctx = tempfile.TemporaryDirectory() if args.data_file is None else None
    try:
        if args.data_file is not None:
            data_path = Path(args.data_file)
        else:
            assert tmp_ctx is not None
            data_path = Path(tmp_ctx.name) / "data.json"
            repo_data = REPO_ROOT / "data.json"
            if not args.seed_demo and repo_data.is_file():
                shutil.copyfile(repo_data, data_path)

        storage = JsonManager(data_path)
        demo_id = seed_demo(storage) if args.seed_demo else None
        storage.load()
        service = QuestService(storage)

        qt_app = QApplication.instance() or QApplication(sys.argv)
        QtFonts.init_fonts()

        window = QtBadQuesterApp(
            quest_service=service,
            xp_service=XPService(storage),
            streak_service=StreakService(storage),
            statistics_service=StatisticsService(storage),
            achievement_service=AchievementService(storage),
            data_file_path=data_path,
            enable_file_watcher=False,
        )
        window.resize(args.width, args.height)
        if args.theme is not None:
            window.apply_theme_preference(args.theme)
        window.show()
        qt_app.processEvents()

        for screen_name in requested:
            context = {}
            if demo_id and screen_name in ("quest_details", "quest_form"):
                context.update(quest_id=demo_id, quest_type="Normal")
                if screen_name == "quest_form":
                    context["mode"] = "edit"
            window.navigate(screen_name, **context)
            settle(window, qt_app)
            pixmap = window.grab()
            suffix = f"_{args.theme}" if args.theme else ""
            target = out_dir / f"{screen_name}{suffix}.png"
            ok = pixmap.save(str(target), "PNG")
            if not ok:
                raise RuntimeError(f"Failed to save screenshot to {target}")
            print(f"CAPTURED {target} ({pixmap.width()}x{pixmap.height()})")

        window.close()
        qt_app.processEvents()
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
