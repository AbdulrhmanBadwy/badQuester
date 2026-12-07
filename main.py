"""Application entry point for badQuester."""

from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox

from src.services import (
    QuestService,
    StatisticsService,
    StreakService,
    XPService,
)
from src.storage.json_manager import JsonManager, StorageError
from src.ui.app import BadQuesterApp


def main(data_file: Path | str | None = None) -> int:
    """Initialize storage & services, recalculate startup state, and launch UI."""
    storage = JsonManager(file_path=data_file)
    try:
        storage.load()
    except StorageError as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "badQuester — Data Error",
            f"Could not load application data safely:\n\n{exc}\n\n"
            "Your existing data file was NOT overwritten. "
            "Please fix or back up 'data.json' before restarting.",
        )
        root.destroy()
        return 1

    quest_service = QuestService(storage)
    xp_service = XPService(storage)
    streak_service = StreakService(storage)
    statistics_service = StatisticsService(storage)

    app = BadQuesterApp(
        quest_service=quest_service,
        xp_service=xp_service,
        streak_service=streak_service,
        statistics_service=statistics_service,
    )
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
