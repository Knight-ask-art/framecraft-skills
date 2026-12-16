"""Audit a declared sequence; never parse a creator's prose or submit media.

Run from a Framecraft *source checkout*. The examples stand in for a host's
interpretation, not machine observations. Review cards are never light commands.
"""
import argparse
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata


HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent / "skills"
EXAMPLES = HERE / "scene_examples.json"
# Catalog medium -> diagnostic medium, compose medium, capture mode.
MODES = {
    "photo": ("photo", "photo", "physical_photo"),
    "film": ("video", "photo", "physical_photo"),
    "illustration": ("illustration", "illustration", "virtual"),
    "animation": ("illustration", "illustration", "virtual"),
    "design": ("other", "other", "virtual"),
}


# Display-only summaries for the English review cards in the bilingual examples.
# The JSON report retains the original retrieved checks and repairs.
ZH_REVIEW = {
    "transfer.rule.receiver-rebinding": "按新几何重查受光面、遮挡与局部对比。换时相后重新检查光路，别照搬上一镜亮斑。",
    "transfer.rule.medium-abstraction": "用原有笔触、轮廓和色块表达受光关系。若风格漂移，先恢复原媒介的形、线和配色。",
    "perception.concept.local-vs-global": "全图明暗分布相近，也可能局部用光不同。分开看整幅、区域和边缘细节。",
    "perception.concept.highlight-rolloff-principle": "检查亮部过渡和光源中心，保住剪切前的层次，不假定已剪切的信息还在。",
}


class Hold(ValueError):
    """No draft may be issued until a declared constraint is reconciled."""


def require(condition, message):
    if not condition:
        raise Hold(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def token(label):
    # Only identifiers are normalized. Never fold literal artwork or title text.
    return unicodedata.normalize("NFKC", label).strip().casefold()


def shape(data, required, optional=()):
    require(isinstance(data, dict) and set(required) <= data.keys() <= set(required) | set(optional),
            "缺字段或含未处理字段，请核对制作记录。")


def pairs(items):
    data = {}
    for key, value in items:
        require(key not in data, "字段重复，请先消解冲突：" + key)
        data[key] = value
    return data


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)


def run(relative, *args):
    script = SKILLS / relative
    require(script.is_file(), "缺少相应模块；请用完整源码仓库复核。")
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(script), *args],
                          cwd=script.parent, capture_output=True, encoding="utf-8", timeout=60)
    require(proc.returncode == 0, "工具未能完成：" + script.name)
    return json.loads(proc.stdout)


def reference(spec, path):
    if spec is None:
        require(path is None, "未分配用途的附件不能自动带入。")
        return None
    shape(spec, ("id", "role", "sha256"))
    require(text(spec["id"]) and spec["role"] in ("style", "subject", "composition"),
            "先确认一张参考图的唯一用途。")
    require(path is not None and path.is_file(), "缺指定参考原件；不能改用旧图或猜选附件。")
    from PIL import Image
    content = path.read_bytes()
    digest = sha256(content).hexdigest()
    require(digest == spec["sha256"], "参考内容与指定原件不同，不能按旧用途继续。")
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
    except (Image.DecompressionBombError, SyntaxError) as exc:
        raise Hold("无法安全核对本地参考图。") from exc
    return {**spec, "sha256": digest}


def layout_pointer(framing, source_id):
    """Only a whole-field pointer, not a mention within an authored instruction.

    A format alone cannot replace placement. Never strip words from the actual
    shot: a source name can itself be artwork. Mixed clauses need human review.
    """
    value = unicodedata.normalize("NFKC", framing).strip().casefold().rstrip(".。!！")
    # Ignore an optional delivery format for this check only.
    value = re.sub(r"^(?:\d+\s*:\s*\d+\s*)?(?:[横竖][版屏幅])?[\s,;:]*", "", value)
    name = token(source_id)
    label = re.escape(name)
    source = rf"(?:参考图(?:片)?|附件|原图|示意图|图)\s*[:#]?\s*(?:{label}|[a-z]|\d+|[一二三四五六七八九十])?"
    en_source = rf"(?:reference|ref|image|attachment)(?:(?:\s*[:#]\s*|\s+)(?:{label}|[a-z]|\d+))?"
    # A bare slot must be the assigned identifier. Don't reserve words such as
    # 居中 or 正面, or strip quotation marks around protected lettering.
    if re.fullmatch(r"[a-z]|\d+|[a-z]+[-_]?\d+", name):
        source = rf"(?:{source}|{label})"
        en_source = rf"(?:{en_source}|{label})"
    aspect = r"(?:构图|布局|版式|取景|裁切|站位)"
    pointer = (rf"(?:{aspect}\s*:?\s*)?(?:只借|沿用|照搬|参照|参考|按照|按|同|如|见|照|与|跟|用)?\s*"
               rf"{source}\s*(?:的?\s*{aspect})?\s*(?:所示|一样|相同|一致)?")
    english = (rf"(?:(?:framing|layout|composition)\s*:\s*)?"
               rf"(?:(?:same (?:framing |layout |composition )?as|as in|see|use)\s+)?"
               rf"(?:the )?{en_source}"
               rf"(?: (?:framing|layout|composition))?")
    return bool(re.fullmatch(pointer, value) or re.fullmatch(english, value))


