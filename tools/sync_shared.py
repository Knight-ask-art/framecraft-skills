"""Synchronize standalone skill copies from shared source. Run from any directory."""
import argparse
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ("lighting-design", "gpt-image-26-sunburst")
REQUIRED_ASSETS = ("handoff.schema.json", "record.schema.json")


def mirror_pairs(assets):
    """Repository-relative POSIX paths, for either a worktree or a Git tree."""
    for module in ("framecraft", "kling-video", "seedance-director"):
        yield "shared/video-shot-essentials.md", f"skills/{module}/references/video-shot-essentials.md"
    for module in HANDOFF:
        yield "shared/handoff_contract.py", f"skills/{module}/scripts/handoff_contract.py"
        for name in assets:
            yield f"shared/handoff-v2/{name}", f"skills/{module}/assets/handoff-v2/{name}"
    for module in ("realistic-human-skin", "realistic-photography"):
        for name in ("compose_contract.py", "media_check.py", "release_suite.py", "select_probe.py"):
            yield f"shared/{name}", f"skills/{module}/scripts/{name}"
        for name in ("integration.md", "release-suite.md", "scene-transfer.md", "tool-adapter.md"):
            yield f"shared/{name}", f"skills/{module}/references/{name}"


def handoff_assets():
    names = set(REQUIRED_ASSETS)
    for folder in (ROOT / "shared/handoff-v2",
                   *(ROOT / f"skills/{module}/assets/handoff-v2" for module in HANDOFF)):
        if folder.is_dir():
            names.update(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())
    return sorted(names)


def sync(check=False):
    pairs = list(mirror_pairs(handoff_assets()))
    missing = []
    for source, copy in pairs:
        original, target = ROOT / source, ROOT / copy
        if not original.is_file():
            if target.exists() or target.is_symlink():
                raise ValueError("orphan shared copy: " + str(target))
            missing.append(original)
    if missing:
        raise ValueError("missing shared source: " + str(missing[0]))
    for source, copy in pairs:
        original, target = ROOT / source, ROOT / copy
        if check:
            if not target.is_file() or original.read_bytes() != target.read_bytes():
                raise ValueError("shared drift: " + str(target))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    sync(parser.parse_args().check)
