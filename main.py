"""Application entry point for badQuester."""

from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox

from src.storage.json_manager import JsonManager, StorageError
from src.ui.app import BadQuesterApp


def main(data_file: Path | str | None = None) -> int:
    """Initialize storage, load/validate data.json, and launch the Tkinter UI."""
    storage = JsonManager(file_path=data_file)
    try:
        app_data = storage.load()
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

    app = BadQuesterApp(player_name=app_data.player.name)
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
