"""Exercise the source-only scene runner and real catalog, review and compose CLIs."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/scene_continuity.py"
COMPOSE = ROOT / "skills/realistic-photography/scripts/compose_contract.py"
SAMPLE = ROOT / "skills/visual-style-library/assets/salt.png"


def examples():
    return json.loads(SCRIPT.with_name("scene_examples.json").read_text(encoding="utf-8"))


class Scenes(unittest.TestCase):
    def invoke(self, *args, code=0):
        with tempfile.TemporaryDirectory() as other:
            proc = subprocess.run([sys.executable, "-B", "-X", "utf8", *map(str, args)],
                                  cwd=other, capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def record(self, script, spec, *args, code=0):
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "制作 记录.json"
            file.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8-sig" if script == SCRIPT else "utf-8")
            flags = ["--plan", file, "--json"] if script == SCRIPT else [file]
            return json.loads(self.invoke(script, *flags, *args, code=code))

    def hold(self, spec, reason, *args):
        report = self.record(SCRIPT, spec, *args, code=2)
        self.assertEqual(report["status"], "hold")
        self.assertIn(reason, report["reason"])
        self.assertNotIn("shots", report)  # No partial pass if the last shot is blocked.
        self.assertIs(report["visual_pass"], False)
        self.assertIs(report["submitted"], False)

    def test_signed_off_title_and_bed_are_not_repaired_on_reformat(self):
        spec = examples()["poster"]
        spec["brief"] += " 标题和副标的专色及各自浅底配对均已审定，不重配；只看字区外原有边框。"
        spec["look"]["reject"] = ["label-pairing"]
        spec["carriers"] = {"title": "横版文字区外边框", "mobile": "手机文字区外边框"}
        for shot in spec["shots"]:
            shot["direction"] = "只检查字区外框层次，原字、字色和现有字底不变"
        self.hold(spec, "no_safe_match")

    def test_authored_pairs_against_independent_expectations(self):
        # No candidate IDs are sent to pick; these expectations live outside the briefs.
        cases = {
            "product": ("product-neutral product-neutral", "product-color-fidelity", "base edge"),
            "actor": ("night-mixed night-mixed", "skin-cross-illuminants", "street counter"),
            "reverse": ("sequence sequence sequence", "shot-color-continuity", "wall wall table"),
            "location": ("sequence-time sequence-time", "receiver-rebinding", "slope bank"),
            "poster": ("type vertical-copy", "graphic-text-readability", "title mobile"),
            "animation": ("animation-dawn animation-dawn", "medium-abstraction", "sky hill"),
            "reference": ("salt salt", "local-vs-global", "sea cabin"),
            "ceramic": ("high-key-studio high-key-studio", "highlight-rolloff-principle", "foot lip"),
            "arc": ("narrative-arc narrative-arc narrative-arc", "shot-color-continuity", "corridor panel floor"),
            "match": ("match-cut match-cut", "shot-color-continuity", "wood desk"),
        }
        self.assertEqual(set(examples()), set(cases))
        for name, (palette, review, paint) in cases.items():
            with self.subTest(case=name):
                spec = examples()[name]
                ref = ["--reference", SAMPLE] if name == "reference" else []
                data = json.loads(self.invoke(SCRIPT, "--example", name, "--json", *ref))
                self.assertEqual(data["status"], "plan_only")
                self.assertIs(data["visual_pass"], False)
                self.assertIs(data["submitted"], False)
                self.assertEqual(data["review"]["id"].split(".")[-1], review)
                self.assertTrue(data["review"]["check"] and data["review"]["repair"])
                if name in {"ceramic", "animation"}:
                    pending = data["review"]["pending"]
                    self.assertEqual(pending["status"], "needs_evidence")
                    expected = ({"character-model", "scene-palette", "cut-pair"} if name == "animation"
                                else {"reference-frame", "capture-latitude", "finish-reference"})
                    self.assertEqual(set(pending["missing_evidence"]), expected)
                shots = data["shots"]
                self.assertEqual([s["choice"]["id"] for s in shots], palette.split())
                self.assertEqual(len(shots), len(spec["shots"]))
                self.assertGreater(len({s["fields"]["light_ledger"][0]["description"] for s in shots}), 1)
                for index, shot in enumerate(shots):
                    fields, claim = shot["fields"], spec["shots"][index]
                    self.assertEqual(fields["environment"], claim["scene"])
                    self.assertEqual(fields["light_ledger"][0]["description"], claim["light"])
                    self.assertEqual(fields["capture_profile"]["framing"], claim["framing"])
                    virtual = name in {"poster", "animation", "reference"}
                    self.assertEqual(fields["capture_profile"]["mode"], "virtual" if virtual else "physical_photo")
                    style = fields["style_intent"]
                    self.assertEqual(style["palette"], palette.split()[index])
                    self.assertEqual(style["carrier"], paint.split()[index])
                    self.assertEqual(style["review"], data["review"]["id"])
                    scope = fields["edit_scope"]
                    self.assertEqual(scope["preserve"], spec["locks"])
                    self.assertEqual(scope["reject"], spec["look"].get("reject", []))
                    self.assertIn(style["carrier"], scope["permitted"])
                    self.assertNotIn(style["carrier"], scope["preserve"])
                    proof = shot["choice"]["decisive_evidence"]
                    self.assertEqual(set(proof["protected_locks"]), set(scope["preserve"]))
                    if name == "reference":
                        self.assertEqual(fields["reference_source"],
                                         {"role": "style", "id": "B", "sha256": sha256(SAMPLE.read_bytes()).hexdigest()})
                    else:
                        self.assertNotIn("reference_source", fields)
                    if name == "poster":
                        self.assertEqual(scope["excluded"], ["medium.relation.smoke"])
                        self.assertIn("回声  A", scope["preserve"]["text"])
                    if name == "product":
                        alt = shot["choice"]["constraint_comparison"]
                        self.assertEqual(alt["id"], "pack-gloss")
                        reasons = {r["code"]: r["values"] for r in alt["reasons"]}
                        self.assertIn("white-bg", reasons["unprotected_lock"])
                        self.assertIn("dark-background", reasons["excluded_effect"])

    def test_readable_output_not_a_provider_payload(self):
        result = self.invoke(SCRIPT, "--example", "poster")
        for phrase in ("未生成、未验图", "回声  A", "明确排除：烟雾", "16:9", "9:16", "成片后复核"):
            self.assertIn(phrase, result)
        self.assertFalse(result.startswith("{"))
        self.assertNotRegex(result, r"--(ar|seed|v)\b|model_id|API_KEY")

    def test_one_shot_checks_alone_do_not_compare_title_literals(self):
        p = examples()["poster"]
        original = p["locks"]["text"]
        changed = original.replace("  ", " ")
        self.assertNotEqual(original, changed)
        # Both are valid in isolation; compose has no earlier lock unless the caller supplies it.
        for title in [original, changed]:
            result = self.record(COMPOSE, {
                "claims": [{"field": "style_intent", "role": "style", "value": {"medium": "other"}},
                           {"field": "edit_scope", "role": "user", "value": {"preserve": {"text": title}}}],
                "execution": {"track": "prompt_only", "capability": "D"},
            })
            self.assertEqual(result["status"], "ready_for_prompt")
        p["shots"][1]["overrides"] = {"text": changed}
        self.hold(p, "edit_scope: missing or changed locked field")

    def test_no_palette_by_default_or_for_missing_facts(self):
        p = examples()["actor"]
        p["look"]["facts"] = []
        self.hold(p, "needs_evidence")
        p["look"]["without"] = ["two-practicals"]
        self.hold(p, "no_safe_match")
        p = examples()["product"]
        p["look"]["reject"].append("light-background")
        self.hold(p, "no_safe_match")

    def test_three_stage_look_needs_both_directions_not_just_changing_mood(self):
        for conflict, beats, colors in (
                ("cool-neutral-local-warm", ["担心迟到", "听到同伴回应", "轻松进场"], ["暖琥珀", "中性", "冷灰"]),
                ("tension-to-release", ["轻松候场", "听见异响", "紧张僵住"], ["冷灰", "中性", "局部暖土色"])):
            with self.subTest(conflict=conflict):
                plan = examples()["arc"]
                plan["brief"] = "；".join(beats) + "。仅背景：" + "、".join(colors)
                for shot, beat, color in zip(plan["shots"], beats, colors):
                    shot.update(beat=beat, direction=color)
                plan["look"]["facts"].remove(conflict)
                self.hold(plan, "needs_evidence")
                plan["look"]["without"] = [conflict]
                self.hold(plan, "no_safe_match")

    def test_arc_approval_belongs_to_the_entire_cut_not_to_local_variants(self):
        p = examples()["arc"]
        p["look"]["reject"] = ["stage-progression"]
        self.hold(p, "no_safe_match")
        p = examples()["arc"]
        p["look"]["facts"].remove("cool-neutral-local-warm")
        for shot in p["shots"]:
            shot["variant"] = {"facts": ["cool-neutral-local-warm"]}
        self.hold(p, "全片")
        p = examples()["arc"]
        p["look"]["facts"].append("match-anchor")
        p["shots"][-1]["variant"] = {"intent": "same-anchor"}
        self.hold(p, "全片")
        p = examples()["arc"]
        del p["look"]["arc_approval"]
        self.hold(p, "needs_evidence")
        p = examples()["arc"]
        p["shots"].reverse()
        self.hold(p, "镜序")
        p = examples()["arc"]
        p["shots"][-1]["paint"] = "corridor"  # Valid elsewhere, not in the last frame.
        self.hold(p, "第 3 镜")
        p = examples()["arc"]
        p["shots"][-1]["overrides"] = {"skin": "脸颊加暖"}
        self.hold(p, "第 3 镜：edit_scope")

    def test_three_stage_permission_is_background_only_and_shot_local(self):
        p = examples()["arc"]
        p["carriers"].update({"global": "全画面", "other": "未获准的道具"})
        for shot, expected in zip(self.record(SCRIPT, p)["shots"], p["shots"]):
            key = expected["paint"]
            self.assertEqual(shot["fields"]["edit_scope"]["permitted"], {key: p["carriers"][key]})
        for key, label in ((" Ｇｌｏｂａｌ ", "全幅"), ("foreground", "琴盒前景"), ("subject", "演员"),
                           ("product", "瓶身"), ("alias", "全画面（包括人物和窗光）"),
                           ("skin", "面颊"), ("lighting", "窗光")):
            with self.subTest(key=key):
                p = examples()["arc"]
                p["carriers"][key] = label
                p["shots"][-1]["paint"] = p["look"]["arc_approval"][-1]["paint"] = key
                self.hold(p, "锁定" if key in p["locks"] else "获准背景")
        p = examples()["arc"]
        p["look"]["without"] = ["colored-background"]
        self.hold(p, "no_safe_match")

    def test_reviewed_arc_compares_the_actual_handoff_not_the_brief(self):
        with tempfile.TemporaryDirectory() as td:
            prior = Path(td) / "上一版回执.json"
            raw = self.invoke(SCRIPT, "--example", "arc", "--json")
            prior.write_text(raw, encoding="utf-8")
            flags = ("--reviewed-arc", prior)
            plan = examples()["arc"]
            plan["brief"] = plan["brief"].replace("独奏家", "小提琴手林黎")
            plan["locks"] = dict(reversed(plan["locks"].items()))
            plan["carriers"]["global"] = "全画面"  # Not passed on to any shot.
            checked = self.record(SCRIPT, plan, *flags)
            self.assertEqual(checked["arc_comparison"], "unchanged")
            self.assertEqual(checked["status"], "plan_only")
            self.assertEqual(checked["shots"][-1]["fields"]["edit_scope"]["permitted"], {"floor": "门内木地板"})
            for key, value, label in (("framing", "只留手指与门把的特写，地板出画", "机位"),
                                      ("beat", "他僵住，紧张达到顶点", "节拍"),
                                      ("direction", "保留冷蓝色", "承色区或色向")):
                with self.subTest(field=key):
                    p = examples()["arc"]
                    p["shots"][-1][key] = value
                    self.hold(p, "第 3 镜" + label, *flags)
            p = examples()["arc"]
            p["carriers"]["floor"] = "琴盒的木质饰面"  # Same ID, different receiver.
            self.hold(p, "获准区域", *flags)
            self.assertEqual(prior.read_text(encoding="utf-8"), raw)

    def test_reviewed_arc_never_grants_permission_or_restores_old_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            prior = Path(td) / "prior.json"
            flags = ("--reviewed-arc", prior)
            valid = self.record(SCRIPT, examples()["arc"])
            prior.write_text(json.dumps(valid), encoding="utf-8")
            for fact in ("cool-neutral-local-warm", "tension-to-release", "arc-background-approved"):
                p = examples()["arc"]
                p["look"]["facts"].remove(fact)
                self.hold(p, "needs_evidence", *flags)
            self.hold(examples()["match"], "仅用于三幕", *flags)
            p = examples()["arc"]
            p["reference"] = examples()["reference"]["reference"]
            self.hold(p, "参考或交接字段", *flags, "--reference", SAMPLE)
            prior.write_text(json.dumps(self.record(SCRIPT, p, "--reference", SAMPLE)), encoding="utf-8")
            self.hold(examples()["arc"], "参考或交接字段", *flags)
            self.hold(p, "缺指定参考", *flags)
            for broken in (None, p, {**valid, "submitted": 0}, {**valid, "shots": [None] * 3}):
                prior.write_text(json.dumps(broken), encoding="utf-8")
                self.hold(examples()["arc"], "回执", *flags)
            valid["shots"][-1]["choice"]["decisive_evidence"]["confirmed_facts"].remove("tension-to-release")
            prior.write_text(json.dumps(valid), encoding="utf-8")
            self.hold(examples()["arc"], "选卡依据", *flags)

    def test_reviewed_arc_accepts_term_reordering_but_not_removed_vetoes(self):
        plan = examples()["arc"]
        plan["look"].update(reject=["signal-red", "temporal-shift"], without=["snow-existing", "night-sodium"])
        with tempfile.TemporaryDirectory() as td:
            prior = Path(td) / "prior.json"
            flags = ("--reviewed-arc", prior)
            prior.write_text(json.dumps(self.record(SCRIPT, plan)), encoding="utf-8")
            for key in ("facts", "reject", "without"):
                plan["look"][key].reverse()
            matched = self.record(SCRIPT, plan, *flags)
            self.assertEqual(matched["arc_comparison"], "unchanged")
            prior.write_text(json.dumps(matched), encoding="utf-8")
            path = Path(td) / "current.json"
            path.write_text(json.dumps(plan), encoding="utf-8")
            self.assertIn("三幕交接字段", self.invoke(SCRIPT, "--plan", path, *flags))
            plan["look"]["reject"].pop()
            self.hold(plan, "保护项", *flags)

    def test_red_receiver_is_shot_local_and_cannot_override_a_shared_veto(self):
        p = {
            "brief": "夜场放映，只有放映机刻度可留红，切镜不补红点。",
            "medium": "film", "query": "受光区重新绑定", "review": "transfer.rule.receiver-rebinding",
            "locks": {"geometry": "保持各镜裁切", "lighting": "不加灯", "time": "夜场"},
            "look": {"task": "night", "intent": "red-signal", "facts": ["red-receiver"]},
            "carriers": {"mark": "机身刻度", "cloth": "椅背暗部"},
            "shots": [
                {"id": "A", "scene": "放映室", "beat": "胶片转动", "framing": "机身近景",
                 "light": "台灯照到刻度", "paint": "mark", "direction": "只留刻度一点红"},
                {"id": "B", "scene": "观众席", "beat": "观众坐定", "framing": "椅背中景，机身出画",
                 "light": "银幕反光扫过椅背", "paint": "cloth", "direction": "暗面分层，不加红点"},
            ],
        }
        self.hold(p, "variant.facts")
        p["shots"][0]["variant"] = {"facts": ["red-receiver"]}
        self.hold(p, "variant.facts")
        del p["look"]["facts"]
        self.hold(p, "needs_evidence")
        p["shots"][1].update(framing="透过放映窗仍见刻度", light="原台灯照到刻度",
                             paint="mark", direction="保留同一红点", variant={"facts": ["red-receiver"]})
        result = self.record(SCRIPT, p)
        self.assertEqual([s["choice"]["id"] for s in result["shots"]], ["ember", "ember"])
        p["look"]["without"] = ["red-receiver"]
        self.hold(p, "without")

    def test_changed_backdrop_reverses_the_decision_without_recoloring_the_bottle(self):
        p = examples()["product"]
        p["brief"] = "同款及同一色样改拍暗幕镜面广告，禁止亮底。"
        del p["locks"]["white-bg"]
        p["look"]["reject"] = ["light-background"]
        for shot in p["shots"]:
            shot["scene"] = shot["scene"].replace("白幕", "暗幕")
        p["shots"][1]["direction"] = "用窄灰边分离暗幕，暖光不进标签"
        shots = self.record(SCRIPT, p)["shots"]
        for shot in shots:
            self.assertEqual(shot["choice"]["id"], "pack-gloss")
            self.assertEqual(shot["fields"]["edit_scope"]["preserve"], p["locks"])
        p["look"]["reject"] = []
        self.hold(p, "needs_choice")

    def test_product_cannot_become_an_environment_paint_surface(self):
        p = examples()["product"]
        p["shots"][1]["paint"] = "product"
        self.hold(p, "第 2 镜没有获准")
        p["carriers"][" Ｐroduct "] = "瓶身"
        self.hold(p, "锁定区域重合")

    def test_dark_plate_preference_is_not_a_cross_shot_clearance(self):
        plan = examples()["poster"]
        plan["brief"] = "横竖两版海报，深色仅给原有不透明字条，保留演员和票面。"
        plan["look"] = {"task": "graphic", "intent": "graphics-readability",
                        "facts": ["stable-type-zone", "opaque-background", "dark-info-plate"]}
        for shot in plan["shots"]:
            shot["direction"] = "仅原条深底反白"
        last = plan["shots"][1]
        del last["variant"]
        # These dedicated or independently narrowed routes were already unambiguous.
        for route in ("dark-label-plate", "reject-light", "label", "animation"):
            with self.subTest(route=route):
                scene = json.loads(json.dumps(plan))
                if route == "dark-label-plate":
                    scene["look"]["intent"] = route
                elif route == "reject-light":
                    scene["look"]["reject"] = ["light-background"]
                elif route == "label":
                    scene["locks"]["label"] = "原有标签分组不变"
                else:
                    scene["medium"] = route
                self.assertEqual([s["choice"]["id"] for s in self.record(SCRIPT, scene)["shots"]],
                                 ["dark-info", "dark-info"])

        plan["carriers"]["foreground"] = "前景"
        last.update(framing="信息条已出画，前景是车票", paint="foreground", direction="前景压暗")
        self.hold(plan, "逐镜确认字槽")
        plan["look"]["intent"] = "dark-label-plate"
        last["variant"] = {"intent": "graphics-readability"}
        self.hold(plan, "逐镜确认字槽")
        # With a neutral lock, only the vertical light plate was a viable alternative.
        plan["locks"]["neutral"] = "票面中性"
        last["variant"]["facts"] = ["vertical-frame"]
        self.hold(plan, "逐镜确认字槽")

    def test_material_locked_side_drape_is_not_a_sequence_clearance(self):
        p = {
            "brief": "镜面铝壳香水礼盒两镜，不改亮带与标签。",
            "medium": "film", "query": "商品本色", "review": "perception.concept.product-color-fidelity",
            "look": {"task": "commercial", "intent": "gloss-label",
                     "facts": ["brand-approved", "specular-pack", "colored-background"],
                     "without": ["translucent-pack"], "reject": ["light-background"]},
            "locks": {"product": "铝壳本色", "material": "亮带的位置、宽度与颜色不变",
                      "brand": "金标原色", "text": "刻字「DAY  12」", "lighting": "固定顶光",
                      "geometry": "盒盖完整", "neutral": "灰台中性"},
            "carriers": {"drape": "侧幕", "foreground": "前景"},
            "shots": [
                {"id": "A", "scene": "柜台", "beat": "认商标", "framing": "正面，盒盖留白",
                 "paint": "drape", "direction": "只压暗侧幕", "light": "冷柔顶光"},
                {"id": "B", "scene": "斜侧", "beat": "读刻字", "framing": "特写，侧幕出画",
                 "paint": "foreground", "direction": "压暗前景", "light": "原冷柔顶光"},
            ],
        }
        self.hold(p, "逐镜")
        # A matching region name still doesn't establish shot-by-shot consent.
        p["shots"][1].update(framing="侧幕在左", paint="drape", direction="只压暗侧幕")
        self.hold(p, "逐镜")
        del p["locks"]["material"]
        self.assertEqual([s["choice"]["id"] for s in self.record(SCRIPT, p)["shots"]], ["pack-gloss"] * 2)

    def test_later_shot_must_not_drop_a_shared_veto(self):
        p = examples()["poster"]
        p["shots"][1]["variant"]["reject"] = []
        self.hold(p, "未处理字段")
        p = examples()["reverse"]
        p["shots"][-1]["overrides"] = {"geometry": "北侧反打，岚看向画右"}
        self.hold(p, "第 3 镜：edit_scope")

    def test_missing_or_changed_attachment_scope(self):
        p = examples()["reference"]
        self.hold(p, "缺指定参考")
        self.hold(p, "参考内容与指定原件不同", "--reference", SAMPLE.with_name("salt-tone.png"))
        p["shots"][1]["role"] = "subject"
        self.hold(p, "reference_source: missing or changed locked field", "--reference", SAMPLE)
        self.hold(examples()["poster"], "未分配用途", "--reference", SAMPLE)

    def test_diagnostic_with_missing_exclusion_or_ambiguous_intent(self):
        p = examples()["poster"]
        del p["exclude"]
        self.hold(p, "排除项")
        p = examples()["reverse"]
        p["query"] = "对色"
        self.hold(p, "诊断缺失或有多义")

    def test_incomplete_or_unhandled_input_is_not_generation(self):
        p = examples()["match"]
        p["shots"][1]["id"] = " ｆ "
        self.hold(p, "镜号重复")
        self.hold({**examples()["actor"], "seed": 1234}, "未处理字段")
        self.hold({**examples()["actor"], "medium": None}, "未明确媒介")
        self.hold({**examples()["location"], "shots": []}, "至少两镜")


if __name__ == "__main__":
    unittest.main()
