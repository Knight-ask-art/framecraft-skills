"""Search pinned gallery catalogs. Only explicit network options contact GitHub."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from urllib.request import urlopen

REVISION = "6d432c1c36c50c3f388bb00c2814dd6e7665ac30"
BASE = f"https://raw.githubusercontent.com/anhao/ai-pose-gallery-zh/{REVISION}"
# Verify before parsing. In particular, do not accept arbitrary links from a CSV.
CATALOGS = {
    "full": ("pose-reference-standard", "dbebcfdfa37cddd9fbea4575f3151001db65ba621956722ef3fa74ac3f779a6a"),
    "upper": ("pose-reference-upper", "facfee470cff968dec91a95f9a7ae68c864627fd1f7f5e0acb046868416936f5"),
    "costume": ("costume-reference", "b5c75338e2fbc03905c93caabde9a80b0d2e4c3a3738bb978fd148b063e9df0e"),
    "portrait": ("portrait-reference", "8b5399b5ab120f67c4fbafdaa866ef33bf745607d59aa92842c1c33a9e7e459c"),
}
VIEWS = ("正面", "斜侧", "侧面", "俯视", "仰视")


def download(url, limit):
    with urlopen(url, timeout=25) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("文件超过大小限制")
    return data


def catalog(kind, root):
    name, digest = CATALOGS[kind]
    relative = f"skills/{name}/references/catalog.csv"
    if root is None:
        raw = download(f"{BASE}/{relative}", 1024 * 1024)
    else:
        path = root / relative
        if not path.exists():
            path = root / f"{name}.csv"
        raw = path.read_bytes()
    # Git on Windows can check out CSV with CRLF.
    normalized = raw.replace(b"\r\n", b"\n")
    if digest not in {hashlib.sha256(data).hexdigest() for data in (raw, normalized)}:
        raise ValueError(f"{name} 与固定版本不符，请核对来源与版本")
    return csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))


def eligible(kind, row):
    if kind == "upper":
        return row.get("分类") == "可爱系"
    if kind == "full":
        return row.get("体系") == "全身单人・标准系"
    return True


def asset(root, relative):
    if root:
        path = (root / relative).resolve()
        if path.is_relative_to(root.resolve()) and path.is_file():
            return str(path)
    return f"{BASE}/{relative}"


def search(rows, kind, words, view=None, section=None, exact=None, root=None):
    for row in rows:
        # A short CSV row can omit optional fields, but never invent its asset identity.
        if not row.get("id") or not row.get("图片"):
            continue
        if not eligible(kind, row) or (exact and row["id"] != exact):
            continue
        if view and row.get("角度") != view:
            continue
        if section and row.get("分区") != section:
            continue
        fields = {k: v or "" for k, v in row.items() if k is not None and k not in ("图片", "热门")}
        text = " ".join(fields.values()).casefold()
        if not all(word.casefold() in text for word in words):
            continue
        result = {k: v for k, v in fields.items() if k not in ("英文关键词", "标签")}
        result["image"] = asset(root, row["图片"].removeprefix("../../"))
        if "角度" in row:
            result["depth"] = asset(root, f"img/depth/{row['id']}.webp")
        yield result


def fetch_picture(location, dest):
    if not location.startswith(BASE + "/img/"):
        return location  # Already available in the local checkout.
    path = dest / location.rsplit("/", 1)[1]
    if path.exists():
        raise FileExistsError(f"目标已存在，请核实本地文件或另选目录：{path}")
    data = download(location, 12 * 1024 * 1024)
    if path.suffix == ".png":
        valid = data.startswith(b"\x89PNG\r\n\x1a\n")
    else:
        valid = data.startswith(b"RIFF") and data[8:12] == b"WEBP"
    if not valid:
        raise ValueError("返回内容与图片格式不符")
    dest.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
    return str(path.resolve())


def main():
    parser = argparse.ArgumentParser(description="查个人练习参考。默认只返回位置，未看图或提交生成。")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--root", type=Path, help="本地上游仓库或四份 CSV 所在目录")
    source.add_argument("--online", action="store_true", help="从固定版本读取单份目录，关键词留在本机")
    parser.add_argument("kind", choices=CATALOGS)
    parser.add_argument("words", nargs="*", help="所有关键词都要命中")
    parser.add_argument("--view", choices=VIEWS)
    parser.add_argument("--section", choices=("正脸参考", "造型氛围"))
    parser.add_argument("--limit", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--offset", type=int, default=0, help="跳过已核对的候选数")
    parser.add_argument("--id", help="完整图片编号，精确匹配")
    parser.add_argument("--fetch", type=Path, metavar="DIR", help="仅按完整编号取一张原图，允许联网，不覆盖")
    parser.add_argument("--depth", action="store_true", help="配合 --fetch 只取深度图")
    args = parser.parse_args()
    pose = args.kind in ("full", "upper")
    if (args.view and not pose) or (args.section and args.kind != "portrait"):
        parser.error("角度只用于姿势，分区只用于人像")
    if args.fetch and not args.id:
        parser.error("取图必须提供完整 --id")
    if args.offset < 0 or (args.offset and args.id):
        parser.error("偏移量不能为负，按编号检索不分页")
    if args.depth and not (args.fetch and pose):
        parser.error("--depth 仅适用于取姿势图")
    words = " ".join(args.words).split()
    if not (words or args.id):
        parser.error("请指定关键词或完整编号")
    try:
        rows = catalog(args.kind, args.root)
        hits = list(search(rows, args.kind, words, args.view, args.section, args.id, args.root))
        selected = hits[args.offset:args.offset + args.limit]
        if args.fetch and selected:
            key = "depth" if args.depth else "image"
            selected[0][key] = fetch_picture(selected[0][key], args.fetch)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps({"total": len(hits), "matches": selected}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
