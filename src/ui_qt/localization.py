"""Configure native Qt controls and presentation catalogs before constructing any dialogs."""

from PySide6.QtCore import QLibraryInfo, QLocale, Qt, QTranslator
from PySide6.QtWidgets import QApplication

from src.ui_shared import i18n
from src.ui_qt.theme.fonts import QtFonts


def configure_application(app: QApplication, language: str = "en") -> None:
    """Apply the saved startup language before constructing the shell."""
    if language == "ar":
        configure_arabic_application(app)
        return
    i18n.set_language("en")
    QtFonts.set_language("en")
    QtFonts.apply_default(app)
    if hasattr(app, "_arabic_translator"):
        app.removeTranslator(app._arabic_translator)
        app._arabic_translator.deleteLater()
        del app._arabic_translator
    QLocale.setDefault(QLocale(QLocale.Language.English, QLocale.Country.UnitedStates))
    app.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
    app.setApplicationName(i18n.core.SHELL["app_name"])


def configure_arabic_application(app: QApplication) -> None:
    """Idempotent setup; keep the native translator alive for the application."""
    i18n.set_language("ar")
    QtFonts.set_language("ar")
    QtFonts.apply_default(app)
    QLocale.setDefault(QLocale(QLocale.Language.Arabic, QLocale.Country.Egypt))
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setApplicationName(i18n.core.SHELL["app_name"])
    if not hasattr(app, "_arabic_translator"):
        translator = QTranslator(app)
        translator.load("qtbase_ar", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
        app.installTranslator(translator)
        app._arabic_translator = translator
