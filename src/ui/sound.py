"""Zero-dependency asynchronous tactical sound manager for badQuester UI."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Callable

from src.ui.theme import resolve_asset_path

try:
    import winsound as _winsound
except ImportError:  # Non-Windows platforms
    _winsound = None  # type: ignore[assignment]


# slot_key -> (wav_filename, priority_rank, lock_duration_seconds)
SOUND_SLOTS: dict[str, tuple[str, int, float]] = {
    "click": ("click.wav", 1, 0.0),
    "subtask_complete": ("subtask_complete.wav", 2, 0.24),
    "error": ("error.wav", 3, 0.45),
    "delete": ("delete.wav", 3, 0.55),
    "create_task": ("create_task.wav", 4, 0.70),
    "quest_complete": ("quest_complete.wav", 4, 0.85),
    "level_up": ("levelup.wav", 5, 1.05),
    "achievement_unlock": ("new_achievement_gain.wav", 6, 1.60),
}

SOUND_ALIASES: dict[str, str] = {
    "subtask_check": "subtask_complete",
    "delete_error": "error",
}

SOUND_FILES: dict[str, str] = {k: v[0] for k, v in SOUND_SLOTS.items()}


def _default_audio_backend(wav_path: Path) -> None:
    """Play a `.wav` file asynchronously without blocking the Tkinter mainloop."""
    if _winsound is not None:
        flags = (
            _winsound.SND_FILENAME
            | _winsound.SND_ASYNC
            | _winsound.SND_NODEFAULT
        )
        _winsound.PlaySound(str(wav_path), flags)
        return

    # Optional non-blocking standard-OS CLI fallback on macOS / Linux
    if sys.platform == "darwin" and shutil.which("afplay"):
        subprocess.Popen(
            ["afplay", str(wav_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    elif shutil.which("aplay"):
        subprocess.Popen(
            ["aplay", "-q", str(wav_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


class SoundManager:
    """Manages Neo-Brutalist UI sound playback, mute state, and priority protection."""

    MAX_HISTORY: int = 32

    def __init__(
        self,
        *,
        enabled: bool = True,
        audible: bool = False,
        sounds_dir: Path | None = None,
        backend: Callable[[Path], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._enabled: bool = bool(enabled)
        self._audible: bool = bool(audible)
        self._sounds_dir: Path = (
            Path(sounds_dir) if sounds_dir is not None else resolve_asset_path("sounds")
        )
        self._backend: Callable[[Path], None] | None = backend
        self._clock: Callable[[], float] = clock

        self._active_priority: int = 0
        self._lock_until: float = 0.0
        self._last_kind: str | None = None
        self._last_played_at: float = 0.0
        self.history: list[str] = []

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        if not self._enabled:
            self._active_priority = 0
            self._lock_until = 0.0
            self._last_kind = None
            self._last_played_at = 0.0
            if self._audible and _winsound is not None:
                try:
                    _winsound.PlaySound(None, _winsound.SND_PURGE)
                except Exception:
                    pass

    @property
    def audible(self) -> bool:
        return self._audible

    def set_audible(self, audible: bool) -> None:
        self._audible = bool(audible)

    @property
    def sounds_dir(self) -> Path:
        return self._sounds_dir

    def sound_path(self, kind: str) -> Path | None:
        canonical = SOUND_ALIASES.get(kind, kind)
        spec = SOUND_SLOTS.get(canonical)
        if spec is None:
            return None
        return self._sounds_dir / spec[0]

    def clear_history(self) -> None:
        self.history.clear()
        self._last_kind = None
        self._last_played_at = 0.0

    def reset_priority_lock(self) -> None:
        self._active_priority = 0
        self._lock_until = 0.0

    def was_just_played(self, kind: str, within_seconds: float = 0.05) -> bool:
        """Return True if `kind` was accepted for playback within the last `within_seconds`."""
        canonical = SOUND_ALIASES.get(kind, kind)
        if self._last_kind != canonical:
            return False
        elapsed = self._clock() - self._last_played_at
        return 0.0 <= elapsed <= within_seconds

    def play(self, kind: str) -> bool:
        """Play sound slot `kind` if enabled, present on disk, and not blocked by higher priority.

        Returns True if the sound was accepted for playback, or False if muted/missing/suppressed.
        """
        if not self._enabled:
            return False

        canonical = SOUND_ALIASES.get(kind, kind)
        spec = SOUND_SLOTS.get(canonical)
        if spec is None:
            return False

        filename, priority, lock_duration = spec
        wav_path = self._sounds_dir / filename
        if not wav_path.is_file():
            return False

        now = self._clock()
        if now < self._lock_until and priority < self._active_priority:
            return False

        if lock_duration > 0.0:
            self._active_priority = priority
            self._lock_until = now + lock_duration
        else:
            self._active_priority = priority
            self._lock_until = now

        self._last_kind = canonical
        self._last_played_at = now
        self.history.append(canonical)
        if len(self.history) > self.MAX_HISTORY:
            del self.history[0 : len(self.history) - self.MAX_HISTORY]

        try:
            if self._backend is not None:
                self._backend(wav_path)
            elif self._audible:
                _default_audio_backend(wav_path)
        except Exception:
            # Hardware or OS audio issues must never interrupt application execution
            return False

        return True


_ACTIVE_MANAGER: SoundManager | None = None


def set_active_sound_manager(manager: SoundManager | None) -> None:
    """Register the active application SoundManager singleton for UI controls."""
    global _ACTIVE_MANAGER
    _ACTIVE_MANAGER = manager


def get_active_sound_manager() -> SoundManager | None:
    """Return the currently registered SoundManager, if any."""
    return _ACTIVE_MANAGER


def play_ui_sound(kind: str) -> bool:
    """Convenience helper for widgets and screens to trigger a semantic UI sound."""
    if _ACTIVE_MANAGER is None:
        return False
    return _ACTIVE_MANAGER.play(kind)
