"""Exercise visible Qt buttons against a fresh fixture per action."""
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QAbstractButton

from scripts.audit_native import drain, start
from src.models.quest import Quest
from src.models.daily_quest import DailyQuest
from src.storage.json_manager import AppData, JsonManager


def main() -> None:
    app = QApplication([])
    assert app.platformName() == "windows"
    for language in ("en", "ar"):
        for theme in ("light", "dark"):
            print(language, theme, flush=True)
            sweep(language, theme)


def sweep(language: str, theme: str) -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "fixture.json"
        data = AppData.create_default("Review سارة")
        data.settings["language"] = language
        data.player.theme_preference = theme
        quest = Quest.create("API مراجعة", "Reading", "Easy", subtask_titles=["A", "B"],
                             deadline=date.today().isoformat())
        data.quests.append(quest)
        data.daily_quests.append(DailyQuest.create("Daily يومي", "Reading", "Easy"))
        storage = JsonManager(path)
        storage.save(data.to_dict())
        window = start(path)
        assert window.theme_manager.mode == theme and window.isRightToLeft() == (language == "ar")
        window.confirm_handler = lambda *_: True
        manager = window.sound_manager
        counts = Counter()
        failures = []
        for name in (*window.SCREEN_NAMES, "schedule", "preview", "confirm", "track", "sidebar", "header"):
            index = 0
            while True:
                storage.save(data.to_dict())
                window._on_external_data_changed()
                window.hide_toast()
                window.navigate("dashboard")
                if name in window.SCREEN_NAMES:
                    opts = dict(quest_type="Normal", quest_id=quest.id) if name == "quest_details" else {}
                    window.navigate(name, **opts)
                    root = window.screens[name]
                    if name == "settings":
                        root.export_path_provider = lambda: str(Path(folder) / "export.json")
                elif name in ("schedule", "preview"):
                    window.navigate("timeline")
                    page = window.screens["timeline"]
                    if name == "schedule":
                        page.schedule()
                    else:
                        page.preview(page.service.entries(date.today(), None)[0])
                    root = page.dialog
                elif name == "track":
                    window.navigate("achievements")
                    page = window.screens["achievements"]
                    page.open_track(window.achievement_service.get_achievement_summary().tracks[0])
                    root = page.dialog
                elif name == "confirm":
                    root = window.modal
                    root.show_modal("Title", "Body")
                else:
                    root = getattr(window, name)
                drain()
                buttons = [b for b in root.findChildren(QAbstractButton) if b.isVisible() and b.isEnabled()]
                if name == "header":
                    buttons = [root.profile_chip]
                if index < len(buttons):
                    button = buttons[index]
                    label = button.text() if name != "header" else name
                    manager.reset_priority_lock()
                    with patch.object(manager, "play", wraps=manager.play) as play:
                        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
                        drain()
                        events = [call.args[0] for call in play.call_args_list]
                    counts[name] += 1
                    if len(events) > 1:
                        failures.append((name, label, events))
                if name in ("schedule", "preview", "track") and page.dialog:
                    page.dialog.reject()
                if window.modal.is_open:
                    window.modal.cancel()
                drain()
                if index >= len(buttons):
                    break
                index += 1
            print(name, counts[name], flush=True)
        window.close()
        window.deleteLater()
        drain()
        print("total", sum(counts.values()), "duplicates", ascii(failures))
        assert not failures and all(counts.values())


if __name__ == "__main__":
    main()
