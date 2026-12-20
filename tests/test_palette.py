import unittest

from src.ui_shared.palette import LIGHT, DARK


def luminance(color: str) -> float:
    channels = [int(color[i:i+2], 16)/255 for i in (1, 3, 5)]
    return sum(weight * (c / 12.92 if c <= .04045 else ((c + .055)/1.055)**2.4)
               for weight, c in zip((.2126, .7152, .0722), channels))


class TestPalette(unittest.TestCase):
    def test_text_contrast(self) -> None:
        for p in (LIGHT, DARK):
            pairs = [(p.ink, bg) for bg in (p.blue_bg, p.success_bg, p.error_bg)]
            pairs.extend((fg, bg) for fg in (p.ink, p.muted)
                         for bg in (p.card, p.main, p.sidebar, p.field, p.secondary))
            pairs.extend([(p.on_blue, p.blue), (p.on_red, p.red),
                          (p.on_bright, p.green), (p.on_bright, p.yellow)])
            for fg, bg in pairs:
                low, high = sorted(map(luminance, (fg, bg)))
                self.assertGreaterEqual((high+.05)/(low+.05), 4.5, (fg, bg))
