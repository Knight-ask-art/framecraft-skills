#!/usr/bin/env python3
"""Automated unit & integration tests for video-prompt-reverse scripts."""

from __future__ import annotations

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# The package test keeps this driver outside the ZIP. Resolve imports and CLI
# invocations against the same extracted scripts, without a source fallback.
SCRIPTS_DIR = Path(os.environ.get("FRAMECRAFT_TEST_REVERSE_DIR", Path(__file__).parent)).resolve()
sys.path.insert(0, str(SCRIPTS_DIR))

import closed_loop
import compile_prompt
import probe_video
import validate_spec

for module in (closed_loop, compile_prompt, probe_video, validate_spec):
    if Path(module.__file__).resolve().parent != SCRIPTS_DIR:
        raise ImportError(f"{module.__name__} was not loaded from {SCRIPTS_DIR}")


def require_media_tools(reason: str = "ffmpeg/ffprobe required") -> None:
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return
    if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
        raise AssertionError(f"FRAMECRAFT_REQUIRE_MEDIA=1 but {reason}")
    raise unittest.SkipTest(reason)


def make_dummy_jpg(path: Path) -> Path:
    # Minimal valid JPEG SOI/EOI payload sufficient for file-copy & hashing tests.
    path.write_bytes(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9")
    return path


def jpeg_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    index = 2
    while index + 4 <= len(data):
        if data[index] != 0xFF:
            raise AssertionError("invalid JPEG marker stream")
        index += 1
        while index < len(data) and data[index] == 0xFF:
            index += 1
        if index >= len(data):
            break
        code = data[index]
        index += 1
        if code in (0x01, 0xD8, 0xD9) or 0xD0 <= code <= 0xD7:
            continue
        if index + 2 > len(data):
            break
        length = int.from_bytes(data[index:index + 2], "big")
        if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height = int.from_bytes(data[index + 3:index + 5], "big")
            width = int.from_bytes(data[index + 5:index + 7], "big")
            return width, height
        index += length
    raise AssertionError("JPEG dimensions not found")


def make_valid_spec(frame_a: Path, frame_b: Path | None = None) -> dict:
    evidence = [
        {
            "id": "E01",
            "shot_id": "S01",
            "timestamp": 0.0,
            "path": str(frame_a),
            "role": "opening",
            "caption_zh": "S01起始画面",
            "caption_en": "Opening frame of S01",
        }
    ]
    if frame_b is not None:
        evidence.append(
            {
                "id": "E02",
                "shot_id": "S01",
                "timestamp": 3.5,
                "path": str(frame_b),
                "role": "ending",
                "caption_zh": "S01结束画面",
                "caption_en": "Ending frame of S01",
            }
        )
    return {
        "schema_version": "1.2",
        "source": {
            "path": "demo.mp4",
            "sha256": "a" * 64,
            "duration_seconds": 4.0,
            "fps": 24.0,
            "width": 1280,
            "height": 720,
            "has_audio": False,
            "sampling_timestamps": [0.0, 2.0, 3.9],
        },
        "intent": {
            "content_policy": "transform-only",
            "target_models": ["generic"],
            "fidelity": "cinematic",
        },
        "global": {
            "subject_archetype": "穿深蓝雨衣的行人",
            "identity_anchors": [],
            "wardrobe_material_anchors": ["哑光深蓝防水布料"],
            "environment": "雨夜狭窄石板巷",
            "foreground_midground_background": "前景雨滴与伞沿，中景行人，背景霓虹招牌虚化",
            "time_and_weather": "夜间小雨",
            "lighting": {
                "type": "冷暖混合街灯",
                "direction": "右后侧轮廓光",
                "intensity": "中低照度",
                "color_temperature": "",
                "contrast": "高对比",
            },
            "palette_and_materials": "冷蓝阴影与暖橙倒影",
            "visual_style": "写实电影摄影质感",
            "narrative_logic": "行人停步抬头观察霓虹灯",
            "pacing_logic": "前慢后稳",
            "continuity_invariants": ["深蓝雨衣", "潮湿地面反光"],
        },
        "shots": [
            {
                "id": "S01",
                "start": 0.0,
                "end": 4.0,
                "shot_size": "中近景",
                "camera_angle": "平视",
                "focal_length": "",
                "composition": "人物位于画面右三分之一",
                "depth_of_field": "浅景深",
                "opening_frame": "行人低头站立在雨巷右侧",
                "subject_action": "缓慢抬头望向左上方",
                "motion_trajectory": "身体原地保持稳定，头部由下向上匀速抬起",
                "expression_change": "",
                "camera_motion": "缓慢向前推镜",
                "camera_speed": "低速平稳",
                "lighting_change": "",
                "ending_frame": "镜头停在人物抬眼后的半身特写",
                "transition_in": "cut",
                "transition_out": "cut",
                "speech_function": "",
                "subtitle_function": "",
                "sound_and_music": "细密雨声与远处低频环境音",
                "effects": "",
                "continuity_anchors": ["右后侧霓虹轮廓光"],
                "confidence": 0.9,
                "evidence_timestamps": [0.0, 3.5],
            }
        ],
        "visual_evidence": evidence,
        "negative_constraints": {
            "identity": ["人物脸型漂移"],
            "anatomy": [],
            "wardrobe_props": ["雨衣变色"],
            "environment": [],
            "motion_physics": ["脚步打滑"],
            "camera_editing": ["画面突然缩放"],
            "rendering": ["字幕水印"],
        },
        "english_prompt": {
            "positive": (
                "A 4-second 16:9 cinematic live-action shot in a narrow rain-slicked alley at night. "
                "A pedestrian in a matte dark-blue raincoat stands in the right third, slowly lifting their gaze "
                "toward the upper left as the camera executes a smooth, slow push-in."
            ),
            "negative": "face drift, raincoat color change, sliding feet, sudden zoom, subtitles or watermarks",
        },
        "uncertainties": ["无法可靠判断原始镜头焦距"],
    }


def spec_from_manifest(manifest: dict) -> dict:
    frames = manifest["frames"]
    first, last = frames[0], frames[-1]
    shot = {
        "id": "S01", "start": 0.0, "end": manifest["source"]["duration_seconds"],
        "shot_size": "全景", "camera_angle": "平视", "composition": "居中构图",
        "opening_frame": "E01", "ending_frame": "E02", "subject_action": "静置",
        "motion_trajectory": "", "expression_change": "", "camera_motion": "固定",
        "camera_speed": "", "transition_in": "cut", "transition_out": "cut",
        "sound_and_music": "", "confidence": 1.0,
        "evidence_timestamps": [first["timestamp"], last["timestamp"]],
    }
    evidence = [
        {"id": "E01", "shot_id": "S01", "timestamp": first["timestamp"], "path": first["path"],
         "role": "opening", "caption_zh": "测试起始画面", "caption_en": "Test opening frame"},
        {"id": "E02", "shot_id": "S01", "timestamp": last["timestamp"], "path": last["path"],
         "role": "ending", "caption_zh": "测试结束画面", "caption_en": "Test ending frame"},
    ]
    return {
        "schema_version": "1.3", "source": manifest["source"], "intent": {"task_mode": "recreate"},
        "global": {}, "shots": [shot], "visual_evidence": evidence, "uncertainties": [],
        "english_prompt": {"positive": "Preserve the source composition.", "negative": ""},
        "negative_constraints": {key: [] for key in (
            "identity", "anatomy", "wardrobe_props", "environment",
            "motion_physics", "camera_editing", "rendering")},
    }


def run_script(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script_name), *args],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


class ValidateSpecTests(unittest.TestCase):
    def test_valid_spec_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frame = make_dummy_jpg(Path(tmp) / "f0.jpg")
            spec = make_valid_spec(frame)
            self.assertEqual(validate_spec.validate(spec), [])

    def test_detects_bad_sha256_overlapping_shots_and_bad_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frame = make_dummy_jpg(Path(tmp) / "f0.jpg")
            spec = make_valid_spec(frame)
            spec["source"]["sha256"] = "z" * 64
            spec["intent"]["generation_mode"] = "invalid_mode"
            shot2 = dict(spec["shots"][0], id="S02", start=2.0, end=4.0)
            spec["shots"].append(shot2)
            errors = validate_spec.validate(spec)
            self.assertTrue(any("hex digest" in e for e in errors))
            self.assertTrue(any("generation_mode" in e for e in errors))
            self.assertTrue(any("overlaps" in e for e in errors))

    def test_allows_empty_negative_when_all_negative_groups_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frame = make_dummy_jpg(Path(tmp) / "f0.jpg")
            spec = make_valid_spec(frame)
            for key in spec["negative_constraints"]:
                spec["negative_constraints"][key] = []
            spec["english_prompt"]["negative"] = ""
            self.assertEqual(validate_spec.validate(spec), [])

    def test_requires_english_negative_when_constraints_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frame = make_dummy_jpg(Path(tmp) / "f0.jpg")
            spec = make_valid_spec(frame)
            spec["english_prompt"]["negative"] = "   "
            errors = validate_spec.validate(spec)
            self.assertTrue(any("english_prompt.negative" in e for e in errors))


