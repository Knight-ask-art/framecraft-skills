"""Exercise the local card builder and the downloadable palette library."""
import json
import importlib.util
from unittest.mock import patch, Mock
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageColor


SKILL = Path(__file__).resolve().parents[1] / "skills/visual-style-library"
SAMPLE = {"id": "sample-v1", "name": "海雾",
          "colors": ["#263544", "#829FA6", "#E4E5DB"], "weights": [25, 55, 20]}


class StyleCards(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.catalog = Path(folder.name) / "my-card.json"
        self.dest = Path(folder.name) / "my-card-v1"

    def build(self, cards=None, *, encoding="utf-8", force=False, code=0):
        args = [sys.executable, "-B", "scripts/render.py", "--destination", str(self.dest)]
        if cards is not None:
            self.catalog.write_text(json.dumps(cards, ensure_ascii=False), encoding=encoding)
            args.extend(["--catalog", str(self.catalog)])
        if force:
            args.append("--force")
        result = subprocess.run(args, cwd=SKILL, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def outputs(self):
        return {file.name: file.read_bytes() for file in self.dest.glob("*.png")}

    def lookup(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", "scripts/catalog.py", *args], cwd=SKILL,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout if code == 0 else result.stderr

    def test_windows_utf8_bom_catalog(self):
        self.build([SAMPLE], encoding="utf-8-sig")
        self.assertEqual(set(self.outputs()), {"sample-v1.png", "sample-v1-tone.png"})
        with Image.open(self.dest / "sample-v1.png") as flat:
            self.assertEqual(flat.getpixel((249, 0)), (38, 53, 68))
            self.assertEqual(flat.getpixel((250, 0)), (130, 159, 166))
            self.assertEqual(flat.getpixel((800, 0)), (228, 229, 219))

    def test_alpha_swatches_are_rgb_in_flat_and_tone_exports(self):
        self.build([dict(SAMPLE, colors=["#00000001", "rgba(255,255,255,127)"], weights=[50, 50])])
        with Image.open(self.dest / "sample-v1.png") as flat, Image.open(self.dest / "sample-v1-tone.png") as tone:
            self.assertEqual(flat.mode, "RGB")
            self.assertEqual(tone.mode, "RGB")
            for im in (flat, tone):
                self.assertEqual(im.getpixel((0, 0)), (0, 0, 0))
                self.assertEqual(im.getpixel((999, 0)), (255, 255, 255))
                self.assertEqual(len(im.getpixel((499, 0))), 3)
            self.assertEqual(tone.getpixel((499, 0)), (185,) * 3)

    def test_import_render_does_not_reconfigure_host_streams(self):
        spec = importlib.util.spec_from_file_location("render_import_test", SKILL / "scripts/render.py")
        module = importlib.util.module_from_spec(spec)
        with patch.object(sys, "stdout", Mock()) as stdout, patch.object(sys, "stderr", Mock()) as stderr:
            spec.loader.exec_module(module)
            stdout.reconfigure.assert_not_called()
            stderr.reconfigure.assert_not_called()

    def test_windows_device_names_rejected_before_writing_on_all_platforms(self):
        for key in ("con", "prn", "nul", "aux", "com1", "com9", "lpt1", "lpt9"):
            with self.subTest(key=key):
                error = self.build([SAMPLE, dict(SAMPLE, id=key)], code=2)
                self.assertIn("reserved Windows device name", error)
                self.assertFalse(self.dest.exists())
        self.build([dict(SAMPLE, id="con-tone")])

    def test_relative_luminance_requires_exact_rgb_hex(self):
        spec = importlib.util.spec_from_file_location("selection_color_test", SKILL / "scripts/selection.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.relative_luminance("#000000"), 0)
        self.assertAlmostEqual(module.relative_luminance("#FFFFFF"), 1)
        for color in ("FF0000", "#FFF", "#FF000000", "#00 000", "#GG0000", " #123456", None, 123):
            with self.subTest(color=color), self.assertRaisesRegex(ValueError, "RRGGBB"):
                module.relative_luminance(color)

    def test_flat_and_tone_output_names_must_be_distinct(self):
        pair = [SAMPLE, dict(SAMPLE, id="sample-v1-tone")]
        for force in (False, True):
            self.assertIn("sample-v1-tone.png", self.build(pair, force=force, code=2))
            self.assertFalse(self.outputs())
        pair[1]["id"] = "sample-v2"
        self.build(pair)
        self.assertEqual(len(self.outputs()), 4)
        self.assertIn("--force", self.build(pair, code=2))
        self.build(pair, force=True)

    def test_weights_are_integer_percentages_not_ratios(self):
        for weights in ([25, 55, 30], [25.5, 54.5, 20], [True, 79, 20]):
            with self.subTest(weights=weights):
                self.assertIn("weights", self.build([dict(SAMPLE, weights=weights)], force=True, code=2))
                self.assertFalse(self.outputs())

    def test_bad_second_palette_does_not_replace_first_export(self):
        second = dict(SAMPLE, id="sample-v2")
        self.build([SAMPLE, second])
        original = self.outputs()
        changed = dict(SAMPLE, colors=SAMPLE["colors"][::-1])
        typo = dict(second, colors=["#263544", "#829GA6", "#E4E5DB"])
        error = self.build([changed, typo], force=True, code=2)
        self.assertIn("sample-v2", error)
        self.assertEqual(self.outputs(), original)
        self.build([changed, second], force=True)
        self.assertNotEqual(self.outputs()["sample-v1.png"], original["sample-v1.png"])

    def test_tone_keeps_weighted_plateaus_with_local_monotonic_transitions(self):
        self.build()
        catalog = json.loads((SKILL / "assets/cards.json").read_text(encoding="utf-8"))
        for card in catalog:
            with self.subTest(card=card["id"]), Image.open(self.dest / (card["id"] + "-tone.png")) as im:
                row = [im.getpixel((x, 0)) for x in range(1000)]
                colors = [ImageColor.getrgb(color) for color in card["colors"]]
                weights = card["weights"]
                self.assertEqual((row[0], row[-1]), (colors[0], colors[-1]))
                edge = 0
                for i, (color, weight) in enumerate(zip(colors, weights)):
                    left = min(3, 0.2 * min(weights[i - 1], weight)) if i > 0 else 0
                    right = min(3, 0.2 * min(weight, weights[i + 1])) if i + 1 < len(weights) else 0
                    plateau = [p for x, p in enumerate(row)
                               if edge + left <= x * 100 / 999 <= edge + weight - right]
                    self.assertGreaterEqual(len(plateau), int(weight * 6) - 1)
                    self.assertEqual(set(plateau), {color})
                    edge += weight
                    if right:
                        transition = [p for x, p in enumerate(row) if abs(x * 100 / 999 - edge) < right]
                        self.assertGreater(len(set(transition)), 2)
                        for channel, start, end in zip(zip(*transition), color, colors[i + 1]):
                            self.assertTrue(all(min(start, end) <= v <= max(start, end) for v in channel))
                            self.assertEqual(list(channel), sorted(channel, reverse=end < start))

    def test_tone_blends_black_to_white_in_linear_srgb(self):
        self.build([dict(SAMPLE, colors=["#000000", "#FFFFFF"], weights=[50, 50])])
        with Image.open(self.dest / "sample-v1-tone.png") as im:
            # A halfway linear-light blend encodes as sRGB 188, not encoded RGB 128.
            self.assertEqual(im.getpixel((499, 0)), (185,) * 3)
            self.assertEqual(im.getpixel((500, 0)), (190,) * 3)

    def test_lookup_returns_exact_local_attachments(self):
        matches = json.loads(self.lookup("list", "--task", "commercial", "--medium", "photo"))
        self.assertEqual(matches["status"], "matches")
        self.assertTrue({"food", "product-neutral", "pack-gloss", "food-fresh"}
                        <= {card["id"] for card in matches["cards"]})
        matches = json.loads(self.lookup("list", "--task", "commercial", "--medium", "design"))
        self.assertTrue({"product-neutral", "pack-gloss"} <= {card["id"] for card in matches["cards"]})
        result = json.loads(self.lookup("show", "night-mixed"))
        self.assertEqual(result["files"], {"flat": "assets/night-mixed.png", "tone": "assets/night-mixed-tone.png"})
        self.assertEqual(result["selection"]["near"]["id"], "dusk")
        for file in result["files"].values():
            self.assertTrue((SKILL / file).is_file())

    def test_lookup_no_match_is_not_a_fallback(self):
        result = json.loads(self.lookup("list", "--task", "portrait", "--medium", "animation"))
        self.assertEqual(result, {"status": "no_match", "cards": []})
        self.assertIn("unknown card id", self.lookup("show", "not-a-card", code=2))

    def select(self, task, medium, intent=None, **constraints):
        record = {"task": task, "medium": medium, **constraints}
        if intent is not None:
            record["intent"] = intent
        self.catalog.write_text(json.dumps(record), encoding="utf-8")
        return json.loads(self.lookup("pick", "--brief", str(self.catalog)))

    def test_product_locks_override_appealing_glossy_packaging(self):
        result = self.select("commercial", "photo", "product-color-control",
                             facts=["brand-approved", "specular-pack"],
                             locks=["product", "brand", "white-bg"], reject=["dark-background"])
        self.assertEqual(result["recommendation"], "product-neutral")
        match, = result["matches"]
        self.assertEqual(match["decisive_evidence"]["protected_locks"], ["product", "brand", "white-bg"])
        self.assertEqual(match["constraint_comparison"], {"id": "pack-gloss", "reasons": [
            {"code": "unprotected_lock", "values": ["white-bg"]},
            {"code": "excluded_effect", "values": ["dark-background"]},
        ]})
        diagnostic = match["ratio_diagnostic"]
        self.assertEqual(diagnostic["scope"], "reference_card_only")
        self.assertEqual(sum(c["nominal_pixels_1000"] for c in diagnostic["swatches"]), 1000)

    def test_same_portrait_goal_requires_real_side_light_not_relighting(self):
        result = self.select("portrait", "photo", "portrait-shape",
                             facts=["side-key", "skin-approved"], without=["rim-existing"],
                             locks=["skin", "fashion", "lighting"])
        self.assertEqual(result["recommendation"], "portrait-side")
        bad = {item["id"]: item["reasons"] for item in result["excluded"]}
        self.assertIn({"code": "explicitly_absent_fact", "values": ["rim-existing"]}, bad["portrait-rim"])
        self.assertIn({"code": "unconfirmed_fact", "values": ["dark-garment"]}, bad["wardrobe"])

    def test_amber_existing_light_not_an_unconfirmed_second_light(self):
        result = self.select("night", "film", "night-existing-light",
                             facts=["night-sodium"], without=["two-practicals"], locks=["lighting", "time"],
                             reject=["multi-light-zones"])
        self.assertEqual(result["recommendation"], "street-sodium")
        bad = {item["id"]: item["reasons"] for item in result["excluded"]}
        self.assertIn({"code": "excluded_effect", "values": ["multi-light-zones"]}, bad["night-mixed"])

    def test_red_cue_needs_a_visible_permitted_receiver_in_this_shot(self):
        locks = ["lighting", "time", "geometry"]
        unknown = self.select("night", "film", "red-signal", locks=locks)
        self.assertEqual(unknown["status"], "needs_evidence")
        absent = self.select("night", "film", "red-signal", locks=locks, without=["red-receiver"])
        self.assertEqual(absent["status"], "no_safe_match")
        for result, code in ((unknown, "unconfirmed_fact"), (absent, "explicitly_absent_fact")):
            self.assertIsNone(result["recommendation"])
            self.assertEqual(result["matches"], [])
            reason = next(item["reasons"] for item in result["excluded"] if item["id"] == "ember")
            self.assertEqual(reason, [{"code": code, "values": ["red-receiver"]}])

    def test_confirmed_red_cue_obeys_veto_and_does_not_substitute_low_key(self):
        shot = dict(facts=["red-receiver"], locks=["lighting", "time", "geometry"])
        cue = self.select("night", "film", "red-signal", **shot)
        self.assertEqual(cue["recommendation"], "ember")
        match, = cue["matches"]
        self.assertEqual(match["decisive_evidence"]["confirmed_facts"], ["red-receiver"])
        alternative = match["nearest_alternative"]
        self.assertEqual(alternative["id"], "low-key")
        self.assertIn({"code": "wrong_visual_job", "values": ["low-key-read"]}, alternative["reasons"])
        veto = self.select("night", "film", "red-signal", reject=["saturated-accent"], **shot)
        self.assertEqual(veto["status"], "no_safe_match")
        self.assertIsNone(veto["recommendation"])
        outline = self.select("value", "film", "low-key-read", without=["red-receiver"],
                              locks=shot["locks"], reject=["saturated-accent"])
        self.assertEqual(outline["recommendation"], "low-key")

    def test_pale_backdrop_precludes_dark_value_cards_but_not_a_local_caption(self):
        locks = ["product", "brand", "material", "geometry"]
        evidence = ["black-object", "light-falloff"]
        for intent, facts in (("matte-black-volume", evidence),
                              ("low-neutral", ["neutral-in-scene", "light-falloff"]),
                              ("low-key-read", [])):
            with self.subTest(intent=intent):
                guard = locks if intent == "matte-black-volume" else ["geometry"]
                base = self.select("value", "photo", intent, facts=facts, locks=guard)
                self.assertEqual(base["status"], "one_match")
                blocked = self.select("value", "photo", intent,
                                      facts=facts + ["white-background"], locks=guard)
                self.assertEqual(blocked["status"], "no_safe_match")
                self.assertIsNone(blocked["recommendation"])
                self.assertEqual(blocked["matches"], [])
                reasons = next(e["reasons"] for e in blocked["excluded"]
                               if e["id"] == base["recommendation"])
                self.assertEqual(reasons, [{"code": "conflicting_fact", "values": ["white-background"]}])

        unknown = self.select("value", "photo", "matte-black-volume",
                              locks=locks, without=["white-background"])
        self.assertEqual(unknown["status"], "needs_evidence")
        airy = self.select("value", "film", "studio-high-edge", locks=["product", "geometry"],
                           facts=["white-background", "neutral-in-scene"])
        self.assertEqual(airy["recommendation"], "high-key-studio")
        plate = self.select("graphic", "film", "graphics-readability", locks=["text", "geometry"],
                            facts=["white-background", "dark-info-plate", "stable-type-zone",
                                   "opaque-background"])
        self.assertEqual(plate["recommendation"], "dark-info")

    def test_vertical_text_preserves_layout_and_safe_area(self):
        result = self.select("graphic", "design", "graphics-readability",
                             facts=["stable-type-zone", "vertical-frame"], locks=["text", "vertical", "geometry"])
        self.assertEqual(result["recommendation"], "vertical-copy")
        self.assertIn({"code": "unprotected_lock", "values": ["vertical"]},
                      result["matches"][0]["constraint_comparison"]["reasons"])

    def test_explicit_text_bed_veto_is_not_just_a_lock_on_wording(self):
        # The approved type and its backing are one locked pair, even on a light plate.
        for medium, intent, facts, locks, card in (
                ("design", "basic-type", [], [], "type"),
                ("design", "vertical-multi-copy", ["vertical-frame"], ["vertical"], "vertical-copy"),
                ("film", "graphics-readability", [], [], "type"),
                ("film", "dark-label-plate", ["dark-info-plate", "opaque-background"], ["label"], "dark-info")):
            with self.subTest(medium=medium, intent=intent):
                args = dict(facts=["stable-type-zone", *facts], locks=["text", "geometry", *locks])
                allowed = self.select("graphic", medium, intent, **args)
                self.assertEqual(allowed["recommendation"], card)
                denied = self.select("graphic", medium, intent, reject=["label-pairing"], **args)
                self.assertEqual(denied["status"], "no_safe_match")
                self.assertIsNone(denied["recommendation"])
                self.assertEqual(denied["matches"], [])
                reasons = next(e["reasons"] for e in denied["excluded"] if e["id"] == card)
                self.assertEqual(reasons, [{"code": "excluded_effect", "values": ["label-pairing"]}])

        art = self.select("graphic", "illustration", "graphic-fresh",
                          locks=["text", "geometry"], reject=["label-pairing"])
        self.assertEqual(art["recommendation"], "salt")

    def test_dark_caption_excludes_light_text_beds_without_a_redundant_veto(self):
        facts = ["stable-type-zone", "dark-info-plate", "opaque-background"]
        locks = ["text", "geometry"]
        result = self.select("graphic", "film", "graphics-readability", facts=facts, locks=locks)
        self.assertEqual(result["recommendation"], "dark-info")
        match, = result["matches"]
        self.assertEqual(match["decisive_evidence"]["protected_locks"], locks)
        self.assertCountEqual(match["decisive_evidence"]["confirmed_facts"], facts)
        self.assertEqual(match["constraint_comparison"], {
            "id": "type", "reasons": [{"code": "conflicting_fact", "values": ["dark-info-plate"]}]})
        self.assertEqual(match["nearest_alternative"]["reasons"], match["constraint_comparison"]["reasons"])
        light = self.select("graphic", "film", "graphics-readability", facts=["stable-type-zone"],
                            without=["dark-info-plate"], locks=locks)
        self.assertEqual(light["recommendation"], "type")

    def test_dark_slot_is_not_permission_to_add_a_plate_or_abandon_other_locks(self):
        facts = ["stable-type-zone", "dark-info-plate"]
        base = dict(facts=[*facts, "opaque-background"], locks=["text", "geometry"])
        for change, status, code, value in (
                (dict(facts=facts), "needs_evidence", "unconfirmed_fact", "opaque-background"),
                (dict(facts=facts, without=["opaque-background"]), "no_safe_match",
                 "explicitly_absent_fact", "opaque-background"),
                (dict(reject=["dark-background"]), "no_safe_match", "excluded_effect", "dark-background"),
                (dict(locks=[*base["locks"], "brand"]), "no_safe_match", "unprotected_lock", "brand"),
                (dict(facts=[*base["facts"], "vertical-frame"], locks=[*base["locks"], "vertical"]),
                 "no_safe_match", "unprotected_lock", "vertical")):
            with self.subTest(change=change):
                result = self.select("graphic", "design", "graphics-readability", **{**base, **change})
                self.assertEqual(result["status"], status)
                self.assertIsNone(result["recommendation"])
                self.assertEqual(result["matches"], [])
                bad = {item["id"]: item["reasons"] for item in result["excluded"]}
                self.assertEqual(bad["dark-info"], [{"code": code, "values": [value]}])
                for other in ("type", "vertical-copy"):
                    self.assertIn({"code": "conflicting_fact", "values": ["dark-info-plate"]}, bad[other])

    def test_distinct_brand_and_hue_rules_obey_missing_and_known_absence(self):
        missing = self.select("interior", "photo", "tungsten-window", facts=["cool-window"], locks=["lighting"])
        absent = self.select("interior", "photo", "tungsten-window", facts=["cool-window"],
                             without=["warm-practical"], locks=["lighting"])
        self.assertEqual((missing["status"], absent["status"]), ("needs_evidence", "no_safe_match"))
        self.assertIsNone(missing["recommendation"])
        self.assertIsNone(absent["recommendation"])

    def test_two_eligible_continuity_cards_are_not_an_automatic_priority(self):
        result = self.select("sequence", "film", "cut-continuity",
                             facts=["match-anchor"], locks=["anchor", "product"])
        self.assertEqual(result["recommendation"], "match-cut")
        ambiguous = self.select("sequence", "film", "cut-continuity", facts=["match-anchor"], locks=["anchor"])
        self.assertEqual(ambiguous["status"], "needs_choice")
        self.assertIsNone(ambiguous["recommendation"])
        self.assertTrue({"sequence", "match-cut"} <= {card["id"] for card in ambiguous["matches"]})

    def test_plot_turns_do_not_establish_a_change_in_mood(self):
        # A courier departs, reroutes and delivers. The route changes, not necessarily the mood.
        facts = ["story-beats", "fixed-series-identity", "match-anchor"]
        locks = ["anchor", "fashion", "time", "lighting", "geometry"]
        unknown = ["arc-background-approved", "cool-neutral-local-warm", "tension-to-release"]
        for without, status in ((["changing-mood"], "no_safe_match"), ([], "needs_evidence")):
            with self.subTest(without=without):
                result = self.select("sequence", "animation", "narrative-stage-progression",
                                     facts=facts, locks=locks, without=without)
                self.assertEqual(result["status"], status)
                self.assertIsNone(result["recommendation"])
                self.assertEqual(result["matches"], [])
                excluded = {item["id"]: item["reasons"] for item in result["excluded"]}
                expected = ([{"code": "explicitly_absent_fact", "values": ["changing-mood"]}] if without else [])
                missing = unknown if without else sorted([*unknown, "changing-mood"])
                self.assertEqual(excluded["narrative-arc"], [
                    *expected, {"code": "unconfirmed_fact", "values": missing}])
                self.assertEqual(excluded["sequence"], [{"code": "wrong_visual_job", "values": ["same-anchor"]}])
        stable = self.select("sequence", "animation", "same-anchor", facts=facts, locks=locks,
                             without=["changing-mood"])
        self.assertEqual(stable["recommendation"], "sequence")

    def test_mood_direction_color_direction_and_background_permission_are_independent(self):
        # A visible backdrop or an eventful script supplies none of these approvals.
        base = ["story-beats", "changing-mood", "fixed-series-identity", "colored-background", "match-anchor"]
        required = ["tension-to-release", "cool-neutral-local-warm", "arc-background-approved"]
        for missing in required:
            facts = base + [fact for fact in required if fact != missing]
            for without, status, code in (([], "needs_evidence", "unconfirmed_fact"),
                                          ([missing], "no_safe_match", "explicitly_absent_fact")):
                with self.subTest(missing=missing, without=without):
                    result = self.select("sequence", "film", "narrative-stage-progression",
                                         facts=facts, without=without)
                    self.assertEqual(result["status"], status)
                    self.assertIsNone(result["recommendation"])
                    self.assertEqual(result["matches"], [])
                    reasons = next(c["reasons"] for c in result["excluded"] if c["id"] == "narrative-arc")
                    self.assertEqual(reasons, [{"code": code, "values": [missing]}])

    def test_marked_emotional_arc_respects_a_veto_on_staged_color_changes(self):
        facts = ["story-beats", "changing-mood", "fixed-series-identity", "tension-to-release",
                 "cool-neutral-local-warm", "arc-background-approved"]
        brief = dict(facts=facts, locks=["anchor", "fashion", "time", "lighting", "geometry"])
        arc = self.select("sequence", "film", "narrative-stage-progression", **brief)
        self.assertEqual(arc["recommendation"], "narrative-arc")
        self.assertCountEqual(arc["matches"][0]["decisive_evidence"]["confirmed_facts"], facts)
        conflict = self.select("sequence", "film", "narrative-stage-progression",
                               without=["colored-background"], **brief)
        self.assertEqual(conflict["status"], "no_safe_match")
        self.assertIsNone(conflict["recommendation"])
        reasons = next(c["reasons"] for c in conflict["excluded"] if c["id"] == "narrative-arc")
        self.assertEqual(reasons, [{"code": "explicitly_absent_fact", "values": ["colored-background"]}])
        for effect in ("stage-progression", "chroma-separation", "background-only", "cool-cast", "amber-cast"):
            with self.subTest(effect=effect):
                veto = self.select("sequence", "film", "narrative-stage-progression", reject=[effect], **brief)
                self.assertEqual(veto["status"], "no_safe_match")
                self.assertIsNone(veto["recommendation"])
                reasons = next(item["reasons"] for item in veto["excluded"] if item["id"] == "narrative-arc")
                self.assertEqual(reasons, [{"code": "excluded_effect", "values": [effect]}])

    def test_colored_glass_needs_a_confirmed_adjustable_backing(self):
        facts = ["brand-approved", "colored-glass"]
        locks = ["product", "brand", "material", "text"]
        for medium in ("photo", "film", "design"):
            for intent in ("product-transmission", "product-color-control"):
                with self.subTest(medium=medium, intent=intent):
                    for without, status, code in (([], "needs_evidence", "unconfirmed_fact"),
                                                  (["colored-background"], "no_safe_match", "explicitly_absent_fact")):
                        out = self.select("commercial", medium, intent, facts=facts, without=without, locks=locks)
                        self.assertEqual(out["status"], status)
                        self.assertIsNone(out["recommendation"])
                        ref = next(item for item in out["excluded"] if item["id"] == "glass-transmit")
                        self.assertEqual(ref["reasons"], [{"code": code, "values": ["colored-background"]}])
                    approved = self.select("commercial", medium, intent, locks=locks,
                                           facts=facts + ["colored-background"])
                    self.assertEqual(approved["recommendation"], "glass-transmit")
                    self.assertIn("colored-background", approved["matches"][0]["decisive_evidence"]["confirmed_facts"])

    def test_translucent_pack_does_not_get_opaque_gloss_card(self):
        result = self.select("commercial", "design", "product-color-control",
                             facts=["brand-approved", "colored-glass", "colored-background"],
                             without=["specular-pack"],
                             locks=["product", "brand", "text", "material"], reject=["dark-background"])
        self.assertEqual(result["recommendation"], "glass-transmit")
        reasons = result["matches"][0]["nearest_alternative"]["reasons"]
        self.assertIn({"code": "explicitly_absent_fact", "values": ["specular-pack"]}, reasons)
        self.assertIn({"code": "excluded_effect", "values": ["dark-background"]}, reasons)

    def test_opaque_mirror_tin_preserves_material_by_coloring_only_the_side_drape(self):
        locks = ["product", "brand", "text", "lighting", "geometry", "material"]
        facts = ["brand-approved", "specular-pack"]
        for intent in ("gloss-label", "product-color-control"):
            with self.subTest(intent=intent):
                result = self.select("commercial", "photo", intent, facts=facts, locks=locks,
                                     without=["translucent-pack"])
                self.assertEqual(result["recommendation"], "pack-gloss")
                match, = result["matches"]
                self.assertEqual(match["decisive_evidence"]["protected_locks"], locks)
                self.assertEqual(match["decisive_evidence"]["confirmed_absences"], ["translucent-pack"])
                self.assertIn("material", match["selection"]["decision"]["supports"])
                self.assertIn("background-only", match["selection"]["decision"]["effects"])
                self.assertNotIn("可落入物体已有反射", match["selection"]["balance"])
                self.assertTrue((SKILL / match["files"]["flat"]).is_file())

    def test_gloss_material_exception_requires_verified_opacity_and_writable_dark_drape(self):
        locks = ["product", "brand", "text", "lighting", "geometry", "material"]
        facts = ["brand-approved", "specular-pack"]
        opaque = dict(facts=facts, locks=locks, without=["translucent-pack"])
        for change in (dict(without=[]), dict(without=["colored-glass"]),
                       dict(without=[], facts=facts + ["translucent-pack"]),
                       dict(facts=facts + ["colored-glass"]), dict(facts=facts + ["white-background"]),
                       dict(without=["translucent-pack", "colored-background"]),
                       dict(locks=locks + ["white-bg"]), dict(locks=locks + ["label"]),
                       dict(reject=["dark-background"]), dict(reject=["background-only"]),
                       dict(facts=["specular-pack"]), dict(facts=["brand-approved"])):
            with self.subTest(change=change):
                result = self.select("commercial", "photo", "product-color-control", **{**opaque, **change})
                self.assertIsNone(result["recommendation"])
                self.assertEqual(result["matches"], [])
        glass = self.select("commercial", "photo", "product-color-control", locks=locks,
                            facts=facts + ["colored-glass", "translucent-pack", "colored-background"])
        self.assertEqual(glass["recommendation"], "glass-transmit")
        multi = self.select("commercial", "photo", "product-color-control", facts=facts,
                            locks=locks[:-1], without=["translucent-pack"])
        self.assertEqual(multi["status"], "needs_choice")
        self.assertIsNone(multi["recommendation"])

    def test_animated_planes_and_confirmed_day_night_do_not_become_generic_styles(self):
        scene = self.select("landscape", "animation", "animation-planes",
                            facts=["planes-declared"], locks=["geometry", "time", "fashion"])
        self.assertEqual(scene["recommendation"], "animation-layer")
        refused = self.select("sequence", "animation", "sequence-day-night",
                              facts=["fixed-series-identity"], without=["day-night-pair"],
                              locks=["anchor", "time"])
        self.assertEqual(refused["status"], "no_safe_match")
        self.assertIsNone(refused["recommendation"])

    def test_bundled_cards_match_gallery_catalog_and_regeneration(self):
        self.build()
        catalog = json.loads((SKILL / "assets/cards.json").read_text(encoding="utf-8"))
        self.lookup("build", "--check")
        gallery = (SKILL / "index.html").read_text(encoding="utf-8")
        guide = (SKILL / "references/cards.md").read_text(encoding="utf-8")
        self.assertTrue(catalog)
        for card in catalog:
            colors = [ImageColor.getrgb(color) for color in card["colors"]]
            self.assertIn(card["name"], guide)
            self.assertIn(card["name"], gallery)
            for suffix in (".png", "-tone.png"):
                name = card["id"] + suffix
                with self.subTest(name=name):
                    self.assertIn(f'(../assets/{name})', guide)
                    self.assertIn(f'href="assets/{name}"', gallery)
                    with Image.open(SKILL / "assets" / name) as asset, Image.open(self.dest / name) as new:
                        self.assertEqual((asset.format, asset.mode, asset.size), ("PNG", "RGB", (1000, 400)))
                        self.assertEqual(asset.tobytes(), new.tobytes())
                        self.assertEqual(asset.getpixel((0, 0)), colors[0])
                        self.assertEqual(asset.getpixel((999, 399)), colors[-1])
                        if suffix == ".png":
                            row = b"".join(bytes(c) * (w * 10) for c, w in zip(colors, card["weights"]))
                            self.assertEqual(asset.crop((0, 0, 1000, 1)).tobytes(), row)
