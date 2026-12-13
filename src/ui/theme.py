"""Google Stitch 'QUEST Neo-Brutalist Productivity Center' design tokens for Tkinter."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import sys
import tkinter as tk
from tkinter import font as tkfont

# ---------------------------------------------------------------------------
# Color Palette (Exact Stitch Manifest Tokens)
# ---------------------------------------------------------------------------
CREAM_BG = "#FAF7F0"           # Warm archival cream page background (default)
PAPER_BG = "#FFFFFF"           # High-contrast paper page background
MAIN_BG = CREAM_BG             # Legacy default constant
CARD_BG = "#FFFFFF"            # Crisp white card/sidebar surface
SECONDARY_BG = "#F3F4F6"       # Neutral light gray track/hover surface
INK = "#0A0A0A"                # Razor-sharp borders, text, hard offset shadows
ON_INK = "#FFFFFF"
PRIMARY_YELLOW = "#FFD400"     # High-voltage yellow focal accent
ON_PRIMARY_YELLOW = "#0A0A0A"
SECONDARY_BLUE = "#2563EB"     # Active status badge fill
ON_SECONDARY_BLUE = "#FFFFFF"
SUCCESS_GREEN = "#16A34A"      # Completed indicator / progress fill
SUCCESS_BG = "#DCFCE7"         # Completed badge / card surface
ON_SUCCESS_BG = "#0A0A0A"
ERROR_RED = "#DC2626"          # Destructive action / hard difficulty / overdue accent
ON_ERROR_RED = "#FFFFFF"
ERROR_BG = "#FEE2E2"           # Error / high-difficulty / overdue badge surface
ON_ERROR_BG = "#0A0A0A"
MUTED_INK = "#525252"          # Subtle secondary copy
MODAL_BACKDROP_BG = "#E5E2DA"  # Crisp tactile Neo-Brutalist overlay backdrop

# Border & Shadow Constants (0px radius, 2px solid borders, hard offset shadows)
BORDER_WIDTH = 2
CARD_SHADOW_OFFSET = 4
CONTROL_SHADOW_OFFSET = 2
SIDEBAR_WIDTH = 252


class ThemePalette:
    """Runtime theme mode switcher ('cream' vs 'paper' from Stitch Settings)."""

    _mode: str = "cream"

    @classmethod
    def mode(cls) -> str:
        return cls._mode

    @classmethod
    def set_mode(cls, mode: str) -> None:
        cls._mode = "paper" if str(mode).lower() == "paper" else "cream"

    @classmethod
    def main_bg(cls) -> str:
        return PAPER_BG if cls._mode == "paper" else CREAM_BG

    @classmethod
    def input_bg(cls) -> str:
        return SECONDARY_BG if cls._mode == "paper" else CREAM_BG


def get_main_bg() -> str:
    """Return active page canvas background (#FAF7F0 cream or #FFFFFF paper)."""
    return ThemePalette.main_bg()


def get_input_bg() -> str:
    """Return subtle input field background matching active theme mode."""
    return ThemePalette.input_bg()


class ThemeFonts:
    """Resolves Stitch font families (Space Grotesk, Plus Jakarta Sans, JetBrains Mono)
    with crisp cross-platform fallbacks when Google Fonts are not installed locally.
    """

    _initialized: bool = False
    headline_family: str = "Segoe UI"
    body_family: str = "Segoe UI"
    mono_family: str = "Consolas"

    @classmethod
    def init_for_root(cls, root: tk.Misc) -> None:
        """Inspect available OS font families once a Tk root exists."""
        if cls._initialized:
            return
        try:
            available = {name.lower(): name for name in tkfont.families(root)}
        except tk.TclError:
            return

        for candidate in ("Space Grotesk", "Segoe UI", "Arial"):
            if candidate.lower() in available:
                cls.headline_family = available[candidate.lower()]
                break

        for candidate in ("Plus Jakarta Sans", "Segoe UI", "Arial"):
            if candidate.lower() in available:
                cls.body_family = available[candidate.lower()]
                break

        for candidate in ("JetBrains Mono", "Cascadia Mono", "Consolas", "Courier New"):
            if candidate.lower() in available:
                cls.mono_family = available[candidate.lower()]
                break

        cls._initialized = True

    @classmethod
    def display_lg(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 22, "bold")

    @classmethod
    def headline_lg(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 18, "bold")

    @classmethod
    def headline_md(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 14, "bold")

    @classmethod
    def headline_sm(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 12, "bold")

    @classmethod
    def label_eyebrow(cls) -> tuple[str, int, str]:
        return (cls.headline_family, 9, "bold")

    @classmethod
    def label_md(cls) -> tuple[str, int, str]:
        return (cls.body_family, 10, "bold")

    @classmethod
    def body_lg(cls) -> tuple[str, int]:
        return (cls.body_family, 11)

    @classmethod
    def body_md(cls) -> tuple[str, int]:
        return (cls.body_family, 10)

    @classmethod
    def body_sm(cls) -> tuple[str, int]:
        return (cls.body_family, 9)

    @classmethod
    def body_sm_strike(cls) -> tuple[str, int, str]:
        return (cls.body_family, 10, "overstrike")

    @classmethod
    def mono_lg(cls) -> tuple[str, int, str]:
        return (cls.mono_family, 20, "bold")

    @classmethod
    def mono_md(cls) -> tuple[str, int, str]:
        return (cls.mono_family, 12, "bold")

    @classmethod
    def mono_sm(cls) -> tuple[str, int, str]:
        return (cls.mono_family, 9, "bold")


# ---------------------------------------------------------------------------
# Editorial Formatting Helpers (Stitch Voice & Content Strategy)
# ---------------------------------------------------------------------------

def format_xp(xp_value: int, signed: bool = False) -> str:
    """Format XP with comma separators and XP suffix (e.g., '12,450 XP' or '+25 XP')."""
    prefix = "+" if signed and xp_value >= 0 else ""
    return f"{prefix}{xp_value:,} XP"


def format_editorial_date(value: str | date | datetime | None = None) -> str:
    """Format a date or ISO timestamp as uppercase editorial text (e.g., 'DEC 07, 2026')."""
    if value is None:
        target = date.today()
    elif isinstance(value, datetime):
        target = value.date()
    elif isinstance(value, date):
        target = value
    else:
        try:
            if "T" in value or " " in value:
                target = datetime.fromisoformat(value).date()
            else:
                target = date.fromisoformat(value)
        except ValueError:
            return str(value).upper()
    return target.strftime("%b %d, %Y").upper()


def format_short_month_day(value: str | date | datetime) -> str:
    """Format a date or ISO timestamp as short uppercase month/day (e.g., 'DEC 06')."""
    if isinstance(value, datetime):
        target = value.date()
    elif isinstance(value, date):
        target = value
    else:
        try:
            if "T" in value or " " in value:
                target = datetime.fromisoformat(value).date()
            else:
                target = date.fromisoformat(value)
        except ValueError:
            return str(value).upper()
    return target.strftime("%b %d").upper()


def format_deadline_caption(
    deadline: str | None,
    today: date | None = None,
) -> tuple[str, str]:
    """Return (caption_text, urgency_state) for an active quest's deadline."""
    if not deadline:
        return "", "none"
    ref = today if today is not None else date.today()
    try:
        due = date.fromisoformat(deadline)
    except ValueError:
        return f"DUE {deadline.upper()}", "scheduled"

    short_due = due.strftime("%b %d").upper()
    days_left = (due - ref).days
    if days_left < 0:
        return f"OVERDUE · {short_due}", "overdue"
    if days_left == 0:
        return f"DUE TODAY · {short_due}", "due_soon"
    if days_left == 1:
        return f"1D LEFT · {short_due}", "due_soon"
    return f"DUE {short_due}", "scheduled"


def format_header_dateline(now: datetime | None = None) -> str:
    """Format top header dateline (e.g., 'MON, DEC 07, 2026 · COMMAND CENTER')."""
    target = now if now is not None else datetime.now()
    return f"{target.strftime('%a, %b %d, %Y').upper()} · COMMAND CENTER"


def greeting_for_time(player_name: str, now: datetime | None = None) -> str:
    """Build Stitch tactical time-of-day greeting (e.g., 'GOOD AFTERNOON, PLAYER')."""
    target = now if now is not None else datetime.now()
    hour = target.hour
    if hour < 12:
        salutation = "GOOD MORNING"
    elif hour < 18:
        salutation = "GOOD AFTERNOON"
    else:
        salutation = "GOOD EVENING"
    return f"{salutation}, {player_name.upper()}"


def player_initials(player_name: str) -> str:
    """Extract 1–2 uppercase initials for the top-right operator avatar chip."""
    parts = [part for part in player_name.strip().split() if part]
    if not parts:
        return "OP"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def resolve_asset_path(*parts: str) -> Path:
    """Resolve a path inside `assets/` for both source runs and PyInstaller `--onefile` builds."""
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base_dir.joinpath("assets", *parts)


def difficulty_badge_variant(difficulty: str) -> str:
    """Map quest difficulty to a Stitch semantic badge variant."""
    mapping = {
        "Hard": "error",
        "Medium": "yellow",
        "Easy": "neutral",
    }
    return mapping.get(difficulty, "neutral")
