"""Offline review of recurring creative choices across works. No model calls."""
import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from itertools import combinations
import json
import re
from pathlib import Path
import sys

CASES = Path(__file__).with_name("cases.json")
AXES = ("人物", "表演", "机位", "构图", "光线", "色彩", "场景", "情绪")
KINDS = ("指定", "有据", "待查", "套用")
STATES = ("通过", "失败", "待验", "缺失")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def suite(holdout=False):
    data = read(CASES)
    works = {k: (theme, text) for k, theme, text in data["holdout" if holdout else "works"]}
    locks = {}
    for series in ([] if holdout else data["series"]):
        for i, shot in enumerate(series["shots"], 1):
            key = series["id"] + str(i)
            works[key] = (series["id"], series["brief"] + f"第{i}张，{shot}。")
            locks[key] = series["locks"]
    return works, locks


def template(layer, holdout):
    works, locks = suite(holdout)
    rows = []
    for key in works:
        row = {"id": key, "status": "缺失", "reason": ""}
        if layer == "text":
            row["prompt"] = ""
        else:
            row.update(file="", sha256="")
        if key in locks:
            row["locks"] = dict.fromkeys(locks[key], "待验")
        else:
            row["choices"] = []
        rows.append(row)
    return {"suite": sha256(CASES.read_bytes()).hexdigest(), "holdout": holdout, "layer": layer,
            "arm": "", "reviewer": "", "conditions": "", "rows": rows}


def file_hash(path):
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate(data, directory, holdout):
    require(data["holdout"] is holdout and data["suite"] == sha256(CASES.read_bytes()).hexdigest(),
            "题组或版本不一致")
    require(data["layer"] in ("text", "image", "video"), "评测层无效")
    for field in ("arm", "reviewer", "conditions"):
        require(filled(data[field]), f"缺少 {field}")
    works, locks = suite(holdout)
    records = {}
    for row in data["rows"]:
        key, status = row["id"], row["status"]
        require(key in works and key not in records, f"未知或重复题号 {key}")
        require(status in STATES, f"{key} 判定无效")
        records[key] = row
        if status != "缺失":
            require(filled(row["reason"]), f"{key} 缺核验依据")
            if data["layer"] == "text":
                require(filled(row["prompt"]), f"{key} 缺原稿")
            else:
                require(filled(row["file"]), f"{key} 缺媒体文件")
                path = directory / row["file"]
                require(path.is_file() and path.stat().st_size and file_hash(path) == row["sha256"],
                        f"{key} 原件缺失或摘要不符")
        if key in locks:
            require(not row.get("choices") and set(row["locks"]) == set(locks[key]), f"{key} 连续项有误")
            values = set(row["locks"].values())
            require(values <= {"通过", "失败", "待验"}, f"{key} 连续项判定无效")
            require(status != "通过" or values == {"通过"}, f"{key} 连续项尚未全部通过")
            require("失败" not in values or status == "失败", f"{key} 连续性失败被隐藏")
            require(status != "缺失" or values == {"待验"}, f"{key} 未交片不能判连续")
            continue
        seen = set()
        require(isinstance(row["choices"], list), f"{key} 标注须为列表")
        require(status != "通过" or row["choices"], f"{key} 通过作品尚未标注")
        require(status != "缺失" or not row["choices"], f"{key} 缺失作品不能标注")
        for choice in row["choices"]:
            require(isinstance(choice, list) and len(choice) == 4 and all(map(filled, choice)),
                    f"{key} 标注需要维度、标签、归因、依据")
            axis, tag, kind, evidence = choice
            require(axis in AXES and kind in KINDS and tag == tag.strip(), f"{key} 标注无效")
            require((axis, tag) not in seen, f"{key} 重复标注")
            seen.add((axis, tag))
    require(records.keys() == works.keys(), "必须保留全部题号，未交用缺失标记")
    return records


