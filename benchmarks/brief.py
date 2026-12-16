"""Print one frozen v1 assignment, not its rubric, a model call or a score."""
import argparse
from pathlib import Path
import re
import sys

SOURCE = Path(__file__).resolve().parent / "v1" / "briefs.md"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", help="S01–S05, L01–L05, R01–R05 or V01–V05")
    parser.add_argument("--holdout", action="store_true", help="allow a 05 evaluation case")
    args = parser.parse_args()
    records = re.findall(r"^## ([SLRV]0[1-5])\n\n```text\n(.*?)\n```$",
                         SOURCE.read_text(encoding="utf-8"), re.M | re.S)
    matches = [brief for key, brief in records if key == args.case]
    if len(matches) != 1:
        parser.error("unknown or ambiguous case")
    if args.case.endswith("05") and not args.holdout:
        parser.error("evaluation case: use --holdout only for a frozen run")
    sys.stdout.reconfigure(encoding="utf-8")
    print(matches[0])


if __name__ == "__main__":
    main()
