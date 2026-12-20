"""Create a runtime ZIP from committed HEAD, not local edits.

Use this same builder for release candidates so they match local checks.
Commit synchronized standalone copies before building.
Tagging and publishing are separate steps.
"""
import argparse
from hashlib import sha1, sha256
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

# Keep test drivers in source and CI. Exclude only audited paths, never user self-tests.
SOURCE_ONLY = (
    "skills/midjourney-v9/scripts/test_lint.py",
    "skills/video-roughcut-qc/scripts/test_roughcut_cadence.py",
    "skills/video-roughcut-qc/scripts/test_roughcut_color.py",
    "skills/video-roughcut-qc/scripts/test_roughcut_qc.py",
    "skills/visual-style-library/scripts/test_export_lut.py",
    "skills/video-prompt-reverse/scripts/test_video_prompt_reverse.py",
)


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
    return {PREFIX + name: oid for name, oid in objects.items()
            if not name.startswith("shared/") and name not in SOURCE_ONLY}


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
    exclusions = [":(exclude,literal)" + name for name in SOURCE_ONLY]
    data = git("archive", "--format=zip", "--prefix=" + PREFIX, commit, "--", *paths, *exclusions)
    with ZipFile(BytesIO(data)) as archive:
        members = [f for f in archive.infolist() if not f.is_dir()]
        if (archive.comment != revision or len(members) != len(expected) or
                {f.filename for f in members} != expected.keys()):
            raise ValueError("archive does not match the committed runtime")
        # Git attributes can transform bytes without changing paths or breaking ZIP CRCs.
        # Reading each member once checks its CRC and lets us compare Git blob IDs.
        digest = sha1 if len(revision) == 40 else sha256
        for member in members:
            header = f"blob {member.file_size}\0".encode("ascii")
            blob = digest(header, usedforsecurity=False)
            with archive.open(member) as source:
                while chunk := source.read(1024 * 1024):
                    blob.update(chunk)
            if blob.hexdigest().encode("ascii") != expected[member.filename]:
                raise ValueError(f"archive content differs from HEAD: {member.filename}; "
                                 "check Git attributes for export or encoding conversions")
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
