"""Keyboard-contained in-window card shared by detail overlays."""

from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QCloseEvent, QColor, QKeySequence, QPainter, QPaintEvent, QShortcut
from PySide6.QtWidgets import QApplication, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.components.button import NeoButton
from src.ui_qt.components.neo_card import NeoCard
from src.ui_shared.tokens import BORDER_WIDTH, GUTTER_MD, INK
from src.ui_shared import i18n


class FocusOverlay(QWidget):
    def focusNextPrevChild(self, next: bool) -> bool:
        # The overlay shares a window with the sidebar. Keep Tab inside the card.
        current = self.focusWidget() or QApplication.focusWidget()
        if current and self.isAncestorOf(current):
            target = current
            while True:
                target = target.nextInFocusChain() if next else target.previousInFocusChain()
                if target is current:
                    return True
                if (self.isAncestorOf(target) and target.isVisible() and target.isEnabled()
                        and target.focusPolicy() & Qt.FocusPolicy.TabFocus):
                    target.setFocus(Qt.FocusReason.TabFocusReason)
                    return True
        return super().focusNextPrevChild(next)


class CardDialog(FocusOverlay):
    finished = Signal()

    def __init__(self, parent: QWidget, heading: str) -> None:
        super().__init__(parent.window())
        self.setAccessibleName(heading)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.parentWidget().installEventFilter(self)
        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.card = NeoCard(self, padding=24)
        self.card.setFixedWidth(520)
        self.card.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        root.addWidget(self.card, 0, Qt.AlignmentFlag.AlignCenter)
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(GUTTER_MD)
        self.header = QHBoxLayout()
        self.body.addLayout(self.header)
        self.close_button = NeoButton("[X]", variant="yellow_hover", padx=7, pady=4, command=self.reject)
        self.close_button.setAccessibleName(i18n.core.SHELL['close'])
        self.header.addStretch()
        self.header.addWidget(self.close_button)
        divider = QWidget()
        divider.setFixedHeight(BORDER_WIDTH)
        ThemeStyle(divider, lambda c: f"background-color: {c.border}")
        self.body.addWidget(divider)
        self.actions = QHBoxLayout()
        self.initial_focus = self.close_button
        shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(self.reject)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Resize and watched is self.parentWidget():
            self.setGeometry(self.parentWidget().rect())
        return super().eventFilter(watched, event)

    def open(self) -> None:
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.initial_focus.setFocus()

    def reject(self) -> None:
        self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.finished.emit()
        super().closeEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        scrim = QColor(ThemePalette.colors().shadow)
        scrim.setAlphaF(0.5)
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), scrim)