def check_copy_clearance(index, framing, geometry):
    """Compare declared poster ranges only, never infer a box from a brief or a still.

    Admit whole, affirmative layout notes. Unknown context (old alternatives,
    quoted artwork, partial strips, etc.) leaves the original handoff to review.
    """
    if "净区" not in framing or "避开" not in geometry:
        return
    punctuation = str.maketrans("，；％", ",;%")
    noun = r"(?:人物|人脸|脸|人手|手|票边|商标|商品|包装|轮廓|原字)"
    lock = re.fullmatch(
        rf"(?:{noun}(?:[和及与、]{noun})*完整[,;]\s*)?(?:文字区|字区|文案区)避开(人手|人脸|脸|商标|商品)。?",
        geometry.translate(punctuation).strip())
    if not lock:
        return
    subject = {"人手": r"(?:人手|手|左手|右手|持物手|持票手)",
               "人脸": r"(?:人脸|脸)", "脸": r"(?:人脸|脸)"}.get(lock[1], lock[1])
    zone = r"(?:标题|副标|副标题|文字|文案)净区"
    full = r"(?:横跨全宽|横贯全宽|纵贯全高|纵跨全高)"
    number = r"[0-9]{1,3}(?:\.[0-9]{1,3})?"
    placement = re.compile(
        rf"(?:((?:前景)?{subject})|({zone})({full}),?\s*)"
        rf"位于(画高|画宽)的?\s*({number})%\s*[到至~～–-]\s*({number})%")
    note = (r"(?:(?:标题|副标|人物|主体|脸|人脸)(?:居中|[偏移靠][上下左右])"
            r"|[顶底上下]部留给(?:界面|标题|副标))")
    ranges = {}
    for clause in re.split("[;。]", framing.translate(punctuation).strip().rstrip(";。")):
        clause = clause.strip()
        if re.fullmatch(rf"{note}(?:,{note})*", clause):
            continue
        match = placement.fullmatch(clause)
        if not match:
            return
        name, band, span, axis, start, end = match.groups()
        if span and (span.endswith("全宽") != (axis == "画高")):
            return
        key = (axis, name or band)
        lo, hi = Decimal(start), Decimal(end)
        if key in ranges or not 0 <= lo < hi <= 100:
            return
        ranges[key] = (lo, hi)

    for (axis, name), (lo, hi) in ranges.items():
        if name.endswith("净区"):
            continue
        for (other, band), (a, b) in ranges.items():
            if axis == other and band.endswith("净区") and max(lo, a) < min(hi, b):
                raise Hold(f"第 {index} 镜：{name}与{band}的标注在{axis} {max(lo, a)}% 到 {min(hi, b)}% "
                           f"重叠，需核对文字区避开{lock[1]}的要求。保留主体和原字，哪一处获准让位？"
                           "未改构图、未裁切、未验图。")


