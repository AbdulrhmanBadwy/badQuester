"""Supported save-file language codes."""

DEFAULT_LANGUAGE = "en"
LANGUAGES = ("en", "ar")


def normalize_language(value: object) -> str:
    return value if isinstance(value, str) and value in LANGUAGES else DEFAULT_LANGUAGE
