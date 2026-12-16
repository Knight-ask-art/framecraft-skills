#!/usr/bin/env python3
"""Offline behavior tests: synthetic syntax fixtures, bundled snapshot, and CLI.

All image-like URLs below are synthetic parser fixtures, including IDNA/IPv6.
They are never fetched, asserted reachable, or presented as usable image assets.
Tests do not call Midjourney, use accounts, or claim anything about image quality.
"""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
from compile_prompt import compile_prompt
from lint_prompt import DEFAULT_MANIFEST, MAX_INPUT_BYTES, lint, load_manifest

SCRIPT = Path(__file__).with_name("lint_prompt.py")
IMAGE = "https://docs.midjourney.com/hc/article_attachments/999000001/image.png"
IMAGE2 = "https://docs.midjourney.com/hc/article_attachments/999000002/image.png"
FENCE = chr(96) * 3


def fixture():
    """Small synthetic registry: test parser behavior, not external facts."""
    def param(kind, **fields):
        return {"kind": kind, "verified": True, "aliases": [], "routes": ["v9"],
                "platforms": ["web", "discord"], **fields}
    return {
        "schema_version": 1, "target_model": "Synthetic regression profile",
        "verification": {"status": "verified", "checked_at": "2026-12-14",
                         "sources": ["https://docs.midjourney.com/"]},
        "routes": {
            "v9": {"verified": True, "expected_version": "9", "requires_explicit_version": True,
                   "allow_text_weights": False, "allow_image_only_min": 2,
                   "disallowed_reference_roles": ["edit"],
                   "max_prompt_chars": 4096, "length_scope": "body"},
            "edit": {"verified": True, "requires_reference": "edit",
                     "requires_text": True, "max_reference_count": 4},
        },
        "parameters": {
            "v": param("choice", aliases=["version"], choices=["9"], unsupported_routes=["edit"]),
            "s": param("number", aliases=["stylize"], min=0, max=1000, integer=False),
            "seed": param("number", min=0, max=4294967295, integer=True),
            "iw": param("number", min=0, max=3, requires_reference="inspiration", routes=["v9", "edit"]),
            "sw": param("number", min=0, max=1000, requires_reference="style",
                        incompatible_with_moodboards=True, routes=["v9", "edit"]),
            "sv": param("choice", verified=False, choices=["6"],
                        incompatible_with_moodboards=True, routes=["v9", "edit"]),
            "ar": param("ratio", aliases=["aspect"], routes=["v9", "edit"],
                        ratio_limits_by_route={"v9": {"max_ratio": 14,
                                                     "max_ratio_by_parameter": {"hd": 4}}}),
            "raw": param("flag", routes=["v9", "edit"]),
            "hd": param("flag", conflicts=["sd"], routes=["v9", "edit"]),
            "sd": param("flag", conflicts=["hd"]),
            "fast": param("flag", conflicts=["relax", "turbo"]),
            "relax": param("flag", conflicts=["fast", "turbo"]),
            "turbo": param("flag", routes=[], unsupported_routes=["v9"],
                           conflicts=["fast", "relax"]),
            "tile": param("choice", choices=["x", "y"], min_values=0, max_values=1,
                          unsupported_routes=["edit"]),
            "no": param("text"),
            "p": param("optional_text", aliases=["profile"], min_values=0,
                       value_role="profile_or_moodboard",
                       note="Profile/account availability is not checked."),
            "sref": param("references", reference_role="style", allow_codes=True,
                          allow_random=True, allow_weights=True, weight_targets=["url"],
                          weight_platforms=["discord"],
                          min_weight_exclusive=0, requires_text=True, routes=["v9", "edit"]),
            "edit": param("references", reference_role="edit", allow_codes=False,
                          allow_random=False, allow_weights=False, min_values=1, max_values=4,
                          routes=["edit"], unsupported_routes=["v9"], platforms=["discord"]),
            "draft": param("flag", verified=False, note="Interface combinations need review."),
            "exp": param("number", verified=False, min=0, max=100, note="Historical bounds only."),
            "q": param("text", aliases=["quality"], routes=[], min_values=0),
            "4k": param("text", routes=[], min_values=0),
        },
    }