def choose(look, medium, locks, variant, *, cross_shot=False):
    arc = look.get("intent") == "narrative-stage-progression"
    optional = ("facts", "without", "reject")
    shape(look, ("task", "intent"), (*optional, "arc_approval") if arc else optional)
    require(text(look["task"]) and text(look["intent"]), "先确认任务和用色目的。")
    # A local change of format can add evidence; it cannot remove a shared veto.
    shape(variant, (), ("intent", "facts"))
    intent = variant.get("intent", look["intent"])
    extra = variant.get("facts", [])
    require(text(intent) and isinstance(extra, list) and isinstance(look.get("facts", []), list),
            "请核对本镜意图与依据。")
    require("red-receiver" not in look.get("facts", []),
            "红色焦点可能随切镜出画。请从 look.facts 移除 red-receiver，逐镜确认后写入本镜的 variant.facts。")
    # A sequence-wide direction cannot be supplied, switched or waived by one shot.
    require(arc == (intent == "narrative-stage-progression") and not (arc and extra),
            "三幕走向和授权必须在全片 look 核对，不能逐镜补事实或切换意图。")
    facts = look.get("facts", []) + extra
    args = ["pick", "--task", look["task"], "--medium", medium, "--intent", intent]
    for name, items in (("lock", list(locks)), ("fact", facts),
                        ("without", look.get("without", [])), ("reject", look.get("reject", []))):
        require(isinstance(items, list) and all(text(x) for x in items), "选卡条件不明确。")
        for item in items:
            args.extend(("--" + name, item))
    require("red-receiver" not in extra or "red-receiver" not in look.get("without", []),
            "本镜的 red-receiver 与全片 look.without 冲突，请先核实红色焦点能否使用。")
    result = run("visual-style-library/scripts/catalog.py", *args)
    require(result["status"] == "one_match" and len(result["matches"]) == 1,
            f"不套色：{result['status']}，请确认依据或保留原色。")
    card = result["matches"][0]
    evidence = card["decisive_evidence"]
    require(result["recommendation"] == card["id"] and evidence["medium"] == medium
            and evidence["intent"] == intent and set(evidence["protected_locks"]) == set(locks)
            and set(evidence["confirmed_facts"]) <= set(facts),
            "选卡未覆盖指定条件。")
    if cross_shot and intent == "graphics-readability" and card["id"] == "dark-info":
        # Only the plate requirement broke this tie. It proves neither visibility
        # nor permission in another shot. Keep independently narrowed routes intact.
        plate_only = [{"code": "conflicting_fact", "values": ["dark-info-plate"]}]
        require(not any(other["reasons"] == plate_only for other in result["excluded"]),
                "深底要求不能替代跨镜许可。请逐镜确认字槽仍在画内且获准调整，暂保原色。")
    return {k: card[k] for k in ("id", "name", "selection", "decisive_evidence",
                                 "nearest_alternative", "constraint_comparison")}


def arc_background(look, shots, index, shot, carriers, locks):
    """Bind only this shot's approved backdrop, never the project's full edit scope."""
    approved = look.get("arc_approval")
    require(isinstance(approved, list) and len(approved) == len(shots) >= 3,
            "不套色：needs_evidence，请核对三幕每镜的背景授权 arc_approval。")
    key = shot["paint"]
    require(approved[index - 1] == {"id": shot["id"], "paint": key},
            f"第 {index} 镜与获准的镜序或背景区域不符。")
    # Reserved identifiers and explicit role labels only. The host must verify
    # the meaning of arbitrary names and the actual visible area before approval.
    terms = read(SKILLS / "visual-style-library/assets/selection-terms.json")
    reserved = set(terms["locks"]) | {token(v) for v in locks.values()} | {
        "global", "all", "full-frame", "whole-frame", "foreground", "subject", "person", "actor",
        "face", "wardrobe", "light", "全局", "全图", "全画面", "前景", "主体", "人物", "演员",
        "脸", "人脸", "肤色", "皮肤", "服装", "光源", "灯光", "时相", "商品", "产品", "文字",
    }
    for label in (key, carriers[key]):
        role = token(label).split("(", 1)[0].split(":", 1)[0].strip()
        require(role not in reserved and role.replace("_", "-").replace(" ", "-") not in reserved,
                f"第 {index} 镜不能把全画面、前景、主体或保护项当作获准背景。")
    return {key: carriers[key]}