class H3HandoffTests(unittest.TestCase):
    """Synthetic edit decisions, not a claim that a video was generated or watched."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "out"
        self.spec = make_valid_spec(make_dummy_jpg(self.root / "a.jpg"), make_dummy_jpg(self.root / "b.jpg"))
        self.spec["shots"][0].update(opening_frame="E01", ending_frame="E02")
        self.spec["visual_evidence"][0]["caption_zh"] = "行人低头，衣领遮住下颌。"
        self.spec["visual_evidence"][1]["caption_zh"] = "行人望向“OPEN  24h”，下颌露出。"
        self.brief = {
            "subjects": [{"role": "character", "description": "右侧深蓝雨衣的行人"}],
            "dialogue": [], "soundscape": "仅保留雨声", "music": "不加配乐",
        }
        self.spec["target_prompts"] = {"h3": self.brief}

    def run_cli(self, *args: str, target: str = "h3") -> subprocess.CompletedProcess:
        path = self.root / "spec.json"
        path.write_text(json.dumps(self.spec, ensure_ascii=False), encoding="utf-8")
        return run_script("compile_prompt.py", str(path), "--target", target, "--output-dir", str(self.out), *args)

    def prompt(self, *args: str, target: str = "h3") -> str:
        result = self.run_cli(*args, target=target)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.out / "prompt_native.txt").read_text(encoding="utf-8")

    def blocked(self, hint: str, *args: str) -> None:
        result = self.run_cli(*args)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(hint, result.stderr)
        self.assertEqual(result.stderr.count("ERROR:"), 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(self.out.exists())

    def test_one_clip_text_preserves_exact_endpoints_original_hailuo_and_receipt(self) -> None:
        text = self.prompt()
        self.assertEqual([line for line in text.splitlines() if line.endswith(":")], [
            "subject_definitions:", "summary:", "retention_analysis:", "detailed_description:",
            "overall_soundscape:", "non_diegetic_music:",
        ])
        for part in ("<Subject 1>", "纯文本", "16:9", "[Shot 1]", "00:00.000", "00:04.000",
                     "缓慢抬头望向左上方", "缓慢向前推镜", "仅保留雨声", "不加配乐"):
            self.assertIn(part, text)
        for frame in self.spec["visual_evidence"]:
            self.assertIn(frame["caption_zh"], text)
            self.assertNotIn(frame["path"], text)
        retention = text.split("retention_analysis:\n")[1].split("detailed_description:\n")[0]
        self.assertIn("不附参考图", retention)
        self.assertNotIn("<d>", text)
        receipt = json.loads((self.out / "reproducibility.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["prompt_native_sha256"], compile_prompt.sha256_text(text))
        self.assertEqual(receipt["target"], "h3")
        self.assertEqual(self.prompt("--overwrite", target="minimax"), self.spec["english_prompt"]["positive"] + "\n")

    def test_h3_text_exact_ratios_match_native_plan_and_receipt(self) -> None:
        self.spec["english_prompt"]["positive"] = "The pedestrian looks up."
        for width, height, ratio in (
            (2520, 1080, "21:9"), (2100, 900, "21:9"), (1920, 1080, "16:9"),
            (1440, 1080, "4:3"), (1080, 1080, "1:1"), (1080, 1440, "3:4"), (1080, 1920, "9:16"),
        ):
            with self.subTest(width=width, height=height):
                self.spec["source"].update(width=width, height=height)
                text = self.prompt("--mode", "t2v", "--overwrite")
                self.assertIn(f"纯文本，{ratio}，", text)
                for name in ("generation_plan.json", "reproducibility.json"):
                    self.assertEqual(json.loads((self.out / name).read_text(encoding="utf-8"))["aspect_ratio"], ratio)

    def test_h3_ratio_does_not_round_or_change_other_modes(self) -> None:
        self.spec["english_prompt"]["positive"] = "The pedestrian looks up."
        self.spec["source"].update(width=2101, height=900)
        self.blocked("ratio", "--mode", "t2v")
        self.spec["source"]["width"] = 2100
        for target, mode in (("minimax", "t2v"), ("h3", "i2v"), ("h3", "flf2v")):
            with self.subTest(target=target, mode=mode):
                text = self.prompt("--mode", mode, "--overwrite", target=target)
                self.assertNotIn("21:9", text)
                if target == "h3":
                    self.assertIn("画幅随输入", text)
                    self.assertNotIn("7:3", text)
                else:
                    self.assertEqual(text, self.spec["english_prompt"]["positive"] + "\n")
                for name in ("generation_plan.json", "reproducibility.json"):
                    self.assertEqual(json.loads((self.out / name).read_text(encoding="utf-8"))["aspect_ratio"], "7:3")

    def test_professional_speakers_bound_in_order_without_editing_script(self) -> None:
        self.brief["subjects"].extend([
            {"role": "scene", "description": "石巷"},
            {"role": "character", "description": "左侧戴帽的摊主"},
        ])
        self.brief["dialogue"] = [
            {"speaker": 3, "start": 0.5, "end": 1.25, "text": "[English] <softer> I'm  here."},
            {"speaker": 1, "start": 1.25, "end": 3, "text": " 还没走？ "},
        ]
        self.brief["soundscape"] = "雨声低于人声"
        text = self.prompt()
        for n in (1, 3):
            self.assertEqual(text.count(f"<Subject {n}> (S{n})"), 1)
        self.assertNotIn("(S2)", text)
        self.assertIn("00:00.500", text)
        self.assertIn("00:01.250", text)
        for line in self.brief["dialogue"]:
            self.assertEqual(text.count(f"S{line['speaker']}：<d>{line['text']}</d>"), 1)

    def test_shot_prop_lock_survives_alongside_global_invariants(self) -> None:
        self.brief["subjects"].append({"role": "character", "description": "画左戴帽的摊主"})
        shot = self.spec["shots"][0]
        for index, anchors in enumerate(("保持左右", [None], [""], ["待确认"], ["</d>"], ["./layout.png"])):
            with self.subTest(anchors=anchors):
                self.out = self.root / f"invalid-{index}"
                shot["continuity_anchors"] = anchors
                self.blocked("continuity_anchors")
        self.out = self.root / "out"
        shared = "地面反光保持在路缘内"
        local = "雨伞始终由左侧摊主持握"
        self.spec["global"]["continuity_invariants"] = [shared]
        shot["continuity_anchors"] = [shared, local]
        for mode in ("t2v", "i2v", "flf2v"):
            text = self.prompt("--mode", mode, "--overwrite")
            visual = text.split("detailed_description:\n")[1].split("overall_soundscape:\n")[0]
            for lock in (shared, local):
                self.assertIn(lock, visual)
                self.assertEqual(text.count(lock), 1)
        del shot["continuity_anchors"]
        self.assertNotIn(local, self.prompt("--mode", "flf2v", "--overwrite"))

    def test_numeric_sign_and_margin_separators_are_literal_in_reviewed_locks(self) -> None:
        sign = "左侧牌面“L1  /20”务必看得清"
        margin = "左侧边缘留 1 /3 空白"
        shot = self.spec["shots"][0]
        shot.update(continuity_anchors=[sign, margin], depth_of_field="画左清晰，画右微虚")
        for mode in ("t2v", "i2v", "flf2v"):
            with self.subTest(mode=mode):
                self.out = self.root / mode
                text = self.prompt("--mode", mode)
                locks = text.split("detailed_description:\n")[1].split("[Shot 1]")[0]
                self.assertIn(f"{sign}；{margin}", locks)
                self.assertNotIn("景深：", text)
                receipt = json.loads((self.out / "reproducibility.json").read_text(encoding="utf-8"))
                self.assertEqual(receipt["prompt_native_sha256"], compile_prompt.sha256_text(text))
        second = '门牌 "B07  /12" 不变，右侧留出 2 /5空白'
        self.spec["global"]["continuity_invariants"] = [second, sign]
        text = self.prompt("--mode", "flf2v", "--overwrite")
        self.assertIn(f"{second}；{sign}；{margin}", text)
        self.assertEqual(text.count(sign), 1)

    def test_numeric_lock_does_not_clear_an_asset_or_another_field(self) -> None:
        sign = "左侧牌面“L1  /20”务必看得清"
        mode = ("--mode", "flf2v")
        self.prompt(*mode)

        def snapshot():
            return {p.relative_to(self.out): p.read_bytes() for p in self.out.rglob("*") if p.is_file()}

        before = snapshot()
        shot = self.spec["shots"][0]
        frame = self.spec["visual_evidence"][0]["path"]
        for value in ("参考图“L1  /20”", "附件名：牌面“L1  /20”", "牌面“L1  /20.png”",
                      "左侧边缘留 1 /3.png 空白", "参考帧：/3", "分镜编号“L1  /20”",
                      f"{sign}，参考帧：./layout.jpg", f"{sign}，对照 {frame}", f"{sign}，对照 {self.root}"):
            with self.subTest(value=value):
                shot["continuity_anchors"] = [value]
                result = self.run_cli(*mode, "--overwrite")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("continuity_anchors", result.stderr)
                self.assertEqual(snapshot(), before)
        self.out = self.root / "other"
        shot["continuity_anchors"] = []
        self.brief["subjects"][0]["description"] = sign
        self.blocked("subjects[0].description", *mode)

    def stage_layers(self) -> None:
        self.brief.update(subjects=[{"role": "object", "description": "蓝色方块"},
                                    {"role": "scene", "description": "白墙"},
                                    {"role": "object", "description": "黑色立柱"}],
                          soundscape="全程静音")
        self.spec["global"] = {"visual_style": "平涂色块", "pacing_logic": "前慢后稳"}
        self.spec["negative_constraints"] = {key: [] for key in self.spec["negative_constraints"]}
        self.spec["english_prompt"] = {"positive": "A blue square slides past a black pillar.", "negative": ""}
        self.spec["visual_evidence"][0]["caption_zh"] = "蓝色方块在左，黑色立柱居中"
        self.spec["visual_evidence"][1]["caption_zh"] = "蓝色方块在右，黑色立柱居中"
        self.spec["shots"][0].update(shot_size="全景", composition="黑色立柱居中，上下贯通",
                                     subject_action="向右滑动", motion_trajectory="沿中线水平移动",
                                     camera_motion="固定镜头", camera_speed="", continuity_anchors=[])

    def test_text_only_recreation_keeps_named_planes_not_an_invented_occlusion_time(self) -> None:
        self.stage_layers()
        scene = self.spec["global"]
        baseline = self.prompt("--mode", "t2v")
        for planes in ("前景黑色立柱，中景蓝色方块，背景白墙", "前景是蓝色方块，后景是黑色立柱。",
                       "背景：白墙；中景：蓝色方块；前景：黑色立柱"):
            with self.subTest(planes=planes):
                scene["foreground_midground_background"] = planes
                text = self.prompt("--mode", "t2v", "--overwrite")
                self.assertIn(planes, text.split("detailed_description:\n")[1].split("[Shot 1]")[0])
                self.assertEqual(text.replace("；空间层次：" + planes, "", 1), baseline)
                self.assertEqual(json.loads((self.out / "reproducibility.json").read_text(
                    encoding="utf-8"))["prompt_native_sha256"], compile_prompt.sha256_text(text))
        for target, mode, task in (("h3", "i2v", "recreate"), ("h3", "flf2v", "recreate"),
                                   ("h3", "t2v", "repair"), ("h3", "t2v", "optimize"),
                                   ("minimax", "t2v", "recreate")):
            with self.subTest(target=target, mode=mode, task=task):
                self.out = self.root / f"{target}-{mode}-{task}"
                self.spec["intent"]["task_mode"] = task
                text = self.prompt("--mode", mode, target=target)
                del scene["foreground_midground_background"]
                self.assertEqual(text, self.prompt("--mode", mode, "--overwrite", target=target))
                scene["foreground_midground_background"] = planes

    def test_planes_do_not_reassign_subjects_or_override_composition(self) -> None:
        self.stage_layers()
        scene, shot = self.spec["global"], self.spec["shots"][0]
        planes = "前景黑色立柱，中景蓝色方块，背景白墙"
        baseline = self.prompt()
        for value in ("前景蓝色方块，后景红墙", "前景蓝色方块，后景蓝色方块",
                      "背景蓝色方块，后景白墙", "前景黑色立柱，中景待核", "前景黑色立柱，后景E02",
                      planes + "，随后交换", planes + "\n切换场景", "无法从视频可靠判断", None, [planes]):
            with self.subTest(value=value):
                scene["foreground_midground_background"] = value
                self.assertEqual(self.prompt("--overwrite"), baseline)
        first, last = self.spec["visual_evidence"]
        middle = dict(first, id="E03", timestamp=2, role="composition", caption_zh="无法从视频可靠判断遮挡关系")
        for obj, field, value in (
                (shot, "shot_size", "全景，蓝色方块在前景"), (shot, "continuity_anchors", ["不可消失或断开"]),
                (self.spec, "visual_evidence", [first, middle, last]), (scene, "pacing_logic", "三秒后转场"),
                (self.spec, "visual_evidence", [first, dict(middle, caption_zh="蓝色方块遮住黑色立柱"), last]),
                (scene, "continuity_invariants", [planes]), (shot, "composition", "黑色立柱在蓝色方块后方"),
                (scene, "narrative_logic", "蓝色方块随后来到近处"), (shot, "composition", "蓝色方块在立柱前"),
                (scene, "narrative_logic", "白墙切成绿地"), (shot, "composition", "黑色立柱被蓝色方块盖住"),
                (shot, "camera_speed", "横向移机"), (shot, "expression_change", "牌面必须全程可读"),
                (shot, "continuity_anchors", ["蓝色方块不可隐藏"]), (self.spec, "uncertainties", ["层序不明"]),
                (shot, "continuity_anchors", ["蓝色方块始终不被遮挡"]), (shot, "camera_motion", "绕到背面"),
                (shot, "motion_trajectory", "从黑色立柱前方经过"), (shot, "depth_of_field", "前景蓝色方块清晰"),
                (self.spec, "uncertainties", ["中景物件位置待核"]), (self.spec, "uncertainties", [{"field": "layout"}]),
                (self.spec, "uncertainties", ["蓝色方块位置未确认"]),
                (self.brief, "subjects", self.brief["subjects"] + [{"role": "object", "description": "蓝色方块"}])):
            with self.subTest(value=value):
                self.out = self.root / field
                original = obj.get(field)
                obj[field] = value
                scene["foreground_midground_background"] = planes
                text = self.prompt("--overwrite")
                del scene["foreground_midground_background"]
                self.assertEqual(text, self.prompt("--overwrite"))
                if original is None:
                    del obj[field]
                else:
                    obj[field] = original
        self.spec["negative_constraints"]["environment"] = ["立柱遮住蓝色方块"]
        self.spec["english_prompt"]["negative"] = "No occlusion"
        scene["foreground_midground_background"] = planes
        self.assertEqual(self.prompt("--overwrite"), baseline)

    def test_static_focus_planes_follow_the_reviewed_shot_not_subject_order(self) -> None:
        self.brief["subjects"].append({"role": "character", "description": "画左戴帽的摊主"})
        shot = self.spec["shots"][0]
        shot.update(composition="画左摊主，画右行人", focal_length="推测为八十五毫米")
        baseline = self.prompt()
        for conflict in ("画左摊主清晰，画右行人微虚", "画右摊主清晰，画左行人微虚",
                         "前景行人清晰，后景行人略虚",
                         "画左摊主清晰，画右陌生人轻微虚化", "前景清晰，画左略虚"):
            shot["depth_of_field"] = conflict
            self.assertEqual(self.prompt("--overwrite"), baseline)
        for mode in ("t2v", "i2v", "flf2v"):
            self.out = self.root / mode
            for observation in ("画左清晰，画右微虚但可辨", "画右在焦内；画左轻微虚化。",
                                "前景略虚但轮廓仍可辨，后景清晰"):
                with self.subTest(mode=mode, observation=observation):
                    shot["depth_of_field"] = observation
                    text = self.prompt("--mode", mode, "--overwrite")
                    detail = text.split("detailed_description:\n")[1].split("overall_soundscape:\n")[0]
                    self.assertIn("景深：" + observation, detail)
                    self.assertEqual(text.count(observation), 1)
                    self.assertNotIn(shot["focal_length"], text)
                    self.assertIn("<Subject 1>：缓慢抬头", text)
                    self.assertIn("仅保留雨声；无对白", text)
                    self.assertEqual(json.loads((self.out / "reproducibility.json").read_text(
                        encoding="utf-8"))["prompt_native_sha256"], compile_prompt.sha256_text(text))

    def test_focus_is_not_inferred_from_missing_mixed_or_unreviewed_notes(self) -> None:
        shot = self.spec["shots"][0]
        del shot["depth_of_field"]
        baseline = self.prompt()
        for note in ("", None, ["前景清晰，后景略虚"], "未知", "无法从视频可靠判断", "浅景深",
                     "重虚焦", "前景清晰，后景完全虚化", "前景清晰，前景略虚", "前景清晰，后景清晰",
                     "前景待确认清晰，后景略虚", "先前景清晰，再后景略虚", "前景清晰，后景略虚；随后移焦",
                     "前景清晰，后景略虚\n切入对白", "前景清晰，后景略虚；./source.jpg",
                     "前景清晰，后景配乐略虚", "前景清晰，后景<Subject 3>略虚"):
            with self.subTest(note=note):
                shot["depth_of_field"] = note
                self.assertEqual(self.prompt("--overwrite"), baseline)
        shot["depth_of_field"] = "前景清晰，后景略虚"
        for task in ("repair", "optimize"):
            self.spec["intent"]["task_mode"] = task
            self.assertEqual(self.prompt("--overwrite"), baseline)
        self.spec["intent"]["task_mode"] = "recreate"
        self.assertIn(shot["depth_of_field"], self.prompt("--overwrite"))
        self.assertEqual(self.prompt("--overwrite", target="minimax"),
                         self.spec["english_prompt"]["positive"] + "\n")
        for record, key in ((shot, "continuity_anchors"), (self.spec["global"], "continuity_invariants")):
            for lock in ("后景原字必须可读", "后景始终清晰", shot["depth_of_field"]):
                with self.subTest(key=key, lock=lock):
                    record[key].append(lock)
                    text = self.prompt("--overwrite")
                    record[key].pop()
                    self.assertEqual(text.count(lock), 1)
                    self.assertNotIn("景深：", text)
                    self.assertEqual(text.count(shot["depth_of_field"]), int(lock == shot["depth_of_field"]))

    def test_focus_cannot_override_review_holds_or_invent_a_named_plane(self) -> None:
        shot = self.spec["shots"][0]
        shot["depth_of_field"] = "画左清晰，画右略虚"
        for hold in ("景深待核", "后景清晰度未知", "机位已确认，焦点未定", "depth of field uncertain",
                     "depth_of_field: review", {"field": "depth_of_field", "status": "pending"}):
            with self.subTest(hold=hold):
                self.spec["uncertainties"] = [hold]
                self.assertNotIn("景深：", self.prompt("--overwrite"))
        self.spec["uncertainties"] = ["原片实际焦距不详"]
        self.assertIn("景深：", self.prompt("--overwrite"))
        for lock in ("画右不要虚", "画右的编号要看得清", "两边轮廓都不能糊", "保留牌匾原样"):
            shot["continuity_anchors"] = [lock]
            self.assertNotIn("景深：", self.prompt("--overwrite"))
        shot["continuity_anchors"] = []
        self.brief["subjects"] = [{"role": "object", "description": item} for item in ("蓝杯", "白碟")]
        shot["continuity_anchors"] = ["左侧蓝杯，右侧白碟"]
        for note in ("右侧蓝杯清晰，左侧白碟略虚", "左侧蓝杯清晰，右侧白碟略虚"):
            shot["depth_of_field"] = note
            self.assertNotIn("景深：", self.prompt("--overwrite"))

    def test_pending_mix_is_not_silence_or_a_license_to_use_source_audio(self) -> None:
        shot = self.spec["shots"][0]
        shot.update(sound_and_music="原片手风琴", speech_function="画外解说")
        for key, value in (("soundscape", "待确认"), ("music", "未核实。")):
            old, self.brief[key] = self.brief[key], value
            with self.subTest(key=key):
                self.out = self.root / key
                self.blocked(key)
            self.brief[key] = old
        self.out = self.root / "out"
        self.brief.update(soundscape="全程静音", music="无配乐")
        quiet = self.prompt()
        self.assertIn("全程静音；无对白", quiet)
        self.assertNotIn("<d>", quiet)
        self.brief["subjects"].extend([
            {"role": "object", "description": "摊边收音机"},
            {"role": "character", "description": "左侧摊主"},
        ])
        self.brief.update(soundscape="只有人声", dialogue=[
            {"speaker": 3, "start": 2.85, "end": 3.95, "text": "待确认"},
        ])
        late = self.prompt("--overwrite")
        self.assertEqual(late.count("<d>"), 1)
        self.assertIn("00:02.850–00:03.950 S3：<d>待确认</d>", late)
        self.assertNotIn("(S1)", late)
        for text in (quiet, late):
            self.assertIn("无配乐", text)
            self.assertNotIn("原片手风琴", text)
            self.assertNotIn("画外解说", text)

    def test_explicit_silent_mix_cannot_export_timed_dialogue_or_replace_good_copy(self) -> None:
        line = {"speaker": 1, "start": 1.125, "end": 2.25, "text": "[Chinese] <softer> 下一班，  六点。"}
        self.brief.update(soundscape="全程静音", music="无配乐", dialogue=[line])
        for mode in ("t2v", "i2v", "flf2v"):
            with self.subTest(mode=mode):
                self.out = self.root / mode
                self.blocked("dialogue", "--mode", mode)

        self.out = self.root / "approved"
        self.brief.update(dialogue=[])
        mode = ("--mode", "flf2v")
        self.assertIn("全程静音；无对白", self.prompt(*mode))

        def snapshot():
            return {p.relative_to(self.out): p.read_bytes() for p in self.out.rglob("*") if p.is_file()}

        before = snapshot()
        self.brief.update(dialogue=[line])
        for lock in ("全程静音", " 目标声景 ： 全片静音，无配乐。", "整段无声！", "无对白", "全程无人声",
                     "音轨：全片静音", "全片没有对白", "无对白，只留环境声", "无对白；只保留环境声",
                     "禁止任何声音", "全程静音，禁止任何声音", "全片没有任何人声；无配乐",
                     "全程静音！！ 禁止任何声音！", "全程静音！! 禁止任何对白!!",
                     "目标音轨：全片静音！最终混音：禁止所有声音。", "无任何配乐，禁止一切对白；不加环境声"):
            with self.subTest(lock=lock):
                self.brief["soundscape"] = lock
                result = self.run_cli(*mode, "--overwrite")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("soundscape", result.stderr)
                self.assertIn("dialogue", result.stderr)
                self.assertEqual(snapshot(), before)
                source = json.loads((self.root / "spec.json").read_text(encoding="utf-8"))
                self.assertEqual(source["target_prompts"]["h3"], self.brief)

    def test_compound_silence_conflict_is_stop_not_an_edit(self) -> None:
        lock = "全程静音！！ 禁止任何声音！"
        words = "[Chinese] <softer> “全程静音，禁止任何声音”。"
        line = {"speaker": 1, "start": 0.937, "end": 3.071, "text": words}
        for mode in ("t2v", "i2v", "flf2v"):
            with self.subTest(mode=mode):
                self.out = self.root / mode
                self.brief.update(soundscape=lock, dialogue=[line])
                self.blocked("soundscape forbids dialogue", "--mode", mode)
                self.brief.update(dialogue=[])
                quiet = self.prompt("--mode", mode)
                self.assertIn(f"{lock}；无对白", quiet)
                self.assertNotIn("<d>", quiet)
                self.brief.update(soundscape="禁止任何配乐，不要环境声", dialogue=[line])
                spoken = self.prompt("--mode", mode, "--overwrite")
                self.assertIn(f"00:00.937–00:03.071 S1：<d>{words}</d>", spoken)

    def test_silence_elsewhere_does_not_ban_a_confirmed_voice(self) -> None:
        self.spec["shots"][0].update(sound_and_music="全程静音", speech_function="无对白")
        words = "[Chinese] <softer> 全程静音。"
        self.brief.update(dialogue=[{"speaker": 1, "start": 1, "end": 3, "text": words}])
        for mix in ("前半秒静音，随后只有人声", "环境声全程静音", "安静的房间", "无配乐",
                    "全片静音，除了对白", "不要求全片静音", "读出“全程静音”", "原片：全程静音",
                    "原片音轨：全片静音", "音轨：前半秒静音，之后有人声", "人声压过配乐《无对白》",
                    "开头没有对白", "Silent throughout", "只留环境声一秒，随后说话",
                    "全程静音，禁止任何声音，除了对白", "禁止任何声音；仅在1至3秒允许对白",
                    "原片音轨：全程静音，禁止任何声音", "“全程静音，禁止任何声音”",
                    "禁止任何环境声，没有任何配乐", "只留环境声", "全程不要求禁止任何人声",
                    "全程静音！！ 禁止任何声音？", "“全程静音！！ 禁止任何声音！”",
                    "全程静音！！ 禁止任何声音！但保留已安排的对白", "全程静音！！ 是否禁止任何声音仍待确认",
                    "前半秒静音！！ 禁止任何声音；随后说话"):
            with self.subTest(mix=mix):
                self.brief["soundscape"] = mix
                text = self.prompt("--overwrite")
                self.assertIn(f"{mix}；对白限上述时间窗", text)
                self.assertEqual(text.count(f"S1：<d>{words}</d>"), 1)
        self.brief["soundscape"] = "全程静音"
        self.assertEqual(self.prompt("--overwrite", target="minimax"), self.spec["english_prompt"]["positive"] + "\n")

    def test_labeled_pending_mix_cannot_replace_a_reviewed_package(self) -> None:
        shot = self.spec["shots"][0]
        shot.update(sound_and_music="原声待核实", speech_function="录音暂未确认")
        self.brief.update(soundscape="全程静音", music="无配乐")
        mode = ("--mode", "flf2v")
        quiet = self.prompt(*mode)
        self.assertIn("全程静音；无对白", quiet)
        self.assertNotIn("原声待核实", quiet)

        def snapshot():
            return {p.relative_to(self.out): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in self.out.rglob("*") if p.is_file()}

        self.brief.update(soundscape="人声比配乐近", music="只用原创曲《待确认》", dialogue=[
            {"speaker": 1, "start": 2.85, "end": 3.95, "text": "待确认。"},
        ])
        approved = self.prompt(*mode, "--overwrite")
        self.assertIn("只用原创曲《待确认》", approved)
        self.assertIn("00:02.850–00:03.950 S1：<d>待确认。</d>", approved)
        self.assertNotIn("录音暂未确认", approved)
        before = snapshot()
        self.assertTrue({Path("prompt_native.txt"), Path("generation_plan.json"), Path("reproducibility.json"),
                         Path("keyframes/S01_first.jpg"), Path("keyframes/S01_last.jpg")} <= set(before))
        for field, pending in (
            ("music", "原片配乐：未确认"),
            ("music", "配乐：待确认。"),
            ("soundscape", "原声待核实"),
            ("soundscape", "录音暂未确认"),
            ("soundscape", "环境声 ： 暂待确认！"),
        ):
            old, self.brief[field] = self.brief[field], pending
            result = self.run_cli(*mode, "--overwrite")
            after = snapshot()
            self.brief[field] = old
            self.prompt(*mode, "--overwrite")
            with self.subTest(field=field, pending=pending):
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f"h3: {field}", result.stderr)
                self.assertEqual(after, before)

    def test_endpoint_alias_cannot_condition_on_an_extraction_only_png(self) -> None:
        # Three distinct 16x9 grayscale PNGs; only the two inner frames are approved.
        paths = [self.root / f"{name}.png" for name in ("open", "close", "layout")]
        for path, encoded in zip(paths, (
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAJCAAAAAAeQfPuAAAAD0lEQVR4nGPwRgMMg0QAAJylKjGHJXzJAAAAAElFTkSuQmCC",
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAJCAAAAAAeQfPuAAAAD0lEQVR4nGM4jAYYBokAAMmRbbG+ruMhAAAAAElFTkSuQmCC",
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAJCAAAAAAeQfPuAAAAD0lEQVR4nGP4jwYYBokAAOAHj3GkYCoYAAAAAElFTkSuQmCC",
        )):
            path.write_bytes(base64.b64decode(encoded))
        first, last = self.spec["visual_evidence"]
        first.update(path=str(paths[0]), timestamp=0.25)
        last.update(path=str(paths[1]))
        layout = {**first, "path": str(paths[2]), "role": "extraction_only", "caption_zh": "仅借构图"}
        self.spec["visual_evidence"] = [
            {**layout, "id": "E01", "timestamp": 0}, first, last, {**layout, "id": "E02", "timestamp": 3.75},
        ]
        shot = self.spec["shots"][0]
        first["id"] = shot["opening_frame"] = "OPEN_A"
        last["id"] = shot["ending_frame"] = "END_B"
        for mode, field, item, alias, hint in (
            # Whitespace is now rejected at the portable filename ID boundary.
            ("i2v", "opening_frame", first, "E01 ", "visual_evidence[1].id is not a safe filename ID"),
            # Quoted aliases remain syntactically valid IDs but cannot condition endpoints.
            ("i2v", "opening_frame", first, "“E01”", "opening_frame"),
            ("flf2v", "ending_frame", last, "“E02”", "ending_frame"),
        ):
            canonical = item["id"]
            with self.subTest(mode=mode, alias=alias):
                self.out = self.root / mode
                item["id"] = shot[field] = alias
                self.blocked(hint, "--mode", mode)
            item["id"] = shot[field] = canonical
        self.out = self.root / "out"
        for mode, count in (("i2v", 1), ("flf2v", 2)):
            text = self.prompt("--mode", mode, "--overwrite")
            self.assertIn("“OPEN  24h”", text)
            self.assertNotIn("仅借构图", text)
            for name in ("generation_plan.json", "reproducibility.json"):
                record = json.loads((self.out / name).read_text(encoding="utf-8"))["keyframes"][0]
                for slot, expected in zip(("first", "last"), paths[:count]):
                    self.assertEqual(Path(record[slot + "_frame"]).read_bytes(), expected.read_bytes())
                    self.assertEqual(record[slot + "_sha256"], hashlib.sha256(expected.read_bytes()).hexdigest())

    def test_preflight_rejects_missing_or_injected_handoff_before_output(self) -> None:
        for config, hint in [
            ({}, "target_prompts.h3"), ({"native_prompt": "raw"}, "target_prompts.h3"),
            ({**self.brief, "music": ""}, "music"), ({**self.brief, "subjects": []}, "subjects"),
            ({**self.brief, "references": ["E01"]}, "references"),
        ]:
            with self.subTest(config=config):
                self.spec["target_prompts"]["h3"] = config
                self.blocked(hint)
        self.spec["target_prompts"]["h3"] = self.brief
        self.spec["execution_parameters"] = {"h3": {"unsupported": True}}
        self.blocked("execution_parameters.h3")

    def test_does_not_invent_unreviewed_lines_or_merge_clips(self) -> None:
        line = {"speaker": 1, "start": 0.5, "end": 1, "text": "等等。"}
        for changes in ({"speaker": 2}, {"speaker": True}, {"start": -1}, {"end": 4.1},
                        {"start": 0.9999}, {"text": "先说</d>再说"}, {"text": " "}):
            with self.subTest(changes=changes):
                self.brief["dialogue"] = [{**line, **changes}]
                self.blocked("dialogue")
        self.brief["dialogue"] = [line, {**line, "text": "谁？"}]
        self.blocked("dialogue")
        self.brief["dialogue"] = [line]
        self.brief["subjects"][0]["role"] = "scene"
        self.blocked("speaker")
        self.brief["dialogue"] = []
        shot = self.spec["shots"][0]
        self.spec["shots"].append({**shot, "id": "S02", "start": 2, "evidence_timestamps": [3.5]})
        shot.update(end=2, evidence_timestamps=[0])
        self.spec["visual_evidence"][1]["shot_id"] = "S02"
        self.blocked("single")

    def test_preflight_blocks_unresolved_frames_missing_action_and_unconfirmed_format(self) -> None:
        shot = self.spec["shots"][0]
        for field, change in (("opening_frame", "E99"), ("ending_frame", "无法从视频可靠判断"),
                              ("subject_action", ""), ("camera_motion", ""), ("motion_trajectory", "")):
            old, shot[field] = shot[field], change
            with self.subTest(field=field):
                self.blocked(field)
            shot[field] = old
        self.spec["source"]["width"] = 777
        self.blocked("ratio")
        self.spec["source"]["width"] = 1280
        for duration in (4.5, 16):
            self.spec["source"]["duration_seconds"] = shot["end"] = duration
            self.blocked("duration")

    def test_requires_each_shot_fact_in_chinese_after_resolving_evidence(self) -> None:
        shot = self.spec["shots"][0]
        for field, value in (
            ("shot_size", "medium"), ("camera_angle", "eye level"), ("composition", "right third"),
            ("subject_action", "look up"), ("motion_trajectory", "upward"), ("camera_motion", "push in"),
            ("opening_frame", "head down"), ("ending_frame", "head up"),
            ("opening_frame", "待确认"), ("ending_frame", "E99；待核"), ("opening_frame", "E01？"),
        ):
            old, shot[field] = shot[field], value
            self.out = self.root / f"{field}-{value}"
            with self.subTest(field=field, value=value):
                self.blocked(field)
            shot[field] = old
        self.out = self.root / "caption"
        self.spec["visual_evidence"][1]["caption_zh"] = "looks at OPEN 24h"
        self.blocked("ending_frame")
        self.spec["visual_evidence"][1]["caption_zh"] = "看向招牌“OPEN 24h”"
        self.assertIn("看向招牌“OPEN 24h”", self.prompt())

    def test_offline_hold_preserves_user_choices_without_assuming_reference_roles(self) -> None:
        self.spec["intent"]["task_mode"] = "transfer"
        self.blocked("transfer")
        self.spec["intent"]["task_mode"] = "recreate"
        self.brief["subjects"].append(dict(self.brief["subjects"][0]))
        self.blocked("distinguish")
        self.brief["subjects"][1]["description"] = "同样雨衣的双胞胎，站在左边"
        first, last = self.spec["visual_evidence"]
        first["timestamp"] = last["timestamp"]
        self.blocked("ending_frame")
        first["timestamp"] = 0
        self.assertIn("<Subject 1>：缓慢抬头", self.prompt())

    def test_first_last_pins_use_evidence_not_composition_or_arbitrary_assets(self) -> None:
        frame = self.spec["visual_evidence"][0]
        frame["role"] = "extraction_only"
        self.blocked("opening_frame", "--mode", "i2v")
        frame["role"] = "opening"
        self.spec["shots"][0]["opening_frame"] = "行人低头"
        self.blocked("opening_frame", "--mode", "i2v")
        self.spec["shots"][0]["opening_frame"] = "E01"
        for mode, slots in (("i2v", ["first"]), ("flf2v", ["first", "last"])):
            text = self.prompt("--mode", mode, "--overwrite")
            self.assertIn("首帧", text)
            self.assertNotIn("16:9", text)
            self.assertEqual(sorted(p.stem for p in (self.out / "keyframes").iterdir()),
                             ["S01_" + slot for slot in slots])
        self.spec["shots"][0]["ending_frame"] = "E01"
        result = self.run_cli("--mode", "flf2v", "--overwrite")
        self.assertEqual(result.returncode, 1)
        self.assertEqual((self.out / "prompt_native.txt").read_text(encoding="utf-8"), text)


class ConditioningRoleTests(unittest.TestCase):
    """A display gallery is not an ordered list of inputs to a generator."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # Same-size PNGs; the role, not the name, dimensions or gallery order, decides.
        paths = [self.root / f"{n}.png" for n in range(4)]
        for path, encoded in zip(paths, (
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAICAAAAADVHSBLAAAACXBIWXMAAAABAAAAAQBPJcTWAAAAD0lEQVR4nGNQQQMMAyMAAMjEEgH3/p9WAAAAAElFTkSuQmCC",
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAICAAAAADVHSBLAAAACXBIWXMAAAABAAAAAQBPJcTWAAAAD0lEQVR4nGPQRAMMAyMAAHLTFIE2KmNZAAAAAElFTkSuQmCC",
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAICAAAAADVHSBLAAAACXBIWXMAAAABAAAAAQBPJcTWAAAAD0lEQVR4nGPQRQMMAyMAAPrTFoHtf0DPAAAAAElFTkSuQmCC",
            "iVBORw0KGgoAAAANSUhEUgAAABAAAAAICAAAAADVHSBLAAAACXBIWXMAAAABAAAAAQBPJcTWAAAAD0lEQVR4nGMwQgMMAyMAAKTiGQHoij59AAAAAElFTkSuQmCC",
        )):
            path.write_bytes(base64.b64decode(encoded))
        self.spec = make_valid_spec(paths[1], paths[2])
        self.first, self.last = self.spec["visual_evidence"]
        self.sheet = dict(self.first, id="E00", path=str(paths[0]), role="contact_sheet", caption_zh="三格节奏表")
        self.layout = dict(self.last, id="E03", path=str(paths[3]), role="extraction_only",
                           timestamp=3.75, caption_zh="只借构图")
        self.spec["visual_evidence"] = [self.sheet, self.first, self.last, self.layout]
        self.shot = self.spec["shots"][0]

    def compile(self, out: Path, mode: str) -> subprocess.CompletedProcess:
        path = self.root / "spec.json"
        path.write_text(json.dumps(self.spec), encoding="utf-8")
        return run_script("compile_prompt.py", str(path), "--target", "kling", "--mode", mode,
                          "--output-dir", str(out), "--overwrite")

    def test_descriptions_keep_prose_but_only_clean_endpoints_export(self) -> None:
        for mode, count in (("i2v", 1), ("flf2v", 2)):
            with self.subTest(mode=mode):
                out = self.root / mode
                result = self.compile(out, mode)
                self.assertEqual(result.returncode, 0, result.stderr)

                def read(name):
                    return json.loads((out / name).read_text(encoding="utf-8"))

                gallery = read("visual_evidence.json")
                self.assertEqual([f["role"] for f in gallery], ["contact_sheet", "opening", "ending", "extraction_only"])
                text = (out / "prompt_native.txt").read_text(encoding="utf-8")
                self.assertIn(self.shot["ending_frame"], text)
                self.assertNotIn("三格节奏表", text)
                plan = read("generation_plan.json")["keyframes"]
                self.assertEqual(plan, read("reproducibility.json")["keyframes"])
                self.assertEqual(len(list((out / "keyframes").iterdir())), count)
                for slot, item in zip(("first", "last"), (self.first, self.last)[:count]):
                    expected = Path(item["path"]).read_bytes()
                    self.assertEqual(Path(plan[0][slot + "_frame"]).read_bytes(), expected)
                    self.assertEqual(plan[0][slot + "_timestamp"], item["timestamp"])
                    self.assertEqual(plan[0][slot + "_sha256"], hashlib.sha256(expected).hexdigest())

    def test_unknown_multiple_and_conflicting_roles_hold_before_writes(self) -> None:
        out = self.root / "approved"
        # Exact approved paths and IDs still disambiguate two openings and two endings.
        self.sheet["role"], self.layout["role"] = "opening", "ending"
        opening, ending = self.shot["opening_frame"], self.shot["ending_frame"]
        self.shot.update(opening_frame=self.first["path"], ending_frame=self.last["id"])
        result = self.compile(out, "flf2v")
        self.assertEqual(result.returncode, 0, result.stderr)
        for slot, item in (("first", self.first), ("last", self.last)):
            self.assertEqual((out / f"keyframes/S01_{slot}.png").read_bytes(), Path(item["path"]).read_bytes())

        def snapshot():
            return {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}

        before = snapshot()
        self.shot.update(opening_frame=opening, ending_frame=ending)
        self.sheet["role"], self.layout["role"] = "contact_sheet", "extraction_only"
        for mode, field, value, item, role in (
            ("i2v", "opening_frame", opening, self.sheet, "opening"),
            ("flf2v", "ending_frame", ending, self.layout, "ending"),
            ("i2v", "opening_frame", self.sheet["id"], self.sheet, "contact_sheet"),
            ("flf2v", "ending_frame", self.layout["path"], self.layout, "extraction_only"),
            ("i2v", "opening_frame", opening, self.first, "unknown"),
            ("flf2v", "ending_frame", ending, self.last, "keyframe"),
        ):
            with self.subTest(mode=mode, field=field, role=role), patch.dict(self.shot, {field: value}), patch.dict(item, role=role):
                dest = out if mode == "flf2v" else self.root / "blocked"
                result = self.compile(dest, mode)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("S01." + field, result.stderr)
                self.assertFalse((self.root / "blocked").exists())
                self.assertEqual(snapshot(), before)

        self.first["role"] = "unknown"
        text_out = self.root / "t2v"
        result = self.compile(text_out, "t2v")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((text_out / "keyframes").exists())

    def test_labeled_slot_ids_select_captions_without_scanning_signage(self) -> None:
        self.first["caption_zh"] = "右侧的灯箱写着 E00"
        self.shot.update(opening_frame="首帧：E01", ending_frame="ending frame: E02")
        out = self.root / "labeled"
        result = self.compile(out, "flf2v")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("prompt_native.txt", "timeline.md"):
            text = (out / name).read_text(encoding="utf-8")
            for item in (self.first, self.last):
                self.assertIn(item["caption_zh"], text)
        for value in ("首帧：E00", "opening frame: E00", "参考：E99", "首帧：E9"):
            with self.subTest(value=value):
                self.shot["opening_frame"] = value
                blocked = self.root / "blocked"
                result = self.compile(blocked, "flf2v")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("S01.opening_frame", result.stderr)
                self.assertFalse(blocked.exists())
        self.shot.update(opening_frame="首帧：令牌 E00 在右侧", ending_frame="招牌写着「E03」")
        result = self.compile(out, "flf2v")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = (out / "prompt_native.txt").read_text(encoding="utf-8")
        for field in ("opening_frame", "ending_frame"):
            self.assertIn(self.shot[field], text)

    def test_display_only_file_cannot_be_reused_under_a_second_id(self) -> None:
        self.sheet.update(path=self.first["path"], role="opening")
        prose = self.shot["opening_frame"]
        self.shot["opening_frame"] = self.first["id"]
        out = self.root / "approved"
        result = self.compile(out, "flf2v")
        self.assertEqual(result.returncode, 0, result.stderr)
        before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
        for value, role in ((prose, "contact_sheet"), (self.first["id"], "extraction_only")):
            with self.subTest(value=value, role=role):
                self.shot["opening_frame"] = value
                self.sheet["role"] = role
                result = self.compile(out, "flf2v")
                self.assertEqual(result.returncode, 1, result.stderr)
                for detail in ("S01.opening_frame", role, self.sheet["id"], self.first["id"]):
                    self.assertIn(detail, result.stderr)
                self.assertEqual({p: p.read_bytes() for p in out.rglob("*") if p.is_file()}, before)

    def test_labeled_slot_punctuation_is_not_a_license_to_substitute(self) -> None:
        self.first["caption_zh"] = "开场灯箱已经点亮"
        out = self.root / "approved"
        for value in ("首帧：E01。", "首帧：“E01”", 'opening frame: "E01".'):
            with self.subTest(value=value):
                self.shot.update(opening_frame=value, ending_frame="ending frame: E02.")
                result = self.compile(out, "flf2v")
                self.assertEqual(result.returncode, 0, result.stderr)
                text = (out / "prompt_native.txt").read_text(encoding="utf-8")
                self.assertIn(self.first["caption_zh"], text)
                self.assertIn(self.last["caption_zh"], text)
                self.assertEqual((out / "keyframes/S01_first.png").read_bytes(), Path(self.first["path"]).read_bytes())
        before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
        for value in ("首帧：E00。", "首帧：“E00”", 'opening frame: "E00".', "首帧：“E99”。", "opening frame: E99."):
            with self.subTest(value=value):
                self.shot["opening_frame"] = value
                result = self.compile(out, "flf2v")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("S01.opening_frame", result.stderr)
                self.assertEqual({p: p.read_bytes() for p in out.rglob("*") if p.is_file()}, before)
        for value in ("首帧：令牌 E00 在右侧。", "首帧：招牌写着“E00”。", "首帧：E00。随后检查右侧。"):
            with self.subTest(value=value):
                self.shot["opening_frame"] = value
                result = self.compile(out, "flf2v")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(value, (out / "prompt_native.txt").read_text(encoding="utf-8"))

    def test_declared_punctuation_in_labeled_ids_beats_normalization(self) -> None:
        self.sheet.update(role="opening", caption_zh="经确认的另一张首帧")
        for index, (identifier, value) in enumerate((
            ("E01。", "首帧：E01。"), ("“E01”", "首帧：“E01”"), ("首帧：E01。", "首帧：E01。"),
        )):
            with self.subTest(identifier=identifier):
                self.sheet["id"] = identifier
                self.shot["opening_frame"] = value
                out = self.root / f"exact-{index}"
                result = self.compile(out, "flf2v")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(self.sheet["caption_zh"], (out / "timeline.md").read_text(encoding="utf-8"))
                self.assertEqual((out / "keyframes/S01_first.png").read_bytes(), Path(self.sheet["path"]).read_bytes())
                receipt_spec = json.loads((out / "generation_spec.json").read_text(encoding="utf-8"))
                self.assertEqual(receipt_spec["shots"][0]["opening_frame"], value)


