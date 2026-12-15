"""Pure responsive layout breakpoints and card streaming constants shared by Tk and Qt."""

from __future__ import annotations

# Progressive streaming constants for My Quests
QUEST_GRID_MAX_COLUMNS: int = 3
INITIAL_SYNC_CARDS: int = 6
ASYNC_CARD_BATCH_SIZE: int = 12

# Header responsive threshold
HEADER_ONLINE_BADGE_MIN_WIDTH: int = 680


def show_header_online_badge(width: int) -> bool:
    """Return True when the top header has enough width to display the status badge."""
    return width >= HEADER_ONLINE_BADGE_MIN_WIDTH


def achievements_columns(width: int) -> int:
    """Responsive column count for the Achievements badge grid."""
    if width >= 1040:
        return 3
    if width >= 700:
        return 2
    return 1


def dashboard_layout_mode(width: int) -> tuple[int, int, int]:
    """Responsive (progress_cols, workspace_cols, active_quest_cols) for Dashboard."""
    if width >= 1240:
        return (3, 2, 2)
    if width >= 820:
        return (3, 2, 1)
    return (1, 1, 1)


def statistics_layout_mode(width: int) -> tuple[int, int]:
    """Responsive (kpi_cols, split_cols) for Statistics & Progress."""
    if width >= 1020:
        return (6, 2)
    if width >= 760:
        return (3, 2)
    return (2, 1)


def quests_grid_columns(width: int, view_mode: str) -> int:
    """Responsive column count for My Quests grid/list view."""
    if view_mode == "list":
        return 1
    if width >= 1320:
        return QUEST_GRID_MAX_COLUMNS
    return 2 if width >= 860 else 1


def quests_compact_controls(width: int) -> bool:
    """Return True when My Quests tabs and right-hand view controls should stack."""
    return width < 980


def quests_compact_filters(width: int) -> bool:
    """Return True when My Quests filter bar should use compact two-row layout."""
    return width < 1020


def is_compact_detail_layout(width: int) -> bool:
    """Return True when Quest Details, Quest Form, or Settings should stack to 1 column."""
    return width < 780
