"""Live palette changes on existing controls, using isolated storage."""
from tests.qt.harness import QtAppTestCase
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.painting.medals import _art
from src.ui_shared.palette import DARK, LIGHT


class TestObsidian(QtAppTestCase):
    language = "en"

    def test_card_and_medal_follow_live_mode(self) -> None:
        card = NeoCard()
        card.resize(120, 80)
        keys = []
        for mode, colors in (("light", LIGHT), ("dark", DARK), ("light", LIGHT)):
            self.app.apply_theme_preference(mode)
            image = card.grab().toImage()
            for x, y, expected in ((0, 0, colors.border), (20, 20, colors.card),
                                   (119, 79, colors.shadow)):
                self.assertEqual(image.pixelColor(x, y).name().upper(), expected)
            keys.append(_art(0, "star", False).cacheKey())
        self.assertNotEqual(keys[0], keys[1])
        self.assertEqual(keys[0], keys[2])
        card.deleteLater()