class TestPrompt(unittest.TestCase):
    def setUp(self):
        self.data = fixture()

    def check(self, prompt, status="pass", **kwargs):
        result = lint(prompt, manifest=kwargs.pop("manifest", self.data), **kwargs)
        self.assertEqual(result["status"], status, result)
        self.assertEqual(result["ok"], status == "pass", result)
        self.assertEqual(result["verified_subset_ok"], status == "pass", result)
        self.assertFalse(result["runtime_verified"])
        self.assertEqual(result["scope"], "offline")
        return result

    def has_issue(self, result, code):
        self.assertIn(code, [i["code"] for i in result["issues"]], result)

    def test_aliases_and_fractional_values(self):
        self.check("Portrait --version 9 --aspect 4:5 --stylize 60.5 --raw")

    def test_unknown_parameters_require_review(self):
        result = self.check("A dog --v 9 --future 20", "review")
        self.has_issue(result, "unknown_parameter")
        self.assertTrue(result["syntax_ok"])

    def test_unverified_values_do_not_become_proven_rejections(self):
        for suffix in ("--draft", "--exp 101", "--exp unsure"):
            with self.subTest(suffix=suffix):
                self.check("A dog --v 9 " + suffix, "review")

    def test_bare_and_explicit_profile(self):
        for suffix in ("--p", "--profile", "--p m1234", "--p --raw"):
            with self.subTest(suffix=suffix):
                self.check("Portrait --v 9 " + suffix)

    def test_profile_kind_requires_an_explicit_profile_value(self):
        for prompt in ("Dog --v 9", "Dog --v 9 --p", "Dog --v 9 --profile"):
            for kind in ("personalization", "moodboard", "mixed"):
                with self.subTest(prompt=prompt, kind=kind):
                    self.check(prompt, "blocked", p_kind=kind)
        self.check("Dog --v 9 --profile m1234", p_kind="personalization")
        self.check("Dog --v 9 --p m1234", "blocked", p_kind="unknown")

    def test_known_moodboards_reject_incompatible_style_controls(self):
        for control in ("--sw 10", "--sv 6"):
            prompt = "Dog --v 9 --sref 123 " + control
            for kind in ("moodboard", "mixed"):
                with self.subTest(control=control, kind=kind):
                    self.check(prompt + " --p m1234", "blocked", p_kind=kind)
            with self.subTest(control=control, source="web_count"):
                self.check(prompt, "blocked", platform="web", moodboard_count=1)
            with self.subTest(control=control, source="web_count_and_personalization"):
                self.check(prompt + " --p m1234", "blocked", platform="web",
                           moodboard_count=1, p_kind="personalization")
        self.check("Dog --v 9 --p m1234", p_kind="moodboard")
        self.check("Dog --v 9", platform="web", moodboard_count=1)

    def test_profile_type_controls_moodboard_compatibility(self):
        # Isolate compatibility from sv's independent verification status.
        self.data["parameters"]["sv"]["verified"] = True
        for control in ("--sw 10", "--sv 6"):
            prompt = "Dog --v 9 --sref 123 " + control
            with self.subTest(control=control, kind="unknown"):
                self.check(prompt + " --p m1234", "review")
            with self.subTest(control=control, kind="personalization"):
                self.check(prompt + " --p m1234", p_kind="personalization")
            with self.subTest(control=control, kind="bare_profile"):
                self.check(prompt + " --p")

    def test_quoted_flags_are_literal_image_text(self):
        result = self.check('Poster saying "--q 2 :: 3" and "光影之间" --v 9')
        self.assertEqual(result["parameters"], ["v"])

    def test_escaped_quotes_remain_opaque_but_need_review(self):
        result = self.check(r'Poster saying "He said \"--q 2\"" --v 9', "review")
        self.assertEqual(result["parameters"], ["v"])
        self.has_issue(result, "quote_escape")

    def test_apostrophes_do_not_invoke_shell_quoting(self):
        self.check("An artist's studio --v 9")

    def test_unclosed_quotes_block(self):
        for text in ('Poster "unclosed --v 9', 'Poster "one" "two --v 9'):
            with self.subTest(text=text):
                self.has_issue(self.check(text, "blocked"), "unbalanced_quotes")

    def test_malformed_flags_and_missing_separators(self):
        for suffix in ("--ar=3:4", "--raw,", "---raw", "--", "--raw extra"):
            with self.subTest(suffix=suffix):
                self.check("Dog --v 9 " + suffix, "blocked")
        self.check("Dog--v 9", "blocked")
        self.check("Dog —v 9", "blocked")

    def test_digit_parameter_name_is_not_ignored(self):
        result = self.check("Dog --v 9 --4k", "blocked")
        self.assertIn("4k", result["parameters"])
        self.has_issue(result, "parameter_route")

    def test_case_and_duplicate_aliases(self):
        self.check("Dog --V 9", "review")
        for suffix in ("--s 20 --stylize 30", "--v 9", "--S 20 --s 30"):
            with self.subTest(suffix=suffix):
                self.has_issue(self.check("Dog --v 9 " + suffix, "blocked"), "duplicate_parameter")

    def test_missing_parameter_values(self):
        for suffix in ("--s", "--ar", "--sref", "--no"):
            with self.subTest(suffix=suffix):
                self.has_issue(self.check("Dog --v 9 " + suffix, "blocked"), "parameter_arity")

    def test_numeric_syntax_and_bounds(self):
        for suffix in ("--s 1000.1", "--s -1", "--seed 0.5", "--s NaN", "--s Infinity",
                       "--s 1e2", "--s 20,", '--s "20"', "--s ２０", "--seed 4294967296"):
            with self.subTest(suffix=suffix):
                self.check("Dog --v 9 " + suffix, "blocked")
        self.check("Dog --v 9 --s .5 --seed 4294967295")

    def test_ratio_limits_are_order_independent(self):
        for suffix in ("--hd --ar 1:5", "--aspect 5:1 --hd", "--ar 15:1", "--ar 1:0", "--ar 1.5:2"):
            with self.subTest(suffix=suffix):
                self.check("Landscape --v 9 " + suffix, "blocked")
        self.check("Landscape --v 9 --ar 1:14 --sd")
        self.check("Landscape --v 9 --hd --ar 4:1")
        for ratio in ("5:1", "1:5"):
            with self.subTest(ratio=ratio):
                self.check("Landscape --v 9 --ar " + ratio, "review")
                self.check("Landscape --v 9 --ar " + ratio + " --sd")

    def test_edit_ratio_syntax_does_not_inherit_v9_ranges(self):
        for ratio in ("1:1", "5:1", "1:20"):
            with self.subTest(ratio=ratio):
                result = self.check("Change --edit " + IMAGE + " --ar " + ratio,
                                    "review", mode="edit")
                self.has_issue(result, "ratio_range_unverified")
        for ratio in ("0:1", "1:0", "1.5:2", "wide"):
            with self.subTest(ratio=ratio):
                self.check("Change --edit " + IMAGE + " --ar " + ratio,
                           "blocked", mode="edit")
        result = self.check("Change --ar 15:1", "review", mode="edit", platform="web",
                            edit_count=1, selected_resolution="hd")
        self.has_issue(result, "ratio_range_unverified")

    def test_web_resolution_settings_need_prompt_agreement(self):
        for suffix, selected, status in (("--ar 5:1", "sd", "pass"),
                                          ("--ar 5:1", "hd", "blocked"),
                                          ("--ar 4:1 --hd", "hd", "pass"),
                                          ("--ar 5:1 --sd", "sd", "pass"),
                                          ("--ar 5:1 --sd", "hd", "review"),
                                          ("--ar 5:1 --hd", "sd", "review")):
            with self.subTest(suffix=suffix, selected=selected):
                self.check("Landscape --v 9 " + suffix, status, platform="web",
                           selected_resolution=selected)

    def test_web_speed_settings_need_prompt_agreement(self):
        for suffix, selected, status in (("", "fast", "pass"), ("", "relax", "pass"),
                                          ("", "turbo", "blocked"),
                                          ("--fast", "fast", "pass"),
                                          ("--relax", "relax", "pass"),
                                          ("--turbo", "turbo", "blocked"),
                                          ("--fast", "relax", "review"),
                                          ("--relax", "fast", "review"),
                                          ("--fast", "turbo", "review"),
                                          ("--turbo", "fast", "review")):
            with self.subTest(suffix=suffix, selected=selected):
                self.check("Dog --v 9 " + suffix, status, platform="web",
                           selected_speed=selected)
        self.check("Dog --v 9 --turbo", "blocked")

    def test_mutually_exclusive_parameters(self):
        for suffix in ("--sd --hd", "--relax --fast"):
            with self.subTest(suffix=suffix):
                self.has_issue(self.check("Dog --v 9 " + suffix, "blocked"), "parameter_conflict")

    def test_no_allows_comma_separated_concepts(self):
        self.check("Empty city --v 9 --no people, text")
        self.check('Poster --v 9 --no "--draft"')

    def test_placeholders_block_except_literal_image_text(self):
        for prompt in ("<IMAGE_URL> dog --v 9", "[YOUR PROMPT] --v 9",
                       "Dog --v 9 --sref STYLE_CODE", "Dog --v 9 --p YOUR_PROFILE_ID",
                       "Dog --v 9 --p <PROFILE_ID>", 'Dog --v 9 --p "YOUR_PROFILE_ID"',
                       'Dog --v 9 --p "<PROFILE_ID>"'):
            with self.subTest(prompt=prompt):
                self.check(prompt, "blocked")
        for literal in ("YOUR_PROFILE_ID", "<PROFILE_ID>", "<IMAGE_URL>", "[YOUR PROMPT]"):
            with self.subTest(literal=literal):
                self.check(f'Poster saying "{literal}" --v 9')
        self.check("A form with a profile_id field --v 9")

    def test_profile_id_url_components_are_not_placeholders(self):
        for url in ("https://real.example-host.com/image.png?profile_id=12345",
                    "https://docs.midjourney.com/profile_id.png",
                    "https://real.example-host.com/PROFILE_ID.png",
                    "https://real.example-host.com/YOUR_PROFILE_ID.png"):
            for prompt, mode in ((url + " Dog --v 9", "v9"),
                                 ("Dog --v 9 --sref " + url, "v9"),
                                 ("Change --edit " + url, "edit")):
                with self.subTest(prompt=prompt, mode=mode):
                    self.check(prompt, mode=mode)

    def test_url_query_values_and_fragments_reject_templates(self):
        for url in ("https://real.example-host.com/image.png?profile_id=YOUR_PROFILE_ID",
                    "https://real.example-host.com/image.png?profile_id=%59%4F%55%52%5FPROFILE_ID",
                    "https://real.example-host.com/image.png#YOUR_PROFILE_ID",
                    "https://real.example-host.com/{{image_name}}.png"):
            for prompt, mode in ((url + " Dog --v 9", "v9"),
                                 ("Dog --v 9 --sref " + url, "v9"),
                                 ("Change --edit " + url, "edit")):
                with self.subTest(url=url, mode=mode, prompt=prompt):
                    self.check(prompt, "blocked", mode=mode)

    def test_generic_parameter_values_reject_explicit_templates(self):
        for value in ("{{unwanted_object}}", "YOUR_PROFILE_ID",
                      '"{{unwanted_object}}"', '"YOUR_PROFILE_ID"'):
            with self.subTest(value=value):
                self.check("Dog --v 9 --no " + value, "blocked")
        self.check("Dog --v 9 --no profile_id")

    def test_example_urls_are_not_real_references(self):
        for host in ("example.com", "cdn.example.org", "example.net", "assets.test",
                     "%65xample.com", "cdn.%65xample.com"):
            with self.subTest(host=host):
                self.has_issue(self.check(f"https://{host}/a.png Dog --v 9", "blocked"), "placeholder_reference")

    def test_malformed_urls_are_rejected(self):
        for url in ("https:/broken/a.png", "https://", "https://host:bad/a.png",
                    "https://[broken/a.png", "https://host/a%ZZ.png"):
            with self.subTest(url=url):
                self.check(url + " Dog --v 9", "blocked")

    def test_invalid_hostnames_cannot_supply_reference_roles(self):
        for host in ("docs.midjourney.com|other", "_docs.midjourney.com",
                     "docs..midjourney.com", "-docs.midjourney.com",
                     "docs-.midjourney.com", "a" * 64 + ".midjourney.com"):
            url = f"https://{host}/image.png"
            for prompt, mode, role in ((url + " Dog --v 9", "v9", "inspiration"),
                                       ("Dog --v 9 --sref " + url, "v9", "style"),
                                       ("Change --edit " + url, "edit", "edit")):
                with self.subTest(host=host, role=role):
                    result = self.check(prompt, "blocked", mode=mode)
                    self.assertEqual(result["reference_counts"][role], 0)

    def test_valid_idna_ipv6_and_query_urls_allow_style_weights(self):
        for url in (IMAGE, IMAGE + "?variant=wide&format=png",
                    "https://bücher.midjourney.com/image.png",
                    "https://xn--bcher-kva.midjourney.com/image.png",
                    "https://%64ocs.midjourney.com/image.png",
                    "https://[2001:db8::1]/image.png", "https://[::1]/image.png"):
            for suffix in ("", "::2"):
                with self.subTest(url=url, suffix=suffix):
                    result = self.check("Dog --v 9 --sref " + url + suffix)
                    self.assertEqual(result["reference_counts"]["style"], 1)

    def test_only_leading_discord_urls_supply_inspiration(self):
        result = self.check(IMAGE + " Dog --v 9 --iw 1.5")
        self.assertEqual(result["reference_counts"]["inspiration"], 1)
        self.check("Dog " + IMAGE + " --v 9 --iw 1", "blocked")
        self.check("Dog " + IMAGE + " --v 9", "review")
        self.check('"' + IMAGE + '" Dog --v 9 --iw 1', "blocked")

    def test_reference_roles_are_not_interchangeable(self):
        self.check("Dog --v 9 --sref 123 --iw 1", "blocked")
        self.check(IMAGE + " Dog --v 9 --sw 10", "blocked")
        self.check("Dog --iw 1 --sw 10", platform="web", selected_version="9",
                   inspiration_count=1, style_count=1)

    def test_web_typed_url_is_not_an_attachment_assertion(self):
        self.check(IMAGE + " Dog --v 9 --iw 1", "blocked", platform="web")
        self.check("Dog --v 9 --iw 1", platform="web", inspiration_count=1)

    def test_web_and_discord_state_do_not_mix(self):
        self.check("Dog --v 9 --iw 1", "blocked", inspiration_count=1)
        self.check("Dog --v 9", "blocked", selected_version="9")
        self.check("Dog --v 9", "blocked", ui=True, platform="discord")
        for kwargs in ({"selected_resolution": "hd"}, {"selected_speed": "fast"},
                       {"moodboard_count": 1}):
            with self.subTest(kwargs=kwargs):
                self.check("Dog --v 9", "blocked", **kwargs)

    def test_web_settings_reject_unknown_values(self):
        for kwargs in ({"selected_resolution": "ultra"}, {"selected_speed": "slow"}):
            with self.subTest(kwargs=kwargs):
                self.check("Dog --v 9", "blocked", platform="web", **kwargs)

    def test_ui_alone_does_not_prove_version(self):
        self.check("Dog", "review", ui=True)
        self.check("Dog", platform="web", selected_version="9")
        self.check("Dog --v 9", "blocked", platform="web", selected_version="7")

    def test_edit_needs_actual_edit_role(self):
        for kwargs in ({}, {"ui": True}, {"platform": "web", "style_count": 1},
                       {"platform": "web", "inspiration_count": 1}):
            with self.subTest(kwargs=kwargs):
                self.check("Change the shirt", "blocked", mode="edit", **kwargs)
        self.check("Change the shirt", mode="edit", platform="web", edit_count=1)
        self.check("Change the shirt --edit " + IMAGE, mode="edit")

    def test_edit_reference_limit_is_not_all_attachment_roles(self):
        self.check("Change the shirt --sw 10 --iw 1", mode="edit", platform="web",
                   edit_count=4, style_count=2, inspiration_count=3)
        self.check("Change the shirt", "blocked", mode="edit", platform="web", edit_count=5)
        self.check("Combine --edit " + " ".join([IMAGE] * 5), "blocked", mode="edit")
        self.check("Change --edit " + IMAGE, "blocked", mode="edit", platform="web", edit_count=1)

    def test_unknown_edit_compatibility_differs_from_explicit_exclusion(self):
        self.check("Change --edit " + IMAGE + " --s 50", "review", mode="edit")
        self.check("Change --edit " + IMAGE + " --tile", "blocked", mode="edit")
        self.check("Change --edit " + IMAGE + " --v 9", "blocked", mode="edit")

    def test_edit_attachments_or_flags_cannot_silently_enter_generation(self):
        result = self.check("A teapot --v 9", "blocked", platform="web", edit_count=1)
        self.has_issue(result, "reference_route_conflict")
        self.check("Change the jacket --v 9 --edit " + IMAGE, "blocked")

    def test_unknown_unicode_dash_requires_review(self):
        self.check("A teapot —mystery 4 --v 9", "review")
        self.check("A teapot—an antique --v 9")

    def test_multiword_permutations_require_review(self):
        self.check("A {red, blue} teapot --v 9", "review")
        self.check('A sign reading "{red, blue}" --v 9')

    def test_parameter_permutations_defer_validation_but_preserve_template_errors(self):
        for suffix in ("--ar {1:1, 2:3}", "--ar {1:1,2:3}", "--sref {1234,5678}"):
            with self.subTest(suffix=suffix):
                result = self.check("A bird --v 9 " + suffix, "review")
                self.assertEqual(result["parameter_validation"],
                                 "not_checked_for_unexpanded_permutations")
                codes = {issue["code"] for issue in result["issues"]}
                self.assertTrue({"parameter_arity", "invalid_ratio", "invalid_reference"}.isdisjoint(codes),
                                result)
        for value in ("YOUR_PROFILE_ID", '"YOUR_PROFILE_ID"', '"{{unwanted_object}}"'):
            with self.subTest(template=value):
                self.check("A bird --v 9 --ar {1:1,2:3} --no " + value, "blocked")
        self.check('A sign reading "{red,blue}" --v 9')
        for url in ("https://docs.midjourney.com/path/{red,blue}.png",
                    IMAGE + "?colors={red,blue}"):
            for prompt in (url + " A bird --v 9", "A bird --v 9 --sref " + url):
                with self.subTest(prompt=prompt):
                    result = self.check(prompt, "review")
                    self.assertEqual(result["parameter_validation"],
                                     "not_checked_for_unexpanded_permutations")
        for url in ("https://docs.midjourney.com/path/%7Bred%2Cblue%7D.png",
                    IMAGE + "?colors=%7Bred%2Cblue%7D"):
            with self.subTest(url=url):
                self.check(url + " A bird --v 9")
                self.check("A bird --v 9 --sref " + url)

    def test_style_weights_are_separate_from_text_weights(self):
        for platform, status in (("discord", "pass"), ("web", "review")):
            with self.subTest(platform=platform):
                self.check("Dog --v 9 --sref " + IMAGE + "::2 --sw 10", status, platform=platform)
        self.check("Dog --v 9 --sref " + IMAGE, platform="web")
        self.check("Dog --v 9 --sref 123::2", "review")
        self.check("Dog::2 cat::1 --v 9", "blocked")

    def test_error_summary_deduplicates_text_weights_but_preserves_each_span(self):
        prompt = 'harbor::2 reflection::1 horizon::1 --v 9 --ar 7:0'
        result = self.check(prompt, "blocked")
        weights = [issue for issue in result["issues"] if issue["code"] == "text_weight_syntax"]
        spans = [prompt[start:end] for start, end in (issue["span"] for issue in weights)]
        self.assertEqual(spans, ["harbor::2", "reflection::1", "horizon::1"])
        self.assertEqual(result["errors"].count(weights[0]["message"]), 1)
        self.assertEqual(result["errors"], list(dict.fromkeys(
            issue["message"] for issue in result["issues"] if issue["level"] == "error"
        )))
        self.assertGreaterEqual(len(result["errors"]), 2)
        control = self.check('A sign reading "SHELF::2" --v 9')
        self.assertEqual(control["errors"], [])
        self.assertTrue(all(issue["code"] != "text_weight_syntax" for issue in control["issues"]))

    def test_weight_boundaries_are_review_not_invented_service_limits(self):
        for weight in ("0", "-1"):
            with self.subTest(weight=weight):
                self.check("Dog --v 9 --sref " + IMAGE + "::" + weight, "review")
        for weight in ("NaN", "Inf", "Infinity", "two", "2,"):
            for prefix, mode, role in (("Dog --v 9 --sref ", "v9", "style"),
                                       ("Change --edit ", "edit", "edit")):
                with self.subTest(weight=weight, role=role):
                    result = self.check(prefix + IMAGE + "::" + weight, "review", mode=mode)
                    self.assertTrue(result["syntax_ok"])
                    self.assertEqual(result["reference_counts"][role], 1)
                    self.assertNotIn("invalid_reference_weight", [i["code"] for i in result["issues"]])
                    if weight == "2,":
                        self.has_issue(result, "url_trailing_punctuation")
            with self.subTest(weight=weight, reference="code"):
                result = self.check("Dog --v 9 --sref 123::" + weight, "blocked")
                self.has_issue(result, "invalid_reference_weight")

    def test_double_colons_in_url_paths_and_queries_require_review(self):
        for url in ("https://docs.midjourney.com/scene::wide/image.png",
                    IMAGE + "?style=scene::wide", IMAGE + "?style=scene::wide&format=png"):
            for prefix, mode, role in (("Dog --v 9 --sref ", "v9", "style"),
                                       ("Change --edit ", "edit", "edit")):
                with self.subTest(url=url, role=role):
                    result = self.check(prefix + url, "review", mode=mode)
                    self.assertTrue(result["syntax_ok"])
                    self.assertEqual(result["reference_counts"][role], 1)
                    self.assertNotIn("invalid_reference_weight", [i["code"] for i in result["issues"]])

    def test_single_image_needs_text_and_style_always_needs_text(self):
        self.check(IMAGE + " --v 9", "blocked")
        self.check(IMAGE + " " + IMAGE2 + " --v 9")
        self.check(IMAGE + " " + IMAGE2 + " --v 9 --sref 123", "blocked")
        self.check("--v 9", "blocked", platform="web", inspiration_count=2, style_count=1)

    def test_empty_web_prompt_can_use_two_inspiration_attachments(self):
        self.check("", platform="web", selected_version="9", inspiration_count=2)
        for counts in ({"inspiration_count": 1}, {"style_count": 1},
                       {"inspiration_count": 2, "style_count": 1}):
            with self.subTest(counts=counts):
                self.check("", "blocked", platform="web", selected_version="9", **counts)
        self.check("", "blocked", mode="edit", platform="web", edit_count=1)

    def test_advice_does_not_change_pass_to_review(self):
        result = self.check("Dog\nin grass --v 9 --sref random --p")
        self.assertTrue(result["warnings"])
        self.assertFalse(result["reviews"])

    def test_original_length_not_whitespace_normalization(self):
        prompt = "A" + (" " * 4100) + "dog --v 9"
        result = self.check(prompt, "review")
        self.assertEqual(result["length"]["body_characters"], 4104)
        self.has_issue(result, "prompt_too_long")
        self.check("a" * 4090 + " --v 9 --raw", "review")
        self.check("a" * 4090 + " --v 9")
        self.check("a" * 4097 + " --v 9", "review")

    def test_literal_quotes_and_unicode_length_preserved(self):
        prompt = '标题 "光影 --q 2" 😀 --v 9'
        result = self.check(prompt)
        self.assertEqual(result["length"]["whole_characters"], len(prompt))
        self.assertEqual(result["length"]["body_characters"], len('标题 "光影 --q 2" 😀'))

    def test_resource_limits_and_invalid_input(self):
        self.has_issue(self.check("A" * (MAX_INPUT_BYTES + 1), "blocked"), "input_reader_limit")
        self.check("Dog --v 9 --ar " + "9" * 5000 + ":1", "blocked")
        self.check("Dog --v 9 --seed " + "9" * 5000, "blocked")
        for text in ("", None, "\ud800", "Dog\x00 --v 9", FENCE + "\nDog --v 9\n" + FENCE):
            with self.subTest(text=repr(text)[:40]):
                self.check(text, "blocked")

    def test_invalid_attachment_counts(self):
        for count in (-1, 1.5, True):
            for name in ("style_count", "moodboard_count"):
                with self.subTest(count=count, name=name):
                    self.check("Dog --v 9", "blocked", platform="web", **{name: count})

    def test_registry_is_replaceable_without_code_changes(self):
        self.data["parameters"]["newflag"] = {
            "kind": "flag", "verified": True, "aliases": ["newalias"],
            "routes": ["v9"], "platforms": ["discord"],
        }
        self.check("Dog --v 9 --newalias")
        self.check("Dog --v 9 --newalias", "blocked", platform="web")

    def test_unverified_registry_never_reports_pass(self):
        self.data["verification"]["status"] = "unverified"
        self.check("Dog --v 9", "review")
        self.data["verification"]["status"] = "verified"
        self.data["routes"]["v9"]["verified"] = False
        self.check("Dog --v 9", "review")

    def test_missing_registry_never_reports_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.json"
            with patch("lint_prompt.DEFAULT_MANIFEST", missing):
                result = lint("Dog --v 9")
            self.assertEqual(result["status"], "review")
            self.check("Dog --v 9", "blocked", manifest=missing)

    def test_malformed_registry_blocks_cleanly(self):
        variants = []
        data = fixture()
        data["parameters"]["s"]["aliases"] = ["v"]
        variants.append(data)
        data = fixture()
        data["parameters"]["s"]["min"] = float("nan")
        variants.append(data)
        data = fixture()
        data["routes"]["v9"]["max_prompt_chars"] = "4096"
        variants.append(data)
        data = fixture()
        data["parameters"]["v"]["unsupported_routes"] = ["v9"]
        variants.append(data)
        for data in variants:
            with self.subTest(data=str(data)[:50]):
                self.has_issue(self.check("Dog --v 9", "blocked", manifest=data), "manifest_invalid")


