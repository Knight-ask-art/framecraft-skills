"""Offline regressions for the exported grid itself; no Pillow or FFmpeg."""
from decimal import Decimal as D
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import export_lut as lut


def samples(payload):
    return [tuple(map(float, row.split())) for row in payload.decode("utf-8").splitlines()[5:]]


class Export(unittest.TestCase):
    def test_all_cards_monotone_smooth_in_every_axis_and_gray_ramp(self):
        cards = json.loads((lut.catalog.ROOT / "assets/cards.json").read_text(encoding="utf-8"))
        size, hashes = 17, set()
        for card in cards:
            with self.subTest(card=card["id"]):
                payload = lut.cube(card, size, D(1))
                hashes.add(hashlib.sha256(payload).digest())
                grid = samples(payload)
                self.assertEqual(len(grid), size ** 3)
                self.assertEqual(grid[0], (0, 0, 0))
                self.assertEqual(grid[-1], (1, 1, 1))
                for i, point in enumerate(grid):
                    for step in (1, size, size * size):
                        k = (i // step) % size
                        if k:
                            prev = grid[i - step]
                            self.assertTrue(all(0 <= x - y <= 1.4 / 16 + 1e-9 for x, y in zip(point, prev)))
                        if k > 1:
                            old = grid[i - 2 * step]
                            self.assertTrue(all(abs(x - 2*y + z) <= 2.4 / 256 + 3e-9
                                                for x, y, z in zip(point, prev, old)))
                gray = grid[::1 + size + size * size]
                self.assertEqual(len(gray), size)
                self.assertTrue(all(all(x < y for x, y in zip(a, b)) for a, b in zip(gray, gray[1:])))
                if card["id"] == "mono":
                    self.assertTrue(all(r == g == b for r, g, b in grid))
        self.assertGreaterEqual(len(cards), 44)
        self.assertEqual(len(cards), len(hashes))

    def test_zero_is_exact_identity_and_red_fastest(self):
        grid = samples(lut.cube(lut.palette("sequence"), 33, D(0)))
        self.assertEqual(len(grid), 33 ** 3)
        for i, point in enumerate(grid):
            self.assertEqual(point, ((i % 33) / 32, (i // 33 % 33) / 32, (i // 1089) / 32))

    def test_cli_determinism_validation_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            def export(name, card="sequence", *args, code=0):
                p = subprocess.run([sys.executable, "-B", "-S", lut.__file__, "--card", card,
                                    "-o", name, *args], cwd=temp, capture_output=True, encoding="utf-8")
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                return json.loads(p.stdout) if not code else None

            first = export("色卡.cube")
            second = export("other.cube", "sequence", "--strength", "0.600", "--size", "33")
            raw = (Path(temp) / "色卡.cube").read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertNotIn(temp.encode("utf-8"), raw)
            self.assertEqual(first["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(second["sha256"], first["sha256"])
            self.assertEqual((Path(temp) / "other.cube").read_bytes(), raw)
            export("色卡.cube", "cloud", code=2)
            export("new.txt", code=2)
            export("new.cube", "no-such-card", code=2)
            export("new.cube", "sequence", "--size", "12", code=2)
            for bad in ("nan", "inf", "1.001", "-1", "0.0001"):
                export("new.cube", "sequence", "--strength", bad, code=2)
            self.assertEqual((Path(temp) / "色卡.cube").read_bytes(), raw)
            self.assertEqual(len(list(Path(temp).iterdir())), 2)

    def test_path_validation_never_interprets_protocols_or_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for bad in ("https://example.invalid/x.cube", "file:x.cube", "//network/x.cube",
                        r"\\network\share\x.cube"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    lut.publish(bad, b"test")
            if os.name == "nt":
                with self.assertRaises(ValueError):
                    lut.publish(str(folder / "look:v1.cube"), b"test")
            else:
                (folder / "00:01").mkdir()
                path = folder / "00:01/look:v1.cube"
                lut.publish(str(path), b"original")
                self.assertEqual(path.read_bytes(), b"original")
                with self.assertRaises(ValueError):
                    lut.publish(str(path), b"replacement")
                self.assertEqual(path.read_bytes(), b"original")
                # Real CLI; "./" makes the colon-bearing basename an explicit local path.
                p = subprocess.run([sys.executable, "-B", "-S", lut.__file__, "--card", "sequence",
                                    "--size", "17", "-o", "./look:v1.cube"], cwd=temp,
                                   capture_output=True, encoding="utf-8")
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertEqual(json.loads(p.stdout)["status"], "written")
                self.assertTrue((folder / "look:v1.cube").is_file())

    def test_hardlink_permission_falls_back_to_create_only_publish(self):
        payload = lut.cube(lut.palette("sequence"), 17, D("0.6"))
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            new = folder / "fallback.cube"
            with patch("export_lut.os.link", side_effect=PermissionError("hard links denied")):
                lut.publish(str(new), payload)
            self.assertEqual(new.read_bytes(), payload)
            self.assertEqual(hashlib.sha256(new.read_bytes()).hexdigest(),
                             hashlib.sha256(payload).hexdigest())
            existing = folder / "existing.cube"
            existing.write_bytes(b"keep me")
            with patch("export_lut.os.link", side_effect=PermissionError("hard links denied")):
                with self.assertRaises(ValueError):
                    lut.publish(str(existing), payload)
            self.assertEqual(existing.read_bytes(), b"keep me")
            raced = folder / "raced.cube"
            with patch("export_lut.os.link", side_effect=FileExistsError("exists")):
                with self.assertRaises(ValueError):
                    lut.publish(str(raced), payload)
            self.assertFalse(raced.exists())


if __name__ == "__main__":
    unittest.main()
