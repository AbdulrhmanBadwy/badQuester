"""PySide6 screens package for badQuester (all 8 Stitch screens)."""

from __future__ import annotations

from src.ui_qt.screens.base import BaseScreen

__all__ = [
    "AchievementsScreen",
    "BaseScreen",
    "DashboardScreen",
    "QuestDetailsScreen",
    "QuestFormScreen",
    "QuestsScreen",
    "SettingsScreen",
    "StatisticsScreen",
    "TimelineScreen",
]


def __getattr__(name: str) -> type[BaseScreen]:
    """Defer each page module until its first visit, keeping imports visible to PyInstaller."""
    match name:
        case "AchievementsScreen":
            from src.ui_qt.screens.achievements import AchievementsScreen
            return AchievementsScreen
        case "DashboardScreen":
            from src.ui_qt.screens.dashboard import DashboardScreen
            return DashboardScreen
        case "QuestDetailsScreen":
            from src.ui_qt.screens.quest_details import QuestDetailsScreen
            return QuestDetailsScreen
        case "QuestFormScreen":
            from src.ui_qt.screens.quest_form import QuestFormScreen
            return QuestFormScreen
        case "QuestsScreen":
            from src.ui_qt.screens.quests import QuestsScreen
            return QuestsScreen
        case "SettingsScreen":
            from src.ui_qt.screens.settings import SettingsScreen
            return SettingsScreen
        case "StatisticsScreen":
            from src.ui_qt.screens.statistics import StatisticsScreen
            return StatisticsScreen
        case "TimelineScreen":
            from src.ui_qt.screens.timeline import TimelineScreen
            return TimelineScreen
        case _:
            raise AttributeError(name)
