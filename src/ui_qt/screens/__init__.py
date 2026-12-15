"""PySide6 screens package for badQuester."""

from __future__ import annotations

from src.ui_qt.screens.achievements import AchievementsScreen
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.screens.dashboard import DashboardScreen
from src.ui_qt.screens.placeholder import PlaceholderScreen
from src.ui_qt.screens.quest_details import QuestDetailsScreen
from src.ui_qt.screens.settings import SettingsScreen
from src.ui_qt.screens.statistics import StatisticsScreen

__all__ = [
    "AchievementsScreen",
    "BaseScreen",
    "DashboardScreen",
    "PlaceholderScreen",
    "QuestDetailsScreen",
    "SettingsScreen",
    "StatisticsScreen",
]
