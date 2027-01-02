"""Seedance 高风险动作提示词确定性预检。

纯 Python 3 标准库，可用 `python -B -S` 运行。只检查结构与高风险措辞，
不调用模型、不联网、不替代真实回片验收。

CLI:
    python lint_prompt.py "提示词文本" --mode action --json
    python lint_prompt.py --file prompt.txt --duration 30
    python lint_prompt.py --stdin --mode action
    python lint_prompt.py --self-test

Exit codes: 0 = 通过（--strict 下 WARN 也算失败，返回 1）；
1 = 至少一条 ERROR 或 --strict 下存在 WARN；2 = CLI 或 IO 用法错误。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

VERSION = "1.1"

# 动作模式关键词：强提示单独触发；弱提示需至少两个同时出现。
STRONG_ACTION_CUES = (
    "武戏", "骑战", "双骑", "对冲", "兵器", "长戟", "方天画戟", "画戟",
    "长矛", "蛇矛", "刀剑交锋", "格挡", "近战", "夺械", "追杀", "打斗",
    "交锋", "相抵", "侧撞", "并线超车", "车追", "空战", "跑酷", "刃风", "气旋",
    "weapon", "combat",
)
MODERATE_ACTION_CUES = (
    "高速", "追逐", "冲撞", "碰撞", "闪避", "劈", "刺", "挥击", "坐骑",
    "骑兵", "战马", "漂移",
)
ACTION_FALSE_COMPOUNDS = (
    "高速公路", "高速路", "目光交错", "视线交错", "追逐梦想",
    "追逐自己的梦", "追逐太阳", "光影交错",
)
PHOTOREAL_CUES = (
    "写实", "写实 CG", "写实CG", "写实电影", "实拍", "电影摄影",
)
REALISTIC_CUES = (
    "写实", "写实 CG", "写实CG", "写实电影", "写实低照度", "接点清晰",
    "接点必见", "接触点清晰", "禁慢镜", "写实搏击", "电影摄影",
)
STYLIZED_CUES = (
    "二维动画", "2D动画", "2d动画", "2D 动画", "2d 动画", "手绘动画", "国漫",
    "动漫", "水墨", "漫画风", "定格动画", "赛璐璐", "水彩绘本", "anime",
    "2d animation",
)
STYLIZED_RE = re.compile(
    r"2d\s*动画|二维动画|手绘动画|定格动画|水彩绘本|国漫|动漫|水墨|漫画风|"
    r"赛璐璐|anime|2d\s*animation",
    re.IGNORECASE,
)

BOUNDARY_CHARS = "，,。；;！!？?\n"
CLAUSE_BREAK_CHARS = "。；;！!？?\n"
NEG_CLAUSE_BREAK_CHARS = "，,。；;！!？?\n"
NEG_TRANSITION_BREAK_CUES = (
    "不过", "然而", "而是", "转为", "改为", "变成", "直接", "突然", "随后",
    "并在", "且在", "并且", "切入", "进入",
    "但", "却", "使用", "采用", "爆发", "吞没", "盖住", "遮住",
)
NEG_CUE_RE = re.compile(
    r"(?:禁止|严禁|不要|不得|不能|不可|不用|不做|不出现|不采用|不写|杜绝|拒绝|禁用|"
    r"避免|勿|别(?!的|人|处)|无(?!论|比|数|声|形|影|色|味|光|言)|没有|未(?!来|必)|绝不|"
    r"不(?!同|仅|但|只|过|久|少|断|停|论)|禁(?!区))"
)
EN_NEG_CUE_RE = re.compile(
    r"\b(?:no|not|never|without|avoid|forbid(?:den)?|prohibit(?:ed)?|"
    r"do\s+not|don't|does\s+not|doesn't|cannot|can't)\b",
    re.IGNORECASE,
)
SUFFIX_NEG_RE = re.compile(
    r"^[^，,。；;！!？?\n]{0,6}(?:被)?(?:禁止|禁用|不得|不使用|不采用|去掉|消除)"
)
LIST_SEP_RE = re.compile(r"[、和与或及\s]+")

CONTACT_TERMS = (
    "耀眼白光", "白光吞没", "吞没一切", "全屏爆闪", "放射状烟花",
    "中心烟花", "中心爆炸光球", "耀眼光团覆盖", "全屏过曝", "全屏爆发",
)
CONTACT_CONTEXT_RE = re.compile(
    r"人物|接点|接触点|兵器|刀口|手|握持|交叉点|双方|全屏|"
    r"contact|weapon|hands?|blade|subject",
    re.IGNORECASE,
)
CONTACT_OCCLUSION_RE = re.compile(
    r"(?:强光|白光|白闪|亮斑|光球|光团|气浪|爆闪|闪光|彩色烟雾|"
    r"white\s+flash|blinding\s+light|bright\s+flash|flash)"
    r"[^。；;！!？?\n]{0,18}"
    r"(?P<verb>吞没|盖住|遮住|遮死|淹没|看不见|occlud\w*|obscur\w*|engulf\w*|"
    r"hid(?:e|ing)|block(?:s|ing)?)",
    re.IGNORECASE,
)
RADIAL_FIREWORK_RE = re.compile(
    r"中心向四周放射|满屏中心烟花|满屏[^。；;！!？?\n]{0,12}烟花|"
    r"炸成[^。；;！!？?\n]{0,12}烟花|radial\s+firework",
    re.IGNORECASE,
)
GEOMETRIC_TERMS = (
    "发光弹簧", "发光绸带", "发光丝带", "彩色光带缠绕", "霓虹光环",
    "完美圆环", "规则光圈", "多层光环", "一圈圈缠", "金色螺旋围绕",
    "螺旋气旋缠绕",
)
GEOMETRIC_REGEXES = (
    re.compile(
        r"(?:金线|光带|气旋|流光)[^。；;！!？?\n]{0,10}(?:等距|规则)"
        r"[^。；;！!？?\n]{0,6}(?:盘绕|绕|缠)"
    ),
    re.compile(r"(?:盘绕|缠绕)[^。；;！!？?\n]{0,4}[三四五六七八九十\d]+匝"),
    re.compile(
        r"glowing\s+spring|glowing\s+ribbon|neon\s+ribbon|perfect\s+glowing\s+ring",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:winds?|coils?|wraps?)\s+(?:around|round)\b[^.,;\n]{0,30}"
        r"\b(?:coils?|helix|spiral|rings?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:gold(?:en)?|glowing|energy)\s+(?:helix|spiral)\s+"
        r"(?:coils?|winds?|wraps?)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bevenly\s+spaced\s+coils?\b", re.IGNORECASE),
)
SLOGAN_TERMS = (
    "电影级", "视觉盛宴", "史诗感", "令人震撼", "绝不拖沓",
    "招招致命", "炸裂特效", "大片质感", "炫酷光效",
)
VFX_STACK_TERMS = (
    "爆炸", "爆发", "气旋", "气浪", "光弧", "火星", "雷电", "光球",
    "冲击波", "浓烟", "粒子", "彩色烟雾", "烟雾", "光环", "光带", "尘土",
    "气旋破碎",
)
SLOWMO_TRIGGER_TERMS = ("慢镜头", "慢动作", "抽帧", "升格", "慢镜")
SLOWMO_HOLD_RE = re.compile(r"(?<!2D )定格(?!动画)", re.IGNORECASE)
SLOWMO_DECL_RE = re.compile(
    r"(?:禁止|严禁|禁用|禁|不要|不得|无|杜绝|拒绝|不出现|不写|不做|不用)\s*"
    r"(?:任何)?\s*(?:慢镜头?|慢动作|定格|抽帧|升格)|全程实速|全程正常速度"
)
PASSIVE_TERMS = (
    "仍伏在", "继续躲避", "重复展示", "举矛蓄力", "等待特效",
)
OVERHEAD_TERMS = ("高空俯拍", "航拍俯视", "上帝视角", "高位俯拍")
OVERHEAD_EXIT_TERMS = (
    "俯冲", "降至", "回到马肩", "切回低机位", "转低机位", "贴地", "切近",
    "切特写", "落回",
)
LOCAL_OVERHEAD_AFTER_RE = re.compile(
    r"(?:高空俯拍|航拍俯视|上帝视角|高位俯拍)[，, \t]*"
    r"(?:仅|只|约|持续|维持|限)?\s*(?:持续|维持)?\s*"
    r"(?P<dur>\d+(?:\.\d+)?)\s*(?:秒|s|S)"
)
LOCAL_OVERHEAD_BEFORE_RE = re.compile(
    r"(?P<dur>\d+(?:\.\d+)?)\s*(?:秒|s|S)\s*(?:短)?"
    r"(?:高空俯拍|航拍俯视|上帝视角|高位俯拍)"
)
TRANSITION_CUES = (
    "改向", "甩开", "反超", "逼近", "撞击", "命中", "弹开", "失衡", "倒地",
    "越过", "穿出", "落地", "挥击", "劈下",
)
TURN_BASED_PATTERNS = (
    re.compile(r"挥完后[^。；;！!？?\n]{0,20}才"),
    re.compile(r"打完[^。；;！!？?\n]{0,20}才"),
    re.compile(r"刺完[^。；;！!？?\n]{0,20}才"),
    re.compile(r"劈完[^。；;！!？?\n]{0,20}才"),
    re.compile(r"招式结束后[^。；;！!？?\n]{0,20}才"),
    re.compile(r"轮流过招"),
    re.compile(r"回合制"),
    re.compile(r"停住[^。；;！!？?\n]{0,20}等[^。；;！!？?\n]{0,20}出招"),
    re.compile(r"等对方[^。；;！!？?\n]{0,20}完[^。；;！!？?\n]{0,10}才"),
)
STAGNANT_POSE_PATTERNS = (
    re.compile(r"摆好架势[^。；;！!？?\n]{0,10}不动"),
    re.compile(r"一动不动"),
    re.compile(r"纹丝不动"),
    re.compile(r"原地摆拍"),
    re.compile(r"静止不动"),
    re.compile(r"站桩"),
    re.compile(r"长时间相抵"),
    re.compile(r"抵在一处[^。；;！!？?\n]{0,10}不动"),
    re.compile(r"抵在一处"),
    re.compile(r"持续相抵"),
    re.compile(r"僵持"),
)
DEADLOCK_DURATION_AFTER_RE = re.compile(
    r"(?:相抵|抵在一处|僵持|纹丝不动|一动不动|静止不动)"
    r"\s*(?:(?P<cmp>超过|逾|大于)|约|了|达|近|足足|整整|长达|多达|持续|维持)?\s*"
    r"(?P<dur>\d+(?:\.\d+)?|[半一二两三四五六七八九十]+)\s*(?:秒|s|S)"
)
DEADLOCK_DURATION_BEFORE_RE = re.compile(
    r"(?:持续|维持|(?P<cmp>超过|逾|大于)|整整|足足|长达)\s*"
    r"(?P<dur>\d+(?:\.\d+)?|[半一二两三四五六七八九十]+)\s*"
    r"(?:秒|s|S).{0,4}(?:相抵|抵在一处|僵持|纹丝不动|一动不动)"
)
VFX_CHARGE_PATTERNS = (
    re.compile(r"等[^。；;！!？?\n]{0,20}聚满"),
    re.compile(r"等待[^。；;！!？?\n]{0,20}成型"),
    re.compile(r"等待特效"),
    re.compile(r"停住[^。；;！!？?\n]{0,20}等[^。；;！!？?\n]{0,15}(?:光|芒|气|能量|特效)"),
    re.compile(r"举[^。；;！!？?\n]{0,10}蓄力"),
    re.compile(r"原地蓄光"),
)
CAMERA_CANCELS_RE = re.compile(
    r"一比一[ \t]*侧跟|1[ \t]*[:：][ \t]*1[ \t]*侧跟|同速[ \t]*侧跟|"
    r"齐头并进[^。；;！!？?\n]{0,20}侧跟"
)
CONCURRENT_WEAPON_TERMS = (
    "长枪", "长矛", "长戟", "方天画戟", "画戟", "戟", "矛", "枪", "刀", "剑",
    "斧", "锤", "刃", "兵器", "格挡", "相抵", "交锋", "碰撞", "劈", "刺", "挥击",
)
CONCURRENT_VFX_TERMS = (
    "气旋", "光弧", "雷电", "电弧", "火焰", "冲击波", "光球", "能量",
    "爆闪", "火花", "火星", "光环", "流光", "光带", "雷光", "气浪",
)
CAMERA_MOVE_FAMILIES = {
    "aerial_overhead": ("航拍", "俯拍"),
    "push": ("推近", "推轨", "急推"),
    "pull": ("拉远", "后拉"),
    "track": ("跟拍", "侧跟"),
    "pan_tilt": ("横摇", "摇镜", "竖摇"),
    "dolly": ("横移",),
    "orbit": ("环绕",),
    "crane": ("升镜", "升降", "俯冲"),
    "zoom": ("变焦",),
    "handheld": ("手持",),
    "whip": ("甩镜",),
}
SUB_BEAT_SPLIT_RE = re.compile(r"[。；;！!？?\n]|随后|接着|然后|之后才|分开后才|撞开后|落地后")
CONCURRENT_WEATHER_TERMS = (
    "风雪", "暴雪", "暴雨", "雨夜", "雨雾", "雨滴", "雨水", "飞雪", "扬雪",
    "雪雾", "沙尘", "尘土", "尘浪", "扬尘", "碎屑", "碎石", "落叶", "火星",
    "浓烟", "泥水", "水花", "蹄雪", "尘流",
)
CONCURRENT_DIALOGUE_TERMS = (
    "对白", "台词", "口型", "说话", "喊", "吼", "念白", "对话", "低语", "说道",
)
EDIT_INTENT_RE = re.compile(r"编辑视频|删除|去掉|替换|改成|修改|移除|增加|加上")
KEEP_ALL_RE = re.compile(r"其他不变|其他保持不变|其余保持不变|其余不变|其他都保持不变")
PROTECTED_OBJECT_RE = re.compile(
    r"人物身份|人物|双骑|持物|握持|手|机位|运镜|光源|光向|光线|色调|服装|"
    r"对白|口型|声音|原声|马蹄声"
)
PRESERVE_VERB_RE = re.compile(r"保留|保持|维持|不改|不变|延续")
EDIT_TARGET_MASK_RE = re.compile(
    r"(?:删除|去掉|替换|改成|修改|移除|增加|加上)[^。；;！!？?\n，,]*?"
    r"(?=保留|保持|维持|不改|不变|延续|并|且|同时|但|，|,|。|；|;|！|!|？|\?|\n|$)"
)

RANGE_RE = re.compile(
    r"[\[【]?[ \t]*(?P<start>\d{1,2}:\d{2}(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"[ \t]*(?:秒|s|S)?[ \t]*[–—\-~～至][ \t]*"
    r"(?P<end>\d{1,2}:\d{2}(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"[ \t]*(?:(?:秒|s|S))?[ \t]*[\]】]?"
)
SHOT_PREFIX_TOKEN = (
    r"(?:镜头[一二三四五六七八九十\d]+|镜[一二三四五六七八九十\d]+|"
    r"Shot[ \t]*\d+|第[ \t]*\d+[ \t]*镜|\d+[.、)）]|[-*·]|（\d+）|\(\d+\))"
)
TIME_LEAD_TOKEN = r"(?:接下来|随后|接着|紧接着|然后|之后|此后|随即|转而|马上|立刻|最后|末段)"
LINE_PREFIX_RE = re.compile(
    r"^[ \t]*(?:" + SHOT_PREFIX_TOKEN + r"[ \t:：]*)?(?:在[ \t]*)?$",
    re.IGNORECASE,
)
INLINE_LEAD_RE = re.compile(
    r"^[ \t]*(?:(?:" + SHOT_PREFIX_TOKEN + r"[ \t:：]*)?(?:" + TIME_LEAD_TOKEN + r"[ \t:：]*)?|"
    r"(?:" + TIME_LEAD_TOKEN + r"[ \t:：]*)?(?:" + SHOT_PREFIX_TOKEN + r"[ \t:：]*)?)(?:在[ \t]*)?$",
    re.IGNORECASE,
)
DURATION_PROSE_PREFIX_RE = re.compile(
    r"(?:每|约|大约|约莫|限|仅|至少|最多|不少于|不超过|超过|持续|保持|停留|耗时|"
    r"用时|长达|长约|花了?|用|需|需要|历时|大概|将近|接近|不足|只|共|共计|"
    r"合计|总计|连续|反复|每隔?|达|相抵|留足|僵持|对峙|第)[ \t]*$"
)
POSITION_DIM_RE = re.compile(r"画左|画右|画面左|画面右|左侧|右侧|左边|右边|居左|居右|前景|居中")
POSE_PROP_DIM_RE = re.compile(
    r"持|握|举|提着|端着|扛|背负|坐骑|骑在|姿势|姿态|蹲|站定|长矛|长戟|画戟|长枪|刀刃"
)
LIGHTING_DIM_RE = re.compile(r"侧光|逆光|顺光|顶光|底光|光源|光向|光从|打来|照亮|窗光|主光|夕阳")
CUT_PREFIX_RE = re.compile(
    r"^(?:镜头切至|切至|切近|切特写|转近景|切近景|近景|特写|中景|全景)[，,、：:\s]*"
)
STATIC_ANCHOR_RE = re.compile(
    r"左骑|右骑|在画左|在画右|画左|画右|前景|中景|后景|"
    r"持长矛|持长枪|持画戟|持横刀|握刀|握剑|手持[^，,。；;]{1,6}|"
    r"夕阳侧光|侧光从[^，,。；;]{1,8}|"
    r"切近|切特写|转近景|镜头切至"
)
KINETIC_OUTCOME_PAIRS = (
    ("逼近", "失衡"),
    ("格挡", "反超"),
    ("弹开", "倒下"),
)
ONSCREEN_LITERAL_RE = re.compile(r"【[^】]+】|「[^」]+」|“[^”]+”|‘[^’]+’|\"[^\"]+\"")
PUNCT_STRIP_RE = re.compile(r"[\s，,。；;：:、！!？?（）()【】\[\]“”\"'—\-]+")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _strip_false_compounds(text):
    cleaned = text
    for phrase in ACTION_FALSE_COMPOUNDS:
        cleaned = cleaned.replace(phrase, " ")
    return cleaned


def _action_cue_stats(text):
    cleaned = _strip_false_compounds(text)
    strong = [cue for cue, _ in positive_terms(cleaned, STRONG_ACTION_CUES)]
    moderate = [cue for cue, _ in positive_terms(cleaned, MODERATE_ACTION_CUES)]
    return strong, moderate


def _has_action_cue(text):
    strong, moderate = _action_cue_stats(text)
    return bool(strong) or len(moderate) >= 2


def detect_mode(text):
    if _has_action_cue(text):
        return "action"
    return "general"


def detect_realistic(text):
    lowered = text.lower()
    if any(cue.lower() in lowered for cue in PHOTOREAL_CUES):
        return True
    if STYLIZED_RE.search(text):
        return False
    if any(cue.lower() in lowered for cue in REALISTIC_CUES):
        return True
    return None


def _clause_start(text, pos):
    cut = 0
    for ch in NEG_CLAUSE_BREAK_CHARS:
        idx = text.rfind(ch, 0, pos)
        if idx + 1 > cut:
            cut = idx + 1
    for dot_match in re.finditer(r"(?<!\d)\.(?!\d)", text[:pos]):
        if dot_match.end() > cut:
            cut = dot_match.end()
    for cue in NEG_TRANSITION_BREAK_CUES:
        idx = text.rfind(cue, 0, pos)
        if idx >= 0:
            if cue in ("使用", "采用", "切入", "进入"):
                prefix = text[:idx].rstrip()
                if any(m.end() == len(prefix) for m in NEG_CUE_RE.finditer(prefix)):
                    continue
            end = idx + len(cue)
            if end > cut:
                cut = end
    return cut


def _clause_before(text, start):
    return text[_clause_start(text, start):start]


def _is_negation_list_between(between):
    if any(ch in between for ch in NEG_CLAUSE_BREAK_CHARS):
        return False
    if re.search(r"(?<!\d)\.(?!\d)", between):
        return False
    if not between.strip():
        return True
    if re.search(r"的(?:白|强|亮|金|紫|红|蓝)", between):
        return False
    pieces = [piece for piece in LIST_SEP_RE.split(between) if piece]
    if not pieces:
        return True
    return all(len(piece) <= 12 for piece in pieces)


def is_negated(text, start, end=None):
    before = _clause_before(text, start)
    for match in NEG_CUE_RE.finditer(before):
        if _is_negation_list_between(before[match.end():]):
            return True
    for match in EN_NEG_CUE_RE.finditer(before):
        if _is_negation_list_between(before[match.end():]):
            return True
    if end is not None:
        suffix = text[end:]
        boundary = min(
            [i for i in (suffix.find(ch) for ch in BOUNDARY_CHARS) if i >= 0] or [len(suffix)]
        )
        if SUFFIX_NEG_RE.search(suffix[:boundary]):
            return True
    return False


def positive_terms(text, terms):
    hits = []
    for term in terms:
        pos = 0
        while True:
            idx = text.find(term, pos)
            if idx < 0:
                break
            if not is_negated(text, idx, idx + len(term)):
                hits.append((term, idx))
            pos = idx + max(1, len(term))
    hits.sort(key=lambda item: item[1])
    return hits


def positive_regex(text, pattern):
    hits = []
    for match in pattern.finditer(text):
        if not is_negated(text, match.start(), match.end()):
            hits.append((match.group(0), match.start()))
    return hits


def _finding(code, severity, message, matched, fix_hint):
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "matched": matched,
        "fix_hint": fix_hint,
    }


def _split_sentences(text):
    return [part.strip() for part in re.split(r"[。；;！!？?\n]", text) if part.strip()]


def _sentence_containing(text, start, end):
    left = max(
        [0] + [text.rfind(ch, 0, start) + 1 for ch in CLAUSE_BREAK_CHARS]
    )
    right_candidates = [idx for idx in (text.find(ch, end) for ch in CLAUSE_BREAK_CHARS) if idx >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return text[left:right]


def _time_to_seconds(value):
    if ":" in value:
        parts = value.split(":")
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return float(value)


def _is_inline_lead(between):
    if not between.strip(" \t"):
        return False
    return bool(INLINE_LEAD_RE.fullmatch(between))


def _is_prose_duration_prefix(text, match):
    preceding = text[:match.start()]
    return bool(DURATION_PROSE_PREFIX_RE.search(preceding[-12:]))


def _timeline_position_ok(text, match):
    if _is_prose_duration_prefix(text, match):
        return False
    line_start = text.rfind("\n", 0, match.start()) + 1
    line_prefix = text[line_start:match.start()]
    if LINE_PREFIX_RE.fullmatch(line_prefix):
        return True
    boundary_idx = max(
        [text.rfind(ch, 0, match.start()) for ch in CLAUSE_BREAK_CHARS]
    )
    if boundary_idx >= 0:
        between = text[boundary_idx + 1:match.start()]
    else:
        between = text[line_start:match.start()]
    if not between.strip(" \t"):
        return True
    if re.fullmatch(r"[^\n]*[，,][ \t]*", between):
        return True
    if _is_inline_lead(between):
        return True
    return False


def _timeline_lead_start(text, match):
    line_start = text.rfind("\n", 0, match.start()) + 1
    line_prefix = text[line_start:match.start()]
    if LINE_PREFIX_RE.fullmatch(line_prefix):
        return line_start
    boundary_idx = max(
        [text.rfind(ch, 0, match.start()) for ch in CLAUSE_BREAK_CHARS]
    )
    if boundary_idx >= 0:
        between = text[boundary_idx + 1:match.start()]
        if not between.strip(" \t") or _is_inline_lead(between):
            return boundary_idx + 1
    return match.start()


def parse_timeline(text, rejected=None):
    accepted = []
    for match in RANGE_RE.finditer(text):
        raw = match.group(0)
        has_bracket = raw.lstrip().startswith(("[", "【")) or raw.rstrip().endswith(("]", "】"))
        has_timecode = ":" in match.group("start") or ":" in match.group("end")
        has_suffix = bool(re.search(r"(?:秒|[sS])[ \t]*[\]】]?$", raw))
        if not (has_bracket or has_timecode or has_suffix):
            continue
        if not has_bracket and not _timeline_position_ok(text, match):
            if rejected is not None and not _is_prose_duration_prefix(text, match):
                rejected.append(raw.strip())
            continue
        try:
            start = _time_to_seconds(match.group("start").strip())
            end = _time_to_seconds(match.group("end").strip())
        except ValueError:
            if rejected is not None and not _is_prose_duration_prefix(text, match):
                rejected.append(raw.strip())
            continue
        lead_start = _timeline_lead_start(text, match)
        accepted.append((match, start, end, raw, lead_start))
    segments = []
    for index, (match, start, end, raw, _lead) in enumerate(accepted):
        next_lead = accepted[index + 1][4] if index + 1 < len(accepted) else len(text)
        content = text[match.end():next_lead].strip()
        segments.append({
            "raw": raw.strip(),
            "start": start,
            "end": end,
            "content": content,
            "valid": end > start,
        })
    return segments


def _local_overhead_duration(content):
    for pattern in (LOCAL_OVERHEAD_AFTER_RE, LOCAL_OVERHEAD_BEFORE_RE):
        for match in pattern.finditer(content):
            return float(match.group("dur"))
    return None


def _parse_duration_token(token):
    token = token.strip()
    if not token:
        return None
    try:
        return float(token)
    except ValueError:
        pass
    if token == "半":
        return 0.5
    digits = {
        "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
        "六": 6, "七": 7, "八": 8, "九": 9,
    }
    if token in digits:
        return float(digits[token])
    if token == "十":
        return 10.0
    if "十" in token:
        parts = token.split("十", 1)
        tens = digits.get(parts[0], 1) if parts[0] else 1
        ones = digits.get(parts[1], 0) if parts[1] else 0
        return float(tens * 10 + ones)
    return None


def _overlaps(start, end, spans):
    return any(start < span_end and end > span_start for span_start, span_end in spans)


def _stagnant_pose_hits(text, seg_length):
    enduring = bool(positive_terms(text, ("持续角力",)))
    duration_spans = []
    hits = []
    for pattern in (DEADLOCK_DURATION_AFTER_RE, DEADLOCK_DURATION_BEFORE_RE):
        for match in pattern.finditer(text):
            if is_negated(text, match.start(), match.end()):
                continue
            duration = _parse_duration_token(match.group("dur"))
            if duration is None:
                continue
            strictly_greater = bool(match.group("cmp"))
            duration_spans.append((match.start(), match.end()))
            if (duration > 1.0 or (strictly_greater and duration >= 1.0)) and not enduring:
                hits.append(match.group(0))
    for pattern in STAGNANT_POSE_PATTERNS:
        for match in pattern.finditer(text):
            if is_negated(text, match.start(), match.end()):
                continue
            if _overlaps(match.start(), match.end(), duration_spans):
                continue
            if enduring:
                continue
            if seg_length is not None and seg_length <= 1.0:
                continue
            hits.append(match.group(0))
    return hits


def _state_dimensions(sentence):
    count = 0
    if POSITION_DIM_RE.search(sentence):
        count += 1
    if POSE_PROP_DIM_RE.search(sentence):
        count += 1
    if LIGHTING_DIM_RE.search(sentence):
        count += 1
    return count


def _replay_core(content):
    core = content.strip()
    while True:
        new_core = CUT_PREFIX_RE.sub("", core, count=1)
        if new_core == core:
            break
        core = new_core
    core = STATIC_ANCHOR_RE.sub("", core)
    return PUNCT_STRIP_RE.sub("", core)


def _different_kinetic_outcomes(first, second):
    for left, right in KINETIC_OUTCOME_PAIRS:
        if (first.endswith(left) and second.endswith(right)) or (
            first.endswith(right) and second.endswith(left)
        ):
            return True
    return False


def _last_action_clause(content):
    parts = [
        PUNCT_STRIP_RE.sub("", part)
        for part in re.split(r"[，,。；;！!？?\n]", content)
        if PUNCT_STRIP_RE.sub("", part)
    ]
    return parts[-1] if parts else ""


def _replay_similar(first_raw, second_raw):
    first = _replay_core(first_raw) if first_raw else ""
    second = _replay_core(second_raw) if second_raw else ""
    if not first or not second:
        return False
    if _different_kinetic_outcomes(first, second):
        return False
    last_first = _last_action_clause(first_raw)
    last_second = _last_action_clause(second_raw)
    if (
        len(last_first) >= 3 and len(last_second) >= 3
        and last_first != first and last_second != second
    ):
        g1 = {last_first[i:i + 2] for i in range(len(last_first) - 1)}
        g2 = {last_second[i:i + 2] for i in range(len(last_second) - 1)}
        if g1 and g2 and not (g1 & g2):
            return False
    shorter, longer = (first, second) if len(first) <= len(second) else (second, first)
    if len(shorter) >= 6:
        for index in range(len(shorter) - 5):
            if shorter[index:index + 6] in longer:
                return True
    cjk_first = "".join(CJK_RE.findall(first))
    cjk_second = "".join(CJK_RE.findall(second))
    grams_first = {cjk_first[i:i + 2] for i in range(len(cjk_first) - 1)}
    grams_second = {cjk_second[i:i + 2] for i in range(len(cjk_second) - 1)}
    if not grams_first or not grams_second:
        return False
    union = grams_first | grams_second
    return bool(union) and len(grams_first & grams_second) / len(union) >= 0.60


REF_HANDLE_PATTERN = r"@?(?:视频|video|图片|图像|image|音频|audio)"


def _handle_from_slice(fragment):
    match = re.search(REF_HANDLE_PATTERN + r"\s*\d*", fragment, re.IGNORECASE)
    if not match:
        return None
    return re.sub(r"\s+", "", match.group(0)).lower()


def _broad_ref_excused_by_qualifier(subclause, qualifier_match, broad_handle):
    trailing = subclause[qualifier_match.end():]
    qualifier_handle_match = re.match(
        r"[ \t]*(" + REF_HANDLE_PATTERN + r"[ \t]*\d*)",
        trailing,
        re.IGNORECASE,
    )
    if not qualifier_handle_match:
        return True
    qualifier_handle = re.sub(r"\s+", "", qualifier_handle_match.group(1)).lower()
    if not broad_handle or qualifier_handle == broad_handle:
        return True
    return False


def _subclause_bounds(text, start, end):
    left = max([0] + [text.rfind(ch, 0, start) + 1 for ch in ",，；;。！!？?\n"])
    right_candidates = [idx for idx in (text.find(ch, end) for ch in ",，；;。！!？?\n") if idx >= 0]
    right = min(right_candidates) if right_candidates else len(text)
    return left, right


def _has_explicit_preservation(text):
    masked = EDIT_TARGET_MASK_RE.sub(" ", text)
    for clause in re.split(r"[。；;！!？?\n，,]", masked):
        if PRESERVE_VERB_RE.search(clause) and PROTECTED_OBJECT_RE.search(clause):
            return True
    return False


def _contact_guard_ok(text, effective_mode):
    if effective_mode == "action":
        return True
    if any(term in text for term in ("接点必见", "接点清晰", "接触点清晰")):
        return True
    if _has_action_cue(text):
        return True
    if any(word in text for word in ("吞没", "盖住", "遮住", "看不见")):
        return True
    return False


VFX_COLOR_RE = re.compile(
    r"(?:金色|紫色|蓝色|红色|青色|绿色|橙色|白色)"
    r"(?:气旋|光弧|光带|雷电|火焰|光球|冲击波|光环|电弧|流光|粒子|光效|螺旋|能量)"
)


def _sub_beats(content):
    merged = re.sub(r"[。；;][ \t]*(?=与此同时|同时|此刻|同一瞬间)", "，", content)
    return [part for part in SUB_BEAT_SPLIT_RE.split(merged) if part.strip()]


def _concurrent_domains(subbeat):
    domains = []
    if positive_regex(subbeat, re.compile(r"骑|人马|坐骑|车队|战车")):
        domains.append("多骑/载具")
    if positive_terms(subbeat, CONCURRENT_WEAPON_TERMS):
        domains.append("兵器交锋")
    vfx_types = {term for term, _ in positive_terms(subbeat, CONCURRENT_VFX_TERMS)}
    vfx_colors = {matched for matched, _ in positive_regex(subbeat, VFX_COLOR_RE)}
    if len(vfx_types) >= 2 or len(vfx_colors) >= 2:
        domains.append("多类特效")
    families = set()
    for family, moves in CAMERA_MOVE_FAMILIES.items():
        for move in moves:
            if positive_terms(subbeat, (move,)):
                families.add(family)
                break
    if families == {"aerial_overhead"} and positive_terms(subbeat, ("固定机位",)):
        families = set()
    if len(families) >= 2:
        domains.append("复合运镜")
    if positive_terms(subbeat, CONCURRENT_WEATHER_TERMS):
        domains.append("天气/碎屑")
    if positive_terms(subbeat, CONCURRENT_DIALOGUE_TERMS):
        domains.append("对白/口型")
    return domains


def analyze(text, mode=None, realistic=None, duration=None, strict=False):
    effective_mode = mode or detect_mode(text)
    if realistic is None:
        detected = detect_realistic(text)
        if detected is None:
            realistic_active = effective_mode == "action"
        else:
            realistic_active = bool(detected)
    else:
        realistic_active = bool(realistic)

    findings = []
    stripped = text.strip()
    if not stripped:
        findings.append(_finding(
            "empty-prompt", "ERROR", "提示词为空，无法预检。", "",
            "补入完整自然语言正文后再预检。",
        ))

    # Internal table / checklist / step header leak.
    step_scan_text = ONSCREEN_LITERAL_RE.sub(" ", text)
    leak_patterns = (
        (re.compile(r"\|\s*-{3,}\s*\|"), "Markdown 表格分隔行", text),
        (re.compile(r"\[[ xX]\]"), "打勾清单标记", text),
        (re.compile(r"终词预审"), "内部术语「终词预审」", text),
        (re.compile(r"跨镜状态账本"), "内部术语「跨镜状态账本」", text),
        (re.compile(r"五级优先级"), "内部术语「五级优先级」", text),
        (re.compile(r"步骤\s*[1-6一二三四五六]"), "步骤标题", step_scan_text),
        (re.compile(r"(?i)\bstep\s*[1-6]\b"), "步骤标题", step_scan_text),
    )
    leaked = []
    for pattern, label, scan_text in leak_patterns:
        match = pattern.search(scan_text)
        if match:
            leaked.append(f"{label}:{match.group(0)}")
    if leaked:
        findings.append(_finding(
            "internal-table-leak", "ERROR", "成稿中残留内部表格、清单或步骤标题。",
            "；".join(leaked),
            "只保留可直接提交的纯自然语言时间轴正文。",
        ))

    # Lazy cross-shot references.
    lazy_pattern = re.compile(
        r"同上|与上一镜相同|保持上一镜|沿用上镜|same\s+as\s+previous\s+shot",
        re.IGNORECASE,
    )
    lazy_hits = []
    for match in lazy_pattern.finditer(text):
        if is_negated(text, match.start(), match.end()):
            continue
        token = match.group(0)
        if "保持上一镜" in token:
            sentence = _sentence_containing(text, match.start(), match.end())
            residual = sentence.replace(token, " ")
            if _state_dimensions(residual) >= 2:
                continue
        lazy_hits.append((token, match.start()))
    if lazy_hits:
        findings.append(_finding(
            "cross-shot-lazy-ref", "ERROR", "使用了跨镜偷懒指代，成片无法确认具体状态。",
            "、".join(dict.fromkeys(term for term, _ in lazy_hits)),
            "在当镜正文直接写清当前姿态、位置、持物与光向。",
        ))

    # Contact occlusion conflict.
    stylized_present = bool(STYLIZED_RE.search(text))
    explicit_contact_lock = any(term in text for term in ("接点必见", "接点清晰", "接触点清晰"))
    if (realistic_active and _contact_guard_ok(text, effective_mode)) or explicit_contact_lock:
        contact_matches = []
        for term, pos in positive_terms(text, CONTACT_TERMS):
            sub_l, sub_r = _subclause_bounds(text, pos, pos + len(term))
            subclause = text[sub_l:sub_r]
            if stylized_present and any(cue in subclause for cue in ("尾卡", "接触结束后")):
                continue
            contact_matches.append(term)
        for matched, pos in positive_regex(text, RADIAL_FIREWORK_RE):
            sub_l, sub_r = _subclause_bounds(text, pos, pos + len(matched))
            subclause = text[sub_l:sub_r]
            if stylized_present and any(cue in subclause for cue in ("尾卡", "接触结束后")):
                continue
            contact_matches.append(matched)
        for match in CONTACT_OCCLUSION_RE.finditer(text):
            if is_negated(text, match.start(), match.end()):
                continue
            if is_negated(text, match.start("verb"), match.end("verb")):
                continue
            matched = match.group(0)
            sub_l, sub_r = _subclause_bounds(text, match.start(), match.end())
            subclause = text[sub_l:sub_r]
            if stylized_present and any(cue in subclause for cue in ("尾卡", "接触结束后")):
                continue
            sentence = _sentence_containing(text, match.start(), match.end())
            if CONTACT_CONTEXT_RE.search(sentence):
                contact_matches.append(matched)
        if contact_matches:
            findings.append(_finding(
                "contact-occlusion-conflict", "ERROR",
                "写实/动作镜头中出现会遮挡或吞没接触点的强光描写。",
                "、".join(dict.fromkeys(contact_matches)),
                "改为贴地尘浪、稀疏切线火星或边缘反光，保持接触点、握持与轮廓清晰。",
            ))

    # Freeze / slow-motion conflict.
    has_slowmo_lock = bool(SLOWMO_DECL_RE.search(text))
    slowmo_hits = positive_terms(text, SLOWMO_TRIGGER_TERMS)
    slowmo_hits.extend(positive_regex(text, SLOWMO_HOLD_RE))
    if has_slowmo_lock and slowmo_hits:
        findings.append(_finding(
            "freeze-slowmo-conflict", "ERROR",
            "提示词已声明禁慢镜/定格或全程实速，却同时正向要求慢动作、抽帧或定格。",
            "、".join(dict.fromkeys(term for term, _ in slowmo_hits)),
            "删去正向慢镜/定格描述，或撤掉禁慢镜锁；两者只能保留一个。",
        ))

    # Geometric VFX trap.
    if realistic_active:
        geo_matches = [term for term, _ in positive_terms(text, GEOMETRIC_TERMS)]
        for pattern in GEOMETRIC_REGEXES:
            for matched, _ in positive_regex(text, pattern):
                geo_matches.append(matched)
        if geo_matches:
            findings.append(_finding(
                "geometric-vfx-trap", "WARN",
                "出现容易生成发光弹簧、规则光圈或光带的几何化特效措辞。",
                "、".join(dict.fromkeys(geo_matches)),
                "改写为被带动的尘流、鬃毛、衣摆、稀疏火星或局部折射微颤，并声明不形成规则光圈。",
            ))

    # VFX stack overload.
    vfx_overloads = []
    for sentence in _split_sentences(text):
        hits = positive_terms(sentence, VFX_STACK_TERMS)
        distinct = sorted({term for term, _ in hits})
        boost = bool(positive_terms(sentence, ("全屏爆发", "中心爆炸")))
        threshold = 3 if boost else 4
        if len(distinct) >= threshold:
            vfx_overloads.append("、".join(distinct))
    if vfx_overloads:
        findings.append(_finding(
            "vfx-stack-overload", "WARN",
            "单句同时堆叠四类以上特效，容易坍缩成中心烟花或满屏色块。",
            "；".join(vfx_overloads),
            "每拍只留 1 种主导动力形态 + 1 种环境介质反馈，删去其余并发特效词。",
        ))

    # Slogan adjectives.
    slogan_hits = positive_terms(text, SLOGAN_TERMS)
    if slogan_hits:
        findings.append(_finding(
            "slogan-adjective-noise", "WARN",
            "出现空泛口号或结果形容词，挤占可执行动作与物理信息。",
            "、".join(dict.fromkeys(term for term, _ in slogan_hits)),
            "删掉口号，改写为可拍的动词、方向、位移、接触点与时间轴。",
        ))

    # Timeline based checks.
    rejected_candidates = []
    segments = parse_timeline(text, rejected_candidates)
    checks_skipped = []
    if rejected_candidates:
        findings.append(_finding(
            "timeline-partially-parsed", "WARN",
            "部分疑似时间区间未被识别为时间轴片段。",
            "、".join(dict.fromkeys(rejected_candidates)),
            "改用 `[0–4秒] ...`、`0–4秒 ...` 或 `镜头一 0–4秒 ...`，并在句首或镜头标记后写明区间。",
        ))
    for seg in segments:
        if seg["end"] <= seg["start"]:
            findings.append(_finding(
                "timeline-reversed-or-zero", "ERROR",
                "时间段时间倒置或长度为零。", seg["raw"],
                "确保每个区间终点大于起点，按时间顺序连续排布。",
            ))
    for prev, curr in zip(segments, segments[1:]):
        if not prev["valid"] or not curr["valid"]:
            continue
        gap = curr["start"] - prev["end"]
        overlap = prev["end"] - curr["start"]
        if gap > 0.5 or overlap > 0.5:
            kind = f"空档 {gap:g}s" if gap > 0 else f"重叠 {overlap:g}s"
            findings.append(_finding(
                "timeline-gap-or-overlap", "WARN",
                f"相邻时间段存在{kind}。",
                f"{prev['end']:g}s→{curr['start']:g}s",
                "让相邻区间首尾相接；确需停顿就在正文里写清停顿，不留未说明的时间缝。",
            ))
    if duration is not None and segments:
        max_end = max(seg["end"] for seg in segments)
        if max_end > duration + 1e-6:
            findings.append(_finding(
                "timeline-exceeds-duration", "ERROR",
                f"末段结束 {max_end:g}s 超过声明的总时长 {duration:g}s。",
                f"末段 {max_end:g}s / 总时长 {duration:g}s",
                "压缩事件或删减低优先级细节；仅在预算与剪辑允许时拆段分别生成后剪辑。",
            ))
        if max_end < duration * 0.75:
            findings.append(_finding(
                "timeline-undershoots-duration", "WARN",
                f"时间轴只排到 {max_end:g}s，明显短于声明的总时长 {duration:g}s。",
                f"末段 {max_end:g}s / 总时长 {duration:g}s",
                "补足后段时间轴或缩短声明时长，避免尾段空转、循环或模型自行补戏。",
            ))

    if effective_mode == "action":
        if not segments and stripped:
            findings.append(_finding(
                "timeline-unparsed", "WARN",
                "动作模式未解析出有效时间轴，无法执行节奏、俯拍停留与相邻重播检查。",
                "segments=0",
                "改用 `[0–4秒] ...`、`0–4秒 ...` 或 `镜头一 0–4秒 ...` 的明确时间轴写法。",
            ))
            checks_skipped.extend([
                "action-beat-stagnation", "overhead-dwell-too-long",
                "action-replay-risk", "shot-concurrent-overload",
            ])

        # Turn-based sparring.
        turn_based = []
        for pattern in TURN_BASED_PATTERNS:
            for matched, _ in positive_regex(text, pattern):
                turn_based.append(matched)
        if turn_based:
            findings.append(_finding(
                "turn-based-combat", "WARN",
                "出现轮流过招、等对方出招或招式做完才反应的回合制描写。",
                "、".join(dict.fromkeys(turn_based)),
                "改为抢拍叠进、接触即改向的连续因果链，让下一招接住上一招余势。",
            ))

        # Stagnant pose hold / unmotivated deadlock.
        stagnant_poses = []
        if segments:
            for seg in segments:
                if not seg["valid"]:
                    continue
                stagnant_poses.extend(
                    _stagnant_pose_hits(seg["content"], seg["end"] - seg["start"])
                )
        else:
            stagnant_poses.extend(_stagnant_pose_hits(text, None))
        if stagnant_poses:
            findings.append(_finding(
                "action-stagnant-pose", "WARN",
                "出现无动机的静止摆架势或长时间僵持措辞，容易生成站桩对峙。",
                "、".join(dict.fromkeys(stagnant_poses)),
                "补入可见距离变化、惯性位移或失衡；确需持续角力时写明受力变化与明确短时长。",
            ))

        # VFX charging wait.
        vfx_waits = []
        for pattern in VFX_CHARGE_PATTERNS:
            for matched, _ in positive_regex(text, pattern):
                vfx_waits.append(matched)
        if vfx_waits:
            findings.append(_finding(
                "vfx-charge-wait", "WARN",
                "人物停住等待光效蓄满或成型，容易让动作卡成站桩。",
                "、".join(dict.fromkeys(vfx_waits)),
                "让蓄力动作与位移或对手压迫同时进行，特效触发点紧跟可见动作而非等待。",
            ))

        camera_cancels = positive_regex(text, CAMERA_CANCELS_RE)
        if camera_cancels:
            long_enough = (
                duration is None or duration >= 3
                or len(segments) >= 2
                or any(seg["valid"] and seg["end"] - seg["start"] >= 3 for seg in segments)
            )
            if long_enough:
                findings.append(_finding(
                    "camera-cancels-speed",
                    "WARN",
                    "摄影机与主体 1:1 同速侧跟会抵消画面中的速度感。",
                    "、".join(dict.fromkeys(term for term, _ in camera_cancels)),
                    "改用固定参照、迎面逼近、侧前方滞后跟拍或速度差拉近拉开，保留相对运动。",
                ))

        if segments:
            stagnant = []
            overheads = []
            overhead_run = 0.0
            overhead_run_items = []
            overhead_run_flagged = False

            for seg in segments:
                if not seg["valid"]:
                    continue
                length = seg["end"] - seg["start"]
                content = seg["content"]
                if length > 5.0 and not positive_terms(content, TRANSITION_CUES):
                    stagnant.append(f"{seg['raw']}（{length:g}s）")
                overhead_hits = positive_terms(content, OVERHEAD_TERMS)
                exits_overhead = bool(positive_terms(content, OVERHEAD_EXIT_TERMS))
                if overhead_hits:
                    local_duration = _local_overhead_duration(content)
                    added = local_duration if local_duration is not None else length
                    overhead_run += added
                    overhead_run_items.append(
                        (seg, added, overhead_hits[0][0], local_duration is not None)
                    )
                    if overhead_run > 2.0 + 1e-9 and not overhead_run_flagged:
                        if len(overhead_run_items) == 1:
                            seg0, added0, term0, local0 = overhead_run_items[0]
                            label = f"局部 {added0:g}s" if local0 else f"{added0:g}s"
                            overheads.append(f"{seg0['raw']} {term0}（{label}）")
                        else:
                            detail = "；".join(
                                f"{item_seg['raw']} {term}（"
                                f"{'局部 ' if is_local else ''}{item_added:g}s）"
                                for item_seg, item_added, term, is_local in overhead_run_items
                            )
                            overheads.append(f"{detail}（连续合计 {overhead_run:g}s）")
                        overhead_run_flagged = True
                    if exits_overhead:
                        overhead_run = 0.0
                        overhead_run_items = []
                        overhead_run_flagged = False
                else:
                    overhead_run = 0.0
                    overhead_run_items = []
                    overhead_run_flagged = False

            if stagnant:
                findings.append(_finding(
                    "action-beat-stagnation", "WARN",
                    "单个动作段超过 5 秒且缺少内部转势或升级变化。",
                    "；".join(stagnant),
                    "缩短该段或补入距离变化、攻守转换、失衡与反超等可见变化。",
                ))
            if overheads:
                findings.append(_finding(
                    "overhead-dwell-too-long", "WARN",
                    "高空俯拍/high-angle 镜头停留超过 2 秒，容易拉慢体感速度。",
                    "；".join(overheads),
                    "高空俯拍压到 1–2 秒只交代方位，随即俯冲或切回低机位。",
                ))

            replay_reasons = []
            for seg in segments:
                content = seg["content"]
                for term, _ in positive_terms(content, PASSIVE_TERMS):
                    replay_reasons.append(f"{seg['raw']} {term}")
            for prev, curr in zip(segments, segments[1:]):
                if not prev["valid"] or not curr["valid"]:
                    continue
                if _replay_similar(prev["content"], curr["content"]):
                    replay_reasons.append(f"{prev['raw']} → {curr['raw']}")
            if replay_reasons:
                findings.append(_finding(
                    "action-replay-risk", "WARN",
                    "出现被动 pose/躲避/等待措辞或相邻时间段重复核心动作，容易造成相邻镜重复播放或人物滞留。",
                    "；".join(dict.fromkeys(replay_reasons)),
                    "下镜承接未停稳余势或直接反击，禁止重播上镜已交代的闪避或中招姿态。",
                ))

            overloads = []
            for seg in segments:
                content = seg["content"]
                worst_domains = []
                for subbeat in _sub_beats(content):
                    domains = _concurrent_domains(subbeat)
                    if len(domains) > len(worst_domains):
                        worst_domains = domains
                if len(worst_domains) >= 5:
                    overloads.append(f"{seg['raw']}（{'、'.join(worst_domains)}）")
            if overloads:
                findings.append(_finding(
                    "shot-concurrent-overload", "WARN",
                    "单镜同时要求 5 类以上并发域，超出固定单次生成预算。",
                    "；".join(overloads),
                    "按五级优先级降载表先删 5→4 级细节，或在同段内错拍分担；仅在预算与剪辑允许时拆镜。",
                ))

    # Broad reference transfer.
    broad_pattern = re.compile(
        r"完全参考[ \t]*@?(?:视频|video|图片|图像|image|音频|audio)|"
        r"全部参考[ \t]*@?(?:视频|video|图片|图像|image|音频|audio)|"
        r"照搬[ \t]*@?(?:视频|video|图片|图像|image|音频|audio)|"
        r"completely\s+reference\s+@?video|reference\s+@?video\s+completely",
        re.IGNORECASE,
    )
    qualifier_pattern = re.compile(r"只借|仅借|只迁移|排除|不带入|不复制|禁止迁移|只取")
    broad_hits = []
    for match in broad_pattern.finditer(text):
        if is_negated(text, match.start(), match.end()):
            continue
        handle = _handle_from_slice(text[match.start():match.end() + 3])
        left, right = _subclause_bounds(text, match.start(), match.end())
        subclause = text[left:right]
        excused = False
        for qualifier_match in qualifier_pattern.finditer(subclause):
            if _broad_ref_excused_by_qualifier(subclause, qualifier_match, handle):
                excused = True
                break
        if not excused and handle:
            # 同一句的其他分句只有在明确点名同一个 @handle 时才算排除边界。
            sentence_left = max(
                [0] + [text.rfind(ch, 0, match.start()) + 1 for ch in CLAUSE_BREAK_CHARS]
            )
            sentence_rights = [
                idx for idx in (text.find(ch, match.end()) for ch in CLAUSE_BREAK_CHARS)
                if idx >= 0
            ]
            sentence_right = min(sentence_rights) if sentence_rights else len(text)
            sentence = text[sentence_left:sentence_right]
            for qualifier_match in qualifier_pattern.finditer(sentence):
                trailing = sentence[qualifier_match.end():]
                same_handle_match = re.match(
                    r"[ \t]*(" + REF_HANDLE_PATTERN + r"[ \t]*\d*)",
                    trailing,
                    re.IGNORECASE,
                )
                if not same_handle_match:
                    continue
                qualifier_handle = re.sub(r"\s+", "", same_handle_match.group(1)).lower()
                if qualifier_handle == handle:
                    excused = True
                    break
        if excused:
            continue
        broad_hits.append(match.group(0))
    if broad_hits:
        findings.append(_finding(
            "broad-ref-transfer", "ERROR",
            "笼统要求完全参考素材，缺少迁移维度与排除边界。",
            "、".join(dict.fromkeys(broad_hits)),
            "按三栏绑定写清迁移什么、作用范围与时间窗、禁止迁移什么。",
        ))

    # Lazy edit keep-all (scoped per edit operation when multiple edits exist).
    if EDIT_INTENT_RE.search(text):
        edit_ops = [
            m.start()
            for m in re.finditer(r"删除|去掉|替换|改成|修改|移除|增加|加上", text)
        ]
        lazy_keep = []
        for match in KEEP_ALL_RE.finditer(text):
            if len(edit_ops) <= 1:
                scope = text
            else:
                prev_ops = [pos for pos in edit_ops if pos <= match.start()]
                next_ops = [pos for pos in edit_ops if pos > match.end()]
                span_start = prev_ops[-1] if prev_ops else 0
                span_end = next_ops[0] if next_ops else len(text)
                scope = text[span_start:span_end]
            if not _has_explicit_preservation(scope):
                lazy_keep.append(match.group(0))
        if lazy_keep:
            findings.append(_finding(
                "edit-mode-keep-all-lazy", "WARN",
                "编辑提示只写其他不变，没有写明具体保持项。",
                "、".join(dict.fromkeys(lazy_keep)),
                "显式列出保持清单：人物身份、手物接触、机位运动、光源方向、对白与口型等。",
            ))

    errors = sum(1 for item in findings if item["severity"] == "ERROR")
    warnings = sum(1 for item in findings if item["severity"] == "WARN")
    passed = errors == 0 and (not strict or warnings == 0)
    return {
        "status": "pass" if passed else "fail",
        "strict": bool(strict),
        "mode": effective_mode,
        "realistic": realistic_active,
        "duration": duration,
        "prompt_chars": len(text),
        "segments_parsed": len(segments),
        "checks_skipped": checks_skipped,
        "error_count": errors,
        "warning_count": warnings,
        "findings": findings,
    }


def self_test():
    checks = []
    good = (
        "写实电影 CG，30 秒古道双骑高速对冲，全程实速无慢动作，禁慢镜与定格，接点必见。\n"
        "[0–4秒] 同侧低机位横移跟拍，两骑沿土路相向逼近，右骑举长戟，左骑横刀。\n"
        "[4–8秒] 贴地低机位，右骑长戟前探，左骑横刀格挡，接触点清晰无白光遮挡。\n"
        "[8–12秒] 两骑错身分开，左骑勒缰减速，右骑借惯性冲出。\n"
        "[12–16秒] 左骑调转马头，右骑回身举戟，距离重新逼近，马蹄带起贴地尘浪。\n"
        "[16–20秒] 横移跟拍两骑再次靠近，长戟横劈，横刀上架，火星沿切线少量飞出。\n"
        "[20–24秒] 右骑长戟被震偏，左骑压进，右骑坐骑侧移失衡，气旋只借贴地尘流与发丝表现、"
        "不形成规则光圈。\n"
        "[24–28秒] 右骑稳住重心甩开半步，左骑收刀驻马，土路留两道蹄痕。\n"
        "[28–30秒] 两骑相隔一骑身停住，末帧清晰收束。"
    )
    good_report = analyze(good, mode="action", realistic=True, duration=30)
    good_codes = {item["code"] for item in good_report["findings"]}
    forbidden = {
        "contact-occlusion-conflict", "geometric-vfx-trap", "freeze-slowmo-conflict",
        "internal-table-leak", "cross-shot-lazy-ref", "broad-ref-transfer",
    }
    checks.append({
        "name": "good_prompt_no_false_positive",
        "passed": good_report["error_count"] == 0 and not (good_codes & forbidden),
    })

    negation = "不要耀眼白光遮挡，不形成规则光圈，无慢动作，全程实速。"
    neg_report = analyze(negation, mode="action", realistic=True)
    neg_codes = {item["code"] for item in neg_report["findings"]}
    neg_forbidden = {
        "contact-occlusion-conflict", "geometric-vfx-trap", "freeze-slowmo-conflict",
    }
    checks.append({
        "name": "negation_handling",
        "passed": not (neg_codes & neg_forbidden),
    })

    bad = (
        "高速利落、电影级、绝不拖沓。\n"
        "| 镜号 | 内容 |\n| --- | --- |\n"
        "[0–4秒] 两骑逼近。\n"
        "[4–9秒] 金色螺旋围绕矛锋旋转，碰撞刹那耀眼白光吞没接触点。\n"
        "[9–15秒] 高空俯拍两骑继续追逐。\n"
        "[15–17秒] 接住仍伏在低处的吕布继续躲避。\n"
        "[17–25秒] 金色气旋与紫色光弧碰撞，爆发、气浪、火星、尘土同时炸开，"
        "双骑交锋，对白喊杀，横移环绕推近，风雪碎屑漫天。\n"
        "完全参考@视频1\n"
    )
    bad_report = analyze(bad, mode="action", realistic=True, duration=30)
    bad_codes = {item["code"] for item in bad_report["findings"]}
    expected = {
        "internal-table-leak", "slogan-adjective-noise",
        "contact-occlusion-conflict", "geometric-vfx-trap", "vfx-stack-overload",
        "action-beat-stagnation", "overhead-dwell-too-long", "action-replay-risk",
        "shot-concurrent-overload", "broad-ref-transfer",
    }
    checks.append({
        "name": "bad_prompt_fires_expected_rules",
        "passed": expected <= bad_codes,
    })

    reversed_report = analyze("[8–4秒] 交锋。", mode="action", realistic=True)
    reversed_codes = {item["code"] for item in reversed_report["findings"]}
    checks.append({
        "name": "reversed_timeline",
        "passed": "timeline-reversed-or-zero" in reversed_codes,
    })

    gap_report = analyze("[0–4秒] 交锋。\n[7–10秒] 追击。", mode="action", realistic=True)
    gap_codes = {item["code"] for item in gap_report["findings"]}
    checks.append({
        "name": "timeline_gap",
        "passed": "timeline-gap-or-overlap" in gap_codes,
    })

    duration_report = analyze("[12–20秒] 交锋。", mode="action", realistic=True, duration=15)
    duration_codes = {item["code"] for item in duration_report["findings"]}
    checks.append({
        "name": "timeline_exceeds_duration",
        "passed": "timeline-exceeds-duration" in duration_codes,
    })

    passed = all(item["passed"] for item in checks)
    return {
        "status": "pass" if passed else "fail",
        "version": VERSION,
        "checks": checks,
    }


class _ArgumentParser(argparse.ArgumentParser):
    json_mode = False

    def error(self, message):
        if self.json_mode:
            print(json.dumps(
                {"status": "error", "reason": message},
                ensure_ascii=False,
                allow_nan=False,
            ))
            raise SystemExit(2)
        super().error(message)


def build_parser():
    parser = _ArgumentParser(
        description="Seedance 提示词确定性预检（纯标准库，不联网、不替代实片验收）。"
    )
    parser.add_argument("prompt", nargs="*", help="直接传入提示词文本")
    parser.add_argument("--file", dest="file", help="从 UTF-8 文件读取提示词")
    parser.add_argument("--stdin", action="store_true", help="从标准输入读取提示词")
    parser.add_argument("--mode", choices=("general", "action"), default=None,
                        help="预检模式；省略时按高风险动作关键词自动判断")
    parser.add_argument("--realistic", dest="realistic", action="store_true", default=None,
                        help="按写实/接点必见 CG 规则检查")
    parser.add_argument("--no-realistic", dest="realistic", action="store_false",
                        help="关闭写实/接点必见相关规则（如二维风格化已获准）")
    parser.add_argument("--duration", type=float, default=None, help="预期的总时长（秒）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    parser.add_argument("--strict", action="store_true", help="把 WARN 也视为失败退出")
    parser.add_argument("--self-test", action="store_true", help="运行内置冒烟检查")
    return parser


def _print_error(message, as_json):
    if as_json:
        print(json.dumps({"status": "error", "reason": message}, ensure_ascii=False, allow_nan=False))
    else:
        print(message, file=sys.stderr)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    parser.json_mode = "--json" in raw_argv
    args = parser.parse_args(raw_argv)

    if args.self_test:
        result = self_test()
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0 if result["status"] == "pass" else 1

    sources = sum(bool(item) for item in (args.file, args.stdin, args.prompt))
    if sources > 1:
        parser.error("提示词位置参数、--file 与 --stdin 只能选一种")
    if args.duration is not None and (
        not math.isfinite(args.duration) or args.duration <= 0
    ):
        _print_error("--duration 必须是大于 0 的有限数值。", args.json)
        return 2
    if args.file:
        try:
            text = Path(args.file).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            _print_error(f"无法读取提示词文件：{exc}", args.json)
            return 2
    elif args.stdin:
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read().encode("utf-8")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            _print_error(f"标准输入不是有效 UTF-8：{exc}", args.json)
            return 2
    else:
        if not args.prompt:
            parser.error("需要提示词文本、--file 或 --stdin，或使用 --self-test")
        text = " ".join(args.prompt)

    report = analyze(
        text, mode=args.mode, realistic=args.realistic,
        duration=args.duration, strict=args.strict,
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    else:
        label = "PASS" if report["status"] == "pass" else "FAIL"
        print(
            f"{label}: mode={report['mode']} realistic={str(report['realistic']).lower()} "
            f"strict={str(report['strict']).lower()} errors={report['error_count']} "
            f"warnings={report['warning_count']} segments={report['segments_parsed']}"
        )
        for item in report["findings"]:
            print(
                f"[{item['severity']}] {item['code']}: {item['message']} "
                f"| matched={item['matched']} | fix={item['fix_hint']}"
            )

    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
