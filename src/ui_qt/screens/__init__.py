"""PySide6 screens package for badQuester (all 7 Stitch screens)."""

from __future__ import annotations

from src.ui_qt.screens.achievements import AchievementsScreen
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.screens.dashboard import DashboardScreen
from src.ui_qt.screens.placeholder import PlaceholderScreen
from src.ui_qt.screens.quest_details import QuestDetailsScreen
from src.ui_qt.screens.quest_form import QuestFormScreen
from src.ui_qt.screens.quests import QuestsScreen
from src.ui_qt.screens.settings import SettingsScreen
from src.ui_qt.screens.statistics import StatisticsScreen

__all__ = [
    "AchievementsScreen",
    "BaseScreen",
    "DashboardScreen",
    "PlaceholderScreen",
    "QuestDetailsScreen",
    "QuestFormScreen",
    "QuestsScreen",
    "SettingsScreen",
    "StatisticsScreen",
]
