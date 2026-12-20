"""Neo-Brutalist input widgets with styled CUT / COPY / PASTE / SELECT ALL context menus."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPointF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QContextMenuEvent,
    QKeyEvent,
    QPainter,
    QPaintEvent,
    QPolygonF,
    QResizeEvent,
    QShowEvent,
    QTextOption,
)
from PySide6.QtWidgets import (
    QComboBox,
    QLineEdit,
    QListView,
    QMenu,
    QPlainTextEdit,
    QSizePolicy,
    QStyle,
    QStyleOptionComboBox,
    QWidget,
)

from src.ui_qt.theme.style import ThemeStyle
from src.ui_qt.theme.fonts import QtFonts
from src.ui_qt.theme.manager import ThemeManager
from src.ui_qt.theme.qss import build_combo_input_qss, build_line_input_qss
from src.ui_shared.tokens import INK
from src.ui_shared import i18n


def _neo_standard_menu(widget: QLineEdit | QPlainTextEdit) -> QMenu:
    """Create a Neo-Brutalist context menu keeping CUT / COPY / PASTE / SELECT ALL."""
    menu = QMenu(widget)
    ThemeStyle(menu, lambda c:
        f"QMenu {{background: {c.card}; color: {c.ink}; border: 2px solid {c.border};}}"
        f"QMenu::item:disabled {{color: {c.muted};}}"
        f"QMenu::item:selected {{background: {c.yellow}; color: {c.on_bright};}}"
        f"QMenu::separator {{background: {c.border};}}"
    )
    has_sel = (
        widget.hasSelectedText()
        if isinstance(widget, QLineEdit)
        else widget.textCursor().hasSelection()
    )
    editable = not widget.isReadOnly()

    cut_act = menu.addAction(i18n.core.SHELL['cut'])
    cut_act.setEnabled(editable and has_sel)
    cut_act.triggered.connect(lambda _checked=False, w=widget: w.cut())

    copy_act = menu.addAction(i18n.core.SHELL['copy'])
    copy_act.setEnabled(has_sel)
    copy_act.triggered.connect(lambda _checked=False, w=widget: w.copy())

    paste_act = menu.addAction(i18n.core.SHELL['paste'])
    paste_act.setEnabled(editable)
    paste_act.triggered.connect(lambda _checked=False, w=widget: w.paste())

    menu.addSeparator()

    select_all_act = menu.addAction(i18n.core.SHELL['select_all'])
    text_len = (
        len(widget.text())
        if isinstance(widget, QLineEdit)
        else len(widget.toPlainText())
    )
    select_all_act.setEnabled(text_len > 0)
    select_all_act.triggered.connect(lambda _checked=False, w=widget: w.selectAll())
    return menu


class _ThemedInput:
    """Style visible controls immediately and hidden controls when next shown."""

    def _init_theme(self) -> None:
        manager = ThemeManager.instance()
        self._apply_input_style()
        manager.changed.connect(self._theme_changed)

    def _apply_input_style(self) -> None:
        self._input_mode = ThemeManager.instance().mode, QtFonts.language
        build_style = build_combo_input_qss if isinstance(self, QComboBox) else build_line_input_qss
        self.setStyleSheet(build_style())

    def _theme_changed(self, mode: str) -> None:
        if self.isVisible() and (mode, QtFonts.language) != self._input_mode:
            self._apply_input_style()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        if self._input_mode != (ThemeManager.instance().mode, QtFonts.language):
            self._apply_input_style()
        super().showEvent(event)


class NeoLineEdit(_ThemedInput, QLineEdit):
    """Single-line input with Neo-Brutalist styling and branded clipboard menu."""

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
    ) -> None:
        super().__init__(text, parent)
        self.setFont(QtFonts.body_md())
        self._init_theme()
        self.setCursorMoveStyle(Qt.CursorMoveStyle.VisualMoveStyle)
        self.setTextMargins(0, 2, 0, 2)
        if placeholder:
            self.setPlaceholderText(placeholder)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802
        menu = _neo_standard_menu(self)
        try:
            menu.exec(event.globalPos())
        finally:
            menu.deleteLater()


class NeoPlainTextEdit(_ThemedInput, QPlainTextEdit):
    """Multi-line text area with Neo-Brutalist styling and branded clipboard menu."""

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
    ) -> None:
        super().__init__(text, parent)
        self.setFont(QtFonts.body_md())
        self._init_theme()
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        option = self.document().defaultTextOption()
        # QPlainTextDocumentLayout uses the document option, not block alignment.
        # Physical right alignment must not force LTR email/ISO text into RTL.
        edge = Qt.AlignmentFlag.AlignRight if self.isRightToLeft() else Qt.AlignmentFlag.AlignLeft
        option.setAlignment(edge | Qt.AlignmentFlag.AlignAbsolute)
        option.setTextDirection(Qt.LayoutDirection.LayoutDirectionAuto)
        self.document().setDefaultTextOption(option)
        self.document().setDocumentMargin(4.0)
        if placeholder:
            self.setPlaceholderText(placeholder)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802
        menu = _neo_standard_menu(self)
        try:
            menu.exec(event.globalPos())
        finally:
            menu.deleteLater()


class AutoGrowPlainTextEdit(NeoPlainTextEdit):
    """Auto-expanding subtask editor: Enter emits `newRowRequested`, Shift+Enter inserts newline."""

    newRowRequested = Signal()
    _MIN_QSS_CHROME_V: int = 18  # (2px border + 7px vertical padding) * 2 pre-polish minimum

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        min_lines: int = 1,
        max_lines: int = 10,
    ) -> None:
        self._min_lines = max(1, int(min_lines))
        self._max_lines = max(self._min_lines, int(max_lines))
        super().__init__(text, parent, placeholder=placeholder)
        self.document().setDocumentMargin(2.0)
        self.setTabChangesFocus(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.textChanged.connect(self._sync_height)
        self.document().documentLayout().documentSizeChanged.connect(
            lambda _sz: self._sync_height()
        )
        self._sync_height()

    def _sync_height(self) -> None:
        if not hasattr(self, "_min_lines") or getattr(self, "_syncing_height", False):
            return
        self._syncing_height = True
        try:
            from math import ceil

            fm = self.fontMetrics()
            line_h = max(fm.height(), fm.lineSpacing())
            # Shaped/fallback glyphs can make QTextLines taller than QFontMetrics.
            # Force layout at the current viewport width before measuring wraps.
            content_h = 0.0
            lines = 0
            block = self.document().firstBlock()
            while block.isValid() and lines < self._max_lines:
                self.blockBoundingRect(block)
                layout = block.layout()
                for idx in range(layout.lineCount()):
                    if lines >= self._max_lines:
                        break
                    content_h += layout.lineAt(idx).height()
                    lines += 1
                block = block.next()
            content_h = max(content_h, self._min_lines * line_h)
            cm = self.contentsMargins()
            chrome_v = max(self._MIN_QSS_CHROME_V, cm.top() + cm.bottom())
            doc_margin_v = self.document().documentMargin() * 2.0
            target_h = ceil(content_h + doc_margin_v + chrome_v) + 2
            if self.height() != target_h:
                self.setFixedHeight(target_h)
        finally:
            self._syncing_height = False

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._sync_height()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
            QEvent.Type.Polish,
        ):
            self._sync_height()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            mods = event.modifiers()
            if mods & Qt.KeyboardModifier.ShiftModifier:
                self.insertPlainText("\n")
                return
            if mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier):
                return
            self.newRowRequested.emit()
            return
        super().keyPressEvent(event)


class NeoComboBox(_ThemedInput, QComboBox):
    """Neo-Brutalist dropdown with crisp painted chevron arrow and QSS-styled popup list."""

    def __init__(
        self,
        items: list[str] | tuple[str, ...] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setFont(QtFonts.content("label_md"))
        self._init_theme()
        self.setView(QListView(self))
        ThemeStyle(self.view(), lambda c:
            f"QListView {{background: {c.card}; color: {c.ink}; border: 2px solid {c.border};"
            f" selection-background-color: {c.yellow}; selection-color: {c.on_bright};}}"
            f"QListView::item:hover, QListView::item:selected {{background: {c.yellow}; color: {c.on_bright};}}"
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if items:
            self.addItems(list(items))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        super().paintEvent(event)
        # Paint crisp geometric triangle inside the 26px yellow drop-down zone
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        arrow = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                           QStyle.SubControl.SC_ComboBoxArrow, self)
        cx = float(arrow.center().x())
        cy = float(arrow.center().y())
        tri = QPolygonF(
            [
                QPointF(cx - 4.0, cy - 2.0),
                QPointF(cx + 4.0, cy - 2.0),
                QPointF(cx, cy + 3.0),
            ]
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(INK))
        painter.drawPolygon(tri)
        painter.end()