def diagnose(project):
    medium = project["medium"]
    require(text(medium) and medium in MODES, "未明确媒介，不能代选拍摄方式。")
    require(text(project["query"]) and text(project["review"]), "先确认待核诊断。")
    lighting = run("lighting-design/scripts/knowledge_base.py", "search", project["query"],
                   "--medium", MODES[medium][0], "--use", "review", "--limit", "1")
    require(lighting["status"] == "candidates_only" and len(lighting["matches"]) == 1
            and lighting["exact_matches"] == [project["review"]],
            "诊断缺失或有多义，不取第一条代替确认：" + project["query"])
    entry = lighting["matches"][0]["entry"]
    require(entry["id"] == project["review"] and entry["use"] == "review"
            and entry["verification"]["visual"] == "not_performed" and not entry["clauses"],
            "实际诊断与所需条件不符；不擅自执行。")
    # A negated request with an unrecognized exclusion must not become a positive plan.
    exclusions = project.get("exclude", [])
    require(isinstance(exclusions, list) and all(text(x) for x in exclusions)
            and set(exclusions) == set(lighting["excluded_candidates"])
            and (not lighting["intent_review_required"] or bool(exclusions)),
            "排除项与检索回执不一致，请先确认。")
    review = {"id": entry["id"], "check": entry["observable"], "repair": entry["repair"],
              "excluded": lighting["excluded_candidates"], "avoid": lighting["excluded_phrases"]}
    if "inspect" in project:
        require(text(project["inspect"]), "缺少待核环节。")
        pending = run("lighting-design/scripts/knowledge_base.py", "diagnose", project["inspect"],
                      "--medium", MODES[medium][0], "--scope", "inspect")
        require(pending["status"] == "needs_evidence" and pending["scope"] == "inspect"
                and pending["missing_evidence"] and pending["proposed_change"] is None
                and pending["executed"] is False and pending["visual_validation"] == "not_performed",
                "未取得单一只读复核清单，停止派发。")
        review["pending"] = {k: pending[k] for k in ("workflow", "status", "missing_evidence", "fallback")}
    return review


def sequence(project, attachment=None):
    shape(project, ("brief", "medium", "look", "query", "review", "locks",
                    "carriers", "shots"), ("exclude", "reference", "inspect"))
    require(text(project["brief"]), "缺少任务说明。")
    locks, carriers, shots = project["locks"], project["carriers"], project["shots"]
    require(isinstance(locks, dict) and locks and all(text(k) and text(v) for k, v in locks.items()),
            "连续保护项需要清楚的名称与内容。")
    require(isinstance(carriers, dict) and carriers and all(text(k) and text(v) for k, v in carriers.items())
            and len({token(k) for k in [*locks, *carriers]}) == len(locks) + len(carriers),
            "用色区域与锁定区域重合或不明确。")
    require(isinstance(shots, list) and len(shots) >= 2, "至少两镜才能检查跨镜交接。")
    require("reference" not in project or project["reference"] is not None, "请明确附件用途。")
    ref = reference(project.get("reference"), attachment)
    review = diagnose(project)
    _, medium, capture = MODES[project["medium"]]
    require(isinstance(project["look"], dict), "缺选卡记录。")
    scope = {"preserve": locks, "permitted": carriers, "excluded": review["excluded"],
             "reject": project["look"].get("reject", [])}
    anchors = {"edit_scope": scope}
    if ref:
        anchors["reference_source"] = ref
    checked, cards = [], {}
    seen = set()
    with tempfile.TemporaryDirectory() as td:
        record = Path(td) / "scene.json"
        for index, shot in enumerate(shots, 1):
            keys = ("id", "scene", "light", "framing", "beat", "paint", "direction")
            shape(shot, keys, ("overrides", "role", "variant"))
            require(all(text(shot[k]) for k in keys) and token(shot["id"]) not in seen,
                    f"第 {index} 镜字段缺失或镜号重复。")
            seen.add(token(shot["id"]))
            if ref and ref["role"] == "composition" and layout_pointer(shot["framing"], ref["id"]):
                raise Hold(f"第 {index} 镜取景只指向参考图。纯借构图不上传原图；"
                           "请按目标画幅写明主体落点、占幅及必须留全的边界，别照裁原图。")
            require(shot["paint"] in carriers, f"第 {index} 镜没有获准的配色承载区。")
            overrides = shot.get("overrides", {})
            require(isinstance(overrides, dict) and overrides.keys() <= locks.keys()
                    and all(text(v) for v in overrides.values()), "未识别的锁定项变更。")
            card = choose(project["look"], project["medium"], locks, shot.get("variant", {}), cross_shot=True)
            # A carrier name cannot prove that the authorized drape is still in frame.
            require(not (card["id"] == "pack-gloss" and "material" in locks),
                    "锁材质时，单场侧幕许可不能跨镜沿用。请先逐镜确认侧幕在画内且获准调整，暂保原色。")
            if card["id"] == "narrative-arc":
                allowed = arc_background(project["look"], shots, index, shot, carriers, locks)
                scope = {**scope, "permitted": allowed}
                anchors["edit_scope"] = scope
            cards[card["id"]] = card["selection"]
            values = {
                "environment": ("environment", shot["scene"]),
                "light_ledger": ("lighting", [{"id": shot["id"], "description": shot["light"]}]),
                "capture_profile": ("photography", {"mode": capture, "framing": shot["framing"]}),
                "style_intent": ("style", {"medium": medium, "palette": card["id"],
                                          "carrier": shot["paint"], "direction": shot["direction"],
                                          "review": review["id"]}),
                "edit_scope": ("user", {**scope, "preserve": {**locks, **overrides}}),
            }
            if ref:
                values["reference_source"] = ("user", {**ref, "role": shot.get("role", ref["role"])})
            else:
                require("role" not in shot, "未绑定参考不能声明其用途。")
            plan = {
                "execution": {"track": "prompt_only", "capability": "D"},
                "claims": [{"field": k, "role": role, "value": v} for k, (role, v) in values.items()],
                "locked_fields": anchors, "required_fields": list(values),
            }
            if checked:
                plan["scene_transition"] = {
                    "from_scene_id": checked[-1]["id"], "to_scene_id": shot["id"],
                    "reference_scope": "reference_source" if ref else "none",
                    "field_origins": dict.fromkeys(
                        ("environment", "light_ledger", "capture_profile", "style_intent"), "target"),
                }
            record.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
            result = run("realistic-photography/scripts/compose_contract.py", str(record))
            require(result["status"] == "ready_for_prompt" and result["visual_pass"] is False,
                    f"第 {index} 镜：" + "; ".join(result["errors"]))
            fields = result["fields"]
            require(all(fields.get(k) == v for k, (_, v) in values.items())
                    and all(fields.get(k) == v for k, v in anchors.items()), "交接字段发生漂移。")
            if project["medium"] == "design" and "geometry" in locks:
                check_copy_clearance(index, shot["framing"], locks["geometry"])
            audit = {k: v for k, v in card.items() if k != "selection"}
            checked.append({"id": shot["id"], "beat": shot["beat"], "fields": fields, "choice": audit})
    return {"status": "plan_only", "visual_pass": False, "submitted": False,
            "shots": checked, "cards": cards, "review": review}


