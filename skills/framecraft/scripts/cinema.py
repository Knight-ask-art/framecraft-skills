"""Offline lookup. Return requested evidence, never choose or assemble a prompt."""
import argparse
import json
from pathlib import Path
import sys

INDEX = Path(__file__).resolve().parents[1] / "assets/cinema/index.json"
GROUPS = ("环境", "剧照", "意图", "表演", "机位", "构图", "布光", "运镜")
FILM = "https://mango.blender.org/wp-content/uploads/2013/05/"
METHOD = "https://github.com/ksamwang/film-creation/tree/02d00c04777a1fadac68eee3c8596d141ad3e1fc"
ALIASES = {"压迫感": "压迫", "孤独感": "孤独", "紧张感": "紧张", "摊牌": "对峙",
           "夜里": "夜景", "夜晚": "夜景", "棚拍": "摄影棚", "街头": "街道"}


def search(rows, group, words):
    terms = [ALIASES.get(w, w).casefold() for w in words]
    for item in rows:
        if item["group"] != group:
            continue
        key = item["source"]
        # Never reverse a technique's possible effect into an emotional prescription.
        fields = [item["name"]]
        if group == "环境":
            fields.extend([item["tags"], key])
        elif group == "剧照":
            fields.extend([key, item["note"]])
        elif group == "运镜" and "tags" in item:
            fields.append(item["tags"])
        haystack = " ".join(fields).casefold()
        if not all(term in haystack for term in terms):
            continue
        result = {"name": item["name"]}
        if group == "环境":
            result.update(id=key, labels=item["note"], source="Poly Haven",
                          url=f"https://polyhaven.com/a/{key}",
                          preview=f"https://cdn.polyhaven.com/asset_img/primary/{key}.png?width=740&height=370&format=webp")
            if "observed" in item:
                result["observed"] = item["observed"]
        elif group == "剧照":
            result.update(source="Tears of Steel · Blender Foundation", preview=FILM + key,
                          observed=item["note"])
        elif group in ("意图", "表演"):
            result["question"] = item["note"]
        elif group == "运镜":
            result.update(possible_effect=item["note"], source=METHOD)
            for field in ("execution", "prompt_cue", "watch_out"):
                if field in item:
                    result[field] = item[field]
        else:
            result.update(possible_effect=item["note"], source=METHOD)
        yield result


def main():
    cli = argparse.ArgumentParser(description="帧造影视参考。指定一类，按空格取交集。结果顺序不代表推荐。")
    cli.add_argument("group", choices=GROUPS)
    cli.add_argument("words", nargs="+")
    cli.add_argument("--limit", type=int, choices=range(1, 9), default=3)
    cli.add_argument("--offset", type=int, default=0)
    args = cli.parse_args()
    words = " ".join(args.words).split()
    if not words or args.offset < 0:
        cli.error("需要具体关键词和非负偏移量")
    try:
        rows = json.loads(INDEX.read_text(encoding="utf-8"))
        matches = list(search(rows, args.group, words))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        cli.error(f"无法读取影视参考索引：{exc}")
    print(json.dumps({"group": args.group, "total": len(matches),
                      "matches": matches[args.offset:args.offset + args.limit]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
