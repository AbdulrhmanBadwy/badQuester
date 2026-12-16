"""Zero-dependency asynchronous tactical sound manager for badQuester UI."""

from __future__ import annotations

from collections import deque
import ctypes
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import threading
import time
from typing import Callable
import wave

from src.ui_shared.assets import resolve_asset_path

try:
    import winsound as _winsound
except ImportError:  # Non-Windows platforms
    _winsound = None  # type: ignore[assignment]

if sys.platform == "win32":
    from ctypes import wintypes as _wintypes
else:
    _wintypes = None  # type: ignore[assignment]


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


def load_trimmed_pcm_44k_stereo(
    wav_path: Path,
    *,
    onset_threshold: int = 900,
    lead_in_frames: int = 44,
) -> bytes | None:
    """Load a 44.1 kHz 16-bit WAV into stereo PCM bytes and trim silent leading pre-roll.

    Returns None if the file uses an unsupported sample rate or bit depth so callers
    can gracefully fall back to the OS filename player.
    """
    try:
        with wave.open(str(wav_path), "rb") as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            nframes = wf.getnframes()
            if sampwidth != 2 or framerate != 44100 or channels not in (1, 2) or nframes <= 0:
                return None
            raw = wf.readframes(nframes)
    except (OSError, wave.Error, EOFError):
        return None

    actual_frames = len(raw) // (sampwidth * channels)
    if actual_frames <= 0:
        return None

    if channels == 1:
        mono_samples = struct.unpack(f"<{actual_frames}h", raw[: actual_frames * 2])
        interleaved: list[int] = []
        for sample in mono_samples:
            interleaved.append(sample)
            interleaved.append(sample)
        stereo_samples: tuple[int, ...] | list[int] = interleaved
        stereo_bytes = struct.pack(f"<{actual_frames * 2}h", *interleaved)
    else:
        stereo_bytes = raw[: actual_frames * 4]
        stereo_samples = struct.unpack(f"<{actual_frames * 2}h", stereo_bytes)

    first_onset: int | None = None
    for frame_idx in range(actual_frames):
        base = frame_idx * 2
        if (
            abs(stereo_samples[base]) >= onset_threshold
            or abs(stereo_samples[base + 1]) >= onset_threshold
        ):
            first_onset = frame_idx
            break

    if first_onset is not None and first_onset > lead_in_frames:
        start_frame = max(0, first_onset - lead_in_frames)
        stereo_bytes = stereo_bytes[start_frame * 4 :]

    return stereo_bytes if stereo_bytes else None


if sys.platform == "win32" and _wintypes is not None:

    class _WAVEFORMATEX(ctypes.Structure):
        _fields_ = [
            ("wFormatTag", _wintypes.WORD),
            ("nChannels", _wintypes.WORD),
            ("nSamplesPerSec", _wintypes.DWORD),
            ("nAvgBytesPerSec", _wintypes.DWORD),
            ("nBlockAlign", _wintypes.WORD),
            ("wBitsPerSample", _wintypes.WORD),
            ("cbSize", _wintypes.WORD),
        ]

    class _WAVEHDR(ctypes.Structure):
        _fields_ = [
            ("lpData", ctypes.c_char_p),
            ("dwBufferLength", _wintypes.DWORD),
            ("dwBytesRecorded", _wintypes.DWORD),
            ("dwUser", ctypes.c_size_t),
            ("dwFlags", _wintypes.DWORD),
            ("dwLoops", _wintypes.DWORD),
            ("lpNext", ctypes.c_void_p),
            ("reserved", ctypes.c_size_t),
        ]