def ordered_terms(record, *keys):
    # These vocabularies are unordered. Never reorder shots or normalize literal artwork.
    require(isinstance(record, dict), "旧回执缺少交接记录。")
    result = record.copy()
    for key in keys:
        values = record.get(key)
        require(isinstance(values, list) and all(text(v) for v in values), "旧回执缺少完整词表依据。")
        result[key] = sorted(values)
    return result


def arc_choice(choice):
    require(isinstance(choice, dict), "旧回执缺少选卡依据。")
    evidence = ordered_terms(choice.get("decisive_evidence"), "protected_locks", "confirmed_facts")
    return {**choice, "decisive_evidence": evidence}


def compare_arc(report, prior):
    """Compare two actual handoffs. A report is not proof of human approval."""
    require(set(report["cards"]) == {"narrative-arc"}, "--reviewed-arc 仅用于三幕色阶。")
    require(isinstance(prior, dict) and report.keys() <= prior.keys() <= report.keys() | {"arc_comparison"}
            and prior["status"] == "plan_only" and prior["visual_pass"] is False
            and prior["submitted"] is False and prior.get("arc_comparison", "unchanged") == "unchanged"
            and isinstance(prior["shots"], list), "请提供已独立复核的完整三幕 JSON 回执，不是待审稿。")
    require(prior["cards"] == report["cards"]
            and ordered_terms(prior["review"], "excluded") == ordered_terms(report["review"], "excluded"),
            "旧回执的色卡或复核条件不符，不能沿用。")
    require(len(prior["shots"]) == len(report["shots"]), "三幕镜数变化，请按新剪辑复核。")
    labels = {"environment": "场景", "capture_profile": "机位或构图", "light_ledger": "灯光",
              "edit_scope": "保护项或获准区域", "style_intent": "承色区或色向", "reference_source": "参考"}
    for index, (old, new) in enumerate(zip(prior["shots"], report["shots"]), 1):
        require(isinstance(old, dict) and old.keys() == new.keys() and isinstance(old["fields"], dict),
                f"第 {index} 镜旧回执不完整。")
        require(old["id"] == new["id"], f"第 {index} 镜与旧回执镜序不符。")
        require(old["beat"] == new["beat"], f"第 {index} 镜节拍记录有变，请重核情绪走向。")
        before, after = old["fields"], new["fields"]
        require(before.keys() == after.keys(), f"第 {index} 镜参考或交接字段不符。")
        for key, value in after.items():
            previous = before[key]
            if key == "edit_scope":
                previous = ordered_terms(previous, "excluded", "reject")
                value = ordered_terms(value, "excluded", "reject")
            require(previous == value, f"第 {index} 镜{labels[key]}记录有变，请重核本镜背景许可和全段走向。")
        require(arc_choice(old["choice"]) == arc_choice(new["choice"]),
                f"第 {index} 镜选卡依据与旧回执不符。")


