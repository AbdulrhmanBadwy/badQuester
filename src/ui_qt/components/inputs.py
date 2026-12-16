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
)
from PySide6.QtWidgets import (
    QComboBox,
    QLineEdit,
    QListView,
    QMenu,
    QPlainTextEdit,
    QSizePolicy,
    QWidget,
)

from src.ui_qt.theme.fonts import QtFonts
from src.ui_qt.theme.manager import ThemeManager
from src.ui_qt.theme.qss import build_combo_input_qss, build_line_input_qss
from src.ui_shared.tokens import INK


def _neo_standard_menu(widget: QLineEdit | QPlainTextEdit) -> QMenu:
    """Create a Neo-Brutalist context menu keeping CUT / COPY / PASTE / SELECT ALL."""
    menu = QMenu(widget)
    has_sel = (
        widget.hasSelectedText()
        if isinstance(widget, QLineEdit)
        else widget.textCursor().hasSelection()
    )
    editable = not widget.isReadOnly()

    cut_act = menu.addAction("CUT")
    cut_act.setEnabled(editable and has_sel)
    cut_act.triggered.connect(lambda _checked=False, w=widget: w.cut())

    copy_act = menu.addAction("COPY")
    copy_act.setEnabled(has_sel)
    copy_act.triggered.connect(lambda _checked=False, w=widget: w.copy())

    paste_act = menu.addAction("PASTE")
    paste_act.setEnabled(editable)
    paste_act.triggered.connect(lambda _checked=False, w=widget: w.paste())

    menu.addSeparator()

    select_all_act = menu.addAction("SELECT ALL")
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
        self._input_mode = ThemeManager.instance().mode
        build_style = build_combo_input_qss if isinstance(self, QComboBox) else build_line_input_qss
        self.setStyleSheet(build_style())

    def _theme_changed(self, mode: str) -> None:
        if self.isVisible() and mode != self._input_mode:
            self._apply_input_style()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        if self._input_mode != ThemeManager.instance().mode:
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

    def _visual_line_count(self) -> int:
        visual_lines = 0
        block = self.document().firstBlock()
        while block.isValid():
            lay = block.layout()
            visual_lines += lay.lineCount() if (lay is not None and lay.lineCount() > 0) else 1
            block = block.next()
        explicit_lines = self.toPlainText().count("\n") + 1
        return max(self._min_lines, min(self._max_lines, max(visual_lines, explicit_lines)))

    def _sync_height(self) -> None:
        if not hasattr(self, "_min_lines"):
            return
        fm = self.fontMetrics()
        line_h = max(fm.height(), fm.lineSpacing())
        line_count = self._visual_line_count()
        cm = self.contentsMargins()
        chrome_v = max(self._MIN_QSS_CHROME_V, cm.top() + cm.bottom())
        doc_margin_v = int(round(self.document().documentMargin() * 2.0))
        target_h = line_count * line_h + doc_margin_v + chrome_v + 2
        if self.height() != target_h:
            self.setFixedHeight(target_h)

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
        self.setFont(QtFonts.label_md())
        self._init_theme()
        self.setView(QListView(self))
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
        cx = self.width() - 13.0
        cy = self.height() / 2.0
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
