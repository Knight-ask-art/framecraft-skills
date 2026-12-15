"""Exercise the local card builder and the downloadable palette library."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageColor


SKILL = Path(__file__).resolve().parents[1] / "skills/visual-style-library"
SAMPLE = {"id": "sample-v1", "name": "海雾",
          "colors": ["#263544", "#829FA6", "#E4E5DB"], "weights": [25, 55, 20]}


class StyleCards(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.catalog = Path(folder.name) / "my-card.json"
        self.dest = Path(folder.name) / "my-card-v1"

    def build(self, cards=None, *, encoding="utf-8", force=False, code=0):
        args = [sys.executable, "-B", "scripts/render.py", "--destination", str(self.dest)]
        if cards is not None:
            self.catalog.write_text(json.dumps(cards, ensure_ascii=False), encoding=encoding)
            args.extend(["--catalog", str(self.catalog)])
        if force:
            args.append("--force")
        result = subprocess.run(args, cwd=SKILL, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def outputs(self):
        return {file.name: file.read_bytes() for file in self.dest.glob("*.png")}

    def lookup(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", "scripts/catalog.py", *args], cwd=SKILL,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout if code == 0 else result.stderr

    def test_windows_utf8_bom_catalog(self):
        self.build([SAMPLE], encoding="utf-8-sig")
        self.assertEqual(set(self.outputs()), {"sample-v1.png", "sample-v1-tone.png"})
        with Image.open(self.dest / "sample-v1.png") as flat:
            self.assertEqual(flat.getpixel((249, 0)), (38, 53, 68))
            self.assertEqual(flat.getpixel((250, 0)), (130, 159, 166))
            self.assertEqual(flat.getpixel((800, 0)), (228, 229, 219))

    def test_flat_and_tone_output_names_must_be_distinct(self):
        pair = [SAMPLE, dict(SAMPLE, id="sample-v1-tone")]
        for force in (False, True):
            self.assertIn("sample-v1-tone.png", self.build(pair, force=force, code=2))
            self.assertFalse(self.outputs())
        pair[1]["id"] = "sample-v2"
        self.build(pair)
        self.assertEqual(len(self.outputs()), 4)
        self.assertIn("--force", self.build(pair, code=2))
        self.build(pair, force=True)

    def test_weights_are_integer_percentages_not_ratios(self):
        for weights in ([25, 55, 30], [25.5, 54.5, 20], [True, 79, 20]):
            with self.subTest(weights=weights):
                self.assertIn("weights", self.build([dict(SAMPLE, weights=weights)], force=True, code=2))
                self.assertFalse(self.outputs())

    def test_bad_second_palette_does_not_replace_first_export(self):
        second = dict(SAMPLE, id="sample-v2")
        self.build([SAMPLE, second])
        original = self.outputs()
        changed = dict(SAMPLE, colors=SAMPLE["colors"][::-1])
        typo = dict(second, colors=["#263544", "#829GA6", "#E4E5DB"])
        error = self.build([changed, typo], force=True, code=2)
        self.assertIn("sample-v2", error)
        self.assertEqual(self.outputs(), original)
        self.build([changed, second], force=True)
        self.assertNotEqual(self.outputs()["sample-v1.png"], original["sample-v1.png"])

    def test_tone_keeps_weighted_plateaus_with_local_monotonic_transitions(self):
        self.build()
        catalog = json.loads((SKILL / "assets/cards.json").read_text(encoding="utf-8"))
        for card in catalog:
            with self.subTest(card=card["id"]), Image.open(self.dest / (card["id"] + "-tone.png")) as im:
                row = [im.getpixel((x, 0)) for x in range(1000)]
                colors = [ImageColor.getrgb(color) for color in card["colors"]]
                weights = card["weights"]
                self.assertEqual((row[0], row[-1]), (colors[0], colors[-1]))
                edge = 0
                for i, (color, weight) in enumerate(zip(colors, weights)):
                    left = min(3, 0.2 * min(weights[i - 1], weight)) if i > 0 else 0
                    right = min(3, 0.2 * min(weight, weights[i + 1])) if i + 1 < len(weights) else 0
                    plateau = [p for x, p in enumerate(row)
                               if edge + left <= x * 100 / 999 <= edge + weight - right]
                    self.assertGreaterEqual(len(plateau), int(weight * 6) - 1)
                    self.assertEqual(set(plateau), {color})
                    edge += weight
                    if right:
                        transition = [p for x, p in enumerate(row) if abs(x * 100 / 999 - edge) < right]
                        self.assertGreater(len(set(transition)), 2)
                        for channel, start, end in zip(zip(*transition), color, colors[i + 1]):
                            self.assertTrue(all(min(start, end) <= v <= max(start, end) for v in channel))
                            self.assertEqual(list(channel), sorted(channel, reverse=end < start))

    def test_tone_blends_black_to_white_in_linear_srgb(self):
        self.build([dict(SAMPLE, colors=["#000000", "#FFFFFF"], weights=[50, 50])])
        with Image.open(self.dest / "sample-v1-tone.png") as im:
            # A halfway linear-light blend encodes as sRGB 188, not encoded RGB 128.
            self.assertEqual(im.getpixel((499, 0)), (185,) * 3)
            self.assertEqual(im.getpixel((500, 0)), (190,) * 3)

    def test_lookup_returns_exact_local_attachments(self):
        matches = json.loads(self.lookup("list", "--task", "commercial", "--medium", "photo"))
        self.assertEqual(matches["status"], "matches")
        self.assertEqual({card["id"] for card in matches["cards"]}, {"food", "product-neutral"})
        matches = json.loads(self.lookup("list", "--task", "commercial", "--medium", "design"))
        self.assertEqual([card["id"] for card in matches["cards"]], ["product-neutral"])
        result = json.loads(self.lookup("show", "night-mixed"))
        self.assertEqual(result["files"], {"flat": "assets/night-mixed.png", "tone": "assets/night-mixed-tone.png"})
        self.assertEqual(result["selection"]["near"]["id"], "dusk")
        for file in result["files"].values():
            self.assertTrue((SKILL / file).is_file())

    def test_lookup_no_match_is_not_a_fallback(self):
        result = json.loads(self.lookup("list", "--task", "portrait", "--medium", "design"))
        self.assertEqual(result, {"status": "no_match", "cards": []})
        self.assertIn("unknown card id", self.lookup("show", "not-a-card", code=2))

    def test_bundled_cards_match_gallery_catalog_and_regeneration(self):
        self.build()
        catalog = json.loads((SKILL / "assets/cards.json").read_text(encoding="utf-8"))
        self.lookup("build", "--check")
        gallery = (SKILL / "index.html").read_text(encoding="utf-8")
        guide = (SKILL / "references/cards.md").read_text(encoding="utf-8")
        self.assertTrue(catalog)
        for card in catalog:
            colors = [ImageColor.getrgb(color) for color in card["colors"]]
            self.assertIn(card["name"], guide)
            self.assertIn(card["name"], gallery)
            for suffix in (".png", "-tone.png"):
                name = card["id"] + suffix
                with self.subTest(name=name):
                    self.assertIn(f'(../assets/{name})', guide)
                    self.assertIn(f'href="assets/{name}"', gallery)
                    with Image.open(SKILL / "assets" / name) as asset, Image.open(self.dest / name) as new:
                        self.assertEqual((asset.format, asset.mode, asset.size), ("PNG", "RGB", (1000, 400)))
                        self.assertEqual(asset.tobytes(), new.tobytes())
                        self.assertEqual(asset.getpixel((0, 0)), colors[0])
                        self.assertEqual(asset.getpixel((999, 399)), colors[-1])
                        if suffix == ".png":
                            row = b"".join(bytes(c) * (w * 10) for c, w in zip(colors, card["weights"]))
                            self.assertEqual(asset.crop((0, 0, 1000, 1)).tobytes(), row)
