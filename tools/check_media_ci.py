#!/usr/bin/env python3
"""Strict CI smoke test for actual contact-sheet text rendering and local paths."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "skills/video-prompt-reverse/scripts/probe_video.py"


def run(*argv):
    subprocess.run(argv, check=True, timeout=120)


def main():
    # Non-ASCII and spaces force the real CLI to exercise local path handling.
    # TemporaryDirectory cleanup also checks that subprocesses/file handles close.
    with tempfile.TemporaryDirectory(prefix="framecraft media ") as directory:
        folder = Path(directory)
        video = folder / "测试视频.mp4"
        output = folder / "联系表"
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-f", "lavfi", "-i", "color=c=red:s=320x180:d=2:r=10",
            "-c:v", "libx264", "-threads:v", "1", "-pix_fmt", "yuv420p", str(video))
        run(sys.executable, str(PROBE), str(video), "--output-dir", str(output),
            "--interval", "0.5", "--contact-sheet", "--sheet-cols", "2", "--sheet-rows", "2",
            "--sheet-tile-width", "160")
        manifest = json.loads((output / "video_manifest.json").read_text(encoding="utf-8"))
        sheets = manifest["contact_sheets"]
        if not sheets or sum(sheet["frame_count"] for sheet in sheets) < 4:
            raise RuntimeError("CI expected a contact sheet with at least four extracted frames")
        for sheet in sheets:
            if sheet.get("timestamp_burned") is not True:
                raise RuntimeError("CI requires successful drawtext rendering, including a usable font")
            with Image.open(sheet["path"]) as image:
                # A solid red source has no white text; check each occupied tile
                # rather than trusting the timestamp_burned metadata alone.
                rgb = image.convert("RGB")
                for index in range(sheet["frame_count"]):
                    x = 8 + index % 2 * (160 + 8)
                    y = 8 + index // 2 * (90 + 8)
                    tile = rgb.crop((x, y, x + 160, y + 90))
                    red, green, blue = tile.split()
                    if ImageChops.darker(ImageChops.darker(red, green), blue).getextrema()[1] < 190:
                        raise RuntimeError(f"CI contact sheet tile {index + 1} lacks rendered white text")
    print("FFmpeg contact sheet: timestamp rendering and local-path smoke passed")


if __name__ == "__main__":
    main()
