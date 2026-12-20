"""Application entry point for badQuester with PySide6."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys
from typing import Callable

from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage.json_manager import JsonManager, StorageError
from src.ui_shared.app_identity import APP_NAME
from src.ui_shared.i18n.en import SHELL, storage_error_text


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--data-file", dest="data_file", default=None)
    parser.add_argument("--smoke", dest="smoke", action="store_true", default=False)
    args, _unknown = parser.parse_known_args(list(argv) if argv is not None else [])
    return args


def _format_storage_error_body(exc: StorageError) -> str:
    return storage_error_text(exc)


def main(
    data_file: Path | str | None = None,
    error_callback: Callable[[str, str], None] | None = None,
    run_loop: bool = True,
    argv: Sequence[str] | None = None,
) -> int:
    """Initialize storage & services, recalculate startup state, and launch UI."""
    args = _parse_args(argv)
    resolved_data_file = data_file if data_file is not None else args.data_file
    storage = JsonManager(file_path=resolved_data_file)

    quest_service = QuestService(storage)
    xp_service = XPService(storage)
    streak_service = StreakService(storage)
    statistics_service = StatisticsService(storage)
    achievement_service = AchievementService(storage)

    error_title = f"{APP_NAME} — {SHELL['startup_error']}"

    def _load_startup() -> tuple[str, str | None]:
        try:
            return storage.load().settings["language"], None
        except StorageError as exc:
            return "en", _format_storage_error_body(exc)

    from src.ui_qt.bootstrap import run_qt

    return run_qt(
        load_startup=_load_startup,
        error_title=error_title,
        quest_service=quest_service,
        xp_service=xp_service,
        streak_service=streak_service,
        statistics_service=statistics_service,
        achievement_service=achievement_service,
        data_file_path=storage.file_path,
        error_callback=error_callback,
        run_loop=run_loop and not args.smoke,
        smoke=bool(args.smoke),
        single_instance=bool(run_loop and not args.smoke),
    )


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