def render(report):
    review, shots = report["review"], report["shots"]
    lines = ["跨镜设计草案｜未生成、未验图。", "全片保留：" + "；".join(
        shots[0]["fields"]["edit_scope"]["preserve"].values())]
    if "arc_comparison" in report:
        lines.append("三幕交接字段与指定回执一致；未核实原话、授权或画面。")
    ref = shots[0]["fields"].get("reference_source")
    if ref and ref["role"] == "composition":
        lines.append(f"附件 {ref['id']} 只借构图。交付时不附图、不上传；逐镜核对取景能否脱离原图读懂。")
    elif ref:
        role = {"subject": "主体", "style": "风格"}[ref["role"]]
        lines.append(f"附件 {ref['id']} 只借{role}，不继承其他属性。")
    if review["avoid"]:
        lines.append("明确排除：" + "、".join(review["avoid"]) + "。")
    shown = set()
    for shot in shots:
        fields = shot["fields"]
        design = fields["style_intent"]
        carrier = fields["edit_scope"]["permitted"][design["carrier"]]
        name = shot["choice"]["name"]
        if design["palette"] not in shown:
            shown.add(design["palette"])
            card = report["cards"][design["palette"]]
            lines.append(f"配色参考「{name}」：{card['balance']}{card['avoid']}")
        lines.append(f"{shot['id']}｜{fields['environment']}。{shot['beat']}。"
                     f"{fields['capture_profile']['framing']}；{fields['light_ledger'][0]['description']}。"
                     f"「{name}」只调{carrier}：{design['direction']}。")
    lines.append("成片后复核：" + ZH_REVIEW.get(review["id"], review["check"] + " " + review["repair"]))
    if "pending" in review:
        checks = review["pending"]["missing_evidence"]
        lines.append("待提供：" + "".join(checks.values()) + review["pending"]["fallback"])
    return "\n".join(lines)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--list", action="store_true", help="show the authored briefs")
    modes.add_argument("--example", help="one named example, not arbitrary free text")
    modes.add_argument("--plan", type=Path, help="optional developer/host scene record")
    parser.add_argument("--reference", type=Path, help="only the explicitly assigned local still")
    parser.add_argument("--reviewed-arc", type=Path, help="compare against a separately reviewed three-stage --json report")
    parser.add_argument("--json", action="store_true", help="print the complete offline audit")
    args = parser.parse_args()
    try:
        if args.plan:
            data = read(args.plan)
        else:
            examples = read(EXAMPLES)
            if args.list:
                require(args.reviewed_arc is None, "请用 --plan 或 --example 比对三幕旧回执。")
                for name, spec in examples.items():
                    print(name + ": " + spec["brief"])
                return 0
            require(args.example in examples, "没有该示例；先用 --list 查看。")
            data = examples[args.example]
        report = sequence(data, args.reference)
        if args.reviewed_arc is not None:
            compare_arc(report, read(args.reviewed_arc))
            report["arc_comparison"] = "unchanged"
        result = json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report)
    except (ValueError, KeyError, OSError, ImportError, subprocess.SubprocessError) as exc:
        report = {"status": "hold", "reason": str(exc), "visual_pass": False, "submitted": False}
        print(json.dumps(report, ensure_ascii=False) if args.json else "暂停：" + report["reason"])
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
