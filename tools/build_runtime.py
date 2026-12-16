"""Create a runtime ZIP from committed HEAD, not local edits.

Use this same builder for release candidates so they match local checks.
Tagging and publishing are separate steps.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import subprocess
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "framecraft-skills/"
FILES = ("AGENTS.md", "README.md", "CHANGELOG.md", "NOTICES.md", "LICENSE",
         "requirements.txt")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, env={**os.environ, "TZ": "UTC"},
                          check=True, stdout=subprocess.PIPE).stdout


def build(destination):
    if destination.suffix.lower() != ".zip":
        raise ValueError("choose a new .zip file")
    if not (ROOT / ".git").exists():
        raise ValueError("run the builder from a Git checkout")
    revision = git("rev-parse", "--verify", "HEAD").strip()
    paths = (*FILES, "skills")
    # Pass one immutable revision to both commands, even if HEAD changes.
    commit = revision.decode("ascii")
    inventory = git("ls-tree", "-r", "-z", "--name-only", commit, "--", *paths)
    expected = {PREFIX + p.decode("utf-8") for p in inventory.split(b"\0") if p}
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
