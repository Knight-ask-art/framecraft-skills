"""Narrow Chinese design cues for explicit filter search; never image observations."""
import re

from scene_constraints import has


EDGE = r"(?:亮边|灯(?:点|牌|芯)(?:的)?(?:边缘|外沿|外缘|亮边)|高光(?:的)?(?:边缘|外沿|外缘))"
LOCAL_REQUEST = re.compile(r"(?:(?:只|仅)?(?:让|把)"+EDGE+r"|"+EDGE+r")(?:再|稍微?|略微?|变|更|调)?柔"
                           r"|(?:只|仅)柔(?:化)?"+EDGE)
CURRENT = re.compile(r"(?:^|[,。;!?])\s*(?:这张|当前图|现稿|底图)([^,。;!?]*)")
FILTER_REQUEST = re.compile(r"(?:加|套|用|选)(?:个|点|些|一个|一点|一层|一款)?滤镜")
NO_FILTER = re.compile(r"(?:不|别|勿|禁|无需)(?:要|再|用|加|套|上|任何)*滤镜|滤镜(?:不要|别|勿)(?:加|套|用|上)")
DENIAL = r"(?:不(?:要|用|加|做|考虑|需要|希望)|无需|别|勿|禁用|避免|去掉)"
QUOTED = re.compile(r"""“[^”]*”|‘[^’]*’|「[^」]*」|"[^"]*"|'[^']*'|《[^》]*》|『[^』]*』""")

# Whole instructions only: “亮芯别动” is a lock and a quoted title is not an order.
CANCEL = re.compile(r"(?:^|[,。;!?\n])\s*(?:现在(?:重新)?确认\s*:\s*)?"
                    r"(?:算了|取消(?:这次修改)?|(?:这张|这次|本次|现稿)?"
                    r"(?:还是|先)?(?:不改|不要改|别改|不动|别动)了?吧?|保持原样)\s*(?=[,。;!?\n]|$)")

# In a local brief, a named effect can be a lock, not the requested change.
SIGN = r"(?:灯牌|招牌)的?"
CORE = SIGN + r"(?:亮芯|灯芯|中心高光)"
OUTER_EDGE = r"(?:外缘|外沿|边缘|亮边)"
RIM = SIGN + r"发光的?" + OUTER_EDGE
CURRENT_SIGN_RIM = re.compile(r"(?:这张|当前图|现稿|底图)[只仅]柔化?灯牌的?" + OUTER_EDGE)
RIM_PERMISSION = re.compile(rf"允许(?:局部处理|[只仅](?:改|调整)(?:灯牌的?(?:发光的?)?)?{OUTER_EDGE})")
RIM_RECONFIRM = re.compile(r"现在(?:重新)?确认\s*:\s*")
RIM_TARGET = rf"(?:{SIGN})?(?:发光的?)?{OUTER_EDGE}|(?:灯牌|招牌)(?!的?(?:亮芯|灯芯|中心高光|牌面|正面))"
RIM_DENIAL = r"(?:禁止|不允许|不要|不能|不许|不得|不可|别|勿)"
RIM_VETO = re.compile(rf"{RIM_DENIAL}\s*(?:(?:局部|单独)(?:处理|改|调整|柔化)|"
                      rf"(?:动|改|处理|调整|柔化)(?:{RIM_TARGET}))"
                      rf"|(?:{RIM_TARGET})\s*(?:(?:保持)?不变|{RIM_DENIAL}(?:动|改|处理|调整|柔化))")
CAST = r"(?:鼻影|鼻子?的?投影)的?(?:边缘|边界)"
LIGHT_AREA = re.compile(rf"{CORE}|{RIM}|{CAST}")
LIGHT_QUESTION = "是亮芯太刺眼、已有亮边太锐，还是脸上的投影太硬（需核对布光）？"
CORE_CHECK = "先区分源片和显示端的剪切。压暗不能恢复源片已剪切的细节。"
SOFTEN = r"(?:柔化?{area}|[让把]{area}(?:稍微|更|变)?柔和?(?:一[点些])?)"
LIGHT_CHANGE = re.compile(
    rf"(?:这张|现稿|当前图)?[只仅](?:"
    rf"(?P<core>让{CORE}(?:没|不)那么刺眼|把{CORE}压低一点|压低{CORE})"
    rf"|(?P<rim>{SOFTEN.format(area=RIM)})|(?P<cast>{SOFTEN.format(area=CAST)}))"
)
LIGHT_LOCKS = {
    "core": r"人?脸|原字|文字|白平衡|光晕(?:大小|范围)?",
    "rim": rf"人?脸|原字|文字|白平衡|亮芯|灯芯|牌面|灯牌面|灯牌正面|{CORE}",
    "cast": rf"灯牌|招牌|亮芯|灯芯|白平衡|{CORE}",
}


def lock_pattern(target):
    field = "(?:" + LIGHT_LOCKS[target] + ")"
    fields = rf"{field}(?:[、和与及]{field})*"
    return rf"{fields}(?:(?:保持)?不变|(?:别|不要)(?:动|改))|(?:别|不要)(?:动|改){fields}"


