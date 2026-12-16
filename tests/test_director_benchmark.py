"""Freeze creative briefs and evaluation conditions, not the desired prose."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import unittest

from PIL import Image


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"
V1 = {
    "briefs.md": "9717581ac9f06476413a435305d85a42cd484e507803d99e1f6490d8df0a6109",
    "protocol.md": "f502076e916f042323da8fe119856fa3d0ff39fc5a61c8274ff18f321c61a2b0",
    "rubric.md": "678a1cb4df3f06b685db50894f31d4b65b48731cf573faf895a18f2023066d19",
}


class DirectorBenchmark(unittest.TestCase):
    def test_frozen_version(self):
        for name, digest in V1.items():
            with self.subTest(name=name):
                normalized = (BENCH / "v1" / name).read_text(encoding="utf-8")
                self.assertEqual(sha256(normalized.encode()).hexdigest(), digest)

    def test_brief_and_review_inventory(self):
        briefs = (BENCH / "v1/briefs.md").read_text(encoding="utf-8")
        rubric = (BENCH / "v1/rubric.md").read_text(encoding="utf-8")
        cases = [f"{group}0{index}" for group in "SLRV" for index in range(1, 6)]
        self.assertCountEqual(re.findall(r"^## (\w+)$", briefs, re.M), cases)
        self.assertCountEqual(re.findall(r"^\| (\w\d\d) \|", rubric, re.M), cases)
        bodies = re.findall(r"^```text\n(.*?)\n```$", briefs, re.M | re.S)
        self.assertEqual(len(bodies), len(cases))
        self.assertEqual(len(set(bodies)), len(cases))

    def run_case(self, *argv, code=0):
        p = subprocess.run([sys.executable, "-B", str(BENCH / "brief.py"), *argv],
                           capture_output=True, text=True, encoding="utf-8", cwd=BENCH.parent)
        self.assertEqual(p.returncode, code, p.stderr)
        if code:
            self.assertEqual(p.stdout, "")
            self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def test_cli_prints_exact_input_only(self):
        text = (BENCH / "v1/briefs.md").read_text(encoding="utf-8")
        for section in text.split("\n## ")[1:]:
            key, body = section.split("\n\n```text\n")
            with self.subTest(case=key):
                options = []
                if key.endswith("05"):
                    self.run_case(key, code=2)
                    options.append("--holdout")
                self.assertEqual(self.run_case(key, *options), body.split("```")[0])
        self.run_case("../v1/rubric.md", code=2)

    def test_fourth_demo_preserves_both_outputs_and_mapping(self):
        record = (BENCH / "rain.md").read_text(encoding="utf-8")
        first, second = re.findall(r"^```text\n(.*?)\n```$", record, re.M | re.S)
        self.assertNotEqual(first, second)
        for version, png, webp in (
            ("ordinary", "6ceeab165b147044a17000eee70d57a64ccaac53e1204600a38c220dc4887e27",
             "a313439333222e3fd12e328df5d9d250bc1bbd47070ac7adf972e008f2ddbb37"),
            ("framecraft", "d3902af1a9ec523aa3976c6387919a50e18df48792df42ac8baf23ebbb6bc5d7",
             "09d5a9892386b3466f608d9199f60d8eacd011867ca004227901a573d8dd3055"),
        ):
            path = BENCH / "fixtures" / f"rain-{version}.webp"
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), webp)
            self.assertIn(f"`{png}` | `{webp}`", record)
            with Image.open(path) as image:
                image.load()
                self.assertEqual(image.size, (1024, 1536))
