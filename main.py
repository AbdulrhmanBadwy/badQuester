"""Application entry point for badQuester."""

from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox
from typing import Callable

from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage.json_manager import JsonManager, StorageError
from src.ui.app import BadQuesterApp


def main(
    data_file: Path | str | None = None,
    error_callback: Callable[[str, str], None] | None = None,
    run_loop: bool = True,
) -> int:
    """Initialize storage & services, recalculate startup state, and launch UI."""
    storage = JsonManager(file_path=data_file)
    try:
        storage.load()
    except StorageError as exc:
        error_title = "badQuester — Data Error"
        error_body = (
            f"Could not load application data safely:\n\n{exc}\n\n"
            "Your existing data file was NOT overwritten. "
            "Please fix or back up 'data.json' before restarting."
        )
        if error_callback is not None:
            error_callback(error_title, error_body)
        else:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(error_title, error_body)
            root.destroy()
        return 1

    quest_service = QuestService(storage)
    xp_service = XPService(storage)
    streak_service = StreakService(storage)
    statistics_service = StatisticsService(storage)
    achievement_service = AchievementService(storage)

    app = BadQuesterApp(
        quest_service=quest_service,
        xp_service=xp_service,
        streak_service=streak_service,
        statistics_service=statistics_service,
        achievement_service=achievement_service,
    )
    if run_loop:
        app.run()
    else:
        app.update_idletasks()
        app.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