def brief_parts(text):
    return [p.strip() for p in re.split(r"[,。;!?\n]", text) if p.strip()]


def current_rim_brief(parts, *, layout=False, require_permission=False):
    locks = lock_pattern("rim")
    if (require_permission and not any(RIM_PERMISSION.fullmatch(p) for p in parts)) or not all(
            re.fullmatch(locks, p) or RIM_PERMISSION.fullmatch(p) or p == "保留原字…" for p in parts):
        return ""
    return ("仅在已有发光外缘获准且能单独隔离时，只让外沿微微化开，牌面、亮芯、脸、原字和白平衡不变。"
            "眼睛和肤纹保持清楚，原光向、肤色和字口不动；分不开就不加滤镜。"
            + ("只改当前图，参考不继承光色或滤镜。" if layout else ""))


def local_light_brief(text):
    """Require one direct request and only understood, disjoint locks around it."""
    parts = [p.strip() for p in re.split(r"[,。;]", text) if p.strip()]
    changes = [m.lastgroup for p in parts if (m := LIGHT_CHANGE.fullmatch(p))]
    hold = "先不加滤镜。当前图中哪一处能隔离且已获准单独调整？"
    if len(changes) != 1:
        return hold
    target = changes[0]
    if target == "core" and "剪切" in text:
        return "先不加滤镜。" + CORE_CHECK
    lock = lock_pattern(target)
    for p in parts:
        if not (LIGHT_CHANGE.fullmatch(p) or re.fullmatch(lock, p)
                or p in ("夜景人像", "这张夜景人像", "允许局部处理")
                or (target == "rim" and RIM_PERMISSION.fullmatch(p))):
            return hold
    if target == "core":
        return (CORE_CHECK + "仅在亮芯还有层次、获准局部调整且能隔离时，才评估让高光过渡更平缓。"
                "不加泛光，光晕大小、脸、原字和白平衡不变。")
    if target == "rim":
        return ("仅在已有发光外缘可隔离且获准局部处理时，才考虑让外缘略柔。"
                "牌面、亮芯、脸、原字和白平衡不变，不套全图滤镜；碰到保护区就停。")
    return ("先核对投影和光源。只有获准调整布光或局部重照明，且能单独控制这条投影时，才考虑柔化鼻影边缘。"
            "灯牌、亮芯和白平衡不变，不用滤镜代替布光。")


def negation_needs_review(text, entries):
    """Flag nearby negative words for review; never exclude catalog entries."""
    terms = {"泛光"}
    terms.update(term for e in entries.values() if e["domain"] == "filter"
                 for term in e["aliases"] if not term.isascii())
    for term in terms:
        name = re.escape(term)
        if re.search(DENIAL + r"\s*(?:(?:再|有|加|出现|看到|做|套|用)\s*)?" + name
                     + "|" + name + r"\s*(?:就|先)?" + DENIAL, text):
            return True
    return False


