"""DataFileWatcher — QFileSystemWatcher live reload ready for future external MCP writes."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal


class DataFileWatcher(QObject):
    """Watches `data.json` and its parent directory with debounced state-token checks.

    Handles atomic `os.replace()` swaps cleanly by re-adding the file path whenever
    the parent directory emits `directoryChanged`, and ignores internal app writes
    whose `get_state_token()` already matches the shell's last observed token.
    """

    externalChangeDetected = Signal()

    def __init__(
        self,
        data_file_path: Path,
        state_token_provider: Callable[[], tuple[object, ...]],
        last_known_token_provider: Callable[[], tuple[object, ...] | None],
        parent: QObject | None = None,
        *,
        debounce_ms: int = 150,
    ) -> None:
        super().__init__(parent)
        self._file_path = Path(data_file_path)
        self._dir_path = self._file_path.parent
        self._state_token_provider = state_token_provider
        self._last_known_token_provider = last_known_token_provider
        self._stopped = False

        self._watcher = QFileSystemWatcher(self)
        self._watcher.fileChanged.connect(self._on_fs_event)
        self._watcher.directoryChanged.connect(self._on_dir_event)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(max(20, int(debounce_ms)))
        self._debounce.timeout.connect(self._check_for_external_change)

        self._ensure_watches()

    def _ensure_watches(self) -> None:
        if self._stopped:
            return
        if self._dir_path.is_dir():
            dir_str = str(self._dir_path)
            if dir_str not in self._watcher.directories():
                self._watcher.addPath(dir_str)
        if self._file_path.is_file():
            file_str = str(self._file_path)
            if file_str not in self._watcher.files():
                self._watcher.addPath(file_str)

    def _on_dir_event(self, _path: str) -> None:
        if self._stopped:
            return
        self._ensure_watches()
        self._debounce.start()

    def _on_fs_event(self, path: str) -> None:
        if self._stopped:
            return
        if Path(path).name.endswith(".tmp"):
            return
        self._ensure_watches()
        self._debounce.start()

    def _check_for_external_change(self) -> None:
        if self._stopped or not self._file_path.is_file():
            return
        current_token = self._state_token_provider()
        known_token = self._last_known_token_provider()
        if known_token is not None and current_token == known_token:
            return
        self.externalChangeDetected.emit()

    def stop(self) -> None:
        self._stopped = True
        self._debounce.stop()
        files = self._watcher.files()
        if files:
            self._watcher.removePaths(files)
        dirs = self._watcher.directories()
        if dirs:
            self._watcher.removePaths(dirs)
