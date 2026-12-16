"""Select bundled palettes or regenerate the offline gallery and selection guide."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from string import Template
import sys

import selection

ROOT = Path(__file__).resolve().parents[1]
TASKS = {
    "night": "夜景与光区", "interior": "室内光色", "portrait": "肤色与服装",
    "commercial": "食物与商品", "value": "明度与灰阶", "graphic": "图形与文字",
    "landscape": "风景与空间", "sequence": "分镜连续",
}
MEDIA = {"photo": "摄影", "film": "影视", "illustration": "插画", "design": "平面设计", "animation": "动画"}
SOURCES = {"original": "帧造原创配色设计", "historical-inspiration": "历史样片启发的设计，非原图取样"}


def files(card):
    name = card["id"]
    return {"flat": f"assets/{name}.png", "tone": f"assets/{name}-tone.png"}


def text_fields(record, keys):
    return isinstance(record, dict) and all(isinstance(record.get(k), str) and record[k].strip()
                                            for k in keys)


def load_cards(terms):
    cards = json.loads((ROOT / "assets/cards.json").read_text(encoding="utf-8-sig"))
    if not isinstance(cards, list) or not cards:
        raise ValueError("expected a nonempty bundled catalog")
    by_id = {}
    output_names = set()
    for card in cards:
        if not text_fields(card, ("id", "name")) or not re.fullmatch(r"[a-z][a-z0-9_-]*", card["id"]):
            raise ValueError("invalid bundled card id or name")
        key = card["id"]
        if key in by_id:
            raise ValueError(f"duplicate card: {key}")
        by_id[key] = card
        colors, weights = card.get("colors"), card.get("weights")
        if (not isinstance(colors, list) or len(colors) < 2
                or any(not isinstance(c, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", c) for c in colors)
                or not isinstance(weights, list) or len(weights) != len(colors)
                or any(type(w) is not int or w <= 0 for w in weights) or sum(weights) != 100):
            raise ValueError(f"{key}: expected RGB hex swatches and integer percentages totaling 100")
        fields = card.get("selection")
        if not text_fields(fields, ("task", "use", "balance", "protect", "avoid", "source")):
            raise ValueError(f"{key}: missing selection details")
        if fields["task"] not in TASKS or fields["source"] not in SOURCES:
            raise ValueError(f"{key}: unknown task or source")
        media = fields.get("media")
        if (not isinstance(media, list) or not media
                or any(not isinstance(m, str) or m not in MEDIA for m in media)
                or len(set(media)) != len(media)):
            raise ValueError(f"{key}: use distinct supported media")
        selection.validate(card, terms)
        for path in files(card).values():
            if path in output_names or not (ROOT / path).is_file():
                raise ValueError(f"{key}: missing or duplicate PNG: {path}")
            output_names.add(path)
    for key, card in by_id.items():
        near = card["selection"].get("near")
        if not text_fields(near, ("id", "when")) or near["id"] == key or near["id"] not in by_id:
            raise ValueError(f"{key}: expected a distinct bundled card for near.id and a comparison")
    return cards, by_id


def confirmed_requirements(card, terms):
    labels = [terms["facts"][f] for f in card["selection"]["decision"]["requires"]]
    return "；".join(labels) or "无额外现场证据，但仍应符合下列保护项与不用条件"


def gallery_card(card, terms):
    key, name = card["id"], escape(card["name"])
    art, data = files(card), card["selection"]
    media = escape(" / ".join(MEDIA[m] for m in data["media"]))
    colors = "".join(f'<li><span class="swatch" aria-hidden="true" style="--swatch:{c}"></span> {c} · {w}%</li>'
                     for c, w in zip(card["colors"], card["weights"]))
    near = data["near"]
    return f'''<article id="{key}">
<img src="{art["flat"]}" alt="{name}的面积色卡" width="1000" height="400" loading="lazy">
<h3>{name}</h3><p>{escape(data["use"])}</p><p class="meta">{media}</p>
<p class="actions"><a href="{art["flat"]}" download aria-label="下载{name}面积色卡">下载面积卡</a></p>
<details><summary aria-label="查看{name}的配色说明与渐变">用法、比例与渐变</summary>
<p><b>先确认：</b>{escape(confirmed_requirements(card, terms))}。</p>
<p><b>分配：</b>{escape(data["balance"])}</p>
<p><b>保留：</b>{escape(data["protect"])}</p><p><b>不用：</b>{escape(data["avoid"])}</p>
<p><b>比较：</b><a href="#{near["id"]}">{escape(near["when"])}</a></p>
<ul class="weights" aria-label="色号与普通卡的面积权重">{colors}</ul>
<img src="{art["tone"]}" alt="{name}的相邻色过渡参考" width="1000" height="400" loading="lazy">
<p class="actions"><a href="{art["tone"]}" download aria-label="下载{name}渐变色卡">下载渐变卡</a></p>
<p class="meta">{escape(SOURCES[data["source"]])}</p>
</details>
</article>'''


def groups(cards):
    for task, label in TASKS.items():
        group = [card for card in cards if card["selection"]["task"] == task]
        if group:
            yield task, label, group


def gallery(cards, terms):
    template = Template((ROOT / "assets/gallery.html.in").read_text(encoding="utf-8"))
    nav, sections = [], []
    for task, label, group in groups(cards):
        nav.append(f'<a href="#group-{task}">{label}</a>')
        content = "\n".join(gallery_card(card, terms) for card in group)
        sections.append(f'<section aria-labelledby="group-{task}"><h2 id="group-{task}">{label}</h2>'
                        f'<div class="grid">\n{content}\n</div></section>')
    return template.substitute(count=len(cards), navigation="".join(nav), sections="\n".join(sections))


def guide(cards, terms):
    lines = [
        "# 从目标选一张", "", "<!-- 由 scripts/catalog.py build 生成；请编辑 assets/cards.json。 -->", "",
        "先按制作目标缩小范围，再看承载区域和不可改项。默认只给无字面积卡；需要相邻色局部过渡才用渐变卡。比例是设计权重，不是实拍取样或要求出图精确占比。", "",
        "色卡不规定构图、光源、材质、品牌色或人脸。已有满意设计或所有区域都锁定时，不套卡。"
        "渐变卡保留纯色区，仅在色带边界混合；比例看面积卡。", "",
        "可打开[离线图册](../index.html)或查[卡片数据](../assets/cards.json)。"
        "参见[如何判断与拒绝](selection.md)。有疑问时只交一个主要方案以及最关键的取舍。", "",
    ]
    for _, label, group in groups(cards):
        lines += [f"## {label}", ""]
        for card in group:
            flat, tone = files(card).values()
            data = card["selection"]
            weights = " / ".join(f"`{c}` {w}%" for c, w in zip(card["colors"], card["weights"]))
            media = " / ".join(MEDIA[m] for m in data["media"])
            lines += [
                f"### {card['name']} · `{card['id']}`", "",
                f"{data['use']} {media}。 [面积卡](../{flat}) · [渐变卡](../{tone})", "",
                f"- **比例：** {weights}",
                f"- **先确认：** {confirmed_requirements(card, terms)}。",
                f"- **色彩与明度分配：** {data['balance']}",
                f"- **保留：** {data['protect']}",
                f"- **不用：** {data['avoid']}",
                f"- **近邻：** {data['near']['when']}",
                f"- **来源：** {SOURCES[data['source']]}。", "",
            ]
    lines += [
        "## 用现有场景承载颜色", "",
        "> 老裁缝将卷帘门拉到肩高，低头看了一眼还亮着的工作台。附图只参考深灰、暮蓝与少量暖白的配色，"
        "门外偏蓝，台面保留暖意。画面是一个连贯的场景，不显示色条。", "",
        "下镜若已到室外，暖意可移到他手里原本有的牛皮纸袋；若没有合适的承载物，减弱暖色，不为配色另添道具。", "",
    ]
    return "\n".join(lines)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="list matching cards as JSON")
    listing.add_argument("--task", choices=TASKS)
    listing.add_argument("--medium", choices=MEDIA)
    show = commands.add_parser("show", help="get one bundled card and its two attachment paths")
    show.add_argument("id")
    commands.add_parser("terms", help="display structured selector vocabulary")
    pick = commands.add_parser("pick", help="check one scene brief against mandatory conditions")
    pick.add_argument("--brief", type=Path, help="UTF-8 JSON brief; do not mix with manual filters")
    pick.add_argument("--task", choices=TASKS)
    pick.add_argument("--medium", choices=MEDIA)
    pick.add_argument("--intent")
    for name in ("lock", "fact", "without", "reject"):
        pick.add_argument(f"--{name}", action="append")
    build = commands.add_parser("build", help="regenerate the checked-in HTML and Markdown")
    build.add_argument("--check", action="store_true", help="only report outdated generated files")
    args = parser.parse_args()
    try:
        terms = selection.read_terms(ROOT / "assets/selection-terms.json")
        cards, by_id = load_cards(terms)
        if args.command == "build":
            outputs = {ROOT / "index.html": gallery(cards, terms), ROOT / "references/cards.md": guide(cards, terms)}
            for path, content in outputs.items():
                if args.check:
                    if path.read_text(encoding="utf-8") != content:
                        raise ValueError(f"outdated {path.relative_to(ROOT)}; run catalog.py build")
                else:
                    path.write_text(content, encoding="utf-8", newline="\n")
            return
        if args.command == "terms":
            result = {"tasks": TASKS, "media": MEDIA, **terms}
        elif args.command == "pick":
            manual = {"task": args.task, "medium": args.medium, "intent": args.intent,
                      "locks": args.lock, "facts": args.fact, "without": args.without, "reject": args.reject}
            if args.brief is not None:
                if any(v is not None for v in manual.values()):
                    raise ValueError("use --brief or individual flags, not both")
                request = json.loads(args.brief.read_text(encoding="utf-8-sig"))
            else:
                request = {k: v for k, v in manual.items() if v is not None}
            request = selection.brief(request, TASKS, MEDIA, terms)
            result = selection.pick(cards, by_id, request, lambda card: {**card, "files": files(card)})
        elif args.command == "show":
            if args.id not in by_id:
                raise ValueError(f"unknown card id: {args.id}")
            card = by_id[args.id]
            result = {**card, "files": files(card), "ratio_diagnostic": selection.diagnose(card)}
        else:
            matches = [card for card in cards
                       if (args.task is None or card["selection"]["task"] == args.task)
                       and (args.medium is None or args.medium in card["selection"]["media"])]
            result = {"status": "matches" if matches else "no_match",
                      "cards": [{**card, "files": files(card)} for card in matches]}
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