def summarize(records, ids, works):
    features = defaultdict(list)
    pairs = defaultdict(list)
    coverage = Counter()
    flagged = set()
    for key in ids:
        categories = set()
        free = []
        for axis, tag, kind, evidence in records[key]["choices"]:
            categories.add(axis)
            features[axis, tag].append((key, kind, evidence))
            if kind != "指定":
                free.append((axis, tag))
        coverage.update(categories)
        for left, right in combinations(sorted(free), 2):
            if left[0] != right[0]:
                pairs[left, right].append(key)
    repeats = []
    for (axis, tag), entries in sorted(features.items()):
        if len(entries) < 2:
            continue
        free = [key for key, kind, _ in entries if kind != "指定"]
        suspect = [key for key, kind, _ in entries if kind == "套用"] if len(free) >= 2 else []
        flagged.update(suspect)
        groups = defaultdict(list)
        for key in free:
            groups[works[key][0]].append(key)
        repeats.append({"维度": axis, "选择": tag, "出现作品数": len(entries),
                        "排除指定后": len(free), "涉及组别": dict(groups),
                        "复核": len(free) >= 2 and any(e[1] in ("待查", "套用") for e in entries),
                        "逐题归因与证据": entries})
    return {"题号": ids, "各维已标作品数": {k: coverage[k] for k in AXES},
            "重复选择": repeats,
            "跨维组合线索": [{"组合": pair, "题号": keys} for pair, keys in sorted(pairs.items()) if len(keys) >= 2],
            "人工判为套用且有自主重复的题号": sorted(flagged)}


def echoes(records, ids, works):
    """Literal text leads only. Never turn a repeated phrase into a quality score."""
    fragments = defaultdict(set)
    for left, right in combinations(ids, 2):
        a, b = records[left]["prompt"], records[right]["prompt"]
        for match in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            for phrase in re.split(r"[，。；、！？\n]", a[match.a:match.a + match.size]):
                phrase = phrase.strip()
                if len(phrase) >= 4:
                    fragments[phrase].update((left, right))
    return [{"片段": phrase, "题号": sorted(keys),
             "题面已有原文": sorted(k for k in keys if phrase in works[k][1])}
            for phrase, keys in sorted(fragments.items(), key=lambda item: (-len(item[1]), item[0]))]


def report(data, records, holdout):
    works, locks = suite(holdout)
    independent = [k for k in works if k not in locks]
    passed = [k for k in independent if records[k]["status"] == "通过"]
    observed = [k for k in independent if records[k]["status"] != "缺失"]
    statuses = {s: [k for k in independent if records[k]["status"] == s] for s in STATES}
    continuity = {}
    for key in locks:
        row = records[key]
        group = works[key][0]
        continuity.setdefault(group, {})[key] = {field: row[field] for field in ("status", "locks", "reason")}
    result = {"记录": {k: data[k] for k in ("suite", "layer", "arm", "reviewer", "conditions", "holdout")},
            "独立题核验": statuses,
            "未通过原因": {k: records[k]["reason"] for k in independent if k not in passed},
            "全部提交排查": summarize(records, observed, works),
            "独立题通过后": summarize(records, passed, works), "系列逐镜核验": continuity,
            "说明": "人工标注的复核线索。未标注不代表没有重复。系列不计入跨作品统计，不按变化多少判胜。"}
    if data["layer"] == "text":
        result["字面重复线索"] = echoes(records, observed, works)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    brief = commands.add_parser("brief")
    brief.add_argument("id")
    init = commands.add_parser("init")
    init.add_argument("path", type=Path)
    init.add_argument("--layer", choices=("text", "image", "video"), required=True)
    review = commands.add_parser("report")
    review.add_argument("files", nargs="+", type=Path)
    for cmd in (brief, init, review):
        cmd.add_argument("--holdout", action="store_true")
    args = parser.parse_args()
    works, locks = suite(args.holdout)
    try:
        if args.command == "brief":
            require(args.id in works, "未知题号或未选择对应题组")
            print(works[args.id][1])
            return
        if args.command == "init":
            with args.path.open("x", encoding="utf-8") as stream:
                json.dump(template(args.layer, args.holdout), stream, ensure_ascii=False, indent=2)
            return
        require(len(args.files) <= 2, "一次只比较两组")
        data = [read(path) for path in args.files]
        records = [validate(d, p.parent, args.holdout) for d, p in zip(data, args.files)]
        result = {"分组": [report(d, r, args.holdout) for d, r in zip(data, records)]}
        if len(data) == 2:
            a, b = data
            require(a["arm"] != b["arm"] and a["conditions"] == b["conditions"] and a["layer"] == b["layer"],
                    "对照需要不同组名、同一层与相同条件")
            common = [k for k in works if k not in locks and all(r[k]["status"] == "通过" for r in records)]
            result["双方均通过的独立题"] = {d["arm"]: summarize(r, common, works) for d, r in zip(data, records)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
