"""Active presentation catalogs for the single Qt application."""

from src.models.language import normalize_language
from . import ar, en, achievements_ar, achievements_en, overview_ar, overview_en
from . import quests_ar, quests_en, timeline_ar, timeline_en

_CATALOGS = {
    "en": (en, quests_en, overview_en, achievements_en, timeline_en),
    "ar": (ar, quests_ar, overview_ar, achievements_ar, timeline_ar),
}
language = "en"
core, quests, overview, achievements, timeline = _CATALOGS[language]


def set_language(code: str) -> None:
    """Select resources before constructing widgets. No storage or Qt dependency."""
    global language, core, quests, overview, achievements, timeline
    language = normalize_language(code)
    core, quests, overview, achievements, timeline = _CATALOGS[language]
