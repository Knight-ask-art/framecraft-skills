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
    if not local and "滤镜" not in text and not re.search(r"只(?:调|改)[^,。;]{0,8}亮度", text):
        return ""
    if re.search(r"只(?:查|看|分析|检查)|诊断|评估|是不是[^,。;]*原因", text) or any(
            "滤镜" in part or LOCAL_REQUEST.search(part) for part in QUOTED.findall(text)):
        return "引文与故障原因只复核，不加滤镜。"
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
    if re.search(r"(?:白底|白瓷|白背景|白色)", text) and re.search(r"商品|产品|包装|品牌|商标|标签|sku", text):
        return "先不加滤镜，保留白色材质与背景的边界、品牌原色和小字。"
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
        return ("先不加滤镜。若是投影或脸上的光太硬，先看布光；若是已有亮边太锐，只核对哪条亮边可单独收柔。"
                      + protect + "这里指照明柔硬，还是灯本身外沿？")
    return "先不加滤镜，不按检索顺序套预设。希望画面哪一处发生什么变化？"
