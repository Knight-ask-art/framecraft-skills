"""Create a runtime ZIP from committed HEAD, not local edits.

Use this same builder for release candidates so they match local checks.
Commit synchronized standalone copies before building.
Tagging and publishing are separate steps.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import subprocess
from zipfile import BadZipFile, ZipFile

if __package__:
    from .sync_shared import HANDOFF, mirror_pairs
else:
    from sync_shared import HANDOFF, mirror_pairs


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "framecraft-skills/"
FILES = ("AGENTS.md", "README.md", "CHANGELOG.md", "NOTICES.md", "LICENSE",
         "requirements.txt")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, env={**os.environ, "TZ": "UTC"},
                          check=True, stdout=subprocess.PIPE).stdout


def checked_inventory(commit, paths):
    """Check Git blob IDs before archiving. Ignore staged and working-tree repairs."""
    listing = git("ls-tree", "-r", "-z", commit, "--", *paths, "shared")
    objects = {}
    for row in listing.split(b"\0"):
        if row:
            metadata, name = row.split(b"\t", 1)
            objects[name.decode("utf-8")] = metadata.split()[2]

    # A committed standalone asset without its upstream source is drift too.
    folders = ["shared/handoff-v2/", *(f"skills/{m}/assets/handoff-v2/" for m in HANDOFF)]
    assets = {"handoff.schema.json", "record.schema.json"}
    assets.update(path[len(prefix):] for prefix in folders for path in objects
                  if path.startswith(prefix))
    for source, copy in mirror_pairs(sorted(assets)):
        if source not in objects:
            raise ValueError(f"missing shared source in HEAD: {source}; restore and commit it")
        if objects.get(copy) != objects[source]:
            raise ValueError(f"missing or stale copy in HEAD: {copy} (source: {source}); "
                             "review changes, run python tools/sync_shared.py and commit the copies")
    return {PREFIX + name for name in objects if not name.startswith("shared/")}


def build(destination):
    if destination.suffix.lower() != ".zip":
        raise ValueError("choose a new .zip file")
    if not (ROOT / ".git").exists():
        raise ValueError("run the builder from a Git checkout")
    revision = git("rev-parse", "--verify", "HEAD").strip()
    paths = (*FILES, "skills")
    # Pass one immutable revision to both commands, even if HEAD changes.
    commit = revision.decode("ascii")
    expected = checked_inventory(commit, paths)
    data = git("archive", "--format=zip", "--prefix=" + PREFIX, commit, "--", *paths)
    with ZipFile(BytesIO(data)) as archive:
        members = [f.filename for f in archive.infolist() if not f.is_dir()]
        if (archive.comment != revision or set(members) != expected or
                len(members) != len(expected) or archive.testzip() is not None):
            raise ValueError("archive does not match the committed runtime")
    # Never overwrite an existing build or include the output in its own input.
    with destination.open("xb") as output:
        output.write(data)
    print(f"commit={commit} files={len(members)} sha256={sha256(data).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new ZIP path; does not publish")
    try:
        build(parser.parse_args().destination)
    except (OSError, ValueError, subprocess.CalledProcessError, BadZipFile) as exc:
        parser.error(str(exc))
