"""PySide6 test package — forces offscreen QPA before any PySide6 import."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
