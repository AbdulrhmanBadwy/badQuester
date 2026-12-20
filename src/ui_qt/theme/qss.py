"""Dynamic Neo-Brutalist Qt StyleSheet generator parameterized by Stitch tokens."""

from __future__ import annotations

from string import Template

from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.palette import ThemePalette
from src.ui_shared.tokens import (
    BORDER_RADIUS,
    BORDER_WIDTH,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
)

_QSS_TEMPLATE = Template(
    """
* {
    border-radius: ${radius}px;
    outline: none;
    ${global_font}
}

QMainWindow,
QWidget[role="page"],
QScrollArea[role="page"],
QWidget[role="scroll-viewport"],
QWidget[role="scroll-content"] {
    background-color: ${main_bg};
    color: ${ink};
    font-family: "${body_family}";
}

QWidget[role="surface"] {
    background-color: ${card_bg};
    color: ${ink};
}

QWidget[role="header"] {
    background-color: ${card_bg};
    color: ${ink};
}

QWidget[role="sidebar"] {
    background-color: palette(dark);
}

QLabel {
    background-color: transparent;
    color: ${ink};
}


QLineEdit,
QPlainTextEdit {
    background-color: ${input_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 7px 10px;
    placeholder-text-color: ${muted_ink};
    selection-background-color: ${primary_yellow};
    selection-color: ${on_primary_yellow};
    font-family: "${body_family}";
    font-size: 14px;
    font-weight: 400;
    letter-spacing: 0px;
}

QLineEdit:focus,
QPlainTextEdit:focus {
    background-color: ${card_bg};
    border: ${border}px solid palette(mid);
}

QLineEdit:disabled,
QPlainTextEdit:disabled {
    background-color: ${secondary_bg};
    color: ${muted_ink};
}

QComboBox {
    background-color: ${input_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 6px 28px 6px 10px;
    font-family: "${body_family}";
    font-size: 13px;
    font-weight: 400;
    letter-spacing: 0px;
}

QComboBox:focus,
QComboBox:on {
    background-color: ${card_bg};
}

QComboBox:disabled {
    background-color: ${secondary_bg};
    color: ${muted_ink};
}

QComboBox::drop-down {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 26px;
    border-left: ${border}px solid palette(mid);
    background-color: ${primary_yellow};
}

QComboBox::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}

QLineEdit, QPlainTextEdit, QTextEdit, QAbstractItemView, QMenu {
    selection-background-color: ${primary_yellow};
    selection-color: ${on_primary_yellow};
}

QComboBox QAbstractItemView {
    background-color: ${card_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    selection-background-color: ${primary_yellow};
    selection-color: ${on_primary_yellow};
    padding: 2px;
    outline: none;
}

QComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected {
    background-color: ${primary_yellow};
    color: ${on_primary_yellow};
}

QMenu {
    background-color: ${card_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 4px;
    font-family: "${mono_family}";
    font-size: 12px;
    font-weight: 400;
    letter-spacing: 0px;
}

QMenu::item {
    padding: 6px 16px;
    background-color: ${card_bg};
    color: ${ink};
}

QMenu::item:selected {
    background-color: ${primary_yellow};
    color: ${on_primary_yellow};
}

QMenu::item:disabled {
    color: ${muted_ink};
}

QMenu::separator {
    height: ${border}px;
    background-color: ${ink};
    margin: 4px 2px;
}

QScrollArea {
    border: none;
    background-color: ${main_bg};
}

QScrollBar:vertical {
    background-color: ${secondary_bg};
    width: 14px;
    border-left: ${border}px solid palette(mid);
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: ${ink};
    min-height: 28px;
    margin: 2px;
    border-radius: ${radius}px;
}

QScrollBar::handle:vertical:hover {
    background-color: ${primary_yellow};
    border: ${border}px solid palette(mid);
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    height: 0px;
    background: none;
    border: none;
}

QScrollBar:horizontal {
    background-color: ${secondary_bg};
    height: 14px;
    border-top: ${border}px solid palette(mid);
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background-color: ${ink};
    min-width: 28px;
    margin: 2px;
    border-radius: ${radius}px;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {
    width: 0px;
    background: none;
    border: none;
}

QToolTip {
    background-color: palette(button);
    color: palette(button-text);
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 4px 8px;
    font-family: "${mono_family}";
    font-size: 11px;
    font-weight: 400;
    letter-spacing: 0px;
}

QMessageBox {
    background-color: ${main_bg};
    color: ${ink};
}

QMessageBox QPushButton {
    background-color: ${primary_yellow};
    color: ${on_primary_yellow};
    border: ${border}px solid palette(mid);
    padding: 6px 14px;
    font-weight: 400;
    letter-spacing: 0px;
}

QMessageBox QPushButton:hover {
    background-color: ${on_primary_yellow};
    color: ${primary_yellow};
}
"""
)


