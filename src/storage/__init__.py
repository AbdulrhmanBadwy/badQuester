"""JSON storage package for badQuester."""

from src.storage.json_manager import (
    DEFAULT_DATA_FILE,
    SCHEMA_VERSION,
    AppData,
    CorruptedDataError,
    DataValidationError,
    JsonManager,
    StorageError,
)

__all__ = [
    "DEFAULT_DATA_FILE",
    "SCHEMA_VERSION",
    "AppData",
    "CorruptedDataError",
    "DataValidationError",
    "JsonManager",
    "StorageError",
]