class _WinMMPersistentPlayer:
    """Keeps a warm 44.1 kHz 16-bit stereo WinMM HWAVEOUT stream and pinned RAM buffers.

    Eliminates the ~500 ms WASAPI session creation penalty and disk I/O paid by
    `winsound.PlaySound(..., SND_FILENAME | SND_ASYNC)` on Windows.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._winmm = None
        self._hwo = None
        self._closed = False
        # resolved_path -> ((mtime_ns, size), pinned_char_array, _WAVEHDR)
        self._buffers: dict[Path, tuple[tuple[int, int], ctypes.Array[ctypes.c_char], object]] = {}
        self._silence_entry: tuple[ctypes.Array[ctypes.c_char], object] | None = None

        if sys.platform == "win32" and _wintypes is not None:
            try:
                winmm = ctypes.WinDLL("winmm")
                winmm.waveOutOpen.argtypes = [
                    ctypes.POINTER(_wintypes.HANDLE),
                    _wintypes.UINT,
                    ctypes.POINTER(_WAVEFORMATEX),
                    ctypes.c_size_t,
                    ctypes.c_size_t,
                    _wintypes.DWORD,
                ]
                winmm.waveOutOpen.restype = _wintypes.UINT
                winmm.waveOutPrepareHeader.argtypes = [
                    _wintypes.HANDLE,
                    ctypes.POINTER(_WAVEHDR),
                    _wintypes.UINT,
                ]
                winmm.waveOutPrepareHeader.restype = _wintypes.UINT
                winmm.waveOutUnprepareHeader.argtypes = [
                    _wintypes.HANDLE,
                    ctypes.POINTER(_WAVEHDR),
                    _wintypes.UINT,
                ]
                winmm.waveOutUnprepareHeader.restype = _wintypes.UINT
                winmm.waveOutWrite.argtypes = [
                    _wintypes.HANDLE,
                    ctypes.POINTER(_WAVEHDR),
                    _wintypes.UINT,
                ]
                winmm.waveOutWrite.restype = _wintypes.UINT
                winmm.waveOutReset.argtypes = [_wintypes.HANDLE]
                winmm.waveOutReset.restype = _wintypes.UINT
                winmm.waveOutClose.argtypes = [_wintypes.HANDLE]
                winmm.waveOutClose.restype = _wintypes.UINT
                self._winmm = winmm
            except Exception:
                self._winmm = None

    @property
    def is_supported(self) -> bool:
        return self._winmm is not None and not self._closed

    def warmup(self, sounds_dir: Path) -> None:
        if not self.is_supported:
            return
        # Decode & trim PCM buffers before taking the device lock
        decoded: list[tuple[Path, tuple[int, int], bytes]] = []
        for filename in SOUND_FILES.values():
            wav_path = (sounds_dir / filename).resolve()
            try:
                st = wav_path.stat()
            except OSError:
                continue
            pcm = load_trimmed_pcm_44k_stereo(wav_path)
            if pcm is not None:
                decoded.append((wav_path, (st.st_mtime_ns, st.st_size), pcm))

        with self._lock:
            if self._closed or self._winmm is None or _wintypes is None:
                return
            if not self._ensure_open_locked():
                return
            for wav_path, sig, pcm in decoded:
                if wav_path not in self._buffers:
                    self._prepare_buffer_locked(wav_path, sig, pcm)

            # Submit 10 ms of silence to wake WASAPI audio session immediately
            if self._silence_entry is None and self._hwo is not None:
                silence_buf = ctypes.create_string_buffer(441 * 4)
                silence_hdr = _WAVEHDR(
                    ctypes.cast(silence_buf, ctypes.c_char_p),
                    len(silence_buf),
                    0,
                    0,
                    0,
                    0,
                    None,
                    0,
                )
                rc = self._winmm.waveOutPrepareHeader(
                    self._hwo,
                    ctypes.byref(silence_hdr),
                    ctypes.sizeof(_WAVEHDR),
                )
                if rc == 0:
                    self._silence_entry = (silence_buf, silence_hdr)
                    self._winmm.waveOutWrite(
                        self._hwo,
                        ctypes.byref(silence_hdr),
                        ctypes.sizeof(_WAVEHDR),
                    )

    def _ensure_open_locked(self) -> bool:
        if self._hwo is not None:
            return True
        if self._closed or self._winmm is None or _wintypes is None:
            return False
        wfx = _WAVEFORMATEX(1, 2, 44100, 44100 * 4, 4, 16, 0)
        hwo = _wintypes.HANDLE()
        rc = self._winmm.waveOutOpen(
            ctypes.byref(hwo),
            _wintypes.UINT(0xFFFFFFFF),
            ctypes.byref(wfx),
            0,
            0,
            0,
        )
        if rc != 0 or not hwo.value:
            return False
        self._hwo = hwo
        return True

    def _prepare_buffer_locked(
        self,
        resolved_path: Path,
        sig: tuple[int, int],
        pcm: bytes,
    ) -> object | None:
        if self._hwo is None or self._winmm is None:
            return None
        old = self._buffers.pop(resolved_path, None)
        if old is not None:
            _old_sig, _old_buf, old_hdr = old
            self._winmm.waveOutUnprepareHeader(
                self._hwo,
                ctypes.byref(old_hdr),  # type: ignore[arg-type]
                ctypes.sizeof(_WAVEHDR),
            )
        buf = ctypes.create_string_buffer(pcm, len(pcm))
        hdr = _WAVEHDR(
            ctypes.cast(buf, ctypes.c_char_p),
            len(pcm),
            0,
            0,
            0,
            0,
            None,
            0,
        )
        rc = self._winmm.waveOutPrepareHeader(
            self._hwo,
            ctypes.byref(hdr),
            ctypes.sizeof(_WAVEHDR),
        )
        if rc != 0:
            return None
        self._buffers[resolved_path] = (sig, buf, hdr)
        return hdr

    def play(self, wav_path: Path) -> bool:
        """Play `wav_path` immediately from pinned RAM on the persistent HWAVEOUT stream."""
        if not self.is_supported or self._winmm is None:
            return False
        if not self._lock.acquire(blocking=False):
            return False
        try:
            if self._closed or not self._ensure_open_locked() or self._hwo is None:
                return False
            resolved = wav_path.resolve()
            try:
                st = resolved.stat()
            except OSError:
                return False
            sig = (st.st_mtime_ns, st.st_size)

            cached = self._buffers.get(resolved)
            if cached is not None and cached[0] == sig:
                hdr = cached[2]
            else:
                pcm = load_trimmed_pcm_44k_stereo(resolved)
                if pcm is None:
                    return False
                self._winmm.waveOutReset(self._hwo)
                hdr = self._prepare_buffer_locked(resolved, sig, pcm)
                if hdr is None:
                    return False

            self._winmm.waveOutReset(self._hwo)
            rc = self._winmm.waveOutWrite(
                self._hwo,
                ctypes.byref(hdr),  # type: ignore[arg-type]
                ctypes.sizeof(_WAVEHDR),
            )
            return rc == 0
        finally:
            self._lock.release()

    def purge(self) -> None:
        """Immediately stop any currently playing buffer while keeping HWAVEOUT warm."""
        if self._winmm is None:
            return
        if self._lock.acquire(blocking=False):
            try:
                if self._hwo is not None and not self._closed:
                    self._winmm.waveOutReset(self._hwo)
            finally:
                self._lock.release()

    def close(self) -> None:
        """Release all prepared headers and close the persistent HWAVEOUT device."""
        if self._winmm is None:
            return
        with self._lock:
            self._closed = True
            if self._hwo is None:
                return
            try:
                self._winmm.waveOutReset(self._hwo)
                for _sig, _buf, hdr in self._buffers.values():
                    self._winmm.waveOutUnprepareHeader(
                        self._hwo,
                        ctypes.byref(hdr),  # type: ignore[arg-type]
                        ctypes.sizeof(_WAVEHDR),
                    )
                self._buffers.clear()
                if self._silence_entry is not None:
                    _sbuf, shdr = self._silence_entry
                    self._winmm.waveOutUnprepareHeader(
                        self._hwo,
                        ctypes.byref(shdr),  # type: ignore[arg-type]
                        ctypes.sizeof(_WAVEHDR),
                    )
                    self._silence_entry = None
                self._winmm.waveOutClose(self._hwo)
            except Exception:
                pass
            finally:
                self._hwo = None


def _default_audio_backend(wav_path: Path) -> None:
    """Play a `.wav` file asynchronously without blocking the UI event loop."""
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


class _AudioWorker:
    """Serialize device access off the GUI thread. Never hold the queue lock during I/O."""

    CAPACITY = 8

    def __init__(self, sounds_dir: Path) -> None:
        self._condition = threading.Condition()
        self._pending: deque[Path] = deque(maxlen=self.CAPACITY)
        self._purging = False
        self._closed = False
        self.thread = threading.Thread(
            target=self._run, args=(sounds_dir,), name="badQuester-Audio", daemon=True,
        )
        self.thread.start()

    def submit(self, path: Path) -> None:
        with self._condition:
            if not self._closed:
                # Discard the oldest stale effect when the device falls behind.
                self._pending.append(path)
                self._condition.notify()

    def purge(self, *, close: bool = False) -> None:
        with self._condition:
            self._closed |= close
            self._pending.clear()
            self._purging = True
            self._condition.notify()

    def _run(self, sounds_dir: Path) -> None:
        player = _WinMMPersistentPlayer()
        try:
            try:
                player.warmup(sounds_dir)
            except Exception:
                pass  # Device unavailable. Individual sounds can still use the fallback.
            while True:
                with self._condition:
                    self._condition.wait_for(lambda: self._purging or self._pending)
                    stop = self._closed
                    path = None if self._purging else self._pending.popleft()
                    self._purging = False
                try:
                    if path is None:
                        player.purge()
                        if _winsound is not None:
                            _winsound.PlaySound(None, _winsound.SND_PURGE)
                    elif not player.play(path):
                        _default_audio_backend(path)
                except Exception:
                    pass  # An audio error must not disable subsequent submissions.
                if stop:
                    break
        finally:
            player.close()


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
        self._worker: _AudioWorker | None = None
        self._closed = False
        self._sync_worker()

    def _sync_worker(self) -> None:
        if self._closed or self._backend is not None or sys.platform != "win32":
            return
        if self._enabled and self._audible:
            if self._worker is None:
                self._worker = _AudioWorker(self._sounds_dir)
        elif self._worker is not None:
            self._worker.purge()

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
        self._sync_worker()

    @property
    def audible(self) -> bool:
        return self._audible

    def set_audible(self, audible: bool) -> None:
        self._audible = bool(audible)
        self._sync_worker()

    def close(self) -> None:
        """Discard pending playback and request asynchronous device teardown."""
        self._closed = True
        if self._worker is not None:
            self._worker.purge(close=True)
            self._worker = None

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
        if self._closed or not self._enabled:
            return False

        canonical = SOUND_ALIASES.get(kind, kind)
        spec = SOUND_SLOTS.get(canonical)
        if spec is None:
            return False

        filename, priority, lock_duration = spec
        wav_path = self._sounds_dir / filename
        if self._worker is None and not wav_path.is_file():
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
                if self._worker is not None:
                    self._worker.submit(wav_path)
                else:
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