_STATIC_SHELL_QSS_TEMPLATE = Template(
    """
* {
    border-radius: ${radius}px;
    outline: none;
    ${global_font}
}

QMainWindow {
    color: ${ink};
    font-family: "${body_family}";
}

QWidget[role="surface"],
QWidget[role="header"],
QWidget[role="sidebar"] {
    background-color: ${card_bg};
    color: ${ink};
}

QWidget[role="sidebar"] {
    background-color: palette(dark);
}

QLabel {
    background-color: transparent;
}


QScrollArea,
QWidget[role="scroll-viewport"] {
    border: none;
    background-color: transparent;
}

QLineEdit, QPlainTextEdit, QTextEdit, QAbstractItemView, QMenu {
    selection-background-color: ${primary_yellow};
    selection-color: ${on_primary_yellow};
}

QComboBox QAbstractItemView {
    background-color: ${card_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    selection-background-color: ${primary_yellow};
    selection-color: ${on_primary_yellow};
    padding: 2px;
    outline: none;
}

QComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected {
    background-color: ${primary_yellow};
    color: ${on_primary_yellow};
}

QMenu {
    background-color: ${card_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 4px;
    font-family: "${mono_family}";
    font-size: 12px;
    font-weight: 400;
    letter-spacing: 0px;
}

QMenu::item {
    padding: 6px 16px;
    background-color: ${card_bg};
    color: ${ink};
}

QMenu::item:selected {
    background-color: ${primary_yellow};
    color: ${on_primary_yellow};
}

QMenu::item:disabled {
    color: ${muted_ink};
}

QMenu::separator {
    height: ${border}px;
    background-color: ${ink};
    margin: 4px 2px;
}

QScrollBar:vertical {
    background-color: ${secondary_bg};
    width: 14px;
    border-left: ${border}px solid palette(mid);
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: ${ink};
    min-height: 28px;
    margin: 2px;
    border-radius: ${radius}px;
}

QScrollBar::handle:vertical:hover {
    background-color: ${primary_yellow};
    border: ${border}px solid palette(mid);
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    height: 0px;
    background: none;
    border: none;
}

QScrollBar:horizontal {
    background-color: ${secondary_bg};
    height: 14px;
    border-top: ${border}px solid palette(mid);
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background-color: ${ink};
    min-width: 28px;
    margin: 2px;
    border-radius: ${radius}px;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {
    width: 0px;
    background: none;
    border: none;
}

QToolTip {
    background-color: palette(button);
    color: palette(button-text);
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 4px 8px;
    font-family: "${mono_family}";
    font-size: 11px;
    font-weight: 400;
    letter-spacing: 0px;
}

QMessageBox QPushButton {
    background-color: ${primary_yellow};
    color: ${on_primary_yellow};
    border: ${border}px solid palette(mid);
    padding: 6px 14px;
    font-weight: 400;
    letter-spacing: 0px;
}

QMessageBox QPushButton:hover {
    background-color: ${on_primary_yellow};
    color: ${primary_yellow};
}
"""
)

_LINE_INPUT_QSS_TEMPLATE = Template(
    """
QLineEdit,
QPlainTextEdit {
    background-color: ${input_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 7px 10px;
    placeholder-text-color: ${muted_ink};
    selection-background-color: ${primary_yellow};
    selection-color: ${on_primary_yellow};
    font-family: "${body_family}";
    font-size: 14px;
    font-weight: 400;
    letter-spacing: 0px;
}
QLineEdit:focus,
QPlainTextEdit:focus {
    background-color: ${card_bg};
    border: ${border}px solid palette(mid);
}
QLineEdit:disabled,
QPlainTextEdit:disabled {
    background-color: ${secondary_bg};
    color: ${muted_ink};
}
"""
)

