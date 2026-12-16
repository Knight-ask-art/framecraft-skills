"""Real search entry: bounded filter design advice, not visual or host acceptance."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SEARCH = ROOT / "skills/lighting-design/scripts/knowledge_base.py"
NIGHT = "给夜景人像加滤镜，灯柔一点但人物别糊、别变黄"
BLOOM = "filter.post.bloom"


class FilterBrief(unittest.TestCase):
    def search(self, text, *args, medium="photo", domain="filter"):
        cmd = [sys.executable, "-B", str(SEARCH), "search", text, "--medium", medium, *args]
        if domain:
            cmd += ["--domain", domain]
        p = subprocess.run(cmd, check=True, capture_output=True, encoding="utf-8")
        out = json.loads(p.stdout)
        ids = [item["entry"]["id"] for item in out["matches"]]
        self.assertTrue(set(ids).isdisjoint(out["excluded_candidates"]))
        return out, ids

    def test_director_reaches_filter_decision(self):
        skills = ROOT / "skills"
        matrix = (skills / "framecraft/references/routing-matrix.md").read_text(encoding="utf-8")
        self.assertRegex(matrix, r"滤镜.*skills/lighting-design/SKILL.md")
        lighting = skills / "lighting-design"
        self.assertIn("references/knowledge-system.md#滤镜取舍",
                      (lighting / "SKILL.md").read_text(encoding="utf-8"))
        guide = (lighting / "references/knowledge-system.md").read_text(encoding="utf-8")
        self.assertIn("## 滤镜取舍", guide)
        self.assertIn('search "' + NIGHT + '" --domain filter --medium photo', guide)

    def test_existing_lamp_not_whole_frame(self):
        result, ids = self.search(NIGHT)
        self.assertEqual(ids, [])
        self.assertEqual(result["exact_matches"], [])
        self.assertTrue(result["intent_review_required"])
        for term in ("布光", "亮边", "眼", "肤色", "耳颈", "黄", "不加"):
            self.assertIn(term, result["note"])
        backlit, ids = self.search("逆光海报加点滤镜，窗沿亮边柔一点，原字「海风」必须清楚", "--summary")
        self.assertEqual(ids, [])
        for term in ("亮边", "原字", "不加"):
            self.assertIn(term, backlit["note"])

    def test_local_sign_edge_is_not_source_softness(self):
        note, ids = self.search("要原光线，只做灯牌亮边，能加滤镜让亮边柔一点吗？")
        self.assertEqual(ids, [])
        self.assertIn("原字", note["note"])
        point, ids = self.search("让灯点边缘柔一点")
        self.assertEqual(ids, [])
        self.assertIn("亮芯", point["note"])
        face, ids = self.search("这张只柔灯牌外缘，脸不要改")
        self.assertEqual(ids, [])
        self.assertIn("眼睛", face["note"])
        self.assertIn("亮芯", face["note"])
        source, ids = self.search("参考图只借构图，这张只柔灯牌外缘，原字别改")
        self.assertEqual(ids, [])
        self.assertIn("只改当前图", source["note"])
        self.assertIn("参考不继承光色或滤镜", source["note"])
        self.assertIn("原字", source["note"])
        for text, cue in (
            ("加滤镜能把灯光变柔吗？", "布光"),
            ("只想让现场灯更柔，能加滤镜吗？", "布光"),
            ("加滤镜柔化现场主光，灯柔一点", "布光"),
            ("只有人脸的明暗交界太硬，想加滤镜让主灯柔一点", "布光"),
            ("想让灯柔一点，原本投影太硬，可以用滤镜吗", "布光"),
            ("只是评估：给夜景人像加滤镜，灯柔一点", "只复核"),
            ("原片说“加滤镜”，灯柔一点", "只复核"),
        ):
            with self.subTest(text=text):
                out, ids = self.search(text)
                self.assertEqual(ids, [])
                self.assertIn(cue, out["note"])

    def test_holds_not_a_preset(self):
        for text, cue in (
            ("白底商品加个电影滤镜，白瓷和品牌色不变，包装小字清楚", "不加"),
            ("不加滤镜", "不加"),
            ("参考图只借滤镜调色，不继承主光和人物", "主光"),
            ("只调局部灯亮度，柔不糊", "亮度"),
            ("给人像加个好看的滤镜，肤色不要动", "？"),
            (NIGHT + "，不要数字泛光", "不加"),
            ("让灯点边缘柔一点，但不要泛光", "不加"),
            ("这里只保原光，只让灯点边缘柔一点但不希望有泛光", "不加"),
            ("参考图怎么做到让灯点边缘柔一点的？不处理这张", "未明确"),
            ("参考图只借造型，照片已经把滤镜用来让灯点边缘柔一点", "未明确"),
            ("保留字幕‘让灯点边缘柔一点’，不改其它", "只复核"),
            ("参考图只借构图，保留字幕‘这张只柔灯牌外缘’，原字别改", "只复核"),
            ("让灯点边缘柔一点，泛光就别上了", "不加"),
            ("让灯点边缘柔一点，后期不允许", "不加"),
            ("只检查让灯点边缘柔一点是否导致脸糊", "只复核"),
            ("旧提示让灯点边缘柔一点，本次不改", "不改"),
            ("上张加滤镜灯柔了，这张不要改", "不改"),
            ("上张加滤镜让灯点边缘柔一点，这张不要改", "不改"),
            ("参考图加滤镜后灯柔一点，只借构图", "构图"),
            ("参考图加滤镜让灯点边缘柔一点，只借构图", "构图"),
            ("只查加滤镜让灯柔一点是不是导致人物糊的原因", "只复核"),
            ("只查加滤镜让灯点边缘柔一点是不是导致人物糊的原因", "只复核"),
            (NIGHT + "，别加滤镜", "不加"),
            ("只分析滤镜，灯柔一点有效吗？", "只复核"),
            ("海报上只写「加滤镜，灯柔一点」", "只复核"),
            ("给夜景人像加黑柔滤镜，灯柔一点", "先不加"),
            (NIGHT + "，但没有独立的亮区", "不加"),
        ):
            with self.subTest(text=text):
                out, ids = self.search(text)
                self.assertEqual(ids, [])
                self.assertTrue(out["intent_review_required"])
                self.assertIn(cue, out["note"])
        browse, ids = self.search("滤镜", "--limit", "1")
        self.assertTrue(ids)  # Browsing a category is not choosing the first item.
        self.assertTrue(browse["intent_review_required"])
        self.assertIn("？", browse["note"])

    def test_negation_note_preserves_baseline_candidates_and_exclusions(self):
        for text, retained, old_excluded in (
            ("加数字泛光别让招牌字糊掉", BLOOM, []),
            ("保留数字泛光不要删", BLOOM, []),
            ("用光学扩散滤镜别动颜色", "filter.capture.optical-diffusion", []),
            ("用数字泛光不要加胶片光晕", BLOOM, ["filter.imaging.halation"]),
            (NIGHT + "，但数字泛光不要用", BLOOM, []),
            ("给现稿的灯点边缘加滤镜让亮边柔一点，但数字泛光不要用", BLOOM, []),
        ):
            with self.subTest(text=text):
                data, ids = self.search(text)
                self.assertEqual(ids, [retained])
                self.assertEqual(data["excluded_candidates"], old_excluded)
                self.assertIn("不要把检索候选当成采用", data["note"])
                self.assertTrue(data["intent_review_required"])

    def test_context_filters_before_advice(self):
        for options in (["--stage", "capture"], ["--slot", "film-imaging"],
                        ["--use", "simulation"], ["--dimension", "color"]):
            with self.subTest(options=options):
                out, ids = self.search("让灯点边缘柔一点", *options)
                self.assertEqual(ids, [])
                self.assertTrue(out["intent_review_required"])
        self.assertEqual(self.search("让灯点边缘柔一点", medium="lineart")[1], [])
        self.assertEqual(self.search("让灯点边缘柔一点", domain=None)[1], [])

    def test_named_mechanisms_are_not_swapped(self):
        for name, key in (("光学扩散滤镜", "filter.capture.optical-diffusion"),
                          ("胶片光晕", "filter.imaging.halation"), ("数字泛光", BLOOM)):
            with self.subTest(label=name):
                exact, ids = self.search(name)
                self.assertEqual(exact["exact_matches"], [key])
                self.assertEqual(ids, [key])
                brief, ids = self.search(NIGHT.replace("滤镜", name), "--limit", "1")
                self.assertEqual(ids, [key])
                self.assertEqual(brief["exact_matches"], [])
        brand, _ = self.search("Black Pro-Mist")
        self.assertEqual(brand["exact_matches"], [])
