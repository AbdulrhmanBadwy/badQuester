"""Canonical application identity constants for badQuester."""

from __future__ import annotations

import getpass
import hashlib
import os

APP_NAME: str = "badQuester"
APP_VERSION: str = "3.2.0"
APP_PUBLISHER: str = "AbdulrhmanBadwy"
APP_USER_MODEL_ID: str = "AbdulrhmanBadwy.badQuester"
APP_MUTEX_NAME: str = "AbdulrhmanBadwy.badQuester.Mutex"


def _resolve_username(username: str | None = None) -> str:
    if username is not None and username.strip():
        return username.strip()
    try:
        resolved = getpass.getuser()
        if resolved:
            return resolved
    except Exception:
        pass
    return os.environ.get("USERNAME") or os.environ.get("USER") or "default"


def single_instance_key(username: str | None = None) -> str:
    """Return a per-user QLocalServer socket key scoped to the current OS user."""
    user_digest = hashlib.sha1(_resolve_username(username).encode("utf-8")).hexdigest()[:8]
    return f"{APP_USER_MODEL_ID}.{user_digest}"


SINGLE_INSTANCE_KEY: str = single_instance_key()