_COMBO_INPUT_QSS_TEMPLATE = Template(
    """
QComboBox {
    background-color: ${input_bg};
    color: ${ink};
    border: ${border}px solid palette(mid);
    border-radius: ${radius}px;
    padding: 6px 28px 6px 10px;
    font-family: "${body_family}";
    font-size: 13px;
    font-weight: 400;
    letter-spacing: 0px;
}
QComboBox:focus,
QComboBox:on {
    background-color: ${card_bg};
}
QComboBox:disabled {
    background-color: ${secondary_bg};
    color: ${muted_ink};
}
QComboBox::drop-down {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 26px;
    border-left: ${border}px solid palette(mid);
    background-color: ${primary_yellow};
}
QComboBox::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}
"""
)


def _global_font() -> str:
    """Keep explicit Stitch weights and tracking on English widgets."""
    if QtFonts.language == "en":
        return ""
    return f'font-family: "{QtFonts.qss_families()}"; font-weight: 400; letter-spacing: 0px;'


def build_static_shell_qss(*, inherit_fonts: bool = False) -> str:
    """Render theme-invariant global shell QSS (applied once to QApplication)."""
    QtFonts.init_fonts()
    shell = _STATIC_SHELL_QSS_TEMPLATE.substitute(
        radius=BORDER_RADIUS,
        border=BORDER_WIDTH,
        card_bg="palette(button)",
        secondary_bg="palette(alternate-base)",
        ink="palette(window-text)",
        muted_ink="palette(midlight)",
        primary_yellow=PRIMARY_YELLOW,
        on_primary_yellow=ON_PRIMARY_YELLOW,
        body_family=QtFonts.qss_families(),
        mono_family=QtFonts.qss_families("mono"),
        global_font=_global_font(),
    )


    # Let QApplication.setFont handle language changes without repolishing every widget.
    if inherit_fonts:
        return "\n".join(line for line in shell.splitlines() if "font-family:" not in line)
    return shell


def build_line_input_qss(mode: str | None = None) -> str:
    """Render compact QSS for NeoLineEdit & NeoPlainTextEdit matching active theme."""
    colors = ThemePalette.colors(mode)
    QtFonts.init_fonts()
    return _LINE_INPUT_QSS_TEMPLATE.substitute(
        radius=BORDER_RADIUS,
        border=BORDER_WIDTH,
        input_bg=colors.field,
        card_bg=colors.card,
        secondary_bg=colors.secondary,
        ink=colors.ink,
        muted_ink=colors.muted,
        primary_yellow=PRIMARY_YELLOW,
        on_primary_yellow=ON_PRIMARY_YELLOW,
        body_family=QtFonts.qss_families(),
    )


def build_combo_input_qss(mode: str | None = None) -> str:
    """Render compact QSS for NeoComboBox matching active theme."""
    colors = ThemePalette.colors(mode)
    QtFonts.init_fonts()
    return _COMBO_INPUT_QSS_TEMPLATE.substitute(
        radius=BORDER_RADIUS,
        border=BORDER_WIDTH,
        input_bg=colors.field,
        card_bg=colors.card,
        secondary_bg=colors.secondary,
        muted_ink=colors.muted,
        ink=colors.ink,
        primary_yellow=PRIMARY_YELLOW,
        body_family=QtFonts.qss_families(),
    )


def build_qss(mode: str | None = None) -> str:
    """Render the complete Neo-Brutalist QSS string for 'light' or 'dark' mode."""
    colors = ThemePalette.colors(mode)
    QtFonts.init_fonts()
    return _QSS_TEMPLATE.substitute(
        radius=BORDER_RADIUS,
        border=BORDER_WIDTH,
        main_bg=colors.main,
        input_bg=colors.field,
        card_bg=colors.card,
        secondary_bg=colors.secondary,
        ink=colors.ink,
        muted_ink=colors.muted,
        primary_yellow=PRIMARY_YELLOW,
        on_primary_yellow=ON_PRIMARY_YELLOW,
        error_red=colors.red,
        on_error_red=colors.on_red,
        error_bg=colors.error_bg,
        success_bg=colors.success_bg,
        body_family=QtFonts.qss_families(),
        mono_family=QtFonts.qss_families("mono"),
        global_font=_global_font(),
    )
