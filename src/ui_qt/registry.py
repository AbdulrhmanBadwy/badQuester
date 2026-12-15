"""Qt-only navigation additions. Tk continues to use the shared registry."""
from src.ui_shared.screens import SCREEN_REGISTRY as SHARED, ScreenSpec

SCREEN_REGISTRY = (
    *SHARED[:2],
    ScreenSpec("timeline", "timeline", "Timeline & Calendar", "calendar", True),
    *SHARED[2:],
)
SCREEN_NAMES = tuple(spec.key for spec in SCREEN_REGISTRY)
SIDEBAR_NAV_SPECS = tuple(spec for spec in SCREEN_REGISTRY if spec.in_sidebar)
SCREEN_TO_NAV_KEY = {spec.key: spec.nav_key for spec in SCREEN_REGISTRY}