class TestCLI(unittest.TestCase):
    def run_cli(self, args, raw=None):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], input=raw,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=8, check=False)

    def test_exit_codes_and_json_scope(self):
        for text, code, status in (("Dog --v 9", 0, "pass"), ("Dog --v 9 --future", 2, "review"),
                                   ("Dog --v 9 --s missing", 1, "blocked")):
            with self.subTest(code=code):
                run = self.run_cli(["--stdin"], text.encode())
                self.assertEqual(run.returncode, code, run.stderr)
                data = json.loads(run.stdout)
                self.assertEqual(data["status"], status)
                self.assertFalse(data["runtime_verified"])

    def test_draft_resolution_routes_and_conflicts(self):
        web = ["--platform", "web"]
        cases = (
            (web, "--draft", 0, "draft", None),
            (["--platform", "discord"], "--draft", 1, "draft", "parameter_platform"),
            ([], "--draft", 2, "draft", "resolution_platform_unknown"),
            (web + ["--selected-resolution", "draft"], "", 0, "draft", None),
            (web + ["--selected-resolution", "hd"], "--draft", 2, None, "selected_setting_conflict"),
            (web, "--draft --hd", 1, None, "parameter_conflict"),
            (web, "--sd --draft", 1, None, "parameter_conflict"),
            (["--platform", "discord"], "--sd", 0, "sd", None),
        )
        for args, suffix, code, effective, issue in cases:
            with self.subTest(args=args, suffix=suffix):
                run = self.run_cli([*args, "--stdin"], ("Moonlit quay --v 9 " + suffix).encode())
                self.assertEqual(run.returncode, code, run.stderr)
                data = json.loads(run.stdout)
                self.assertEqual(data["settings"]["resolution"]["effective"], effective)
                self.assertFalse(data["runtime_verified"])
                if issue:
                    self.assertIn(issue, [i["code"] for i in data["issues"]])

    def test_cli_forwards_web_settings_and_moodboard_context(self):
        cases = (
            (["--platform", "web", "--selected-resolution", "hd"],
             "Landscape --v 9 --ar 5:1", 1, "blocked", "ratio_out_of_range"),
            (["--platform", "web", "--selected-speed", "fast"],
             "Dog --v 9 --relax", 2, "review", "selected_setting_conflict"),
            (["--p-kind", "moodboard"],
             "Dog --v 9 --p m1234 --sref 123 --sw 10", 1, "blocked", "moodboard_parameter_conflict"),
            (["--platform", "web", "--moodboard-count", "1"],
             "Dog --v 9 --sref 123 --sw 10", 1, "blocked", "moodboard_parameter_conflict"),
            (["--platform", "web", "--selected-version", "9", "--inspiration-count", "2"],
             "", 0, "pass", None),
        )
        for args, prompt, code, status, issue in cases:
            with self.subTest(args=args):
                run = self.run_cli([*args, "--stdin"], prompt.encode())
                self.assertEqual(run.returncode, code, run.stderr)
                data = json.loads(run.stdout)
                self.assertEqual(data["status"], status, data)
                if issue is not None:
                    self.assertIn(issue, [i["code"] for i in data["issues"]], data)
                self.assertFalse(data["runtime_verified"])

    def test_file_and_stdin_handle_arbitrary_literal_text_without_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "should-not-exist"
            text = 'Poster "$(touch ' + str(marker) + ')" "' + chr(96) + 'id' + chr(96) + '" 中文 --v 9'
            file = Path(directory) / "prompt.txt"
            file.write_bytes(b"\xef\xbb\xbf" + text.encode())
            a = self.run_cli(["--file", str(file)])
            b = self.run_cli(["--file", "-"], text.encode())
            c = self.run_cli(["--", text])
            self.assertEqual((a.returncode, b.returncode, c.returncode), (0, 0, 0))
            self.assertFalse(marker.exists())
            self.assertEqual(json.loads(a.stdout), json.loads(b.stdout))

    def test_invalid_utf8_and_missing_files_are_structured_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "invalid.txt"
            file.write_bytes(b"\xff")
            for args, raw in ((["--file", str(file)], None), (["--stdin"], b"\xff"),
                              (["--file", str(file.with_name("missing.txt"))], None)):
                with self.subTest(args=args):
                    run = self.run_cli(args, raw)
                    self.assertEqual(run.returncode, 1)
                    self.assertEqual(json.loads(run.stdout)["status"], "blocked")
                    self.assertNotIn(b"Traceback", run.stderr)

    def test_sources_are_mutually_exclusive(self):
        run = self.run_cli(["--stdin", "Dog --v 9"], b"another prompt")
        self.assertEqual(run.returncode, 1)
        self.assertIn(b"exactly one", run.stderr)

    def test_duplicate_manifest_keys_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "manifest.json"
            file.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
            run = self.run_cli(["--manifest", str(file), "--stdin"], b"Dog --v 9")
            self.assertEqual(run.returncode, 1)
            self.assertIn("Duplicate JSON", json.loads(run.stdout)["errors"][0])


