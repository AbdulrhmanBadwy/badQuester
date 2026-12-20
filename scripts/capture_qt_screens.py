"""Dev tool: capture offscreen PNG screenshots of PySide6 screens for visual parity review."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
import os
from pathlib import Path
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
from src.ui_qt.localization import configure_arabic_application  # noqa: E402
from src.ui_qt.theme import QtFonts  # noqa: E402
from src.ui_shared.screens import SCREEN_NAMES  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture offscreen PNGs of badQuester Qt screens.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--seed-demo", action="store_true", help="Use an isolated demo workspace.")
    source.add_argument(
        "--data-file",
        default=None,
        help="Path to an isolated synthetic save (if omitted, seeds temporary demo data).",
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
    now = datetime.combine(today, datetime.min.time())
    created = now - timedelta(days=21)
    storage.initialize_if_missing(now=created)
    service = QuestService(storage)
    service.update_player_profile(
        "سارة أحمد", handle="@sara_dev", role_title="مهندسة برمجيات · API Lead",
        email="sara@example.invalid",
    )
    service.update_preferences(sound_enabled=False)
    for offset, title in enumerate(("نشر ملاحظات الإصدار API v1", "مراجعة دليل المستخدم",
                                    "اختبار عميل iOS 17", "تحديث أمثلة Python", "مراجعة خطة الإصدار")):
        done = service.create_quest(title, "Programming", "Easy", now=created)
        service.complete_quest(done.id, now=now - timedelta(days=offset))
    daily = service.create_daily_quest(
        "قراءة يومية ومراجعة قائمة Issues", "Reading", "Easy",
        description="قراءة عشر صفحات ثم مراجعة طلبات الفريق في GitHub.", now=created,
    )
    for offset in (0, 1, 2, 4, 7):
        service.complete_daily_quest(daily.id, now=now - timedelta(days=offset))
    service.create_quest(
        "مراجعة توثيق API v2 والأمثلة", "Programming", "Medium", now=created,
        description="تدقيق خطوات المصادقة وروابط الأمثلة قبل تسليم الدليل للفريق.",
        start_date=(today - timedelta(days=5)).isoformat(),
        deadline=(today - timedelta(days=2)).isoformat(),
        subtask_titles=["مراجعة أمثلة Python وJavaScript", "التحقق من الروابط والأرقام 123"],
    )
    quest = service.create_quest(
        "إطلاق محدد الطلبات API v2", "Programming", "Hard", now=created,
        description="حماية الواجهة العامة وتوثيق سياسة إعادة المحاولة للعملاء.\n"
                    "اختبار HTTP 429 وRetry-After مع عميل iOS 17 قبل الإطلاق.",
        start_date=today.isoformat(),
        deadline=(today + timedelta(days=7)).isoformat(),
        subtask_titles=["دراسة المتطلبات Research 27", "اختبار ضغط الطلبات\nالتحقق من Retry-After"],
    )
    AchievementService(storage).evaluate_and_unlock(now=now)
    demo = storage.load()
    selected = next(item for item in demo.quests if item.id == quest.id)
    for index, item in enumerate(demo.quests, start=1):
        item.created_at = demo.player.created_at
        item.id = f"q_{index:08d}"
    storage.save(demo)
    return selected.id


def isolated_data_path(value: str) -> Path:
    """Reject real save names lexically, without resolving or probing either file."""
    def normalized(path: Path | str) -> str:
        return os.path.normcase(os.path.abspath(os.path.normpath(os.fspath(path))))

    roaming = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    protected = {normalized(REPO_ROOT / "data.json"), normalized(roaming / "badQuester" / "data.json")}
    candidate = os.path.abspath(os.path.expanduser(os.path.expandvars(value)))
    if normalized(candidate) in protected:
        raise ValueError("Capture requires an isolated synthetic save.")
    return Path(candidate)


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
    # Validate explicit input before output creation, temporary directories or storage access.
    explicit_data_path = isolated_data_path(args.data_file) if args.data_file is not None else None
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
        if explicit_data_path is not None:
            data_path = explicit_data_path
        else:
            assert tmp_ctx is not None
            data_path = Path(tmp_ctx.name) / "data.json"

        storage = JsonManager(data_path)
        demo_id = seed_demo(storage) if args.data_file is None else None
        storage.load()
        service = QuestService(storage)

        qt_app = QApplication.instance() or QApplication(sys.argv)
        configure_arabic_application(qt_app)
        QtFonts.init_fonts()
        QtFonts.apply_default(qt_app)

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
