"""Framework-agnostic bar chart specifications and StatisticsSummary builders."""

from __future__ import annotations

from dataclasses import dataclass

from src.services.statistics_service import StatisticsSummary
from src.ui_shared.tokens import INK, PRIMARY_YELLOW, SECONDARY_BG, SECONDARY_BLUE


@dataclass(frozen=True)
class BarSpec:
    """Visual specification for a single vertical bar in a Neo-Brutalist bar chart."""

    label: str
    value: int
    value_text: str
    fill_color: str
    emphasize_label: bool = False


def build_weekly_activity_bars(summary: StatisticsSummary) -> list[BarSpec]:
    """Build 7-day weekly activity bar specifications from a StatisticsSummary."""
    bars: list[BarSpec] = []
    for point in summary.weekly_activity:
        if point.is_today:
            bar_color = INK
        elif point.is_weekend:
            bar_color = SECONDARY_BG
        else:
            bar_color = PRIMARY_YELLOW
        bars.append(
            BarSpec(
                label=point.day_label,
                value=point.count,
                value_text=str(point.count),
                fill_color=bar_color,
                emphasize_label=point.is_today,
            )
        )
    return bars


def build_xp_history_bars(summary: StatisticsSummary) -> list[BarSpec]:
    """Build 6-week XP history bar specifications from a StatisticsSummary."""
    bars: list[BarSpec] = []
    for point in summary.xp_history_6_weeks:
        if point.is_current_week:
            bar_color = INK
        elif point.is_peak:
            bar_color = PRIMARY_YELLOW
        else:
            bar_color = SECONDARY_BLUE
        bars.append(
            BarSpec(
                label=point.week_label,
                value=point.xp,
                value_text=f"{point.xp:,}",
                fill_color=bar_color,
                emphasize_label=point.is_current_week,
            )
        )
    return bars