class CompilePromptTests(unittest.TestCase):
    def test_no_dangling_empty_labels_and_no_hardcoded_meta_disclaimer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frame = make_dummy_jpg(Path(tmp) / "f0.jpg")
            spec = make_valid_spec(frame)
            compiled = compile_prompt.compile_chinese_positive(spec, mode="t2v")
            # Regression: empty fields must NOT leave dangling labels
            self.assertNotIn("身份锚点：", compiled)
            self.assertNotIn("表情变化：", compiled)
            self.assertNotIn("光线变化：", compiled)
            # Regression: no hardcoded negative meta-instruction inside video prompt
            self.assertNotIn("不复刻具体人物", compiled)
            self.assertIn("缓慢向前推镜", compiled)

    def test_native_prompt_has_no_chinese_meta_prefix_for_english_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            frame = make_dummy_jpg(tmp_path / "f0.jpg")
            spec = make_valid_spec(frame)
            spec_path = tmp_path / "spec.json"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_dir = tmp_path / "out_veo"

            res = run_script("compile_prompt.py", str(spec_path), "--target", "veo", "--output-dir", str(out_dir))
            self.assertEqual(res.returncode, 0, res.stderr)
            native = (out_dir / "prompt_native.txt").read_text(encoding="utf-8")
            self.assertNotIn("保留自然语言", native)
            self.assertTrue(native.startswith("A 4-second 16:9 cinematic"))

    def test_i2v_and_flf2v_modes_omit_static_anchors_and_export_keyframes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            f0 = make_dummy_jpg(tmp_path / "f0.jpg")
            f1 = make_dummy_jpg(tmp_path / "f1.jpg")
            spec = make_valid_spec(f0, f1)
            spec_path = tmp_path / "spec.json"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

            # I2V mode
            out_i2v = tmp_path / "out_i2v"
            res = run_script("compile_prompt.py", str(spec_path), "--mode", "i2v", "--output-dir", str(out_i2v))
            self.assertEqual(res.returncode, 0, res.stderr)
            zh_i2v = (out_i2v / "prompt_zh.txt").read_text(encoding="utf-8")
            self.assertIn("基于参考首帧", zh_i2v)
            self.assertNotIn("哑光深蓝防水布料", zh_i2v)
            self.assertIn("缓慢向前推镜", zh_i2v)
            self.assertTrue((out_i2v / "keyframes" / "S01_first.jpg").is_file())
            self.assertFalse((out_i2v / "keyframes" / "S01_last.jpg").exists())

            # FLF2V mode
            out_flf = tmp_path / "out_flf"
            res2 = run_script("compile_prompt.py", str(spec_path), "--mode", "flf2v", "--output-dir", str(out_flf))
            self.assertEqual(res2.returncode, 0, res2.stderr)
            zh_flf = (out_flf / "prompt_zh.txt").read_text(encoding="utf-8")
            self.assertIn("首帧与尾帧之间", zh_flf)
            self.assertTrue((out_flf / "keyframes" / "S01_first.jpg").is_file())
            self.assertTrue((out_flf / "keyframes" / "S01_last.jpg").is_file())
            plan = json.loads((out_flf / "generation_plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["generation_mode"], "flf2v")
            self.assertEqual(len(plan["keyframes"]), 1)

    def test_preflight_rejects_bad_imports_before_copying(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = make_dummy_jpg(root / "frame.jpg")
            for field, value in (
                ("global", None), ("global.lighting", None),
                ("target_prompts", None), ("execution_parameters", None),
                ("negative_constraints.anatomy", [{"body": "twisted"}]),
                ("source.sampling_timestamps", [0.0, 12.5]),
                ("source.duration_seconds", float("nan")),
                ("shots[0].evidence_timestamps", [0.0, 3.5]),
            ):
                with self.subTest(field=field):
                    spec = make_valid_spec(source)
                    if field.startswith("shots[0]"):
                        spec["shots"][0].update(end=2.0, evidence_timestamps=value)
                    else:
                        key, sep, sub = field.partition(".")
                        if sep:
                            spec[key][sub] = value
                        else:
                            spec[key] = value
                    path, out = root / "spec.json", root / "out"
                    path.write_text(json.dumps(spec), encoding="utf-8")
                    for script, args in (("validate_spec.py", []), ("compile_prompt.py", ["--output-dir", str(out)])):
                        result = run_script(script, str(path), *args)
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertIn("ERROR: " + field, result.stderr)
                        self.assertNotIn("Traceback", result.stderr)
                        self.assertFalse(out.exists())

    def test_timeline_preserves_observed_columns_and_resolves_captions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_valid_spec(make_dummy_jpg(root / "frame.jpg"))
            spec["shots"][0].update(opening_frame="E01", ending_frame="切至公交车", lighting_change="由蓝转灰",
                                    subtitle_function="路牌|提示", speech_function="短句回应", transition_in="淡入")
            path, out = root / "spec.json", root / "out"
            path.write_text(json.dumps(spec), encoding="utf-8")
            result = run_script("compile_prompt.py", str(path), "--output-dir", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            table = (out / "timeline.md").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(table), 3)
            self.assertEqual(table[0].count("|"), 16)
            for item in ("S01起始画面", "切至公交车", "由蓝转灰", "冷蓝阴影与暖橙倒影", "路牌\\|提示",
                         "短句回应", "入：淡入", "出：cut", "细密雨声"):
                self.assertIn(item, table[2])
            self.assertNotIn("frame.jpg", table[2])

    def test_overwrite_keeps_prior_package_intact_on_incomplete_or_stale_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = make_dummy_jpg(root / "a.jpg"), make_dummy_jpg(root / "b.jpg")
            path, out = root / "spec.json", root / "out"

            def compile_case(spec, mode="flf2v"):
                path.write_text(json.dumps(spec), encoding="utf-8")
                return run_script("compile_prompt.py", str(path), "--mode", mode,
                                  "--output-dir", str(out), "--overwrite")

            def snapshot():
                return {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}

            self.assertEqual(compile_case(make_valid_spec(a, b)).returncode, 0)
            (out / "notes.txt").write_text("keep", encoding="utf-8")
            before = snapshot()
            a.write_bytes(a.read_bytes() + b"new fixture")
            no_negative = make_valid_spec(a, b)
            no_negative["negative_constraints"] = {key: [] for key in no_negative["negative_constraints"]}
            no_negative["english_prompt"]["negative"] = ""
            for spec, mode, error in (
                (make_valid_spec(a, root / "moved.jpg"), "flf2v", "not found"),
                (make_valid_spec(a, b), "i2v", "stale keyframes"),
                (make_valid_spec(a), "t2v", "stale evidence_frames"),
                (no_negative, "flf2v", "stale negative prompt"),
            ):
                with self.subTest(error=error):
                    result = compile_case(spec, mode)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(error, result.stderr)
                    self.assertEqual(snapshot(), before)
            self.assertEqual(compile_case(make_valid_spec(a, b)).returncode, 0)
            self.assertEqual((out / "keyframes" / "S01_first.jpg").read_bytes(), a.read_bytes())
            self.assertEqual((out / "notes.txt").read_text(encoding="utf-8"), "keep")

    def test_gallery_resolves_named_evidence_as_local_images(self) -> None:
        from urllib.parse import unquote, urlsplit

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_valid_spec(make_dummy_jpg(root / "a.jpg"), make_dummy_jpg(root / "b.jpg"))
            spec["visual_evidence"][0]["id"] = "湖面 01"
            spec["visual_evidence"][1]["id"] = "收尾#2"
            path, out = root / "spec.json", root / "out"
            path.write_text(json.dumps(spec), encoding="utf-8")
            result = run_script("compile_prompt.py", str(path), "--output-dir", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            gallery = (out / "evidence_gallery.md").read_text(encoding="utf-8")
            links = [line.split("](", 1)[1][:-1] for line in gallery.splitlines() if line.startswith("![")]
            evidence = json.loads((out / "visual_evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(len(links), 2)
            self.assertEqual(len(evidence), 2)
            for link, item in zip(links, evidence):
                with self.subTest(link=link):
                    self.assertNotIn(" ", link)
                    self.assertFalse(urlsplit(link).fragment)
                    self.assertEqual((out / unquote(urlsplit(link).path)).resolve(), Path(item["path"]))

    def test_reproduction_summary_preserves_plan_duration_and_framing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_valid_spec(make_dummy_jpg(root / "frame.jpg"))
            spec["source"].update(duration_seconds=4.25, width=1080, height=1920)
            spec["shots"][0]["end"] = 4.25
            path, out = root / "spec.json", root / "out"
            path.write_text(json.dumps(spec), encoding="utf-8")
            result = run_script("compile_prompt.py", str(path), "--output-dir", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((out / "reproducibility.json").read_text(encoding="utf-8"))
            plan = json.loads((out / "generation_plan.json").read_text(encoding="utf-8"))
            for key, value in (("duration_seconds", 4.25), ("aspect_ratio", "9:16")):
                with self.subTest(key=key):
                    self.assertEqual(plan[key], value)
                    self.assertEqual(manifest.get(key), value)

    def test_compile_checks_shot_bindings_before_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = make_dummy_jpg(root / "a.jpg"), make_dummy_jpg(root / "b.jpg")

            def check(name, spec, mode, error=None):
                path, out = root / "spec.json", root / name
                path.write_text(json.dumps(spec), encoding="utf-8")
                result = run_script("compile_prompt.py", str(path), "--mode", mode, "--output-dir", str(out))
                if error:
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(error, result.stderr)
                    self.assertFalse(out.exists())
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    return json.loads((out / "generation_plan.json").read_text(encoding="utf-8"))["keyframes"]

            spec = make_valid_spec(a)
            check("single", spec, "flf2v", "first_timestamp")
            self.assertEqual(len(check("first-only", spec, "i2v")), 1)
            first = spec["shots"][0]
            spec["shots"].append(dict(first, id="S02", start=2.0, evidence_timestamps=[3.5]))
            first.update(end=2.0, evidence_timestamps=[0.0])
            check("missing", spec, "i2v", "S02")
            self.assertEqual(check("sparse", spec, "t2v"), [])

            second = make_valid_spec(a, b)["visual_evidence"][1]
            second.update(timestamp=2.0, role="opening")
            spec["visual_evidence"].append(second)
            check("wrong-cut", spec, "i2v", "outside shot S01")
            second["shot_id"] = "S02"
            first["opening_frame"] = "E02"
            check("cross", spec, "i2v", "S01.opening_frame")
            second["id"] = first["opening_frame"] = "nextShot"
            check("cross-custom", spec, "i2v", "S01.opening_frame")
            first["opening_frame"] = "different.jpg"
            check("unmapped", spec, "i2v", "S01.opening_frame")
            first["opening_frame"] = "E01"
            frames = check("split", spec, "i2v")
            self.assertEqual([x["first_timestamp"] for x in frames], [0.0, 2.0])

            spec = make_valid_spec(a, b)
            spec["shots"][0].update(opening_frame="E02", ending_frame="E01")
            check("reversed", spec, "flf2v", "first_timestamp")
            spec["shots"][0].update(opening_frame="a.jpg", ending_frame="E02")
            self.assertEqual(check("ordered", spec, "flf2v")[0]["last_timestamp"], 3.5)

    def test_authored_chinese_prompt_override_and_positive_only_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            f0 = make_dummy_jpg(tmp_path / "f0.jpg")
            spec = make_valid_spec(f0)
            spec["chinese_prompt"] = {"positive": "这是一段由模型直接撰写的流畅电影感中文提示词。"}
            for key in spec["negative_constraints"]:
                spec["negative_constraints"][key] = []
            spec["english_prompt"]["negative"] = ""
            spec_path = tmp_path / "spec.json"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

            out_dir = tmp_path / "out_pos"
            res = run_script("compile_prompt.py", str(spec_path), "--output-dir", str(out_dir))
            self.assertEqual(res.returncode, 0, res.stderr)
            zh = (out_dir / "prompt_zh.txt").read_text(encoding="utf-8")
            en = (out_dir / "prompt_en.txt").read_text(encoding="utf-8")
            self.assertIn("流畅电影感中文提示词", zh)
            self.assertNotIn("中文负面提示词", zh)
            self.assertNotIn("English Negative Prompt", en)
            self.assertFalse((out_dir / "negative_prompt.txt").exists())

    def test_wan_word_budget_warning_surfaces_in_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            f0 = make_dummy_jpg(tmp_path / "f0.jpg")
            spec = make_valid_spec(f0)
            spec["english_prompt"]["positive"] = " ".join(["motion"] * 120)
            spec_path = tmp_path / "spec.json"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_dir = tmp_path / "out_wan"

            res = run_script("compile_prompt.py", str(spec_path), "--target", "wan", "--output-dir", str(out_dir))
            self.assertEqual(res.returncode, 0, res.stderr)
            plan = json.loads((out_dir / "generation_plan.json").read_text(encoding="utf-8"))
            self.assertIn("exceeding the 100-word guidance", plan["native_prompt_warning"])

    def test_all_targets_match_model_profiles_and_compile_cleanly(self) -> None:
        profiles = json.loads((SCRIPTS_DIR.parent / "references" / "model_profiles.json").read_text(encoding="utf-8"))
        for target in compile_prompt.TARGETS:
            self.assertIn(target, profiles)
            self.assertIn("supports_negative_prompt", profiles[target])
            self.assertIn("recommended_modes", profiles[target])

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            f0 = make_dummy_jpg(tmp_path / "f0.jpg")
            spec = make_valid_spec(f0)
            spec["intent"]["task_mode"] = "transfer"
            spec_path = tmp_path / "spec.json"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

            for target in ("seedance", "minimax", "kling"):
                out_dir = tmp_path / f"out_{target}"
                res = run_script("compile_prompt.py", str(spec_path), "--target", target, "--output-dir", str(out_dir))
                self.assertEqual(res.returncode, 0, res.stderr)
                plan = json.loads((out_dir / "generation_plan.json").read_text(encoding="utf-8"))
                self.assertEqual(plan["target"], target)
                self.assertEqual(plan["task_mode"], "transfer")
                expected_neg_mode = (
                    "separate_negative_prompt"
                    if profiles[target]["supports_negative_prompt"]
                    else "positive_constraints_recommended"
                )
                self.assertEqual(plan["negative_prompt_mode"], expected_neg_mode)

    def test_invalid_task_mode_rejected_by_validator(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            f0 = make_dummy_jpg(Path(tmp) / "f0.jpg")
            spec = make_valid_spec(f0)
            spec["intent"]["task_mode"] = "unknown_task"
            errors = validate_spec.validate(spec)
            self.assertTrue(any("intent.task_mode" in e for e in errors))

    def test_chinese_prompt_resolves_frame_paths_and_never_leaks_paths(self) -> None:
        spec = {
            "source": {"duration_seconds": 6.0, "width": 1920, "height": 1080},
            "global": {"visual_style": "电影质感"},
            "visual_evidence": [
                {
                    "id": "E01", "shot_id": "S01", "timestamp": 0.0,
                    "path": "/private/tmp/work/probe/frames/frame_0001.jpg",
                    "role": "opening", "caption_zh": "暖橙霓虹招牌前的中景人物", "caption_en": "Medium shot under neon",
                },
                {
                    "id": "E02", "shot_id": "S01", "timestamp": 2.0,
                    "path": r"C:\Users\Alice\probe\frames\frame_0002.png",
                    "role": "ending", "caption_zh": "", "caption_en": "Character turns toward camera",
                },
            ],
            "shots": [
                {
                    "id": "S01", "start": 0.0, "end": 2.0, "shot_size": "中景", "camera_angle": "平视",
                    "opening_frame": "/private/tmp/work/probe/frames/frame_0001.jpg",
                    "ending_frame": "C:/Users/Alice/probe/frames/frame_0002.png",
                    "subject_action": "人物缓步前行", "transition_out": "cut",
                },
                {
                    "id": "S02", "start": 2.0, "end": 4.0, "shot_size": "特写", "camera_angle": "平视",
                    "opening_frame": "/unmapped/secret/path/frame_9999.jpg",
                    "ending_frame": r"D:\Private\secret_frame.webp",
                    "subject_action": "镜头推进", "transition_out": "cut",
                },
                {
                    "id": "S03", "start": 4.0, "end": 6.0, "shot_size": "远景", "camera_angle": "俯拍",
                    "opening_frame": "暖光/冷光交替的街角全景",
                    "ending_frame": "frame_orphan.jpg",
                    "subject_action": "车流穿过路口", "transition_out": "fade",
                },
            ],
        }
        self.assertFalse(compile_prompt.looks_like_file_path("暖光/冷光交替的街角全景"))
        self.assertFalse(compile_prompt.looks_like_file_path("50/50对称构图"))
        self.assertTrue(compile_prompt.looks_like_file_path("/private/tmp/frame.jpg"))
        self.assertTrue(compile_prompt.looks_like_file_path(r"C:\Users\Alice\frame.png"))
        self.assertTrue(compile_prompt.looks_like_file_path("frame_orphan.jpg"))

        for mode in ("t2v", "i2v", "flf2v"):
            compiled = compile_prompt.compile_chinese_positive(spec, mode=mode)
            for forbidden in ("/private/tmp", "C:/Users", r"C:\Users", "/unmapped", r"D:\Private", "frame_orphan.jpg", ".jpg", ".png", ".webp"):
                self.assertNotIn(forbidden, compiled)
            self.assertIn("Character turns toward camera", compiled)
            if mode in ("t2v", "flf2v"):
                self.assertIn("暖橙霓虹招牌前的中景人物", compiled)
                self.assertIn("暖光/冷光交替的街角全景", compiled)

    def test_wrapped_annotated_paths_directory_scoping_and_prose_filename_preservation(self) -> None:
        spec = {
            "source": {"duration_seconds": 6.0, "width": 1920, "height": 1080},
            "global": {"lighting": {}},
            "visual_evidence": [
                {
                    "id": "E01", "shot_id": "S01", "timestamp": 0.0,
                    "path": "C:/Users/Peregrine/work/A/evidence.jpg",
                    "role": "opening", "caption_zh": "A目录首帧雨夜霓虹街角", "caption_en": "Folder A neon street",
                },
                {
                    "id": "E02", "shot_id": "S01", "timestamp": 2.0,
                    "path": "C:/Users/Peregrine/work/frames/end_frame.jpg",
                    "role": "ending", "caption_zh": "人物驻足回望的收尾定格", "caption_en": "Ending freeze frame",
                },
            ],
            "shots": [
                {
                    "id": "S01", "start": 0.0, "end": 2.0, "shot_size": "中景", "camera_angle": "平视",
                    "opening_frame": "`C:/Users/Peregrine/work/A/evidence.jpg`",
                    "ending_frame": "参考：C:/Users/Peregrine/work/frames/end_frame.jpg（落幅）",
                    "subject_action": "主角向前行走", "transition_out": "cut",
                },
                {
                    "id": "S02", "start": 2.0, "end": 4.0, "shot_size": "近景", "camera_angle": "平视",
                    "opening_frame": "B/evidence.jpg",
                    "ending_frame": "参考：D:/Secret/unmapped_frame.png（落幅）",
                    "subject_action": "色调按 60/30/10 比例分布", "transition_out": "cut",
                },
                {
                    "id": "S03", "start": 4.0, "end": 6.0, "shot_size": "特写", "camera_angle": "俯视",
                    "opening_frame": "画面中央的屏幕显示 example.png",
                    "ending_frame": "人物在霓虹下驻足（参考：C:/Secret/leak.webp）",
                    "subject_action": "手指轻触触控板", "transition_out": "none",
                },
            ],
        }
        captions = compile_prompt.build_evidence_caption_map(spec)
        # Cross-directory same basename must NOT collide with A/evidence.jpg
        self.assertEqual(compile_prompt.resolve_frame_description("B/evidence.jpg", captions), "")
        self.assertEqual(compile_prompt.resolve_frame_description(r"B\evidence.jpg", captions), "")
        # Valid visual prose ending with an image filename must be preserved verbatim
        self.assertFalse(compile_prompt.looks_like_file_path("画面中央的屏幕显示 example.png"))
        self.assertEqual(
            compile_prompt.resolve_frame_description("画面中央的屏幕显示 example.png", captions),
            "画面中央的屏幕显示 example.png",
        )

        for mode in ("t2v", "i2v", "flf2v"):
            compiled = compile_prompt.compile_chinese_positive(spec, mode=mode)
            for forbidden in (
                "C:/Users", "D:/Secret", "C:/Secret", "evidence.jpg",
                "end_frame.jpg", "unmapped_frame.png", "leak.webp", "参考：（落幅）",
            ):
                self.assertNotIn(forbidden, compiled)
            self.assertIn("人物驻足回望的收尾定格", compiled)
            self.assertIn("人物在霓虹下驻足", compiled)
            self.assertIn("60/30/10", compiled)
            if mode in ("t2v", "flf2v"):
                # S01 gets A's caption; S02 (B/evidence.jpg) must NOT duplicate A's caption
                self.assertEqual(compiled.count("A目录首帧雨夜霓虹街角"), 1)
                self.assertIn("画面中央的屏幕显示 example.png", compiled)


    def test_frame_reference_scope_and_literal_prose(self) -> None:
        evidence = {"visual_evidence": [
            {"id": "E01", "shot_id": "S01", "path": "/用户/我的项目/首帧.jpg",
             "caption_zh": '标题显示 "60/30/10"，人物侧身（参考：/用户/我的项目/首帧.jpg）'},
            {"id": "E02", "shot_id": "S02", "path": r"\\Server\Share\我的项目\首帧.jpg",
             "caption_zh": "人物迎面走来"},
            {"id": "E03", "shot_id": "S02", "path": r"C:\Temp\Project One\end.png",
             "caption_zh": "C:/Temp/Project One/end.png", "caption_en": "Person looks back"},
        ]}
        captions = compile_prompt.build_evidence_caption_map(evidence)
        for shot, value, expected in (
            ("S01", "E01", '标题显示 "60/30/10"，人物侧身'),
            ("S02", "E01", ""),
            ("S01", "E99", ""),
            ("S01", "参考：/用户/我的项目/首帧.jpg（起幅）", '标题显示 "60/30/10"，人物侧身'),
            ("S01", "/用户/别的项目/首帧.jpg", ""),
            ("S02", "首帧.jpg", "人物迎面走来"),
            ("S02", "file://server/share/我的项目/首帧.jpg", "人物迎面走来"),
            ("S02", "file:///c:/temp/Project%20One/end.png", "Person looks back"),
            ("S01", "/Users/artist/Project One/ending frame.jpg", ""),
            ("S01", '人物说 "慢一点，见 /Users/artist/Project One/ending frame.jpg"', '人物说 "慢一点"'),
            ("S01", "画面中央显示 example.png，使用 UI/UX/AI 三个词", "画面中央显示 example.png，使用 UI/UX/AI 三个词"),
        ):
            with self.subTest(value=value, shot=shot):
                self.assertEqual(compile_prompt.resolve_frame_description(value, captions, shot_id=shot), expected)

    def test_cli_resolves_evidence_for_all_modes_and_keyframe_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = make_valid_spec(make_dummy_jpg(root / "首帧.jpg"), make_dummy_jpg(root / "尾帧.jpg"))
            spec["shots"][0].update(opening_frame="E01", ending_frame="E02")
            spec["visual_evidence"][0].update(timestamp=0.5, caption_zh='行人侧身，招牌写着 "60/30/10"')
            spec["visual_evidence"][1]["caption_zh"] = "人物回头（参考：/用户/我的项目/尾帧.jpg）"
            old_first = dict(spec["visual_evidence"][0], id="E00", timestamp=0.0,
                             path=str(make_dummy_jpg(root / "earlier.jpg")))
            spec["visual_evidence"].insert(0, old_first)
            spec_path = root / "spec.json"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            for mode in ("t2v", "i2v", "flf2v"):
                with self.subTest(mode=mode):
                    out = root / mode
                    result = run_script("compile_prompt.py", str(spec_path), "--mode", mode,
                                        "--target", "seedance", "--output-dir", str(out))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    for name in ("prompt_zh.txt", "prompt_native.txt"):
                        text = (out / name).read_text(encoding="utf-8")
                        self.assertNotIn("尾帧.jpg", text)
                        self.assertNotIn("E02", text)
                        self.assertIn("人物回头", text)
                        self.assertEqual("60/30/10" in text, mode != "i2v")
                    if mode != "t2v":
                        plan = json.loads((out / "generation_plan.json").read_text(encoding="utf-8"))
                        self.assertEqual(plan["keyframes"][0]["first_timestamp"], 0.5)
                        if mode == "flf2v":
                            self.assertEqual(plan["keyframes"][0]["last_timestamp"], 3.5)


class ProbeVideoTests(unittest.TestCase):
    def test_parse_rate_and_half_open_shot_intervals(self) -> None:
        self.assertAlmostEqual(probe_video.parse_rate("24000/1001"), 23.976023976, places=5)
        self.assertIsNone(probe_video.parse_rate("0/0"))
        frames = [{"timestamp": t, "path": f"/f_{i}.jpg"} for i, t in enumerate([0.0, 1.5, 2.0, 4.9])]
        intervals = probe_video.build_shot_intervals([2.0], 5.0, frames)
        self.assertEqual(len(intervals), 2)
        self.assertEqual(intervals[0]["start"], 0.0)
        self.assertEqual(intervals[0]["end"], 2.0)
        self.assertEqual(intervals[1]["start"], 2.0)
        self.assertEqual(intervals[1]["end"], 5.0)
        self.assertEqual(intervals[0]["ending_timestamp"], 1.5)
        self.assertEqual(intervals[1]["opening_timestamp"], 2.0)
        self.assertIsNone(probe_video.build_shot_intervals([2.0, 3.0], 5.0, frames[:2])[1]["opening_frame"])

    def test_probe_synthetic_video_with_contact_sheet(self) -> None:
        require_media_tools("ffmpeg/ffprobe required for real video probing test")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            video_path = tmp_path / "测试视频.mp4"
            # Generate a 2-second 2-scene synthetic video (red then blue) with FFmpeg.
            gen = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=red:s=320x180:d=1:r=10",
                    "-f", "lavfi", "-i", "color=c=blue:s=320x180:d=1:r=10",
                    "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-pix_fmt", "yuv420p", str(video_path),
                ],
                text=True, encoding="utf-8", errors="replace", capture_output=True,
            )
            self.assertEqual(gen.returncode, 0, gen.stderr)

            out_dir = tmp_path / "probe_out"
            res = run_script(
                "probe_video.py", str(video_path),
                "--output-dir", str(out_dir),
                "--interval", "0.5",
                "--contact-sheet",
                "--sheet-cols", "2",
                "--sheet-rows", "3",
                "--sheet-tile-width", "160",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            manifest = json.loads((out_dir / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["source"]["width"], 320)
            self.assertGreaterEqual(len(manifest["frames"]), 4)
            self.assertGreaterEqual(len(manifest["contact_sheets"]), 1)
            self.assertTrue(Path(manifest["contact_sheets"][0]["path"]).is_file())
            self.assertGreaterEqual(len(manifest["shot_intervals"]), 2)

    def test_structural_similarity_invariance_and_micro_shot_merging(self) -> None:
        # Textured pattern vs brightness-lifted & scaled version -> ZNCC ~ 1.0
        base = bytearray()
        lifted = bytearray()
        inverted = bytearray()
        for i in range(probe_video.THUMB_W * probe_video.THUMB_H):
            v = 40 + ((i * 19) % 120)
            base.extend((v, v, v))
            lv = min(255, int(v * 1.35 + 40))
            lifted.extend((lv, lv, lv))
            iv = 255 - v
            inverted.extend((iv, iv, iv))

        sim_lift, metric_lift = probe_video.frame_structural_similarity(bytes(base), bytes(lifted))
        self.assertEqual(metric_lift, "zncc_luma")
        self.assertGreater(sim_lift, 0.98)

        sim_inv, _ = probe_video.frame_structural_similarity(bytes(base), bytes(inverted))
        self.assertLess(sim_inv, 0.0)

        # Flat solid red vs solid blue -> flat_rgb similarity must stay low so cut is preserved
        solid_red = bytes([220, 20, 20] * (probe_video.THUMB_W * probe_video.THUMB_H))
        solid_blue = bytes([20, 20, 220] * (probe_video.THUMB_W * probe_video.THUMB_H))
        sim_rb, metric_rb = probe_video.frame_structural_similarity(solid_red, solid_blue)
        self.assertEqual(metric_rb, "flat_rgb")
        self.assertLess(sim_rb, 0.6)

        # Metadata score parsing
        sample_meta = "frame:0 pts:6656 pts_time:0.433333\nlavfi.scene_score=1.000000\nframe:1 pts:7680 pts_time:0.5\nlavfi.scene_score=0.812500\n"
        parsed = probe_video.parse_scene_metadata(sample_meta)
        self.assertEqual(parsed, [
            {"pts": 6656, "timestamp": 0.433333, "scene_score": 1.0},
            {"pts": 7680, "timestamp": 0.5, "scene_score": 0.8125},
        ])

        # Micro-shot merging in build_shot_intervals
        frames = [{"timestamp": t, "path": f"/f_{i}.jpg"} for i, t in enumerate([0.0, 1.0, 2.0, 3.0, 4.9])]
        merged = probe_video.build_shot_intervals([0.43, 0.50, 2.0, 2.08, 2.16], 5.0, frames, min_shot_duration=0.30)
        self.assertEqual([(s["start"], s["end"]) for s in merged], [(0.0, 0.43), (0.43, 2.0), (2.0, 5.0)])

    def test_probe_rejects_exposure_flash_strobe_and_preserves_flash_to_cut(self) -> None:
        require_media_tools("ffmpeg/ffprobe required for flash-rejection integration test")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # 1) Issue #2 exact strobe repro: 1 continuous shot with white flash every 0.5s
            strobe = tmp_path / "strobe.mp4"
            gen1 = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=4",
                    "-vf", "geq=lum='if(gte(mod(T,0.5),0.42),255,90)':cb=128:cr=128",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(strobe),
                ],
                text=True, encoding="utf-8", errors="replace", capture_output=True,
            )
            self.assertEqual(gen1.returncode, 0, gen1.stderr)
            out1 = tmp_path / "out_strobe"
            res1 = run_script("probe_video.py", str(strobe), "--output-dir", str(out1))
            self.assertEqual(res1.returncode, 0, res1.stderr)
            m1 = json.loads((out1 / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(m1["shot_intervals"]), 1)
            self.assertEqual(m1["sampling"]["scene_timestamps"], [])
            self.assertGreater(len(m1["sampling"]["scene_candidates"]), 0)
            self.assertTrue(all(not c["kept"] for c in m1["sampling"]["scene_candidates"]))

            # 2) Genuine cut hidden inside a 0.10s white flash -> 2 shots, 1 clean cut
            flash_cut = tmp_path / "flash_cut.mp4"
            gen2 = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=1.8",
                    "-f", "lavfi", "-i", "color=c=white:s=320x180:r=30:d=0.10",
                    "-f", "lavfi", "-i", "smptebars=size=320x180:rate=30:duration=1.8",
                    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
                    "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(flash_cut),
                ],
                text=True, encoding="utf-8", errors="replace", capture_output=True,
            )
            self.assertEqual(gen2.returncode, 0, gen2.stderr)
            out2 = tmp_path / "out_flash_cut"
            res2 = run_script("probe_video.py", str(flash_cut), "--output-dir", str(out2))
            self.assertEqual(res2.returncode, 0, res2.stderr)
            m2 = json.loads((out2 / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(m2["shot_intervals"]), 2)
            self.assertEqual(len(m2["sampling"]["scene_timestamps"]), 1)
            self.assertAlmostEqual(m2["shot_intervals"][0]["ending_timestamp"], 53 / 30)
            self.assertAlmostEqual(m2["shot_intervals"][1]["opening_timestamp"], 57 / 30)

    def test_fast_insert_cut_toggle_bypass_and_camera_pan_with_flashes(self) -> None:
        require_media_tools("ffmpeg/ffprobe required for fast-cut & pan+flash integration test")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # 1) Genuine 0.20s insert cut (A -> B 0.20s -> A): both cuts [1.2, 1.4] must survive
            fast_insert = tmp_path / "fast_insert_020s.mp4"
            gen_insert = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=1.20",
                    "-f", "lavfi", "-i", "smptebars=size=320x180:rate=30:duration=0.20",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=1.20",
                    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
                    "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(fast_insert),
                ],
                text=True, encoding="utf-8", errors="replace", capture_output=True,
            )
            self.assertEqual(gen_insert.returncode, 0, gen_insert.stderr)

            out_default = tmp_path / "out_insert_default"
            res_default = run_script("probe_video.py", str(fast_insert), "--output-dir", str(out_default))
            self.assertEqual(res_default.returncode, 0, res_default.stderr)
            m_default = json.loads((out_default / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m_default["sampling"]["scene_timestamps"], [1.2, 1.4])
            self.assertEqual(len(m_default["shot_intervals"]), 3)

            # Explicitly disabling both switches (--min-shot-duration 0 --flash-corr-threshold 1)
            # must preserve all raw FFmpeg cuts verbatim, even on a 2-frame (0.067s) micro-insert.
            micro_insert = tmp_path / "micro_insert_2frames.mp4"
            gen_micro = subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=1.00",
                    "-f", "lavfi", "-i", "color=c=white:s=320x180:rate=30:duration=0.067",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=1.00",
                    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
                    "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(micro_insert),
                ],
                text=True, encoding="utf-8", errors="replace", capture_output=True,
            )
            self.assertEqual(gen_micro.returncode, 0, gen_micro.stderr)

            out_bypass = tmp_path / "out_micro_bypass"
            res_bypass = run_script(
                "probe_video.py",
                str(micro_insert),
                "--output-dir", str(out_bypass),
                "--min-shot-duration", "0",
                "--flash-corr-threshold", "1",
            )
            self.assertEqual(res_bypass.returncode, 0, res_bypass.stderr)
            m_bypass = json.loads((out_bypass / "video_manifest.json").read_text(encoding="utf-8"))
            raw_ts = [c["timestamp"] for c in m_bypass["sampling"]["scene_candidates"]]
            self.assertGreaterEqual(len(raw_ts), 2)
            self.assertEqual(m_bypass["sampling"]["scene_timestamps"], raw_ts)
            self.assertEqual(len(m_bypass["shot_intervals"]), len(raw_ts) + 1)

            # 2) Continuous camera pan + two short exposure pulses (both eq boost & full whiteout) -> 1 shot
            for suffix, flash_vf in (
                ("eq_pulses", "eq=brightness=0.75:contrast=1.5:enable='between(t,1.00,1.05)+between(t,1.30,1.35)'"),
                ("whiteout_pulses", "geq=lum='if(between(T,1.00,1.05)+between(T,1.30,1.35),255,lum(X,Y))':cb=128:cr=128"),
            ):
                pan_clip = tmp_path / f"pan_{suffix}.mp4"
                vf = f"crop=320:180:x='(iw-320)*t/2.4':y=0,{flash_vf},format=yuv420p"
                gen_pan = subprocess.run(
                    [
                        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=960x180:rate=30:duration=2.40",
                        "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(pan_clip),
                    ],
                    text=True, encoding="utf-8", errors="replace", capture_output=True,
                )
                self.assertEqual(gen_pan.returncode, 0, gen_pan.stderr)
                out_pan = tmp_path / f"out_pan_{suffix}"
                res_pan = run_script("probe_video.py", str(pan_clip), "--output-dir", str(out_pan))
                self.assertEqual(res_pan.returncode, 0, res_pan.stderr)
                m_pan = json.loads((out_pan / "video_manifest.json").read_text(encoding="utf-8"))
                self.assertGreaterEqual(len(m_pan["sampling"]["scene_candidates"]), 4)
                self.assertEqual(m_pan["sampling"]["scene_timestamps"], [], f"Unexpected cut on {suffix}: {m_pan['sampling']}")
                self.assertEqual(len(m_pan["shot_intervals"]), 1)

            pan_slow = tmp_path / "slow_pan.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                "testsrc2=size=640x180:rate=30:duration=3", "-vf",
                r"crop=320:180:x=min(t*125\,320):y=0,"
                "eq=brightness=0.6:enable='between(t,1.0,1.10)+between(t,1.25,1.35)'",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(pan_slow),
            ], check=True, capture_output=True)
            out = tmp_path / "out_slow_pan"
            result = run_script("probe_video.py", str(pan_slow), "--output-dir", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(manifest["sampling"]["scene_candidates"]), 4)
            self.assertEqual(manifest["sampling"]["scene_timestamps"], [])

    def test_short_cut_and_exact_export_with_variable_frame_spacing(self) -> None:
        require_media_tools("ffmpeg/ffprobe required for boundary frame integration test")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "vfr.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=red:s=320x180:r=10:d=1.2",
                "-f", "lavfi", "-i", "color=blue:s=320x180:r=10:d=0.2",
                "-f", "lavfi", "-i", "color=red:s=320x180:r=10:d=1.2",
                "-filter_complex", r"[0:v][1:v][2:v]concat=n=3:v=1:a=0,select=not(eq(n\,11)+eq(n\,13))[v]",
                "-map", "[v]", "-fps_mode", "passthrough", "-c:v", "libx264", str(source),
            ], check=True, capture_output=True)
            out = root / "probe"
            result = run_script("probe_video.py", str(source), "--output-dir", str(out), "--max-frames", "5")
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["sampling"]["scene_timestamps"], [1.2, 1.4])
            self.assertEqual(manifest["sampling"]["scene_candidates"][1]["candidate_source"], "adjacent_frame_change")
            self.assertEqual(len(manifest["frames"]), 5)
            previous, insert, following = manifest["shot_intervals"]
            self.assertEqual(previous["ending_timestamp"], 1.0)
            self.assertEqual(insert["opening_timestamp"], 1.2)
            self.assertEqual(insert["ending_frame"], insert["opening_frame"])
            self.assertEqual(following["opening_timestamp"], 1.4)
            for frame, channel in ((previous["ending_frame"], 0), (insert["opening_frame"], 2),
                                   (following["opening_frame"], 0)):
                rgb = subprocess.run([
                    "ffmpeg", "-loglevel", "error", "-i", frame, "-vf", "scale=1:1,format=rgb24",
                    "-frames:v", "1", "-threads:v", "1", "-f", "rawvideo", "-",
                ], check=True, capture_output=True).stdout
                self.assertEqual(rgb.index(max(rgb)), channel)
            out_min = root / "minimum"
            result = run_script("probe_video.py", str(source), "--output-dir", str(out_min),
                                "--min-shot-duration", "0.3")
            self.assertEqual(result.returncode, 0, result.stderr)
            limited = json.loads((out_min / "video_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(limited["sampling"]["scene_timestamps"], [1.2])
            self.assertEqual([shot["start"] for shot in limited["shot_intervals"]], [0.0, 1.2])
            self.assertEqual(limited["sampling"]["scene_candidates"][1]["reason"], "below_min_shot_duration")

    def test_preserves_short_textured_and_bright_inserts_and_similar_hard_cut(self) -> None:
        require_media_tools("ffmpeg/ffprobe required for fast-cut integration test")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, rate, outer, insert, expected in (
                ("low_fps", 10, "smptebars", "testsrc2", [1.2, 1.4]),
                ("graphic", 30, "smptebars", "color=c=white", [1.2, 1.4]),
                ("small_graphic", 30, "smptebars", "color=c=white", [1.2, 1.4]),
                ("reframe", 30, "nullsrc", "nullsrc", [1.2]),
            ):
                with self.subTest(name=name):
                    video = root / f"{name}.mp4"
                    def source_filter(kind: str, duration: float) -> str:
                        separator = ":" if "=" in kind else "="
                        return f"{kind}{separator}size=320x180:rate={rate}:duration={duration}"

                    if name == "reframe":
                        stripe = r",geq=lum='if(lt(mod(X\,28)\,14)\,220\,30)':cb=128:cr=128"
                        sources = [source_filter(outer, 1.2) + stripe,
                                   source_filter(insert, 1.2) + stripe.replace("mod(X", "mod(X+14")]
                    else:
                        middle = source_filter(insert, 0.2)
                        if insert.startswith("color="):
                            size = 12 if name == "small_graphic" else 48
                            middle += f",drawbox=x=146:y=64:w={size}:h={size}:color=black:t=fill"
                        sources = [source_filter(outer, 1.2), middle, source_filter(outer, 1.2)]
                    inputs = [arg for source in sources for arg in ("-f", "lavfi", "-i", source)]
                    streams = "".join(f"[{index}:v]" for index in range(len(sources)))
                    subprocess.run([
                        "ffmpeg", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex",
                        f"{streams}concat=n={len(sources)}:v=1:a=0[v]", "-map", "[v]",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video),
                    ], check=True, capture_output=True)
                    out = root / name
                    result = run_script("probe_video.py", str(video), "--output-dir", str(out))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    manifest = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
                    self.assertEqual(manifest["sampling"]["scene_timestamps"], expected)


class GeometryRotationTests(unittest.TestCase):
    def source(self, width: int = 160, height: int = 90) -> dict:
        return {
            "sha256": "a" * 64, "duration_seconds": 2.0, "video_start_seconds": 0.0,
            "width": width, "height": height,
        }

    def test_display_geometry_quarter_turns_and_legacy_anamorphic(self) -> None:
        source = self.source()
        for rotation in (90, -90):
            with self.subTest(rotation=rotation):
                record, size = probe_video.display_geometry(source, "1:1", rotation_ccw=rotation)
                self.assertEqual(record["sample_aspect_ratio"], "1:1")
                self.assertEqual(record["rotation_ccw"], rotation)
                self.assertEqual(record["display_aspect_ratio"], "9:16")
                self.assertEqual(len(record["basis_sha256"]), 64)
                self.assertLessEqual(size[0], 1280)
                self.assertLessEqual(size[1], 2560)
                self.assertEqual(size[0] % 2, 0)
                self.assertEqual(size[1] % 2, 0)
                self.assertEqual(size[0] * 16, size[1] * 9)
        for rotation in (180, -180):
            with self.subTest(rotation=rotation):
                record, size = probe_video.display_geometry(source, "1:1", rotation_ccw=rotation)
                self.assertEqual(record["rotation_ccw"], rotation)
                self.assertEqual(record["display_aspect_ratio"], "16:9")
                self.assertEqual(size, (1280, 720))
        anamorphic = self.source(720, 576)
        record, size = probe_video.display_geometry(anamorphic, "64:45", rotation_ccw=0)
        self.assertEqual(set(record), {"sample_aspect_ratio", "display_aspect_ratio", "basis_sha256"})
        self.assertEqual(record["display_aspect_ratio"], "16:9")
        self.assertEqual(size, (1280, 720))
        basis = [anamorphic["sha256"], 720, 576, 0.0, 2.0, "64:45"]
        self.assertEqual(record["basis_sha256"], hashlib.sha256(json.dumps(basis).encode()).hexdigest())

    def test_display_geometry_rejects_missing_or_invalid_rotation(self) -> None:
        source = self.source()
        for sar, rotation in (("1:1", 0), ("1:1", 45), ("1:1", 30), ("1:1", "90"),
                              ("1:1", True), ("64:45", 90), ("64:45", 180)):
            with self.subTest(sar=sar, rotation=rotation):
                with self.assertRaises(ValueError):
                    probe_video.display_geometry(source, sar, rotation_ccw=rotation)

    def test_aspect_ratio_uses_verified_rotation_and_rejects_tampering(self) -> None:
        source = self.source()
        for rotation, ratio in ((90, "9:16"), (-90, "9:16"), (180, "16:9"), (-180, "16:9")):
            with self.subTest(rotation=rotation):
                record, _ = probe_video.display_geometry(source, "1:1", rotation_ccw=rotation)
                candidate = dict(source, verified_geometry=record)
                self.assertEqual(compile_prompt.aspect_ratio(candidate), ratio)
                self.assertEqual(compile_prompt.h3_text_ratio(candidate), ratio)
        record, _ = probe_video.display_geometry(source, "1:1", rotation_ccw=90)
        for patch_record in ({"rotation_ccw": -90}, {"rotation_ccw": 45}, {"rotation_ccw": 0},
                             {"rotation_ccw": "90"}, {"rotation_ccw": True},
                             {"display_aspect_ratio": "16:9"}, {"sample_aspect_ratio": "2:1"}):
            with self.subTest(patch_record=patch_record):
                tampered = {**record, **patch_record}
                with self.assertRaises(ValueError):
                    compile_prompt.aspect_ratio(dict(source, verified_geometry=tampered))
        without_rotation = {key: value for key, value in record.items() if key != "rotation_ccw"}
        with self.assertRaises(ValueError):
            compile_prompt.aspect_ratio(dict(source, verified_geometry=without_rotation))

    def test_probe_and_compile_quarter_turned_video(self) -> None:
        require_media_tools("ffmpeg/ffprobe required for rotated video test")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            help_text = subprocess.run(
                ["ffmpeg", "-hide_banner", "-h", "full"], capture_output=True,
                text=True, encoding="utf-8", errors="replace",
            )
            if "-display_rotation" not in help_text.stdout + help_text.stderr:
                if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
                    self.fail("FRAMECRAFT_REQUIRE_MEDIA=1 but FFmpeg lacks -display_rotation support")
                self.skipTest("need FFmpeg display_rotation fixture support")
            base = tmp_path / "base.mp4"
            gen = subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=10:duration=2",
                "-vf", "setsar=1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-threads:v", "1", str(base),
            ], text=True, encoding="utf-8", errors="replace", capture_output=True)
            self.assertEqual(gen.returncode, 0, gen.stderr)
            for angle in (90, -90):
                with self.subTest(angle=angle):
                    video = tmp_path / f"rotated_{angle}.mp4"
                    remux = subprocess.run([
                        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-display_rotation", str(angle), "-i", str(base), "-c", "copy", str(video),
                    ], text=True, encoding="utf-8", errors="replace", capture_output=True)
                    self.assertEqual(remux.returncode, 0, remux.stderr)
                    out = tmp_path / f"probe_{angle}"
                    result = run_script(
                        "probe_video.py", str(video), "--output-dir", str(out),
                        "--interval", "1", "--max-frames", "2",
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    manifest = json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))
                    source = manifest["source"]
                    self.assertEqual((source["width"], source["height"]), (160, 90))
                    geometry = source["verified_geometry"]
                    self.assertEqual(geometry["sample_aspect_ratio"], "1:1")
                    self.assertEqual(geometry["rotation_ccw"], angle)
                    self.assertEqual(geometry["display_aspect_ratio"], "9:16")
                    self.assertGreaterEqual(len(manifest["frames"]), 2)
                    for frame in manifest["frames"]:
                        width, height = jpeg_dimensions(Path(frame["path"]))
                        self.assertLess(width, height)
                        self.assertEqual(width * 16, height * 9)
                    spec = spec_from_manifest(manifest)
                    spec_path = tmp_path / f"spec_{angle}.json"
                    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
                    compiled = tmp_path / f"compiled_{angle}"
                    result = run_script(
                        "compile_prompt.py", str(spec_path), "--target", "kling",
                        "--mode", "t2v", "--output-dir", str(compiled),
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    plan = json.loads((compiled / "generation_plan.json").read_text(encoding="utf-8"))
                    self.assertEqual(plan["aspect_ratio"], "9:16")
                    self.assertEqual(compile_prompt.h3_text_ratio(source), "9:16")
            for name, extra in (
                ("reflection", ["-display_rotation", "90", "-display_hflip"]),
                ("oblique", ["-display_rotation", "45"]),
            ):
                with self.subTest(name=name):
                    bad = tmp_path / f"{name}.mp4"
                    remux = subprocess.run([
                        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        *extra, "-i", str(base), "-c", "copy", str(bad),
                    ], text=True, encoding="utf-8", errors="replace", capture_output=True)
                    self.assertEqual(remux.returncode, 0, remux.stderr)
                    out = tmp_path / f"out_{name}"
                    result = run_script("probe_video.py", str(bad), "--output-dir", str(out), "--interval", "1")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("rotation", result.stderr)
                    self.assertFalse(out.exists())


class PreflightSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.frame = make_dummy_jpg(self.root / "frame.jpg")

    def write_spec(self, spec: dict, name: str = "spec.json") -> Path:
        path = self.root / name
        path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        return path

    def test_unsafe_evidence_and_shot_ids_cannot_escape_output_dir(self) -> None:
        sentinel = self.root / "victim"
        sentinel.write_bytes(b"sentinel")
        for field in ("evidence", "shot"):
            with self.subTest(field=field):
                spec = make_valid_spec(self.frame)
                if field == "evidence":
                    spec["visual_evidence"][0]["id"] = "../../victim"
                else:
                    spec["shots"][0]["id"] = "../../victim"
                path = self.write_spec(spec, f"{field}.json")
                out = self.root / f"out_{field}"
                result = run_script("compile_prompt.py", str(path), "--output-dir", str(out))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("safe filename ID", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(out.exists())
                self.assertEqual(sentinel.read_bytes(), b"sentinel")

    def test_case_colliding_ids_are_rejected(self) -> None:
        spec = make_valid_spec(self.frame)
        spec["visual_evidence"].append(dict(spec["visual_evidence"][0], id="e01"))
        path = self.write_spec(spec, "evidence_case.json")
        out = self.root / "out_evidence_case"
        result = run_script("compile_prompt.py", str(path), "--output-dir", str(out))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("duplicated", result.stderr)
        self.assertFalse(out.exists())

        spec = make_valid_spec(self.frame)
        first = spec["shots"][0]
        first["end"] = 2.0
        spec["shots"].append(dict(first, id="s01", start=2.0, end=4.0, evidence_timestamps=[2.0]))
        path = self.write_spec(spec, "shot_case.json")
        out = self.root / "out_shot_case"
        result = run_script("compile_prompt.py", str(path), "--output-dir", str(out))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("duplicated", result.stderr)
        self.assertFalse(out.exists())

    def test_symlink_output_directory_is_rejected(self) -> None:
        spec = make_valid_spec(self.frame)
        path = self.write_spec(spec)
        outside = self.root / "outside"
        outside.mkdir()
        sentinel = outside / "sentinel.txt"
        sentinel.write_bytes(b"keep")
        out = self.root / "out"
        out.mkdir()
        link = out / "evidence_frames"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        result = run_script("compile_prompt.py", str(path), "--output-dir", str(out), "--overwrite")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("symbolic link", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(sentinel.read_bytes(), b"keep")
        self.assertTrue(link.is_symlink())

    def test_symlink_output_file_is_rejected(self) -> None:
        spec = make_valid_spec(self.frame)
        path = self.write_spec(spec)
        target = self.root / "outside.txt"
        target.write_bytes(b"keep")
        out = self.root / "out"
        out.mkdir()
        link = out / "prompt_native.txt"
        try:
            link.symlink_to(target)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        result = run_script("compile_prompt.py", str(path), "--output-dir", str(out), "--overwrite")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("symbolic link", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(target.read_bytes(), b"keep")
        self.assertTrue(link.is_symlink())

    def test_overwrite_replaces_hardlinks_without_mutating_outside_files(self) -> None:
        spec = make_valid_spec(self.frame)
        path = self.write_spec(spec)
        out = self.root / "out_hardlink"
        first_run = run_script("compile_prompt.py", str(path), "--mode", "i2v", "--output-dir", str(out))
        self.assertEqual(first_run.returncode, 0, first_run.stderr)

        victims = {}
        targets = {
            "root": out / "prompt_native.txt",
            "evidence": next((out / "evidence_frames").glob("E01_*.jpg")),
            "keyframe": out / "keyframes" / "S01_first.jpg",
        }
        for label, dest in targets.items():
            victim = self.root / f"victim_{label}.bin"
            payload = f"KEEP ORIGINAL {label}".encode("utf-8")
            victim.write_bytes(payload)
            dest.unlink()
            try:
                os.link(victim, dest)
            except OSError as exc:
                self.skipTest(f"hard links unavailable: {exc}")
            victims[label] = (victim, payload, dest)

        rerun = run_script("compile_prompt.py", str(path), "--mode", "i2v", "--output-dir", str(out), "--overwrite")
        self.assertEqual(rerun.returncode, 0, rerun.stderr)
        for label, (victim, payload, dest) in victims.items():
            with self.subTest(label=label):
                self.assertEqual(victim.read_bytes(), payload)
                self.assertNotEqual(dest.read_bytes(), payload)

    def test_require_media_env_fails_when_tools_missing(self) -> None:
        with patch.dict(os.environ, {"FRAMECRAFT_REQUIRE_MEDIA": "1"}), patch("shutil.which", return_value=None):
            with self.assertRaises(AssertionError):
                require_media_tools("ffmpeg/ffprobe missing")


class ClosedLoopTests(unittest.TestCase):
    def test_secret_redaction_and_weighted_score_parsing(self) -> None:
        cmd = ["python", "gen.py", "--api-key", "sk-12345", "--token=secret99", "--seed", "42"]
        red = closed_loop.redacted(cmd)
        self.assertEqual(red, ["python", "gen.py", "--api-key", "<redacted>", "--token=<redacted>", "--seed", "42"])

    def test_inline_credentials_and_echoed_logs(self) -> None:
        cmd = ["python", "--header", "Authorization: Bearer synthetic-value", "--seed", "42",
               "Bearer synthetic-second", "--api-key=synthetic-key", "--header=X-API-Key: synthetic-third",
               "--max-tokens", "20", "--clientSecret", "synthetic-fourth", "--label", "synthetic-value"]
        self.assertEqual(closed_loop.redacted(cmd),
                         ["python", "--header", "Authorization: <redacted>", "--seed", "42",
                          "Bearer <redacted>", "--api-key=<redacted>", "--header=X-API-Key: <redacted>",
                          "--max-tokens", "20", "--clientSecret", "<redacted>", "--label", "<redacted>"])
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            out, err = directory / "stdout", directory / "stderr"
            command = [sys.executable, "-c", "import sys; print(sys.argv[1]); print(sys.argv[1].split()[-1], file=sys.stderr)",
                       "Authorization: Bearer synthetic-echo"]
            code, _ = closed_loop.execute(command, out, err, None)
            self.assertEqual(code, 0)
            self.assertNotIn("synthetic-echo", out.read_text())
            self.assertNotIn("synthetic-echo", err.read_text())

    def config_fixture(self, directory: Path) -> dict:
        (directory / "ref.mp4").write_bytes(b"ref")
        (directory / "prompt.txt").write_text("prompt", encoding="utf-8")
        (directory / "adapter.py").write_text(
            "import json, sys; from pathlib import Path; "
            "Path(sys.argv[2]).write_text({'gen':'video','eval':json.dumps({'scores':{'semantic':0.5}}),'rewrite':'next'}[sys.argv[1]],encoding='utf-8')",
            encoding="utf-8")
        command = [sys.executable, str(directory / "adapter.py")]
        return {
            "target": {"model": "mock", "version": "test"},
            "generator": {"command": command + ["gen", "{candidate_path}"]},
            "evaluator": {"command": command + ["eval", "{score_file}"]},
            "rewriter": {"command": command + ["rewrite", "{next_prompt_file}"]},
            "score_weights": {"semantic": 1}, "candidates_per_iteration": 1,
            "max_iterations": 2, "target_score": 0.9,
        }

    def run_loop(self, directory: Path, config: dict, out_name: str = "output"):
        path = directory / "config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        output = directory / out_name
        result = run_script("closed_loop.py", "--config", str(path), "--reference", str(directory / "ref.mp4"),
                            "--prompt", str(directory / "prompt.txt"), "--output-dir", str(output))
        return result, output

    def test_missing_adapters_fail_ledger_and_candidate(self) -> None:
        for stage, expected_status in (("generator", "generation_failed"), ("evaluator", "evaluation_failed"),
                                       ("rewriter", "scored")):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as tmp:
                directory = Path(tmp)
                config = self.config_fixture(directory)
                config[stage] = {"command": [str(directory / "missing_program"), "--header",
                                              "Authorization: Bearer synthetic-ledger-token", "--seed", "42", "--label", "synthetic-ledger-token"]}
                config["target"]["note"] = "synthetic-ledger-token"
                result, output = self.run_loop(directory, config)
                self.assertNotEqual(result.returncode, 0)
                ledger_text = (output / "ledger.json").read_text(encoding="utf-8")
                ledger = json.loads(ledger_text)
                self.assertEqual(ledger["status"], "failed")
                self.assertEqual(ledger["stop_reason"], stage + "_failure")
                self.assertEqual(ledger["iterations"][0]["candidates"][0]["status"], expected_status)
                self.assertNotIn("synthetic-ledger-token", ledger_text)
                self.assertIn('"--seed"', ledger_text)
                self.assertNotIn("synthetic-ledger-token", result.stderr)
                snapshot = output / "config.lock.json"
                self.assertNotIn("synthetic-ledger-token", snapshot.read_text(encoding="utf-8"))
                self.assertEqual(ledger["locked"]["config_sha256"], hashlib.sha256(snapshot.read_bytes()).hexdigest())
                self.assertEqual(ledger["locked"]["source_config_sha256"],
                                 hashlib.sha256((directory / "config.json").read_bytes()).hexdigest())
                self.assertIn('"--seed"', snapshot.read_text(encoding="utf-8"))
                for artifact in output.rglob("*"):
                    if artifact.is_file():
                        self.assertNotIn(b"synthetic-ledger-token", artifact.read_bytes())
                self.assertTrue(any("ADAPTER START FAILED" in f.read_text(encoding="utf-8")
                                    for f in output.rglob("*.stderr.txt")))

    def test_successful_loop_scrubs_known_credential_echoes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config = self.config_fixture(directory)
            config["generator"]["command"] += ["--header", "Authorization: Bearer synthetic-run-secret"]
            config["evaluator"]["command"] += ["--label", "synthetic-run-secret"]
            adapter = directory / "adapter.py"
            with adapter.open("a", encoding="utf-8") as handle:
                handle.write("\nprint(sys.argv[-1]); print(sys.argv[-1].split()[-1], file=sys.stderr)\n")
            result, output = self.run_loop(directory, config)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("synthetic-run-secret", (directory / "config.json").read_text(encoding="utf-8"))
            for artifact in output.rglob("*"):
                if artifact.is_file():
                    self.assertNotIn(b"synthetic-run-secret", artifact.read_bytes())

    def test_failure_detail_does_not_echo_known_credential(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config = self.config_fixture(directory)
            config["generator"]["command"] += ["--token", "synthetic-error-secret"]
            config["generator"]["candidate_extension"] = "/synthetic-error-secret"
            result, output = self.run_loop(directory, config)
            self.assertNotEqual(result.returncode, 0)
            ledger = (output / "ledger.json").read_text(encoding="utf-8")
            self.assertEqual(json.loads(ledger)["stop_reason"], "invalid_candidate_extension")
            self.assertNotIn("synthetic-error-secret", ledger)
            self.assertNotIn("synthetic-error-secret", result.stderr)

    def test_oserror_without_filename_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out, err = Path(tmp) / "out", Path(tmp) / "err"
            with patch.object(closed_loop.subprocess, "run", side_effect=PermissionError(
                    13, "Permission denied", "synthetic-private-filename")):
                code, _ = closed_loop.execute(["fake"], out, err, None)
            self.assertEqual(code, 126)
            self.assertIn("PermissionError", err.read_text())
            self.assertNotIn("synthetic-private-filename", err.read_text())

    def test_invalid_numeric_config_rejected_before_running(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config = self.config_fixture(directory)
            invalid_values = [True, False, float("nan"), float("inf"), -float("inf"), 10 ** 400]
            cases = [(field, value) for field in ("max_iterations", "candidates_per_iteration", "base_seed",
                     "patience", "target_score", "min_improvement", "command_timeout_seconds")
                     for value in invalid_values]
            cases.extend(("score_weights", {"semantic": value}) for value in invalid_values)
            cases.extend([("score_weights", {"semantic": 1e308, "motion": 1e308}),
                          ("max_iterations", 1.5), ("command_timeout_seconds", 0)])
            for n, (field, value) in enumerate(cases):
                with self.subTest(field=field, value=str(value)[:30]):
                    result, output = self.run_loop(directory, dict(config, **{field: value}), f"out_{n}")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertFalse((output / "ledger.json").exists())

    def test_invalid_scores_stop_loop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config = self.config_fixture(directory)
            for n, value in enumerate([True, False, float("nan"), float("inf"), -float("inf"), 10 ** 400]):
                with self.subTest(value=str(value)[:30]):
                    score_text = json.dumps({"scores": {"semantic": value}})
                    script = "from pathlib import Path; import sys; Path(sys.argv[1]).write_text(" + repr(score_text) + ")"
                    updated = dict(config, evaluator={"command": [sys.executable, "-c", script.replace("{", "{{").replace("}", "}}"), "{score_file}"]})
                    result, output = self.run_loop(directory, updated, f"out_{n}")
                    self.assertNotEqual(result.returncode, 0)
                    ledger = json.loads((output / "ledger.json").read_text(encoding="utf-8"))
                    self.assertEqual(ledger["status"], "failed")
                    self.assertEqual(ledger["stop_reason"], "invalid_evaluation")
                    self.assertEqual(ledger["iterations"][0]["candidates"][0]["status"], "invalid_evaluation")

    def test_closed_loop_reaches_target_score_with_mock_adapters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ref = tmp_path / "ref.mp4"
            ref.write_bytes(b"fake-video-bytes")
            prompt = tmp_path / "prompt.txt"
            prompt.write_text("初始提示词", encoding="utf-8")

            gen_script = tmp_path / "mock_gen.py"
            gen_script.write_text(
                "import sys; from pathlib import Path; Path(sys.argv[1]).write_bytes(b'cand')\n",
                encoding="utf-8",
            )
            eval_script = tmp_path / "mock_eval.py"
            eval_script.write_text(
                "import json, sys; from pathlib import Path; "
                "Path(sys.argv[1]).write_text(json.dumps({'scores': {"
                "'semantic': 0.9, 'composition': 0.9, 'motion': 0.9, 'camera': 0.9, "
                "'style': 0.9, 'temporal': 0.9, 'audio': 0.9}}), encoding='utf-8')\n",
                encoding="utf-8",
            )
            cfg = {
                "target": {"model": "wan2.2-t2v", "version": "test-v1"},
                "generator": {"candidate_extension": ".mp4", "command": [sys.executable, str(gen_script), "{candidate_path}"]},
                "evaluator": {"command": [sys.executable, str(eval_script), "{score_file}"]},
                "candidates_per_iteration": 1,
                "max_iterations": 2,
                "target_score": 0.85,
            }
            cfg_path = tmp_path / "cfg.json"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
            out_dir = tmp_path / "loop_out"

            res = run_script(
                "closed_loop.py",
                "--config", str(cfg_path),
                "--reference", str(ref),
                "--prompt", str(prompt),
                "--output-dir", str(out_dir),
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            ledger = json.loads((out_dir / "ledger.json").read_text(encoding="utf-8"))
            self.assertEqual((out_dir / "config.lock.json").read_bytes(), cfg_path.read_bytes())
            self.assertEqual(ledger["locked"]["config_sha256"], ledger["locked"]["source_config_sha256"])
            self.assertEqual(ledger["status"], "complete")
            self.assertEqual(ledger["stop_reason"], "target_score_reached")
            self.assertAlmostEqual(ledger["best_aggregate"], 0.9, places=4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
