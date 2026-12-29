#!/usr/bin/env python3
"""Read-only inventory of optional Framecraft script and media dependencies."""

import argparse
from importlib import metadata
import re
import shutil
import subprocess
import sys

# Keep these in step with requirements*.txt and the media CI in development.md.
RUNTIME = {"Pillow": (10,), "jsonschema": (4, 21)}
DEVELOPMENT = {"PyYAML": (6,)}
MEDIA = {
    "-filters": ("aformat", "anullsrc", "apad", "aresample", "asetpts", "asettb",
                 "ashowinfo", "astats", "atrim", "blackdetect", "colorspace",
                 "concat", "ebur128", "format", "fps", "loudnorm", "lut3d",
                 "metadata", "pad", "scale", "select", "setpts", "setsar",
                 "showinfo", "sidedata", "silencedetect", "tile", "transpose"),
    "-encoders": ("aac", "libx264", "mjpeg", "pcm_s16le"),
    "-bsfs": ("h264_metadata",),
}

ODD_BT709 = ("extractplanes", "pad", "fillborders", "mergeplanes", "crop")
# Optional enhancements and fixture generation; these do not gate ordinary media.
EXTRA_MEDIA = {
    "-filters": ("scdet", "drawtext"),
}
TEST_MEDIA = {
    "-filters": ("color", "drawbox", "geq", "pan", "setparams", "sine", "testsrc2", "volume"),
    "-encoders": ("mpeg4",),
    "-devices": ("lavfi",),
    "-bsfs": ("setts",),
}


def package_status(name, minimum):
    required = ".".join(map(str, minimum))
    try:
        installed = metadata.version(name)
    except metadata.PackageNotFoundError:
        return False, f"{name}>={required}: MISSING"
    # Compare normal release numbers. Exotic/prerelease versions are reported
    # for manual checking rather than falsely certified as compatible.
    match = re.fullmatch(r"(\d+(?:\.\d+)*)(?:\.post\d+)?(?:\+[\w.]+)?", installed)
    if not match:
        return False, f"{name} {installed}: CHECK (requires >={required})"
    actual = tuple(map(int, match[1].split(".")))
    length = max(len(actual), len(minimum))
    meets = actual + (0,) * (length - len(actual)) >= minimum + (0,) * (length - len(minimum))
    return meets, f"{name} {installed}: {'OK' if meets else 'UPDATE'} (requires >={required})"


def run_listing(path, *args):
    try:
        result = subprocess.run([path, *args], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if result.returncode:
        return None, f"exit {result.returncode}"
    return result.stdout + "\n" + result.stderr, None


def tool_status(name):
    path = shutil.which(name)
    if not path:
        return None, f"{name}: MISSING (not on PATH)"
    output, error = run_listing(path, "-version")
    if output is None:
        return None, f"{name}: CHECK ({error})"
    lines = output.strip().splitlines()
    if not lines:
        return None, f"{name}: CHECK (empty version output)"
    return path, f"{name}: OK ({lines[0]})"


def capability_names(output, flag):
    """Parse capability names, not prose/descriptions or substrings."""
    if flag == "-bsfs":
        return {line.strip() for line in output.splitlines()
                if re.fullmatch(r"[a-zA-Z0-9_]+", line.strip())}
    return {match[1] for line in output.splitlines()
            if (match := re.match(r"^\s*[A-Z.]{1,8}\s+([A-Za-z0-9_]+)\s+", line))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require", choices=("scripts", "media", "dev"),
                        help="exit 1 if the selected inventory is incomplete (media: listed production components only)")
    args = parser.parse_args(argv)
    print("Prompt-only: AVAILABLE (no local dependencies; host authorization still required for generation)")
    print(f"Python: {sys.version.split()[0]} (CI baseline: 3.13; other versions not certified)")
    runtime = [package_status(name, minimum) for name, minimum in RUNTIME.items()]
    dev = [package_status(name, minimum) for name, minimum in DEVELOPMENT.items()]
    print("\nScript package inventory:")
    for _, line in runtime:
        print(" ", line)
    print("\nDevelopment package inventory (not needed for ordinary prompts):")
    for _, line in dev:
        print(" ", line)

    print("\nMedia tool inventory:")
    ffprobe, probe_line = tool_status("ffprobe")
    ffmpeg, ffmpeg_line = tool_status("ffmpeg")
    print(" ", probe_line)
    print(" ", ffmpeg_line)
    media_ok = bool(ffprobe and ffmpeg)
    odd_ok = media_ok
    for flag in dict.fromkeys((*MEDIA, *EXTRA_MEDIA, *TEST_MEDIA)):
        required = MEDIA.get(flag, ())
        if not ffmpeg:
            print(f"  {flag}: NOT CHECKED (FFmpeg unavailable)")
            continue
        listing, error = run_listing(ffmpeg, "-hide_banner", flag)
        if listing is None:
            print(f"  {flag}: CHECK ({error})")
            if required:
                media_ok = False
            if flag == "-filters":
                odd_ok = False
            continue
        names = capability_names(listing, flag)
        for name in required:
            present = name in names
            print(f"  {name}: {'OK' if present else 'MISSING'} ({flag})")
            media_ok &= present
        if flag == "-filters":
            print("  BT.709 odd-size color conversion (conditional):")
            for name in ODD_BT709:
                present = name in names
                print(f"    {name}: {'OK' if present else 'MISSING'}")
                odd_ok &= present
        for name in EXTRA_MEDIA.get(flag, ()):
            print(f"  {name}: {'OK' if name in names else 'MISSING'} (optional enhancement)")
        for name in TEST_MEDIA.get(flag, ()):
            print(f"  {name}: {'OK' if name in names else 'MISSING'} (test fixture component)")
    if not ffmpeg:
        print(f"  BT.709 odd-size color conversion: NOT CHECKED ({', '.join(ODD_BT709)})")
    scripts_ok = all(ok for ok, _ in runtime)
    dev_ok = scripts_ok and all(ok for ok, _ in dev) and sys.version_info[:2] == (3, 13)
    status = {"scripts": scripts_ok, "media": media_ok and odd_ok, "dev": dev_ok}
    print(f"\nProbe (roughcut probe only): {'OK' if ffprobe else 'INCOMPLETE'}")
    print(f"Common media components: {'OK' if media_ok else 'INCOMPLETE'}")
    print(f"BT.709 odd-size components: {'OK' if odd_ok else 'INCOMPLETE'}")
    print("\nSummary (inventory only, not a media execution or host-routing test):")
    for key, ok in status.items():
        print(f"  {key}: {'LISTED COMPONENTS PRESENT' if ok else 'INCOMPLETE'}")
    return int(args.require is not None and not status[args.require])


if __name__ == "__main__":
    raise SystemExit(main())
