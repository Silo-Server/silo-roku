"""Player backdrop regression checks; run python3 -I scripts/test_player_art.py.

Contrast uses encoded-sRGB alpha compositing over a white SDR video frame.
It checks the generated asset and actual overlay layout, not a Roku screenshot
(those omit the video plane). Physical HDR/display validation remains separate.
"""
import importlib.util
import math
import pathlib
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("player_art", ROOT / "scripts/player-art.py")
PLAYER_ART = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAYER_ART)


def luminance(value):
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


class PlayerBackdropTests(unittest.TestCase):
    """The shades of the controls (TitleHud): one at the bottom, and the same
    ramp upside down over what plays and the clock."""

    def setUp(self):
        self.rows = PLAYER_ART.controls_gradient()
        self.xml = ET.parse(ROOT / "components/player/hud/TitleHud.xml")
        self.source = (ROOT / "components/player/hud/TitleHud.bs").read_text()

    def node(self, name):
        return self.xml.find(f".//*[@id='{name}']")

    def top_of(self, name):
        return float((self.node(name).get("translation") or "[0, 0]").strip("[]").split(",")[1])

    def constant(self, name):
        return re.search(rf'^const {name} = (.+)$', self.source, re.M)[1].strip('"')

    def ramp(self, share):
        # Pixel-centre mapping when scaleToFill stretches this small texture.
        pos = max(0, min(len(self.rows) - 1, share * len(self.rows) - .5))
        lo, hi = math.floor(pos), math.ceil(pos)
        return (self.rows[lo][0][3] * (1 - pos + lo) + self.rows[hi][0][3] * (pos - lo)) / 255

    def bottom_alpha(self, y):
        return self.ramp((y + .5 - self.top_of("shade")) / float(self.node("shade").get("height")))

    def top_alpha(self, y):
        opacity = float(re.search(r"m\.topShade\.setFields\(.*opacity: ([0-9.]+)", self.source)[1])
        return self.ramp(1 - (y + .5) / float(self.node("topShade").get("height"))) * opacity

    def test_packaged_asset_matches_generator_and_controls(self):
        self.assertIn('m.shade.uri = ART + "controls_gradient.png"', self.source)
        self.assertEqual((ROOT / "images/player/controls_gradient.png").read_bytes(), PLAYER_ART.art.png(self.rows))
        for name in ("shade", "topShade"):
            self.assertEqual(self.node(name).get("loadDisplayMode"), "scaleToFill")
            self.assertEqual(float(self.node(name).get("width")), 1920)
        self.assertEqual(self.top_of("shade") + float(self.node("shade").get("height")), 1080)

    def test_backdrop_is_smooth_translucent_black(self):
        alphas = [row[0][3] for row in self.rows]
        self.assertEqual(alphas[0], 0)
        self.assertLess(max(alphas), 255)
        self.assertTrue(all(0 <= b - a <= 3 for a, b in zip(alphas, alphas[1:])))
        self.assertTrue(all(row == [(0, 0, 0, row[0][3])] * 2 for row in self.rows))

    def test_text_contrast_on_white_video_throughout_each_label(self):
        faint = int(self.constant("FAINT")[-2:], 16) / 255
        times = int(self.constant("TIMELINE_Y")) + 24
        shelf = int(self.constant("SHELF_Y"))
        for name, top, height, text_alpha, shade in [
            ("name", self.top_of("nameLabel"), 54, 1, self.top_alpha),
            ("line", self.top_of("lineLabel"), 32, faint, self.top_alpha),
            ("clock", self.top_of("clockLabel"), 42, 1, self.top_alpha),
            ("ends", self.top_of("endsLabel"), 32, faint, self.top_alpha),
            ("times", times, 34, 1, self.bottom_alpha),
            ("chapter", times, 32, faint, self.bottom_alpha),
            ("row", shelf, 36, 1, self.bottom_alpha),
        ]:
            for y in range(int(top), int(top) + height):
                background = 1 - shade(y)
                foreground = text_alpha + background * (1 - text_alpha)
                contrast = (luminance(foreground) + .05) / (luminance(background) + .05)
                self.assertGreaterEqual(contrast, 4.5, f"{name} at y={y}: {contrast:.2f}:1")


if __name__ == "__main__":
    unittest.main()
