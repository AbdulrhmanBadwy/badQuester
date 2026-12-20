"""Google Stitch 'QUEST Neo-Brutalist Productivity Center' design tokens."""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Color Palette (Exact Stitch Manifest Tokens — design-context/tokens.json)
# ---------------------------------------------------------------------------
CREAM_BG: str = "#FAF7F0"           # Warm archival cream page background (default)
PAPER_BG: str = "#FFFFFF"           # High-contrast paper page background
MAIN_BG: str = CREAM_BG             # Legacy default constant
CARD_BG: str = "#FFFFFF"            # Crisp white card/sidebar surface
SECONDARY_BG: str = "#F3F4F6"       # Neutral light gray track/hover surface
INK: str = "#0A0A0A"                # Razor-sharp borders, text, hard offset shadows
ON_INK: str = "#FFFFFF"
PRIMARY_YELLOW: str = "#FFD400"     # High-voltage yellow focal accent
ON_PRIMARY_YELLOW: str = "#0A0A0A"
SECONDARY_BLUE: str = "#2563EB"     # Active status badge fill
ON_SECONDARY_BLUE: str = "#FFFFFF"
SUCCESS_GREEN: str = "#16A34A"      # Completed indicator / progress fill
SUCCESS_BG: str = "#DCFCE7"         # Completed badge / card surface
ON_SUCCESS_BG: str = "#0A0A0A"
ERROR_RED: str = "#DC2626"          # Destructive action / hard difficulty / overdue accent
ON_ERROR_RED: str = "#FFFFFF"
ERROR_BG: str = "#FEE2E2"           # Error / high-difficulty / overdue badge surface
ON_ERROR_BG: str = "#0A0A0A"
MUTED_INK: str = "#525252"          # Subtle secondary copy
MODAL_BACKDROP_BG: str = "#E5E2DA"  # Crisp tactile Neo-Brutalist overlay backdrop

# ---------------------------------------------------------------------------
# Radius, Border, Shadow & Spacing Constants
# ---------------------------------------------------------------------------
BORDER_RADIUS: int = 0
BORDER_WIDTH: int = 2
CARD_SHADOW_OFFSET: int = 4
CONTROL_SHADOW_OFFSET: int = 2
SIDEBAR_WIDTH: int = 252

GUTTER_XS: int = 4
GUTTER_SM: int = 8
GUTTER_MD: int = 16
GUTTER_LG: int = 24
GUTTER_XL: int = 32
PAGE_MARGIN: int = 32
SECTION_GAP: int = 48

# ---------------------------------------------------------------------------
# Chart & Telemetry Tokens
# ---------------------------------------------------------------------------
GRAPH_GRID_COLOR: str = "#EBEBEB"
GRAPH_GRID_STEP: int = 24

CATEGORY_BAR_COLORS: tuple[str, ...] = (
    PRIMARY_YELLOW,
    SECONDARY_BLUE,
    SUCCESS_GREEN,
    INK,
    PRIMARY_YELLOW,
    SECONDARY_BLUE,
)

# ---------------------------------------------------------------------------
# Semantic Component Variant Maps
# ---------------------------------------------------------------------------
# variant -> (default_bg, default_fg, hover_bg, hover_fg)
BUTTON_VARIANTS: dict[str, tuple[str, str, str, str]] = {
    "primary": (PRIMARY_YELLOW, ON_PRIMARY_YELLOW, INK, PRIMARY_YELLOW),
    "secondary": (CARD_BG, INK, SECONDARY_BG, INK),
    "yellow_hover": (CARD_BG, INK, PRIMARY_YELLOW, ON_PRIMARY_YELLOW),
    "destructive": (ERROR_RED, ON_ERROR_RED, INK, ON_INK),
    "success": (SUCCESS_BG, ON_SUCCESS_BG, INK, PRIMARY_YELLOW),
}

# variant -> (bg, fg)
BADGE_STYLES: dict[str, tuple[str, str]] = {
    "yellow": (PRIMARY_YELLOW, ON_PRIMARY_YELLOW),
    "success": (SUCCESS_BG, ON_SUCCESS_BG),
    "error": (ERROR_BG, ON_ERROR_BG),
    "error_solid": (ERROR_RED, ON_ERROR_RED),
    "blue": (SECONDARY_BLUE, ON_SECONDARY_BLUE),
    "neutral": (SECONDARY_BG, INK),
    "white": (CARD_BG, INK),
    "ink": (INK, PRIMARY_YELLOW),
    "ink_white": (INK, ON_INK),
}

DARK_BG: str = "#121216"