class TestAttentionBudget(unittest.TestCase):
    """Text-only controls. Clause roles are agent attestations, not detections."""
    front = ("camera left of the doorway", "a nearby post hides the shorter friend's shoulder",
             "the taller friend stops mid-wave")
    body = "two friends wait; " + "; ".join(front)
    draft = body + " --v 9"

    def test_published_same_words_before_after_and_optional_trim(self):
        text = (SCRIPT.parents[1] / "references" / "attention-budget.md").read_text(encoding="utf-8")
        source, expected = re.findall(FENCE + r"text\n(.*?)\n" + FENCE, text, re.DOTALL)
        result = compile_prompt(source, front=self.front)
        self.assertEqual(result["prompt"], expected)
        self.assertEqual(result["source_lint"]["status"], "pass")
        self.assertEqual(result["candidate_lint"]["status"], "pass")
        self.assertEqual(result["before"], dict(camera=[41, 45], occlusion=[46, 53], action=[54, 58]))
        self.assertEqual(result["after"], dict(camera=[1, 5], occlusion=[6, 13], action=[14, 18]))
        self.assertCountEqual(source.split(), expected.split())
        slim = compile_prompt(source, front=self.front, trim_repeat=["masterpiece"])
        self.assertEqual(slim["removed"], ["masterpiece"])
        self.assertEqual(slim["prompt"], expected.replace("masterpiece; masterpiece;", "masterpiece;"))
        self.assertIn('"夏日  冰室; OPEN"', slim["prompt"])
        self.assertEqual(compile_prompt(expected, front=self.front)["prompt"], expected)

    def test_discord_urls_literals_and_suffix_byte_for_byte(self):
        prefix = IMAGE2 + "  " + IMAGE + "   "
        suffix = '  --sref 123 --sw 50 --ar 3:2 --seed 42 --v 9 --no rain  '
        label = '; sign reads "best quality; masterpiece;  --v 7"'
        draft = prefix + self.body + label + suffix
        r = compile_prompt(draft, front=self.front, platform="discord")
        self.assertEqual(r["prompt"], prefix + "; ".join(self.front) + "; two friends wait" + label + suffix)
        self.assertEqual(r["candidate_lint"]["reference_counts"], dict(inspiration=2, style=1, edit=0))
        self.assertFalse(r["runtime_verified"])

    def test_web_draft_and_ui_assertions(self):
        r = compile_prompt(self.body, front=self.front, platform="web", selected_version="9",
                           inspiration_count=2, style_count=1, selected_resolution="draft",
                           selected_speed="fast")
        self.assertEqual(r["status"], "pass")
        self.assertNotIn("--", r["prompt"])
        self.assertEqual(r["candidate_lint"]["settings"]["resolution"]["effective"], "draft")
        self.assertEqual(r["candidate_lint"]["settings"]["speed"]["effective"], "fast")
        self.assertEqual(r["candidate_lint"]["web_attachment_counts"],
                         dict(inspiration=2, style=1, edit=0, moodboard=0))

    def test_edit_is_not_generation(self):
        r = compile_prompt(self.body, front=self.front, mode="edit", platform="web", edit_count=1)
        self.assertEqual(r["source_lint"]["status"], "pass")
        self.assertEqual(r["status"], "review")
        self.assertIsNone(r["prompt"])

    def test_no_guessing_boundaries_dependencies_or_symmetry(self):
        for unsafe in ("exact axial symmetry", "centred product", "balanced composition", "then turn",
                       "her scarf", "which hides the bag", "左门框", '"a; b" printed on sleeve',
                       "a 'printed; word'", self.front[0]):
            with self.subTest(prefix=unsafe):
                held = compile_prompt(unsafe + "; " + self.draft, front=self.front)
                self.assertEqual(held["status"], "review")
                self.assertIsNone(held["prompt"])
        for args in (None, self.front[:2], self.front[:2] + ("mid-wave",), self.front[:1] * 3):
            self.assertIsNone(compile_prompt(self.draft, front=args)["prompt"])
        self.assertIsNone(compile_prompt(self.draft.replace(";", ","), front=self.front)["prompt"])

    def test_budget_edge_and_no_clipping(self):
        for extra, expected in ((" under a striped awning in afternoon light", "pass"),
                                (" under a striped awning in summer afternoon light", "review")):
            front = (*self.front[:2], self.front[2] + extra)
            r = compile_prompt("two friends; " + "; ".join(reversed(front)) + " --v 9", front=front)
            self.assertEqual(r["status"], expected)
            if expected == "pass":
                self.assertEqual(r["after"]["action"][1], 25)
                self.assertIn(extra, r["prompt"])
            else:
                self.assertEqual(r["after"]["action"][1], 26)
                self.assertIsNone(r["prompt"])

    def test_trimming_is_narrow_and_opt_in(self):
        head = '8k; 8k; best quality; best quality; best quality linen; '
        source = head + self.body + '; label reads "best quality" --v 9'
        self.assertIn(head, compile_prompt(source, front=self.front)["prompt"])
        trimmed = compile_prompt(source, front=self.front, trim_repeat=["best quality"])
        self.assertIn('8k; 8k; best quality; best quality linen;', trimmed["prompt"])
        self.assertIn('label reads "best quality"', trimmed["prompt"])
        for item in ("8k", "best quality linen", "masterpiece"):
            self.assertIsNone(compile_prompt(source, front=self.front, trim_repeat=[item])["prompt"])

    def test_cli_status_comes_from_real_linter(self):
        for flags, suffix, code, issue in ((["--platform", "web"], "--draft", 0, None),
                                           (["--platform", "discord"], "--draft", 1, "parameter_platform"),
                                           ([], "--draft", 2, "resolution_platform_unknown"),
                                           ([], "--future-flag", 2, "unknown_parameter"),
                                           (["--platform", "web", "--selected-resolution", "hd"],
                                            "--draft", 2, "selected_setting_conflict")):
            with self.subTest(flags=flags, suffix=suffix):
                command = [sys.executable, str(SCRIPT.with_name("compile_prompt.py")), "--stdin",
                           "--front", *self.front, *flags]
                run = subprocess.run(command, input=(self.draft + " " + suffix).encode(),
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual(run.returncode, code, run.stderr)
                r = json.loads(run.stdout)
                self.assertEqual(r["source_lint"]["status"], r["status"])
                if issue:
                    self.assertIsNone(r["prompt"])
                    self.assertIn(issue, [x["code"] for x in r["source_lint"]["issues"]])
                else:
                    self.assertTrue(r["prompt"].endswith("--v 9 --draft"))


class TestBundledProfile(unittest.TestCase):
    def test_manifest_and_review_boundaries(self):
        load_manifest(DEFAULT_MANIFEST)
        for prompt, status in (("Dog --v 9 --p", "pass"), ("Dog --v 9 --draft", "review"),
                               ("Dog --v 9 --exp 101", "review"), ("Dog --v 9 --q 2", "blocked"),
                               ("Dog --v 9 --s 50.5", "pass")):
            with self.subTest(prompt=prompt):
                self.assertEqual(lint(prompt)["status"], status)

    def test_published_examples_with_declared_attachment_conditions(self):
        path = SCRIPT.parents[1] / "references" / "examples.md"
        source = path.read_text(encoding="utf-8")
        pattern = r"<!--\s*lint:\s*(\{[^\n]*\})\s*-->\s*" + FENCE + r"text\s*\n(.*?)\n" + FENCE
        examples = re.findall(pattern, source, re.DOTALL)
        self.assertGreater(len(examples), 0, "Examples need explicit lint setup metadata.")
        for index, (metadata, prompt) in enumerate(examples, 1):
            with self.subTest(example=index):
                options = json.loads(metadata)
                expected_status = options.pop("expected_status", "pass")
                expected_issue = options.pop("expected_issue", None)
                result = lint(prompt.strip(), **options)
                self.assertEqual(result["status"], expected_status, result)
                if expected_issue is not None:
                    self.assertIn(expected_issue, [i["code"] for i in result["issues"]], result)
                self.assertFalse(result["runtime_verified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
