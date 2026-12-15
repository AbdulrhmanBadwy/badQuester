"""Backward-compatible alias: implementation lives in `src.ui_shared.sound`."""

from __future__ import annotations

import sys

from src.ui_shared import sound as _shared_sound

sys.modules[__name__] = _shared_sound
