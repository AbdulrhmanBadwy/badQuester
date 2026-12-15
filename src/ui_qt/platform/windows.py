"""Windows shell integration: AUMID, foreground activation, and installer AppMutex."""

from __future__ import annotations

import ctypes
import sys

from src.ui_shared.app_identity import APP_MUTEX_NAME, APP_USER_MODEL_ID

_ASFW_ANY = 0xFFFFFFFF
_ACTIVE_MUTEX_HANDLE: int | None = None


def set_app_user_model_id(aumid: str = APP_USER_MODEL_ID) -> bool:
    """Register the Windows AppUserModelID BEFORE creating QApplication().

    Ensures the taskbar groups the running process with its Start Menu / Desktop
    shortcuts and displays the badQuester icon instead of the Python icon.
    """
    if sys.platform != "win32":
        return False
    try:
        shell32 = ctypes.windll.shell32
        rc = shell32.SetCurrentProcessExplicitAppUserModelID(str(aumid))
        return int(rc) == 0
    except Exception:
        return False


def allow_set_foreground_window(process_id: int = _ASFW_ANY) -> bool:
    """Permit the primary instance to raise itself to the foreground on Windows."""
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        return bool(user32.AllowSetForegroundWindow(int(process_id)))
    except Exception:
        return False


def create_app_mutex(name: str = APP_MUTEX_NAME) -> int | None:
    """Create a named Win32 mutex so Inno Setup `AppMutex=` detects a running app."""
    global _ACTIVE_MUTEX_HANDLE
    if sys.platform != "win32":
        return None
    if _ACTIVE_MUTEX_HANDLE is not None:
        return _ACTIVE_MUTEX_HANDLE
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, str(name))
        if handle:
            _ACTIVE_MUTEX_HANDLE = int(handle)
            return _ACTIVE_MUTEX_HANDLE
    except Exception:
        return None
    return None


def release_app_mutex() -> None:
    """Release the named Win32 AppMutex handle on shutdown."""
    global _ACTIVE_MUTEX_HANDLE
    if sys.platform != "win32" or _ACTIVE_MUTEX_HANDLE is None:
        return
    try:
        ctypes.windll.kernel32.CloseHandle(_ACTIVE_MUTEX_HANDLE)
    except Exception:
        pass
    finally:
        _ACTIVE_MUTEX_HANDLE = None
