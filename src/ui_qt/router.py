"""ScreenRouter — QStackedWidget router with lazy instantiation & O(1) cache tokens."""

from __future__ import annotations

from typing import Callable

from PySide6.QtWidgets import QStackedWidget, QWidget

from src.ui_qt.screens.base import BaseScreen
from src.ui_shared.palette import ThemePalette
from src.ui_shared.screen_cache import build_screen_cache_token


class ScreenRouter(QStackedWidget):
    """Single-visible-screen router enforcing off-screen renders and O(1) cache reuse."""

    def __init__(
        self,
        state_token_provider: Callable[[], tuple[object, ...]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._state_token_provider = state_token_provider
        self._factories: dict[str, Callable[[], BaseScreen]] = {}
        self.screens: dict[str, BaseScreen] = {}
        self._cache_tokens: dict[str, tuple[object, ...]] = {}
        self._current_name: str = ""
        self.setProperty("role", "page")

    @property
    def current_screen_name(self) -> str:
        return self._current_name

    def register(self, screen_name: str, factory: Callable[[], BaseScreen]) -> None:
        self._factories[screen_name] = factory

    def registered_names(self) -> tuple[str, ...]:
        return tuple(self._factories.keys())

    def get_or_create(self, screen_name: str) -> BaseScreen:
        if screen_name not in self._factories:
            raise ValueError(f"Unknown screen {screen_name!r}.")
        screen = self.screens.get(screen_name)
        if screen is None:
            screen = self._factories[screen_name]()
            screen.setVisible(False)
            self.addWidget(screen)
            self.screens[screen_name] = screen
        return screen

    def compute_cache_token(
        self,
        screen_name: str,
        context: dict[str, object],
    ) -> tuple[object, ...] | None:
        if screen_name == "quest_form":
            return None
        screen = self.screens.get(screen_name)
        if screen is None:
            return None
        extra = screen.cache_key(**context)
        if extra is None:
            return None
        return build_screen_cache_token(self._state_token_provider(), extra)

    def mark_clean(self, screen_name: str) -> None:
        tok = self.compute_cache_token(screen_name, {})
        if tok is not None:
            self._cache_tokens[screen_name] = tok

    def retheme_cached_screens(
        self, previous_state: tuple[object, ...] | None, state_token: tuple[object, ...]
    ) -> None:
        """Recheck post-polish geometry without advancing the cached calendar day."""
        for name, token in self._cache_tokens.items():
            if token[0] in (previous_state, state_token):
                extra = self.screens[name].cache_key()
                if extra is not None:
                    self._cache_tokens[name] = (state_token, ThemePalette.mode(), token[2], extra)

    def invalidate(self, screen_name: str) -> None:
        self._cache_tokens.pop(screen_name, None)

    def invalidate_all(self) -> None:
        self._cache_tokens.clear()

    def navigate(self, screen_name: str, **context: object) -> BaseScreen:
        if screen_name not in self._factories:
            raise ValueError(f"Unknown screen {screen_name!r}.")

        already_built = screen_name in self.screens
        target_screen = self.get_or_create(screen_name)

        # Ensure off-screen target matches the router's actual size before cache/render
        if self.width() > 120 and self.height() > 120:
            if target_screen.size() != self.size():
                target_screen.resize(self.size())
                target_screen.scroll.resize(self.size())

        target_token = (
            self.compute_cache_token(screen_name, context) if already_built else None
        )
        is_cache_hit = (
            already_built
            and target_token is not None
            and self._cache_tokens.get(screen_name) == target_token
        )

        self._current_name = screen_name

        if is_cache_hit:
            self.setCurrentWidget(target_screen)
            if context:
                target_screen.scroll.scroll_to_top()
            return target_screen

        # Render dirty screen off-screen BEFORE mapping it as current
        target_screen.on_show(**context)
        self.setCurrentWidget(target_screen)
        self.mark_clean(screen_name)
        return target_screen
