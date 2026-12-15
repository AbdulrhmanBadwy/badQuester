"""Application entry point for badQuester with parallel Tkinter / PySide6 UI switch."""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import os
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

DEFAULT_UI: str = "qt"  # v3.0.0 cutover; `--ui tk` stays available as fallback until v3.1.0
VALID_UIS: tuple[str, ...] = ("tk", "qt")


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--ui", dest="ui", default=None)
    parser.add_argument("--data-file", dest="data_file", default=None)
    parser.add_argument("--smoke", dest="smoke", action="store_true", default=False)
    args, _unknown = parser.parse_known_args(list(argv) if argv is not None else [])
    return args


def resolve_ui(
    explicit: str | None = None,
    cli_ui: str | None = None,
    env: Mapping[str, str] | None = None,
) -> str:
    """Resolve active UI backend with precedence: explicit > --ui > BADQUESTER_UI > DEFAULT_UI."""
    env_map = env if env is not None else os.environ
    raw = explicit or cli_ui or env_map.get("BADQUESTER_UI") or DEFAULT_UI
    normalized = str(raw).strip().lower()
    if normalized not in VALID_UIS:
        raise ValueError(
            f"Unsupported UI backend {raw!r}. Expected one of: {', '.join(VALID_UIS)}."
        )
    return normalized


def _format_storage_error_body(exc: StorageError) -> str:
    return (
        f"Could not load application data safely:\n\n{exc}\n\n"
        "Your existing data file was NOT overwritten. "
        "Please fix or back up 'data.json' before restarting."
    )


def main(
    data_file: Path | str | None = None,
    error_callback: Callable[[str, str], None] | None = None,
    run_loop: bool = True,
    ui: str | None = None,
    argv: Sequence[str] | None = None,
) -> int:
    """Initialize storage & services, recalculate startup state, and launch UI."""
    args = _parse_args(argv)
    ui_choice = resolve_ui(explicit=ui, cli_ui=args.ui)
    resolved_data_file = data_file if data_file is not None else args.data_file
    storage = JsonManager(file_path=resolved_data_file)

    quest_service = QuestService(storage)
    xp_service = XPService(storage)
    streak_service = StreakService(storage)
    statistics_service = StatisticsService(storage)
    achievement_service = AchievementService(storage)

    error_title = "badQuester — Data Error"

    if ui_choice == "qt":
        def _load_storage_error() -> str | None:
            try:
                storage.load()
                return None
            except StorageError as exc:
                return _format_storage_error_body(exc)

        from src.ui_qt.bootstrap import run_qt

        return run_qt(
            load_storage_error=_load_storage_error,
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

    # Legacy Tkinter UI path (zero PySide6 imports)
    try:
        storage.load()
    except StorageError as exc:
        error_body = _format_storage_error_body(exc)
        if error_callback is not None:
            error_callback(error_title, error_body)
        else:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(error_title, error_body)
            root.destroy()
        return 1

    from src.ui.app import BadQuesterApp

    app = BadQuesterApp(
        quest_service=quest_service,
        xp_service=xp_service,
        streak_service=streak_service,
        statistics_service=statistics_service,
        achievement_service=achievement_service,
    )
    if run_loop and not args.smoke:
        app.run()
    else:
        app.update_idletasks()
        app.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