def filter_brief(text, positive, entries):
    """Return only a design note, with no newly ranked candidates."""
    current = CURRENT.search(positive)
    composition_only = re.search(r"(?:只|仅)(?:借|取|参考)构图", text)
    current_local = LOCAL_REQUEST.match(current[1].lstrip()) if current else None
    bound_current = current_local and ("参考" not in text or composition_only)
    local = LOCAL_REQUEST.search(positive)
    if re.fullmatch(r"(?:夜景人像,\s*)?灯柔一点[。!?]?", text):
        return "先不加滤镜。" + LIGHT_QUESTION
    area = LIGHT_AREA.search(text)
    if not area and not local and "滤镜" not in text and not re.search(r"只(?:调|改)[^,。;]{0,8}亮度", text):
        return ""
    if re.search(r"只(?:查|看|分析|检查)|诊断|评估|是不是[^,。;]*原因", text) or any(
            "滤镜" in part or LOCAL_REQUEST.search(part) or LIGHT_AREA.search(part) for part in QUOTED.findall(text)):
        return "引文与故障原因只复核，不加滤镜。"
    plain = QUOTED.sub("…", text)
    cancellations = list(CANCEL.finditer(plain))
    if cancellations:
        # An old cancellation only yields to a later, complete confirmation
        # of the same narrow current-image rim edit, with explicit permission.
        tail = plain[cancellations[-1].end():].lstrip(" ,。;!?\n")
        renewed = RIM_RECONFIRM.match(tail)
        if renewed:
            parts = brief_parts(tail[renewed.end():])
            if (parts and CURRENT_SIGN_RIM.fullmatch(parts[0])
                    and "参考" not in plain and not (NO_FILTER.search(plain) or RIM_VETO.search(plain))):
                note = current_rim_brief(parts[1:], require_permission=True)
                if note:
                    return note
        if renewed or LOCAL_REQUEST.search(tail):
            return "先不加滤镜。请确认以哪条修改指令为准。"
        return "当前要求不改，保留原图，不加滤镜。"
    if not bound_current and composition_only:
        return "只借构图，不继承参考的光色、人物或滤镜。"
    if not bound_current and "参考" in text and re.search(r"(?:只|仅)[^,。;]{0,8}(?:调色|色调|颜色|配色|色彩)", text):
        return "只借获准的色彩关系，不继承参考人物、主光方向或原阴影；不加成像效果。"
    if (not bound_current and "参考" in text) or re.search(r"只(?:看|问|讨论)|不处理这张", text):
        return "区分参考观察和当前改动，未明确获准前不加滤镜。"
    if re.search(r"(?:这张|整张|现稿)(?:不要改|别改|照旧)|(?:^|[,。;])(?:不改|不要改|别改)[,。;\s]*$"
                 r"|不作改动|新稿照旧|本次不改|这次不改|上张|上一张|上一版|前一版|上次|旧提示", text):
        return "先区分上一版与当前授权；当前要求不改就不加滤镜。"
    if NO_FILTER.search(text) or re.search(r"(?:无|没有)(?:独立的?|可见的?)?(?:亮边|亮区|高光)", text):
        return "不加滤镜，也不换用同类效果；布光与调色按原授权另判。"
    if CURRENT_SIGN_RIM.search(plain) and RIM_VETO.search(plain):
        return "先不加滤镜。保留灯牌外缘，不做这项局部调整。"
    if re.search(r"(?:白底|白瓷|白背景|白色)", text) and re.search(r"商品|产品|包装|品牌|商标|标签|sku", text):
        return "先不加滤镜，保留白色材质与背景的边界、品牌原色和小字。"
    # Validate the whole current sign brief, *before* stripping words like
    # “不要”: a lock can protect the core, or veto the intended change itself.
    parts = brief_parts(plain)
    layout = parts and re.fullmatch(r"参考图?(?:只|仅)(?:借|取|参考)构图", parts[0])
    if layout:
        parts = parts[1:]
    if parts and parts[0] in ("夜景人像", "这张夜景人像"):
        parts = parts[1:]
    if any(CURRENT_SIGN_RIM.fullmatch(p) for p in parts):
        if CURRENT_SIGN_RIM.fullmatch(parts[0]):
            note = current_rim_brief(parts[1:], layout=layout)
            if note:
                return note
        # Never fall back to looser keyword advice after an exact current
        # edit clause with unrecognized surrounding scope or vetoes.
        return "先不加滤镜。需要确认允许单独调整灯牌外缘，且不碰保护区。"
    if area and not re.fullmatch(rf"只(?:调|改){CORE}亮度。?", text):
        return local_light_brief(text)
    if re.search(r"(?:只|仅)(?:调|改)[^,。;]{0,8}亮度", text):
        return "只核对指定受光区和亮度，不加柔焦或泛光。"
    if re.search(r"现场灯|现场主光|灯光变柔|主灯柔|投影太硬|明暗交界太硬", text):
        return "先核对布光与投影边缘；照明柔硬不用滤镜泛光代替。"
    if re.search(r"后期不允许|(?:不|别|勿|禁)(?:上|用|做)?后期|(?:不|别)(?:改|动)(?:灯|亮边|高光)"
                 r"|(?:不|别)(?:让|把)?[^,。;]{0,6}(?:亮边|高光)[^,。;]{0,4}(?:柔|扩散)", text):
        return "不加新的滤镜；先核对禁改项与允许的效果。"
    if any(has(positive, alias) for e in entries.values() if e["domain"] == "filter"
           for alias in [e["id"], *e["aliases"]]):
        return "按原话核对具体机制与作用区，不自动叠加、替换或推断器材强度。"

    protect = ""
    if re.search(r"人像|人物|脸|肤色", text):
        protect += "眼睛和肤纹保持清楚，肤色不染黄，暗侧脸颊与同侧耳颈明暗连贯。"
    if re.search(r"白衬衫|白墙|白色|白衣|白瓷", text):
        protect += "白色材质保留原色和层次。"
    if re.search(r"原字|文字|小字|标题|招牌|灯牌|海报|商标|品牌|标签|包装|logo", text):
        protect += "避开原字笔画与品牌色，按交付尺寸复看；若粘字就撤掉。"

    # Without an explicit filter request, accept only a direct local directive;
    # a nested phrase like “研究怎么让……” is not a direction to modify.
    direct = local and re.match(r"(?:只|仅)?[让把]", local[0]) and not positive[:local.start()].strip(" ,。;:!?")
    requested = bound_current or (local and (FILTER_REQUEST.search(positive) or direct))
    if requested and not re.search(r"胶片|光学|镜前|实拍|调色|黑白|黑柔|白柔|暖色", text):
        return ("先不套滤镜。若确认这条已有亮边可单独处理，只让外沿微微化开，亮芯保持清晰。"
                       + protect + ("只改当前图，参考不继承光色或滤镜。" if bound_current and "参考" in text else "")
                       + "不改原光向或全图色温。无法隔离保护区就不加滤镜。")
    if FILTER_REQUEST.search(positive) and re.search(r"灯[^,。;]{0,5}柔|柔[^,。;]{0,5}灯", positive):
        return "先不加滤镜。" + protect + LIGHT_QUESTION
    return "先不加滤镜，不按检索顺序套预设。希望画面哪一处发生什么变化？"
