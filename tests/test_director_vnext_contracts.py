"""Contract and anti-template tests for Framecraft Director Core vNext (Phase 1).

Covers:
  - the four JSON Schema contracts under skills/framecraft/contracts/;
  - the standard-library validator skills/framecraft/scripts/validate_spec.py;
  - the knowledge/compatibility audit tool tools/audit_knowledge.py;
  - a 12-case anti-template fixture table proving the contracts and validator
    allow bright, comedic, static, minimal, commercial, picture-book,
    expressionless and already-finished-action forms without style errors.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
FRAMECRAFT = ROOT / "skills" / "framecraft"
CONTRACTS = FRAMECRAFT / "contracts"
VALIDATOR_SCRIPT = FRAMECRAFT / "scripts" / "validate_spec.py"
AUDIT_SCRIPT = ROOT / "tools" / "audit_knowledge.py"


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATE = load_module(VALIDATOR_SCRIPT, "framecraft_validate_spec_test")
AUDIT = load_module(AUDIT_SCRIPT, "framecraft_audit_knowledge_test")
SCHEMAS = {
    name: json.loads((CONTRACTS / name).read_text(encoding="utf-8"))
    for name in (
        "scene.schema.json",
        "shot.schema.json",
        "sequence.schema.json",
        "reference.schema.json",
    )
}


def write_lf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def make_reference(
    reference_id="REF_01",
    role="identity",
    verified_attached=True,
    grounding_status="grounded",
    allowed_attributes=None,
    forbidden_attributes=None,
):
    return {
        "reference_id": reference_id,
        "role": role,
        "allowed_attributes": allowed_attributes or ["face_structure"],
        "forbidden_attributes": forbidden_attributes or ["lighting", "composition"],
        "verified_attached": verified_attached,
        "grounding_status": grounding_status,
    }


def make_scene():
    return {
        "schema_version": "framecraft.scene/1",
        "entities": [
            {"id": "father", "kind": "character", "name": "父亲"},
            {"id": "daughter", "kind": "character", "name": "女儿"},
            {"id": "shared_dish", "kind": "object", "name": "共享菜盘"},
            {"id": "food", "kind": "object", "name": "夹起的菜"},
            {"id": "daughter_bowl", "kind": "object", "name": "女儿的碗"},
            {"id": "paper", "kind": "object", "name": "退学通知"},
        ],
        "relationships": [
            {"subject": "father", "predicate": "parent_of", "object": "daughter"},
            {"subject": "father", "predicate": "serves_food_to", "object": "daughter"},
        ],
        "spatial_layout": {
            "places": ["dining_table", "under_table"],
            "positions": [{"entity": "father", "where": "far_side"}],
            "occlusion": [{"viewer": "father", "target": "paper", "by": "tabletop"}],
            "notes": "父女隔桌对坐，桌下动作只有摄影机与女儿可见。",
        },
        "event": {
            "summary": "父亲给女儿夹菜，筷子停在女儿碗上方；女儿把通知往口袋藏。",
            "participants": ["father", "daughter"],
            "stage": "interrupted_before_release",
        },
        "preceding_state": "父亲已经得知女儿准备退学，女儿以为父亲尚不知情。",
        "intentions": [
            {"entity": "father", "goal": "照常给女儿夹菜", "conceal": "已知退学的事"},
            {"entity": "daughter", "goal": "藏起通知", "conceal": "准备退学"},
        ],
        "knowledge": [
            {"holder": "father", "knows": ["女儿准备退学"]},
            {"holder": "daughter", "does_not_know": ["父亲已经知道"]},
        ],
        "environment": {"time": "傍晚", "place": "家中饭桌", "weather": "晴"},
        "art_direction": {
            "medium": "still photograph",
            "style": "restrained realism",
            "lighting_approach": "motivated overhead dining lamp",
        },
        "locks": [],
        "references": [],
        "provenance": {
            "source": "user_explicit",
            "fields": [
                {"path": "entities.father", "source": "user_explicit"},
                {"path": "intentions.father.conceal", "source": "director_inference"},
            ],
            "unconfirmed_assumptions": [],
        },
    }


def make_shot():
    return {
        "schema_version": "framecraft.shot/1",
        "dramatic_purpose": "观众从父亲停在女儿碗上方的筷子察觉他知道真相。",
        "viewer_discovery": [
            "父亲筷子夹着菜停在女儿碗口上方，尚未松开",
            "女儿桌下的手正把通知压进口袋",
        ],
        "selected_instant": "筷子悬在女儿碗口上方，女儿的手刚把纸边塞进外套口袋。",
        "visible_actions": [
            {
                "id": "serve_food",
                "kind": "pinch",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "object": "food",
                "source": "shared_dish",
                "destination": "daughter_bowl",
                "phase": "interrupted_before_release",
                "camera_visibility": "visible",
                "character_visibility": {"father": "visible", "daughter": "visible"},
                "visual_priority": "筷子、菜与女儿碗沿之间的空隙",
            },
            {
                "id": "hide_paper",
                "kind": "conceal",
                "actor": "daughter",
                "effector": "left_hand",
                "object": "paper",
                "destination": "jacket_pocket",
                "phase": "partially_concealed",
                "camera_visibility": "visible",
                "character_visibility": {"father": "occluded_by_table"},
                "visual_priority": "纸边与口袋的接触",
            },
        ],
        "visibility": {
            "camera": ["daughter_bowl", "food_between_chopsticks", "paper_edge"],
            "characters": {
                "father": {"daughter_bowl": "visible", "paper": "occluded_by_table"},
                "daughter": {"chopsticks": "visible", "paper": "visible"},
            },
        },
        "framing": {
            "shot_size": "medium",
            "camera_angle": "eye_level",
            "camera_position": "across_table",
            "composition": {"layers": ["foreground_glasses", "table_and_figures"]},
        },
        "visual_priority": [
            "father's paused chopsticks above daughter's bowl",
            "daughter's hand at the pocket",
        ],
        "focus_and_exposure": {
            "focus_target": "daughter_bowl and chopsticks",
            "depth_of_field": "clear table plane, soft background",
            "exposure_priority": "keep hands, chopsticks and bowl readable",
        },
        "light_response": {
            "sources": ["overhead dining lamp"],
            "response": "soft sheen on porcelain, hands and cheekbones follow the same light",
        },
        "required_text": [],
        "protected_regions": [],
        "uncertainties": [],
        "failure_attribution": [],
        "locks": [],
        "overrides": [],
        "references": [],
    }


def make_sequence():
    return {
        "schema_version": "framecraft.sequence/1",
        "beats": [
            {
                "id": "beat_01",
                "order": 1,
                "summary": "观众看见女儿藏起通知。",
                "state_change": "观众比父亲更早确认隐瞒。",
            }
        ],
        "shots": [
            {
                "id": "shot_01",
                "order": 1,
                "beat_ids": ["beat_01"],
                "dramatic_task": "establish_hidden_paper",
                "shot_spec": make_shot(),
                "state_in": {"paper": "on_lap"},
                "state_out": {"paper": "inside_pocket"},
                "screen_direction": "father_left_daughter_right",
                "cut_reason": "reveal_daughter_concealment",
            }
        ],
        "state_transitions": [
            {
                "from_shot": "shot_01",
                "to_shot": "shot_02",
                "entity": "paper",
                "attribute": "location",
                "before": "daughter_lap",
                "after": "jacket_pocket",
                "cause": "daughter_hides_paper",
            }
        ],
        "audio_timeline": {
            "events": [
                {
                    "id": "a1",
                    "kind": "dialogue",
                    "speaker": "father",
                    "in": 0.2,
                    "out": 1.8,
                    "text": "吃吧。",
                }
            ]
        },
        "picture_timeline": {
            "events": [
                {"id": "p1", "shot_id": "shot_01", "in": 0.0, "out": 3.0}
            ]
        },
    }


def anti_template_cases():
    """Twelve style/instant fixtures sharing the same story core."""
    cases = []

    def add(name, scene_patch=None, shot_patch=None):
        scene = make_scene()
        shot = make_shot()
        if scene_patch:
            scene_patch(scene)
        if shot_patch:
            shot_patch(shot)
        cases.append((name, scene, shot))

    def bright(scene):
        scene["art_direction"] = {
            "medium": "bright commercial photograph",
            "style": "lighthearted sunny comedy",
            "lighting_approach": "high-key soft daylight",
            "palette": ["sky blue", "warm yellow", "clean white"],
        }

    def bright_shot(shot):
        shot["dramatic_purpose"] = "明亮轻快的误会上，父亲夸张地夹菜逗笑女儿。"
        shot["viewer_discovery"] = ["both share a bright laugh at the table"]
        shot["selected_instant"] = "父亲举着筷子夸张示意，女儿笑到眯眼。"
        shot["visible_actions"] = [
            {
                "id": "playful_serve",
                "kind": "serve",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "object": "food",
                "source": "shared_dish",
                "destination": "daughter_bowl",
                "phase": "in_progress",
                "visual_priority": "bright laugh and lifted chopsticks",
            }
        ]
        shot["framing"]["shot_size"] = "medium"
        shot["light_response"] = "high-key daylight wraps both faces and the table"

    add("bright_light_comedy", bright, bright_shot)

    def restrained(scene):
        scene["art_direction"] = {
            "medium": "still photograph",
            "style": "restrained realism",
            "lighting_approach": "single motivated overhead lamp",
        }
    add("restrained_realism", restrained)

    def commercial(scene):
        scene["art_direction"] = {
            "medium": "studio advertising photograph",
            "style": "high-saturation commercial advertising",
            "lighting_approach": "crisp product key light on white sweep",
            "palette": ["vivid red", "clean white", "tropical teal"],
        }

    def commercial_shot(shot):
        shot["dramatic_purpose"] = "高饱和商业广告画面，产品与人物关系清晰。"
        shot["viewer_discovery"] = ["product clearly presented in foreground"]
        shot["selected_instant"] = "父亲把冒着气泡的饮料放到女儿面前，标志完整可见。"
        shot["visible_actions"] = [
            {
                "id": "place_drink",
                "kind": "place",
                "actor": "father",
                "effector": "right_hand",
                "object": "sparkling_bottle",
                "source": "cooler",
                "destination": "table_center",
                "phase": "completed",
                "camera_visibility": "visible",
                "visual_priority": "bottle label and condensation",
            }
        ]
        shot["framing"]["shot_size"] = "medium_close"
        shot["required_text"] = ["SPARKLING SPRING"]
        shot["light_response"] = "crisp specular highlights on the bottle, clean white background"

    add("high_saturation_commercial", commercial, commercial_shot)

    def static_composition_shot(shot):
        shot["dramatic_purpose"] = "正面静态构图中的餐桌关系。"
        shot["viewer_discovery"] = ["centered symmetrical table and two figures"]
        shot["selected_instant"] = "两人端坐桌边，双手安静放好，动作已停。"
        shot["visible_actions"] = [
            {
                "id": "still_posture",
                "kind": "posture",
                "actor": "father",
                "effector": "upper_body",
                "phase": "static_hold",
                "visual_priority": "symmetrical placement",
            }
        ]
        shot["framing"] = {
            "shot_size": "medium_full",
            "camera_angle": "eye_level",
            "camera_position": "dead_center_front",
            "composition": {"symmetry": "centered"},
        }

    add("frontal_static_composition", None, static_composition_shot)

    def monochrome(scene):
        scene["art_direction"] = {
            "medium": "black and white still photograph",
            "style": "German expressionist shadow play",
            "palette": ["black", "white", "silver grey"],
            "lighting_approach": "hard side key with deep shadows",
        }

    def monochrome_shot(shot):
        shot["framing"]["shot_size"] = "close_up"
        shot["viewer_discovery"] = ["父亲下颌收紧、瞳孔微收，黑白硬光强调脸部明暗"]
        shot["visible_actions"] = [
            {
                "id": "jaw_tighten",
                "kind": "expression",
                "actor": "father",
                "effector": "jaw",
                "phase": "in_progress",
                "camera_visibility": "visible",
                "visual_priority": "下颌与瞳孔",
                "light_response": "hard side key splits the face into light and shadow",
            }
        ]

    add("black_and_white_expressionism", monochrome, monochrome_shot)

    def picturebook(scene):
        scene["art_direction"] = {
            "medium": "children's picture book illustration",
            "style": "soft watercolor and colored pencil",
            "palette": ["pastel yellow", "leaf green", "berry red"],
        }

    def picturebook_shot(shot):
        shot["framing"]["shot_size"] = "wide"
        shot["dramatic_purpose"] = "儿童绘本跨页，桌边晚餐被画成温暖的家。"
        shot["viewer_discovery"] = ["small round table, two cheerful figures and a paper kite"]
        shot["selected_instant"] = "父亲举着一双大筷子，女儿把纸折成小飞机。"
        shot["visible_actions"] = [
            {
                "id": "raise_chopsticks",
                "kind": "gesture",
                "actor": "father",
                "effector": "right_hand",
                "object": "chopsticks",
                "phase": "in_progress",
                "visual_priority": "friendly silhouette of raised chopsticks",
            }
        ]
        shot["light_response"] = "flat watercolor washes with soft paper texture"

    add("children_picture_book", picturebook, picturebook_shot)

    def minimal_architecture(scene):
        scene["art_direction"] = {
            "medium": "architectural photograph",
            "style": "minimalist clean geometry",
            "palette": ["warm concrete", "off-white", "pale grey"],
            "lighting_approach": "single strip of daylight across a bare wall",
        }

    def minimal_shot(shot):
        shot["framing"]["shot_size"] = "extreme_wide"
        shot["dramatic_purpose"] = "极简建筑空间里只留一条光带与两个极小的人。"
        shot["viewer_discovery"] = ["empty concrete hall, a narrow band of light on the wall"]
        shot["selected_instant"] = "空荡大厅中，两人隔着长桌静坐。"
        shot["visible_actions"] = [
            {
                "id": "seated_stillness",
                "kind": "settled",
                "actor": "father",
                "effector": "whole_body",
                "phase": "static_hold",
                "visual_priority": "scale of the empty hall",
            }
        ]
        shot["light_response"] = "a single daylight band models the wall and floor"

    add("minimal_architecture", minimal_architecture, minimal_shot)

    def fantasy(scene):
        scene["art_direction"] = {
            "medium": "fantasy cinematic still",
            "style": "mythic fantasy epic",
            "palette": ["emerald", "antique gold", "storm violet"],
            "lighting_approach": "glowing rune light against stormy dusk",
        }

    def fantasy_shot(shot):
        shot["framing"]["shot_size"] = "wide"
        shot["dramatic_purpose"] = "奇幻史诗场景，父亲把发光钥匙交给女儿。"
        shot["viewer_discovery"] = ["glowing key crossing from father to daughter before a stone gate"]
        shot["selected_instant"] = "发光钥匙悬在女儿掌心上方，远处石门开启。"
        shot["visible_actions"] = [
            {
                "id": "offer_key",
                "kind": "handover",
                "actor": "father",
                "effector": "right_hand",
                "instrument": None,
                "object": "glowing_key",
                "source": "father_palm",
                "destination": "daughter_palm",
                "phase": "mid_transfer",
                "camera_visibility": "visible",
                "visual_priority": "glowing key and two hands",
            }
        ]
        shot["light_response"] = "emerald key glow lights both hands while dusk stays violet"

    add("fantasy_epic", fantasy, fantasy_shot)

    def surveillance(scene):
        scene["art_direction"] = {
            "medium": "CCTV security camera still",
            "style": "surveillance footage",
            "lighting_approach": "flat fluorescent corridor lighting",
        }

    def surveillance_shot(shot):
        shot["framing"] = {
            "shot_size": "wide",
            "camera_angle": "high_corner",
            "camera_position": "ceiling_corner",
            "subject_scale": "small",
        }
        shot["dramatic_purpose"] = "监控视角记录走廊里两人的距离。"
        shot["viewer_discovery"] = ["two small figures at opposite ends of a corridor"]
        shot["selected_instant"] = "父亲站在走廊中段，女儿走向尽头。"
        shot["visible_actions"] = [
            {
                "id": "walk_away",
                "kind": "locomotion",
                "actor": "daughter",
                "effector": "legs",
                "phase": "in_progress",
                "camera_visibility": "visible",
                "visual_priority": "distance between the two figures",
            }
        ]
        shot["required_text"] = ["CAM 03 14:22:07"]

    add("surveillance_camera", surveillance, surveillance_shot)

    def documentary(scene):
        scene["art_direction"] = {
            "medium": "handheld documentary photograph",
            "style": "rough daily-life snapshot with slight motion blur",
            "lighting_approach": "mixed window and kitchen fluorescent light",
        }

    def documentary_shot(shot):
        shot["framing"]["shot_size"] = "medium"
        shot["selected_instant"] = "女儿已经把纸塞进口袋，父亲低头继续吃饭。"
        shot["viewer_discovery"] = ["paper already tucked away, father eating quietly"]
        shot["visible_actions"] = [
            {
                "id": "eat_after",
                "kind": "settled",
                "actor": "father",
                "effector": "right_hand",
                "object": "bowl",
                "phase": "aftermath",
                "camera_visibility": "visible",
                "visual_priority": "ordinary tabletop",
            }
        ]

    add("rough_life_documentary", documentary, documentary_shot)

    def no_expression_shot(shot):
        shot["dramatic_purpose"] = "父亲刻意不显露任何明显表情。"
        shot["viewer_discovery"] = ["father's face stays neutral, no visible expression"]
        shot["selected_instant"] = "父亲面部平静无表情，双手停在桌沿。"
        shot["visible_actions"] = [
            {
                "id": "neutral_hold",
                "kind": "posture",
                "actor": "father",
                "effector": "face",
                "phase": "static_hold",
                "visual_priority": "neutral face and still hands",
            }
        ]
        shot["framing"]["shot_size"] = "medium"

    add("no_obvious_expression", None, no_expression_shot)

    def finished_action_shot(shot):
        shot["dramatic_purpose"] = "动作已经全部结束，只留下结果。"
        shot["viewer_discovery"] = ["teapot resting on the table, hands already withdrawn"]
        shot["selected_instant"] = "茶壶已放回桌面，父亲双手离开茶壶。"
        shot["visible_actions"] = [
            {
                "id": "finished_pour",
                "kind": "settled",
                "actor": "father",
                "effector": "right_hand",
                "object": "teapot",
                "phase": "completed",
                "camera_visibility": "visible",
                "visual_priority": "teapot resting on the table",
            }
        ]
        shot["framing"]["shot_size"] = "medium"
        shot["selected_instant"] = "动作已经完全结束：茶壶稳稳放在桌面，杯口不再有水流。"

    add("action_already_finished", None, finished_action_shot)
    return cases


class SchemaContracts(unittest.TestCase):
    def test_schemas_parse_and_are_valid_draft_2020_12(self):
        self.assertEqual(
            set(SCHEMAS),
            {"scene.schema.json", "shot.schema.json", "sequence.schema.json", "reference.schema.json"},
        )
        for name, schema in SCHEMAS.items():
            with self.subTest(schema=name):
                Draft202012Validator.check_schema(schema)
                self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
                self.assertEqual(schema["type"], "object")
                self.assertIn("title", schema)
        self.assertTrue(SCHEMAS["scene.schema.json"]["properties"]["schema_version"]["const"])
        self.assertTrue(SCHEMAS["shot.schema.json"]["properties"]["schema_version"]["const"])
        self.assertTrue(SCHEMAS["sequence.schema.json"]["properties"]["schema_version"]["const"])

    def test_scene_schema_covers_blueprint_fields_and_enums(self):
        scene = SCHEMAS["scene.schema.json"]
        props = set(scene["properties"])
        for field in (
            "schema_version",
            "entities",
            "relationships",
            "spatial_layout",
            "event",
            "preceding_state",
            "intentions",
            "knowledge",
            "environment",
            "art_direction",
            "locks",
            "references",
            "provenance",
        ):
            self.assertIn(field, props, field)
        self.assertEqual(
            set(scene["$defs"]["source"]["enum"]),
            {
                "user_explicit",
                "user_reference",
                "confirmed_canon",
                "director_inference",
                "platform_adaptation",
                "unconfirmed_assumption",
            },
        )
        self.assertEqual(
            set(scene["$defs"]["lock"]["required"]),
            {"id", "target", "immutable"},
        )

    def test_shot_schema_covers_action_fields_and_failure_enum(self):
        shot = SCHEMAS["shot.schema.json"]
        self.assertIn("visible_actions", shot["properties"])
        action_props = set(shot["$defs"]["action"]["properties"])
        for field in (
            "actor",
            "effector",
            "instrument",
            "object",
            "source",
            "destination",
            "phase",
            "character_visibility",
            "camera_visibility",
            "visibility",
            "framing",
            "visual_priority",
            "focus_and_exposure",
            "light_response",
            "required_text",
            "protected_regions",
            "uncertainties",
            "failure_attribution",
        ):
            self.assertIn(field, action_props, field)
        expected_categories = {
            "INTENT",
            "DIRECTION",
            "RELATION",
            "VISIBILITY",
            "PERFORMANCE",
            "COMPILATION",
            "BINDING",
            "RENDER",
            "CONTINUITY",
            "EDITING",
            "PREFERENCE",
        }
        self.assertEqual(len(expected_categories), 11)
        self.assertEqual(set(shot["$defs"]["failure_category"]["enum"]), expected_categories)
        for field in (
            "dramatic_purpose",
            "viewer_discovery",
            "selected_instant",
            "visible_actions",
            "visibility",
            "framing",
            "visual_priority",
            "focus_and_exposure",
            "light_response",
            "required_text",
            "protected_regions",
            "uncertainties",
            "failure_attribution",
        ):
            self.assertIn(field, shot["properties"], field)

    def test_sequence_schema_reserves_phase_2_3_fields(self):
        sequence = SCHEMAS["sequence.schema.json"]
        props = sequence["properties"]
        for field in (
            "beats",
            "shots",
            "state_transitions",
            "audio_timeline",
            "picture_timeline",
        ):
            self.assertIn(field, props, field)
        self.assertIn("events", sequence["$defs"]["timeline"]["oneOf"][1]["properties"])

    def test_reference_schema_has_required_binding_fields(self):
        reference = SCHEMAS["reference.schema.json"]
        self.assertEqual(
            set(reference["required"]),
            {
                "reference_id",
                "role",
                "allowed_attributes",
                "forbidden_attributes",
                "verified_attached",
                "grounding_status",
            },
        )
        self.assertIn("grounding_status", reference["properties"])
        self.assertIn("verified_attached", reference["properties"])

    def test_provenance_source_enum_stays_distinct_from_action_source_origin(self):
        shot = SCHEMAS["shot.schema.json"]
        scene = SCHEMAS["scene.schema.json"]
        source_enum = set(shot["$defs"]["source"]["enum"])
        self.assertEqual(source_enum, set(scene["$defs"]["source"]["enum"]))
        # scene-and-shot.md Mode B mapping resolves to these documented values.
        documented_mapping = {
            "user_locked": {"user_explicit", "confirmed_canon"},
            "user_implied": {"unconfirmed_assumption"},
            "director_inferred": {"director_inference"},
            "reference_bound": {"user_reference"},
            "platform_adaptation": {"platform_adaptation"},
        }
        for values in documented_mapping.values():
            self.assertTrue(values <= source_enum, values)
        # visible_actions[].source is the action origin (an entity or offscreen
        # marker), not one of the provenance fact-source labels.
        action_source = shot["$defs"]["action"]["properties"]["source"]
        self.assertNotEqual(action_source, {"$ref": "#/$defs/source"})
        self.assertIn({"$ref": "#/$defs/entity_ref"}, action_source["oneOf"])
        self.assertIn({"type": "null"}, action_source["oneOf"])
        provenance_fields = shot["$defs"]["provenance"]["properties"]["fields"]
        self.assertEqual(
            provenance_fields["items"]["properties"]["source"],
            {"$ref": "#/$defs/source"},
        )

    def test_fixtures_validate_against_their_schemas(self):
        cases = [
            ("scene.schema.json", make_scene()),
            ("shot.schema.json", make_shot()),
            ("sequence.schema.json", make_sequence()),
            ("reference.schema.json", make_reference()),
        ]
        for schema_name, document in cases:
            with self.subTest(schema=schema_name):
                validator = Draft202012Validator(SCHEMAS[schema_name])
                errors = sorted(validator.iter_errors(document), key=lambda err: list(err.absolute_path))
                self.assertEqual(
                    errors,
                    [],
                    [f"{list(err.absolute_path)}: {err.message}" for err in errors],
                )


class ValidatorBehavior(unittest.TestCase):
    def assert_clean(self, kind, document):
        report = VALIDATE.validate_document(kind, document)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["error_count"], 0, report["diagnostics"])
        return report

    def codes(self, report, severity=None):
        items = report["diagnostics"]
        if severity is not None:
            items = [item for item in items if item["severity"] == severity]
        return [item["code"] for item in items]

    def test_normal_samples_for_multiple_styles_pass(self):
        # Ordinary realism, bright commercial, minimal architecture, comedy, fantasy.
        wanted = {
            "restrained_realism",
            "bright_light_comedy",
            "high_saturation_commercial",
            "minimal_architecture",
            "fantasy_epic",
        }
        seen = set()
        for name, scene, shot in anti_template_cases():
            if name not in wanted:
                continue
            seen.add(name)
            with self.subTest(case=name):
                scene_report = self.assert_clean("scene", scene)
                shot_report = self.assert_clean("shot", shot)
                self.assertEqual(scene_report["diagnostics"], [])
                self.assertEqual(shot_report["diagnostics"], [])
        self.assertEqual(seen, wanted)

    def test_transfer_action_missing_destination_fails_like_v2_bowl(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "serve_food",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "object": "food",
                "source": "shared_dish",
                "phase": "interrupted_before_release",
                "camera_visibility": "visible",
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("ACTION_MISSING_DESTINATION", self.codes(report, "error"))
        diagnostic = next(d for d in report["errors"] if d["code"] == "ACTION_MISSING_DESTINATION")
        self.assertEqual(diagnostic["path"], "$.visible_actions[0].destination")
        self.assertIn("destination", diagnostic["message"])

    def test_transfer_action_missing_object_fails(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "handover",
                "kind": "handover",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "destination": "daughter_bowl",
                "phase": "mid_transfer",
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("ACTION_MISSING_OBJECT", self.codes(report, "error"))
        diagnostic = next(d for d in report["errors"] if d["code"] == "ACTION_MISSING_OBJECT")
        self.assertEqual(diagnostic["path"], "$.visible_actions[0].object")

    def test_transfer_kind_without_object_or_destination_reports_both(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {"id": "deliver", "kind": "delivery", "actor": "father", "effector": "right_hand"}
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        codes = self.codes(report, "error")
        self.assertIn("ACTION_MISSING_OBJECT", codes)
        self.assertIn("ACTION_MISSING_DESTINATION", codes)

    def test_transfer_action_missing_actor_fails(self):
        shot = make_shot()
        action = copy.deepcopy(shot["visible_actions"][0])
        action.pop("actor")
        shot["visible_actions"] = [action]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("ACTION_MISSING_ACTOR", self.codes(report, "error"))
        diagnostic = next(d for d in report["errors"] if d["code"] == "ACTION_MISSING_ACTOR")
        self.assertEqual(diagnostic["path"], "$.visible_actions[0].actor")
        self.assertIn("actor", diagnostic["message"])

    def test_explicit_transfer_action_missing_source_fails(self):
        for kind in ("pinch", "handover", "pick", "delivery"):
            with self.subTest(kind=kind):
                shot = make_shot()
                shot["visible_actions"] = [
                    {
                        "id": "serve_food",
                        "kind": kind,
                        "actor": "father",
                        "effector": "right_hand",
                        "instrument": "chopsticks",
                        "object": "food",
                        "destination": "daughter_bowl",
                        "phase": "mid_transfer",
                    }
                ]
                report = VALIDATE.validate_shot(shot)
                self.assertFalse(report["valid"])
                self.assertIn("ACTION_MISSING_SOURCE", self.codes(report, "error"))
                diagnostic = next(
                    d for d in report["errors"] if d["code"] == "ACTION_MISSING_SOURCE"
                )
                self.assertEqual(diagnostic["path"], "$.visible_actions[0].source")
                self.assertIn("source", diagnostic["message"])

    def test_missing_actor_and_source_report_both_faults(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "handover",
                "kind": "handover",
                "effector": "right_hand",
                "object": "glowing_key",
                "destination": "daughter_palm",
            }
        ]
        codes = self.codes(VALIDATE.validate_shot(shot), "error")
        self.assertIn("ACTION_MISSING_ACTOR", codes)
        self.assertIn("ACTION_MISSING_SOURCE", codes)

    def test_actor_and_source_exemptions_do_not_false_positive(self):
        shot = make_shot()
        shot["visible_actions"] = [
            # Non-transfer action with no actor/source.
            {
                "id": "ambient_rain",
                "kind": "ambient",
                "effector": "rain_on_window",
                "phase": "ongoing",
            },
            # Intentional actor omission on a transfer-like action.
            {
                "id": "offscreen_hand",
                "kind": "handover",
                "actor_omitted": True,
                "effector": "visible_hand",
                "object": "letter",
                "source": "offscreen",
                "destination": "table_center",
            },
            # Explicit offscreen source markers with actor/object/destination.
            {
                "id": "source_omitted_flag",
                "kind": "delivery",
                "actor": "waiter",
                "effector": "right_hand",
                "object": "dish",
                "source_omitted": True,
                "destination": "table_center",
            },
            {
                "id": "source_offscreen_token",
                "kind": "handover",
                "actor": "father",
                "effector": "right_hand",
                "object": "key",
                "source": "offscreen",
                "destination": "daughter_palm",
            },
            {
                "id": "source_offscreen_flag",
                "kind": "pick",
                "actor": "daughter",
                "effector": "right_hand",
                "object": "paper",
                "source_offscreen": True,
                "destination": "jacket_pocket",
            },
            # Concealment may rely on destination/phase without a source.
            {
                "id": "hide_paper",
                "kind": "conceal",
                "actor": "daughter",
                "effector": "left_hand",
                "object": "paper",
                "destination": "jacket_pocket",
                "phase": "partially_concealed",
            },
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

    def test_simple_non_transfer_actions_do_not_false_positive(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "smile",
                "actor": "daughter",
                "effector": "face",
                "phase": "in_progress",
            },
            {
                "id": "look_at_door",
                "kind": "look",
                "actor": "father",
                "effector": "eyes",
                "phase": "settled",
            },
            {
                "id": "hold_chopsticks_resting",
                "kind": "hold",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "object": "chopsticks",
                "phase": "static_hold",
            },
            {
                "id": "gesture_escape_hatch",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "object": "chopsticks",
                "transfer": False,
                "phase": "static_hold",
            },
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

    def test_wide_shot_with_micro_detail_warns_like_u8(self):
        shot = make_shot()
        shot["framing"]["shot_size"] = "extreme_wide"
        shot["viewer_discovery"] = [
            "远处男子吞咽，手指缩回袖口，目光落在女方袖口",
            "女方手腕下垂，未点亮的灯笼倾斜",
        ]
        shot["visible_actions"] = [
            {
                "id": "distant_swallow",
                "kind": "expression",
                "actor": "father",
                "effector": "throat",
                "phase": "in_progress",
                "camera_visibility": "visible",
                "visual_priority": "喉结与手指微动",
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["error_count"], 0)
        self.assertIn("VISIBILITY_SCALE_CONFLICT", self.codes(report, "warning"))
        diagnostic = next(d for d in report["warnings"] if d["code"] == "VISIBILITY_SCALE_CONFLICT")
        self.assertEqual(diagnostic["path"], "$.framing.shot_size")
        self.assertEqual(len(report["warnings"]), 1)

        for size in ("wide", "extreme_wide"):
            with self.subTest(size=size):
                variant = copy.deepcopy(shot)
                variant["framing"]["shot_size"] = size
                result = VALIDATE.validate_shot(variant)
                self.assertIn("VISIBILITY_SCALE_CONFLICT", self.codes(result, "warning"))

    def test_wide_scale_warning_can_be_resolved_by_mechanism_or_framing(self):
        shot = make_shot()
        shot["framing"]["shot_size"] = "wide"
        shot["viewer_discovery"] = ["远处男子吞咽，指尖停在袖口"]
        shot["visible_actions"] = [
            {"id": "swallow", "kind": "expression", "actor": "father", "effector": "throat"}
        ]

        with_mechanism = copy.deepcopy(shot)
        with_mechanism["framing"]["auxiliary_readability"] = "画中画特写插入喉结与指尖"
        report = VALIDATE.validate_shot(with_mechanism)
        self.assertTrue(report["valid"])
        self.assertEqual(report["diagnostics"], [])

        close_up = copy.deepcopy(shot)
        close_up["framing"]["shot_size"] = "close_up"
        report = VALIDATE.validate_shot(close_up)
        self.assertTrue(report["valid"])
        self.assertEqual(report["diagnostics"], [])

        coarse_wide = copy.deepcopy(shot)
        coarse_wide["viewer_discovery"] = ["两人分站回廊两端，距离与朝向清楚可读"]
        coarse_wide["visible_actions"] = [
            {"id": "distance", "kind": "posture", "actor": "father", "effector": "whole_body"}
        ]
        report = VALIDATE.validate_shot(coarse_wide)
        self.assertTrue(report["valid"])
        self.assertEqual(report["diagnostics"], [])

    def test_immutable_lock_conflict_is_error(self):
        shot = make_shot()
        shot["locks"] = [
            {
                "id": "lock_camera",
                "target": "framing.camera_position",
                "value": "frontal_static",
                "immutable": True,
                "source": "user_explicit",
            }
        ]
        shot["overrides"] = [
            {
                "target": "framing.camera_position",
                "value": "diagonal_side",
                "source": "platform_adaptation",
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("LOCK_OVERRIDE_CONFLICT", self.codes(report, "error"))
        conflict = next(d for d in report["errors"] if d["code"] == "LOCK_OVERRIDE_CONFLICT")
        self.assertEqual(conflict["path"], "$.overrides[0]")
        self.assertEqual(conflict["lock_id"], "lock_camera")

        by_id = make_shot()
        by_id["locks"] = [
            {"id": "lock_camera", "target": "framing.camera_position", "immutable": True}
        ]
        by_id["overrides"] = [{"lock_id": "lock_camera", "value": "anything"}]
        self.assertIn("LOCK_OVERRIDE_CONFLICT", self.codes(VALIDATE.validate_shot(by_id), "error"))

        via_modifications = make_shot()
        via_modifications["locks"] = [
            {"id": "lock_style", "target": "art_direction.style", "immutable": True}
        ]
        via_modifications["modifications"] = [{"target": "art_direction.style", "value": "noir"}]
        self.assertIn(
            "LOCK_OVERRIDE_CONFLICT", self.codes(VALIDATE.validate_shot(via_modifications), "error")
        )

        scene = make_scene()
        scene["locks"] = [
            {"id": "lock_costume", "target": "entities.father.costume", "value": "white_suit", "immutable": True}
        ]
        scene["overrides"] = [{"target": "entities.father.costume", "value": "dark_coat"}]
        scene_report = VALIDATE.validate_scene(scene)
        self.assertFalse(scene_report["valid"])
        self.assertIn("LOCK_OVERRIDE_CONFLICT", self.codes(scene_report, "error"))

    def test_non_conflicting_or_mutable_overrides_are_allowed(self):
        shot = make_shot()
        shot["locks"] = [
            {"id": "lock_camera", "target": "framing.camera_position", "value": "frontal", "immutable": True},
            {"id": "lock_soft", "target": "framing.camera_angle", "value": "eye_level", "immutable": False},
        ]
        shot["overrides"] = [
            {"target": "framing.camera_position", "value": "frontal"},
            {"target": "framing.camera_angle", "value": "low_angle"},
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertNotIn("LOCK_OVERRIDE_CONFLICT", self.codes(report))

    def test_required_text_blank_is_error_and_nonempty_passes(self):
        shot = make_shot()
        shot["required_text"] = ["渡口 TIDE 7:05"]
        self.assertTrue(VALIDATE.validate_shot(shot)["valid"])

        shot["required_text"] = ["   "]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("REQUIRED_TEXT_EMPTY", self.codes(report, "error"))

        shot["required_text"] = [{"text": ""}]
        report = VALIDATE.validate_shot(shot)
        self.assertIn("REQUIRED_TEXT_EMPTY", self.codes(report, "error"))

        shot["required_text"] = [{"language": "zh", "exact": True}]
        report = VALIDATE.validate_shot(shot)
        self.assertIn("REQUIRED_TEXT_EMPTY", self.codes(report, "error"))

        shot["required_text"] = [{"text": "渡口 TIDE 7:05", "language": "zh", "exact": True}]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])

    def test_unverified_identity_reference_warns(self):
        shot = make_shot()
        shot["references"] = [
            make_reference(
                reference_id="REF_FACE",
                role="identity",
                verified_attached=False,
                grounding_status="claimed_unverified",
            )
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["errors"])
        self.assertIn("REFERENCE_UNVERIFIED_IDENTITY", self.codes(report, "warning"))
        warning = next(d for d in report["warnings"] if d["code"] == "REFERENCE_UNVERIFIED_IDENTITY")
        self.assertEqual(warning["path"], "$.references[0]")

        verified = make_shot()
        verified["references"] = [make_reference(verified_attached=True)]
        self.assertEqual(VALIDATE.validate_shot(verified)["diagnostics"], [])

        style_ref = make_shot()
        style_ref["references"] = [
            make_reference(
                reference_id="REF_STYLE",
                role="style",
                verified_attached=False,
                grounding_status="claimed_unverified",
            )
        ]
        self.assertEqual(VALIDATE.validate_shot(style_ref)["diagnostics"], [])

        claimed = make_shot()
        claimed["references"] = [
            dict(
                make_reference(
                    reference_id="REF_CUSTOM",
                    role="other",
                    verified_attached=False,
                    grounding_status="missing_attachment",
                ),
                claims_identity_binding=True,
            )
        ]
        report = VALIDATE.validate_shot(claimed)
        self.assertIn("REFERENCE_UNVERIFIED_IDENTITY", self.codes(report, "warning"))

        standalone = VALIDATE.validate_reference(
            make_reference(reference_id="REF_STANDALONE", verified_attached=False)
        )
        self.assertIn("REFERENCE_UNVERIFIED_IDENTITY", self.codes(standalone, "warning"))

    def test_sequence_document_passes(self):
        report = self.assert_clean("sequence", make_sequence())
        self.assertEqual(report["diagnostics"], [])
        self.assertTrue(VALIDATE.validate_sequence({"schema_version": "framecraft.sequence/1"})["valid"])

    def test_cli_json_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            good_scene = base / "scene.json"
            good_shot = base / "shot.json"
            good_sequence = base / "sequence.json"
            bad_shot = base / "bad_shot.json"
            warning_shot = base / "warning_shot.json"
            good_scene.write_text(json.dumps(make_scene(), ensure_ascii=False), encoding="utf-8")
            good_shot.write_text(json.dumps(make_shot(), ensure_ascii=False), encoding="utf-8")
            good_sequence.write_text(json.dumps(make_sequence(), ensure_ascii=False), encoding="utf-8")

            bad = make_shot()
            bad["visible_actions"] = [
                {
                    "id": "serve_food",
                    "actor": "father",
                    "effector": "right_hand",
                    "instrument": "chopsticks",
                    "object": "food",
                    "phase": "interrupted_before_release",
                }
            ]
            bad_shot.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")

            warning = make_shot()
            warning["framing"]["shot_size"] = "wide"
            warning["viewer_discovery"] = ["远处父亲吞咽，指尖停在袖口"]
            warning_shot.write_text(json.dumps(warning, ensure_ascii=False), encoding="utf-8")

            run = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(VALIDATOR_SCRIPT),
                    "--scene",
                    str(good_scene),
                    "--shot",
                    str(good_shot),
                    "--sequence",
                    str(good_sequence),
                    "--json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            data = json.loads(run.stdout)
            self.assertTrue(data["valid"])
            self.assertEqual(data["error_count"], 0)
            self.assertEqual([item["kind"] for item in data["files"]], ["scene", "shot", "sequence"])
            self.assertEqual(len(data["diagnostics"]), 0)

            failed = subprocess.run(
                [sys.executable, "-B", str(VALIDATOR_SCRIPT), "--shot", str(bad_shot), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
            failed_data = json.loads(failed.stdout)
            self.assertFalse(failed_data["valid"])
            self.assertIn("ACTION_MISSING_DESTINATION", [d["code"] for d in failed_data["errors"]])

            warned = subprocess.run(
                [sys.executable, "-B", str(VALIDATOR_SCRIPT), "--shot", str(warning_shot), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(warned.returncode, 0, warned.stdout + warned.stderr)
            warned_data = json.loads(warned.stdout)
            self.assertTrue(warned_data["valid"])
            self.assertEqual(warned_data["warning_count"], 1)
            self.assertEqual(
                warned_data["warnings"][0]["code"], "VISIBILITY_SCALE_CONFLICT"
            )


class ValidatorRegressions(unittest.TestCase):
    """Regression cases for Director Core vNext validator review findings."""

    def error_codes(self, report):
        return [item["code"] for item in report["errors"]]

    def test_chinese_non_transfer_intent_not_misclassified_as_transfer(self):
        shot_validator = Draft202012Validator(SCHEMAS["shot.schema.json"])
        actions = [
            {
                "id": "hold_folder",
                "kind": "hold",
                "actor": "A",
                "object": "文件夹",
                "transfer": False,
                "intent": "握住文件夹",
            },
            {
                "id": "pass_kindness",
                "kind": "look",
                "actor": "A",
                "intent": "传递善意",
            },
            {
                "id": "hold_jacket",
                "kind": "hold",
                "actor": "A",
                "object": "夹克",
                "transfer": False,
                "intent": "整理夹克",
            },
            {
                "id": "hold_tool",
                "kind": "hold",
                "actor": "A",
                "object": "工具",
                "transfer": False,
                "intent": "静持工具",
            },
            {
                "id": "hold_folder_flag_only",
                "actor": "A",
                "object": "文件夹",
                "transfer": False,
                "intent": "握住文件夹",
            },
            {
                "id": "walk_in_jacket_nl_only",
                "actor": "A",
                "object": "夹克",
                "intent": "穿着夹克向前走",
            },
            {
                "id": "walk_with_folder_nl_only",
                "actor": "A",
                "object": "文件夹",
                "intent": "拿着文件夹向门口走",
            },
            {
                "id": "share_goodwill_nl_only",
                "actor": "A",
                "intent": "传递善意给别人",
            },
        ]
        for action in actions:
            with self.subTest(action=action["id"]):
                shot = make_shot()
                shot["visible_actions"] = [action]
                schema_errors = list(shot_validator.iter_errors(shot))
                self.assertEqual(schema_errors, [], [error.message for error in schema_errors])
                report = VALIDATE.validate_shot(shot)
                self.assertTrue(report["valid"], report["diagnostics"])
                self.assertEqual(report["diagnostics"], [])

        # Real action-semantic Chinese/English transfer phrases are still diagnosed.
        for case_id, obj, intent in (
            ("serve_tool", "工具", "把工具夹起递向乙"),
            ("pass_water", "水杯", "递一杯水给同事"),
            ("pass_jacket", "夹克", "递一件夹克给同事"),
            ("pass_folder", "文件夹", "把文件夹递给同事"),
            ("pinch_tofu", "豆腐", "夹一块豆腐给孩子"),
            ("delivering_parcel", "parcel", "delivering the parcel"),
            ("transferring_parcel", "parcel", "transferring the parcel"),
        ):
            with self.subTest(transfer_case=case_id):
                transfer = make_shot()
                transfer["visible_actions"] = [
                    {
                        "id": case_id,
                        "actor": "A",
                        "object": obj,
                        "intent": intent,
                    }
                ]
                report = VALIDATE.validate_shot(transfer)
                self.assertFalse(report["valid"], intent)
                self.assertIn("ACTION_MISSING_DESTINATION", self.error_codes(report))

    def test_chinese_and_english_support_negations_and_original_support(self):
        for state in ("无支撑", "脱离支撑", "离开支撑", "未接触支撑", "不接触支撑", "悬空"):
            with self.subTest(state=state):
                shot = make_shot()
                shot["visible_actions"] = [
                    {
                        "id": "lifted_box",
                        "kind": "contact",
                        "actor": "father",
                        "effector": "right_hand",
                        "object": "box",
                        "contact_state": state,
                    }
                ]
                report = VALIDATE.validate_shot(shot)
                self.assertTrue(report["valid"], report["diagnostics"])
                self.assertNotIn("ACTION_SUPPORT_CONFLICT", self.error_codes(report))

        for action in (
            {"support": "right_hand", "contact_state": "lifted_off_table"},
            {"support": "右手", "contact_state": "离开桌面"},
            {"support": "右手", "contact_state": "已脱离桌面"},
            {"support": "右手", "contact_state": "已脱离桌面两厘米"},
        ):
            with self.subTest(lifted_from_original_support=action):
                shot = make_shot()
                shot["visible_actions"] = [
                    {
                        "id": "rehanded_box",
                        "kind": "contact",
                        "actor": "father",
                        "effector": "right_hand",
                        "object": "box",
                        **action,
                    }
                ]
                report = VALIDATE.validate_shot(shot)
                self.assertTrue(report["valid"], report["diagnostics"])
                self.assertEqual(report["diagnostics"], [])

        for action in (
            {"support": "table", "contact_state": "lifted_off_table"},
            {"support": "table", "contact_state": "lifted off the table"},
            {"support": "table", "contact_state": "lifted off table but resting on table"},
            {"support": "work_table", "contact_state": "lifted_off_work_table"},
            {"support": "right_hand", "contact_state": "lifted_off_right_hand"},
            {"support": "right_hand", "contact_state": "lifted_off"},
            {"support": "桌面", "contact_state": "离开桌面"},
            {"support": "桌面", "contact_state": "已脱离桌面"},
            {"support": "桌面", "contact_state": "已脱离桌面两厘米"},
        ):
            with self.subTest(conflicting_support=action):
                shot = make_shot()
                shot["visible_actions"] = [
                    {
                        "id": "ambiguous_box",
                        "kind": "contact",
                        "actor": "father",
                        "effector": "right_hand",
                        "object": "box",
                        **action,
                    }
                ]
                report = VALIDATE.validate_shot(shot)
                self.assertFalse(report["valid"])
                self.assertIn("ACTION_SUPPORT_CONFLICT", self.error_codes(report))

    def test_non_transfer_action_fields_are_validated_with_nested_paths(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "hold_blank_text",
                "kind": "hold",
                "actor": "father",
                "required_text": "   ",
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("REQUIRED_TEXT_EMPTY", self.error_codes(report))
        diagnostic = next(d for d in report["errors"] if d["code"] == "REQUIRED_TEXT_EMPTY")
        self.assertEqual(diagnostic["path"], "$.visible_actions[0].required_text")

        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "hold_crop_conflict",
                "kind": "hold",
                "actor": "father",
                "framing": {
                    "required_visible_parts": ["father's left hand"],
                    "excluded_parts": ["father's left hand"],
                },
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("FRAME_REQUIRED_PART_CROPPED", self.error_codes(report))
        diagnostic = next(
            d for d in report["errors"] if d["code"] == "FRAME_REQUIRED_PART_CROPPED"
        )
        self.assertEqual(
            diagnostic["path"], "$.visible_actions[0].framing.excluded_parts[0]"
        )

        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "hold_panel_back",
                "kind": "hold",
                "actor": "father",
                "visibility": {
                    "surface_views": [
                        {
                            "surface": "panel",
                            "observer": "father",
                            "visible_face": "back",
                            "must_read": True,
                        }
                    ]
                },
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))
        diagnostic = next(
            d for d in report["errors"] if d["code"] == "SURFACE_READER_CONFLICT"
        )
        self.assertEqual(
            diagnostic["path"], "$.visible_actions[0].visibility.surface_views[0]"
        )

    def test_part_crop_matching_handles_longest_phrases_sides_and_separators(self):
        cases = [
            ("upper_body_vs_feet", ["upper body"], ["feet"], False),
            ("wrist_vs_fingers_zh", ["左手腕"], ["左手指"], False),
            ("left_hand_vs_right_hand_zh", ["左手"], ["右手"], False),
            ("underscore_left_hand_same", ["left_hand"], ["left_hand"], True),
            ("hand_vs_phone_zh", ["手"], ["手机"], False),
            (
                "structured_side_left_vs_right",
                [{"actor": "father", "part": "hand", "side": "left"}],
                [{"actor": "father", "part": "hand", "side": "right"}],
                False,
            ),
        ]
        for name, required, excluded, expect_conflict in cases:
            with self.subTest(case=name):
                shot = make_shot()
                shot["framing"]["required_visible_parts"] = required
                shot["framing"]["excluded_parts"] = excluded
                report = VALIDATE.validate_shot(shot)
                if expect_conflict:
                    self.assertFalse(report["valid"])
                    self.assertIn("FRAME_REQUIRED_PART_CROPPED", self.error_codes(report))
                else:
                    self.assertTrue(report["valid"], report["diagnostics"])
                    self.assertNotIn("FRAME_REQUIRED_PART_CROPPED", self.error_codes(report))

    def test_surface_reader_conflict_matches_same_observer_only(self):
        shot = make_shot()
        shot["visibility"]["surface_views"] = [
            {
                "surface": "panel",
                "observer": "A",
                "visible_face": "back",
                "must_read": False,
                "readers": ["camera"],
            },
            {
                "surface": "panel",
                "observer": "camera",
                "visible_face": "front",
                "must_read": True,
            },
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

        conflict = copy.deepcopy(shot)
        conflict["visibility"]["surface_views"][0]["must_read"] = True
        report = VALIDATE.validate_shot(conflict)
        self.assertFalse(report["valid"])
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))

        # An unnamed back-face view must not wildcard-match a named surface in
        # a different record, while same-record back + must_read still fails.
        unnamed_cross = make_shot()
        unnamed_cross["visibility"]["surface_views"] = [
            {"observer": "A", "visible_face": "back", "must_read": False},
            {"surface": "panel", "observer": "A", "visible_face": "front", "must_read": True},
        ]
        report = VALIDATE.validate_shot(unnamed_cross)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

        unnamed_same = make_shot()
        unnamed_same["visibility"]["surface_views"] = [
            {"observer": "A", "visible_face": "back", "must_read": True},
        ]
        report = VALIDATE.validate_shot(unnamed_same)
        self.assertFalse(report["valid"])
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))

    def test_immutable_lock_comparison_distinguishes_booleans_from_numbers(self):
        def build(lock_value, override_value):
            shot = make_shot()
            shot["locks"] = [
                {
                    "id": "lock_feature",
                    "target": "feature.enabled",
                    "value": lock_value,
                    "immutable": True,
                }
            ]
            shot["overrides"] = [
                {"target": "feature.enabled", "value": override_value}
            ]
            return shot

        same = VALIDATE.validate_shot(build(True, True))
        self.assertTrue(same["valid"], same["diagnostics"])
        self.assertEqual(same["diagnostics"], [])

        for lock_value, override_value in ((True, 1), (False, 0), (1, True), (0, False)):
            with self.subTest(lock_value=lock_value, override_value=override_value):
                report = VALIDATE.validate_shot(build(lock_value, override_value))
                self.assertFalse(report["valid"])
                self.assertIn("LOCK_OVERRIDE_CONFLICT", self.error_codes(report))

    def test_effector_hand_conflict_respects_explicit_different_instants(self):
        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "pass_component",
                "kind": "contact",
                "actor": "father",
                "effector_side": "left",
                "instant": "before",
                "object": "component",
            },
            {
                "id": "pass_component",
                "kind": "contact",
                "actor": "father",
                "effector_side": "right",
                "instant": "after",
                "object": "component",
            },
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertNotIn("EFFECTOR_BINDING_CONFLICT", self.error_codes(report))

        same_instant = copy.deepcopy(shot)
        same_instant["visible_actions"][1]["instant"] = "before"
        report = VALIDATE.validate_shot(same_instant)
        self.assertFalse(report["valid"])
        self.assertIn("EFFECTOR_BINDING_CONFLICT", self.error_codes(report))

    def test_cli_invalid_utf8_returns_error_two_without_traceback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad_shot.json"
            path.write_bytes(b'\xff\xfe{"schema_version": "framecraft.shot/1"}')
            run = subprocess.run(
                [sys.executable, "-B", str(VALIDATOR_SCRIPT), "--shot", str(path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertIn("UTF-8", run.stderr)


def make_bilingual_shot_spec():
    """Shared ShotSpec driving both Chinese and English compiled fixtures."""
    return {
        "schema_version": "framecraft.shot/1",
        "dramatic_purpose": "观众同时读见父亲夹菜给女儿与女儿藏起纸页，并确认父亲看不见桌下手部。",
        "viewer_discovery": [
            "父亲夹着从公盘取的豆腐停在女儿碗口上方",
            "女儿把膝上的纸塞进外套口袋，纸角还露出",
            "桌板挡住父亲看向女儿手部的视线",
            "面板原字“余量  05%”清楚可读",
        ],
        "selected_instant": "豆腐仍夹在筷尖、停在女儿碗口上方；女儿近镜侧的本人左手把纸角送入外套口袋，纸角未完全消失。",
        "visible_actions": [
            {
                "id": "serve_tofu",
                "kind": "pinch",
                "actor": "father",
                "effector": "right_hand",
                "instrument": "chopsticks",
                "object": "tofu",
                "source": "shared_dish",
                "destination": "daughter_bowl",
                "phase": "interrupted_before_release",
                "camera_visibility": "visible",
                "character_visibility": {"father": "visible", "daughter": "visible"},
                "visual_priority": "筷尖、豆腐与女儿碗口上方的空隙",
            },
            {
                "id": "hide_paper",
                "kind": "conceal",
                "actor": "daughter",
                "effector": "left_hand",
                "object": "paper",
                "source": "daughter_lap",
                "destination": "jacket_pocket",
                "phase": "partially_concealed",
                "camera_visibility": "visible",
                "character_visibility": {"father": "occluded_by_table"},
                "visual_priority": "露出口袋的纸角",
            },
        ],
        "visibility": {
            "camera": [
                "daughter_bowl",
                "chopsticks_and_tofu_gap",
                "daughter_hand_and_paper_corner",
                "panel",
            ],
            "characters": {
                "father": {"daughter_bowl": "visible", "paper": "occluded_by_table"},
                "daughter": {"daughter_bowl": "visible", "paper": "visible"},
            },
        },
        "framing": {
            "shot_size": "medium",
            "camera_angle": "eye_level",
            "camera_position": "across_table_side",
            "composition": {"layers": ["table_edge_and_panel", "father_and_daughter"]},
        },
        "visual_priority": [
            "chopsticks holding tofu just above daughter's bowl",
            "paper corner still visible at the jacket pocket",
            "tabletop blocking father's view",
            "exact panel reading",
        ],
        "focus_and_exposure": {
            "focus_target": "daughter_bowl, chopsticks tip and paper corner",
            "depth_of_field": "table plane clear, background soft",
            "exposure_priority": "keep hands, food and panel text readable",
        },
        "light_response": {
            "sources": ["soft indoor daylight"],
            "response": "flat watercolor washes keep paper, skin and panel equally readable",
        },
        "required_text": [
            {
                "text": "余量  05%",
                "language": "zh",
                "placement": "panel",
                "exact": True,
            }
        ],
        "protected_regions": [],
        "uncertainties": [],
        "failure_attribution": [],
        "locks": [
            {
                "id": "lock_panel_text",
                "target": "required_text[0].text",
                "value": "余量  05%",
                "immutable": True,
                "source": "user_explicit",
            },
            {
                "id": "lock_side_view",
                "target": "framing.camera_position",
                "value": "across_table_side",
                "immutable": True,
                "source": "user_explicit",
            },
            {
                "id": "lock_father_occlusion",
                "target": "visibility.characters.father.paper",
                "value": "occluded_by_table",
                "immutable": True,
                "source": "user_explicit",
            },
        ],
        "overrides": [],
        "references": [],
        "provenance": {
            "source": "user_explicit",
            "fields": [
                {"path": "visible_actions[0].source", "source": "user_explicit", "note": "shared_dish"},
                {
                    "path": "visible_actions[1].destination",
                    "source": "user_explicit",
                    "note": "jacket_pocket",
                },
                {"path": "required_text[0].text", "source": "user_explicit"},
            ],
            "unconfirmed_assumptions": [],
        },
    }


ZH_COMPILED_FIXTURE = (
    "一幅横向水彩插画以克制的水色定调，从窄餐桌侧面看父女二人，焦点是两只手。"
    "场景：从窄餐桌侧面看，公盘在桌心，父女各自面前有一只碗，女儿这一侧的桌边留出近景空隙。"
    "主体与动作：画面左侧的父亲用右手执筷，夹着从桌心公盘取的一块豆腐，越过桌面，"
    "仍夹在右侧女儿面前的碗口上方。父亲自己的碗在他面前。"
    "画面右侧的女儿用本人左手，落在画面右下近侧，把膝上的纸塞进自己的外套口袋；右手仍搭在碗沿。"
    "关键细节与光影成像：从靠近女儿一侧的桌边空隙，可以看到女儿左手把纸塞入口袋，纸角还露在外面。"
    "桌板挡住父亲看向这只手的视线。面板清楚显示“余量  05%”。"
    "用途与基调：横版叙事水彩插画，锁定桌侧视角，日常用餐中藏着一个安静的小动作。"
    "约束：面板原字保留两个空格、前导零、原字形与间距；远处背景标牌没有可读文字。"
    "父亲指尖未松，豆腐仍停在碗沿上方；桌板仍挡住父亲看藏纸手的视线。"
)

EN_COMPILED_FIXTURE = (
    "A horizontal watercolor opens with a restrained wash, showing a father and daughter from the side of a narrow dining table with the two hands as the focus. "
    "Scene: Seen from the side of a narrow dining table, a shared dish sits in the center with a bowl in front of each diner and a near-side gap beside the daughter. "
    "Subject: On frame left, the father uses chopsticks in his right hand; he still holds a piece of tofu from the shared dish just above his daughter’s bowl on frame right. "
    "His own bowl sits in front of him. "
    "On frame right, the daughter uses her own left hand, placed at the lower right of the frame in the foreground, to slip a sheet of paper from her lap into her own jacket pocket; her right hand stays resting on the edge of her bowl. "
    "Important Details: Through the gap beside the table on the daughter’s side, we see her left hand slipping the paper into her jacket pocket, and one corner still sticks out. "
    "The tabletop blocks the father’s view of that hand. The panel clearly reads “余量  05%”. "
    "Use Case: A horizontal narrative illustration with the locked side-on view, hiding a quiet gesture inside an everyday meal. "
    "Constraints: Preserve both spaces, the leading zero, the original letterforms and spacing for the exact panel text; the distant signs in the background have no legible text. "
    "The father’s fingertips have not released, and the tofu still hangs above the rim of her bowl; the tabletop still blocks the father’s view of the hand hiding the paper."
)

# Text-contract fixtures only: these strings verify shared semantic tags,
# explicit five-slot structure and bilingual alignment. They are not model
# output quality samples.
BILINGUAL_PROMPTS = {"zh": ZH_COMPILED_FIXTURE, "en": EN_COMPILED_FIXTURE}

# Canonical semantic tags mapped to language-specific surface cues. The test
# compares unordered tag sets, so literal translation and word order are free.
BILINGUAL_SEMANTIC_LEXICON = {
    "zh": {
        "entity:father": r"父亲",
        "entity:daughter": r"女儿",
        "entity:tofu": r"豆腐",
        "entity:chopsticks": r"筷",
        "entity:shared_dish": r"公盘",
        "entity:daughter_bowl": r"女儿面前的碗|碗口",
        "entity:paper": r"纸",
        "entity:jacket_pocket": r"外套口袋",
        "entity:table": r"餐桌|桌板|桌边",
        "entity:panel": r"面板",
        "opening:tone": r"以克制的水色定调",
        "slot:scene": r"场景：",
        "slot:subject": r"主体与动作：",
        "slot:details": r"关键细节与光影成像：",
        "slot:usecase": r"用途与基调：",
        "slot:constraints": r"约束：",
        "hand:daughter_own_left": r"女儿用本人左手",
        "hand:daughter_projection": r"画面右下近侧",
        "hand:daughter_other_hand": r"右手仍搭在碗沿",
        "confirm:short_check": r"指尖未松",
        "serve:actor": r"父亲[^。]*?(?:执筷|用右手)",
        "serve:effector": r"右手",
        "serve:instrument": r"筷",
        "serve:object": r"夹着[^。]*?豆腐",
        "serve:source": r"桌心公盘|从[^。]*?公盘",
        "serve:destination": r"女儿面前的碗口|女儿面前的碗",
        "serve:phase": r"仍夹在[^。]*?上方|尚未松开|尚未落下",
        "hide:actor": r"女儿[^。]*?手",
        "hide:effector": r"本人左手",
        "hide:object": r"膝上的纸|纸角",
        "hide:source": r"膝上",
        "hide:destination": r"自己的外套口袋|外套口袋",
        "hide:phase": r"纸角还露在外面|露出[^。]*?纸角",
        "visibility:gap": r"桌边空隙|桌侧",
        "visibility:father_blocked": r"挡住父亲[^。]*?视线|父亲[^。]*?被挡",
        "visibility:paper_corner": r"纸角[^。]*?露|露出[^。]*?纸角",
        "reading:exact_text": r"余量  05%",
        "reading:background_illegible": r"背景标牌没有可读文字|没有可读文字",
        "lock:exact_text": r"保留两个空格|前导零|原字形|间距",
        "lock:side_view": r"侧面|桌侧|锁定[^。]*?视角",
        "lock:occlusion": r"桌板挡住父亲[^。]*?视线",
    },
    "en": {
        "entity:father": r"\bfather\b",
        "entity:daughter": r"\bdaughter\b",
        "entity:tofu": r"\btofu\b",
        "entity:chopsticks": r"\bchopsticks?\b",
        "entity:shared_dish": r"\bshared dish\b",
        "entity:daughter_bowl": r"\bdaughter[’']s bowl\b",
        "entity:paper": r"\bpaper\b",
        "entity:jacket_pocket": r"\bjacket pocket\b",
        "entity:table": r"\btable(?:top)?\b",
        "entity:panel": r"\bpanel\b",
        "opening:tone": r"\bopens with a restrained wash\b",
        "slot:scene": r"\bScene:",
        "slot:subject": r"\bSubject:",
        "slot:details": r"\bImportant Details:",
        "slot:usecase": r"\bUse Case:",
        "slot:constraints": r"\bConstraints:",
        "hand:daughter_own_left": r"\bdaughter uses her own left hand\b",
        "hand:daughter_projection": r"\blower right of the frame\b",
        "hand:daughter_other_hand": r"\bright hand stays resting on the edge of her bowl\b",
        "confirm:short_check": r"\bfingertips have not released\b",
        "serve:actor": r"\bfather\b[^.]*?\bchopsticks\b",
        "serve:effector": r"\bright hand\b",
        "serve:instrument": r"\bchopsticks?\b",
        "serve:object": r"\btofu\b",
        "serve:source": r"\bfrom the shared dish\b",
        "serve:destination": r"\bdaughter[’']s bowl\b",
        "serve:phase": r"\bstill holds\b[^.]*?\bjust above\b",
        "hide:actor": r"\bdaughter\b[^.]*?\bher own left hand\b",
        "hide:effector": r"\bher own left hand\b",
        "hide:object": r"\bsheet of paper\b",
        "hide:source": r"\bfrom her lap\b",
        "hide:destination": r"\bjacket pocket\b",
        "hide:phase": r"\bone corner still sticks out\b",
        "visibility:gap": r"\bthrough the gap beside the table\b",
        "visibility:father_blocked": r"\bblocks the father[’']s view\b",
        "visibility:paper_corner": r"\bone corner still sticks out\b",
        "reading:exact_text": r"余量  05%",
        "reading:background_illegible": r"\bno legible text\b",
        "lock:exact_text": r"\bpreserve both spaces\b[^.]*?\bleading zero\b",
        "lock:side_view": r"\bside of\b[^.]*?\btable\b|\bside-on view\b",
        "lock:occlusion": r"\btabletop blocks the father[’']s view\b",
    },
}


class BilingualSemanticAlignment(unittest.TestCase):
    """Text-contract tests for bilingual compiled prompt fixtures.

    These fixtures check shared semantic tags, explicit five-slot order and
    text-level alignment only; they do not measure model output quality.
    """

    def test_zh_en_compiled_fixtures_share_shot_spec_semantics(self):
        shot = make_bilingual_shot_spec()
        shot_validator = Draft202012Validator(SCHEMAS["shot.schema.json"])
        self.assertEqual(list(shot_validator.iter_errors(shot)), [])
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

        expected_tags = set(BILINGUAL_SEMANTIC_LEXICON["zh"])
        extracted = {}
        for language, prompt in BILINGUAL_PROMPTS.items():
            patterns = BILINGUAL_SEMANTIC_LEXICON[language]
            tags = {
                tag
                for tag, pattern in patterns.items()
                if re.search(pattern, prompt, re.IGNORECASE)
            }
            extracted[language] = tags
            self.assertEqual(
                tags,
                expected_tags,
                f"{language} missing={sorted(expected_tags - tags)}",
            )
            # Exact readings must be verbatim in both compiled artifacts.
            for entry in shot["required_text"]:
                self.assertIn(entry["text"], prompt)
                self.assertRegex(prompt, r"余量  05%")
            # Action relationships must agree with the shared ShotSpec.
            actions = {action["id"]: action for action in shot["visible_actions"]}
            self.assertEqual(actions["serve_tofu"]["source"], "shared_dish")
            self.assertEqual(actions["serve_tofu"]["destination"], "daughter_bowl")
            self.assertEqual(actions["hide_paper"]["actor"], "daughter")
            self.assertEqual(actions["hide_paper"]["source"], "daughter_lap")
            self.assertEqual(actions["hide_paper"]["destination"], "jacket_pocket")
            # Visibility blocking and immutable locks are preserved.
            self.assertEqual(
                shot["visibility"]["characters"]["father"]["paper"],
                "occluded_by_table",
            )
            lock_values = {lock["id"]: lock["value"] for lock in shot["locks"]}
            self.assertEqual(lock_values["lock_panel_text"], "余量  05%")
            self.assertTrue(all(lock["immutable"] for lock in shot["locks"]))

        self.assertEqual(extracted["zh"], extracted["en"])
        # Explicit total tone first, five slots in order, and a short physical
        # confirmation retained in the final Constraints slot.
        zh_slot_order = [
            "场景：",
            "主体与动作：",
            "关键细节与光影成像：",
            "用途与基调：",
            "约束：",
        ]
        en_slot_order = [
            "Scene:",
            "Subject:",
            "Important Details:",
            "Use Case:",
            "Constraints:",
        ]
        for prompt, slots, tone in (
            (ZH_COMPILED_FIXTURE, zh_slot_order, "以克制的水色定调"),
            (EN_COMPILED_FIXTURE, en_slot_order, "opens with a restrained wash"),
        ):
            positions = [prompt.index(slot) for slot in slots]
            self.assertEqual(positions, sorted(positions))
            self.assertLess(prompt.index(tone), positions[0])
            self.assertGreater(prompt.index("指尖未松" if prompt is ZH_COMPILED_FIXTURE else "fingertips have not released"), positions[-1])
        self.assertIn("本人左手", ZH_COMPILED_FIXTURE)
        self.assertIn("画面右下近侧", ZH_COMPILED_FIXTURE)
        self.assertIn("右手仍搭在碗沿", ZH_COMPILED_FIXTURE)
        self.assertIn("her own left hand", EN_COMPILED_FIXTURE)
        self.assertIn("lower right of the frame", EN_COMPILED_FIXTURE)
        self.assertIn("right hand stays resting on the edge of her bowl", EN_COMPILED_FIXTURE)
        # Different languages and wording, same semantic contract.
        self.assertNotEqual(ZH_COMPILED_FIXTURE, EN_COMPILED_FIXTURE)


class KnowledgeAuditTool(unittest.TestCase):
    def build_clean_fixture(self, root):
        for name in AUDIT.EXPECTED_SKILLS:
            skill = root / "skills" / name
            write_lf(
                skill / "SKILL.md",
                f"---\nname: {name}\ndescription: Test skill {name}.\n---\n\n# {name}\n\n"
                "See [reference](references/guide.md).\n",
            )
            write_lf(skill / "references" / "guide.md", "# Guide\n\nPlain reference.\n")
            write_lf(
                skill / "assets" / "icon.svg",
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"></svg>\n',
            )
            write_lf(
                skill / "agents" / "openai.yaml",
                "interface:\n"
                f'  display_name: "Test {name}"\n'
                '  short_description: "Test skill"\n'
                f'  default_prompt: "Use ${name} for this task."\n'
                '  icon_small: "assets/icon.svg"\n'
                '  icon_large: "assets/icon.svg"\n'
                "policy:\n"
                "  products: [CHAT, CODEX]\n"
                "  allow_implicit_invocation: true\n",
            )
            if name in AUDIT.EXPECTED_LICENSES:
                write_lf(skill / "LICENSE", "Permission is hereby granted.\n")
            if name in AUDIT.EXPECTED_SOURCES:
                write_lf(skill / "SOURCES.md", "# Sources\n\n- local fixture\n")
        write_lf(root / "LICENSE", "GNU GPL v3\n")
        write_lf(root / "NOTICES.md", "# Notices\n\n- fixture\n")
        write_lf(root / "README.md", "# Framecraft\n\n[entry](skills/framecraft/SKILL.md)\n")
        write_lf(root / "AGENTS.md", "# Agents\n\n[entry](skills/framecraft/SKILL.md)\n")

    def test_cli_runs_on_repo_and_reports_structure(self):
        run = subprocess.run(
            [sys.executable, "-B", str(AUDIT_SCRIPT), "--json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr)
        data = json.loads(run.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["skill_count"], 28)
        self.assertEqual(data["expected_skill_count"], 28)
        self.assertEqual(data["summary"]["errors"], 0)
        self.assertIsInstance(data["findings"], list)
        self.assertIsInstance(data["errors"], list)
        self.assertIsInstance(data["warnings"], list)
        self.assertEqual(
            {skill["name"] for skill in data["skills"]}, set(AUDIT.EXPECTED_SKILLS)
        )
        for skill in data["skills"]:
            for key in (
                "name",
                "present",
                "skill_lines",
                "reference_count",
                "hotspot_counts",
            ):
                self.assertIn(key, skill)
            self.assertTrue(skill["present"])
            self.assertGreater(skill["skill_lines"], 0)
            self.assertIsInstance(skill["hotspot_counts"], dict)

    def test_skill_count_only_counts_present_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            empty_report = AUDIT.audit(root)
            self.assertEqual(empty_report["expected_skill_count"], 28)
            self.assertEqual(empty_report["skill_count"], 0)
            self.assertFalse(empty_report["ok"])

            self.build_clean_fixture(root)
            self.assertEqual(AUDIT.audit(root)["skill_count"], 28)

            shutil.rmtree(root / "skills" / "asset-bible")
            partial = AUDIT.audit(root)
            self.assertEqual(partial["skill_count"], 27)
            missing = [item for item in partial["skills"] if item["name"] == "asset-bible"]
            self.assertEqual(len(missing), 1)
            self.assertFalse(missing[0]["present"])

    def test_fixture_clean_then_strict_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.build_clean_fixture(root)
            clean = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--root", str(root), "--json", "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
            data = json.loads(clean.stdout)
            self.assertTrue(data["ok"])
            self.assertTrue(data["strict_ok"])
            self.assertEqual(data["skill_count"], 28)

            # Introduce a broken link, CRLF, BOM, name mismatch, incomplete yaml, missing license.
            target = root / "skills" / "framecraft"
            with (target / "SKILL.md").open("a", encoding="utf-8", newline="") as handle:
                handle.write("\n[broken](references/missing.md)\n")
            write_lf(
                root / "skills" / "performance-and-acting" / "SKILL.md",
                "---\r\nname: wrong-name\r\ndescription: Test.\r\n---\r\n\r\n# Acting\r\n",
            )
            bom_file = root / "skills" / "composition-and-blocking" / "references" / "bom.md"
            bom_file.write_bytes(b"\xef\xbb\xbf# BOM\n")
            write_lf(
                root / "skills" / "framecraft" / "agents" / "openai.yaml",
                "interface:\n  display_name: Incomplete\npolicy:\n  products: [CHAT]\n"
                "  allow_implicit_invocation: false\n",
            )
            (root / "skills" / "asset-bible" / "LICENSE").unlink()

            broken = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--root", str(root), "--json", "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(broken.returncode, 1, broken.stdout + broken.stderr)
            report = json.loads(broken.stdout)
            self.assertFalse(report["ok"])
            codes = {item["code"] for item in report["findings"]}
            for expected in (
                "LOCAL_LINK_BROKEN",
                "ENCODING_CRLF",
                "ENCODING_BOM",
                "FRONTMATTER_NAME_MISMATCH",
                "OPENAI_YAML_INCOMPLETE",
                "LICENSE_MISSING",
            ):
                self.assertIn(expected, codes)

            # Warnings fail only under --strict.
            warnings_root = Path(temp) / "warnings"
            self.build_clean_fixture(warnings_root)
            write_lf(
                warnings_root / "skills" / "framecraft" / "SKILL.md",
                "---\nname: framecraft\n---\n\n# framecraft\n",
            )
            normal = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--root", str(warnings_root), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(normal.returncode, 0, normal.stdout + normal.stderr)
            normal_data = json.loads(normal.stdout)
            self.assertIn(
                "FRONTMATTER_DESCRIPTION_MISSING",
                {item["code"] for item in normal_data["findings"]},
            )
            strict = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(AUDIT_SCRIPT),
                    "--root",
                    str(warnings_root),
                    "--json",
                    "--strict",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(strict.returncode, 1, strict.stdout + strict.stderr)


class AntiTemplateStyles(unittest.TestCase):
    def test_twelve_style_cases_are_schema_valid_and_style_neutral(self):
        cases = anti_template_cases()
        self.assertEqual(len(cases), 12)
        names = [name for name, _, _ in cases]
        self.assertEqual(len(set(names)), 12)
        for required_name in (
            "bright_light_comedy",
            "restrained_realism",
            "high_saturation_commercial",
            "frontal_static_composition",
            "black_and_white_expressionism",
            "children_picture_book",
            "minimal_architecture",
            "fantasy_epic",
            "surveillance_camera",
            "rough_life_documentary",
            "no_obvious_expression",
            "action_already_finished",
        ):
            self.assertIn(required_name, names)

        scene_validator = Draft202012Validator(SCHEMAS["scene.schema.json"])
        shot_validator = Draft202012Validator(SCHEMAS["shot.schema.json"])
        for name, scene, shot in cases:
            with self.subTest(case=name):
                scene_errors = list(scene_validator.iter_errors(scene))
                self.assertEqual(scene_errors, [], [e.message for e in scene_errors])
                shot_errors = list(shot_validator.iter_errors(shot))
                self.assertEqual(shot_errors, [], [e.message for e in shot_errors])
                scene_report = VALIDATE.validate_scene(scene)
                shot_report = VALIDATE.validate_shot(shot)
                self.assertTrue(scene_report["valid"], scene_report["diagnostics"])
                self.assertTrue(shot_report["valid"], shot_report["diagnostics"])
                self.assertEqual(scene_report["diagnostics"], [])
                self.assertEqual(shot_report["diagnostics"], [])
                # Style/art-direction text alone must never trigger diagnostics.
                self.assertEqual(shot_report["warning_count"], 0)
                self.assertEqual(scene_report["warning_count"], 0)


class Phase16SingleFrameDecisions(unittest.TestCase):
    """Phase 1.6 optional physical/visibility contracts and risk-route docs."""

    def make_shot_with_actions(self, actions):
        shot = make_shot()
        shot["visible_actions"] = actions
        return shot

    def error_codes(self, report):
        return [item["code"] for item in report["errors"]]

    def test_optional_shot_fields_are_backward_compatible(self):
        base_schema_validator = Draft202012Validator(SCHEMAS["shot.schema.json"])
        self.assertEqual(list(base_schema_validator.iter_errors(make_shot())), [])
        base_report = VALIDATE.validate_shot(make_shot())
        self.assertTrue(base_report["valid"], base_report["diagnostics"])
        self.assertEqual(base_report["diagnostics"], [])

        shot = make_shot()
        shot["visible_actions"] = [
            {
                "id": "push_component",
                "kind": "contact",
                "actor": "father",
                "effector": "right_hand",
                "effector_side": "right",
                "projected_side": "screen_left",
                "object": "component",
                "support": "workbench",
                "contact_state": "sliding_on_support",
            }
        ]
        shot["framing"]["required_visible_parts"] = [
            "father's right hand",
            {"actor": "father", "part": "foot"},
        ]
        shot["framing"]["excluded_parts"] = ["daughter's feet"]
        shot["visibility"]["surface_views"] = [
            {
                "surface": "gauge",
                "observer": "technician",
                "visible_face": "front",
                "must_read": True,
            }
        ]
        shot["required_text"] = [
            {
                "text": "18.4 g",
                "placement": "gauge",
                "readers": ["technician"],
                "exact": True,
            }
        ]
        schema_errors = list(base_schema_validator.iter_errors(shot))
        self.assertEqual(schema_errors, [], [error.message for error in schema_errors])
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])
        self.assertEqual(SCHEMAS["shot.schema.json"]["required"], ["schema_version"])

    def test_support_and_contact_are_independent(self):
        clean = self.make_shot_with_actions(
            [
                {
                    "id": "slide_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "right_hand",
                    "object": "component",
                    "support": "workbench",
                    "contact_state": "sliding_along_support",
                },
                {
                    "id": "steady_housing",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "left_hand",
                    "object": "housing",
                    "support": "workbench",
                    "contact_state": "resting_on",
                },
            ]
        )
        report = VALIDATE.validate_shot(clean)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertNotIn("ACTION_SUPPORT_CONFLICT", self.error_codes(report))

        conflict = self.make_shot_with_actions(
            [
                {
                    "id": "slide_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "right_hand",
                    "object": "component",
                    "support": "workbench",
                    "contact_state": "sliding_along_support",
                },
                {
                    "id": "lift_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "right_hand",
                    "object": "component",
                    "contact_state": "lifted_off",
                },
            ]
        )
        report = VALIDATE.validate_shot(conflict)
        self.assertFalse(report["valid"])
        self.assertIn("ACTION_SUPPORT_CONFLICT", self.error_codes(report))

        single = self.make_shot_with_actions(
            [
                {
                    "id": "ambiguous_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "right_hand",
                    "object": "component",
                    "support": "workbench",
                    "contact_state": "sliding_on_support but airborne",
                }
            ]
        )
        report = VALIDATE.validate_shot(single)
        self.assertIn("ACTION_SUPPORT_CONFLICT", self.error_codes(report))

        different_instant = self.make_shot_with_actions(
            [
                {
                    "id": "slide_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "right_hand",
                    "object": "component",
                    "instant": "before",
                    "support": "workbench",
                    "contact_state": "sliding_along_support",
                },
                {
                    "id": "lift_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "right_hand",
                    "object": "component",
                    "instant": "after",
                    "contact_state": "lifted_off",
                },
            ]
        )
        report = VALIDATE.validate_shot(different_instant)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

    def test_explicit_crop_conflict_and_shot_size_exemption(self):
        shot = make_shot()
        shot["framing"]["shot_size"] = "medium"
        shot["framing"]["required_visible_parts"] = [{"actor": "father", "part": "feet"}]
        report = VALIDATE.validate_shot(shot)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

        shot["framing"]["excluded_parts"] = [{"actor": "father", "part": "foot"}]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("FRAME_REQUIRED_PART_CROPPED", self.error_codes(report))

        # Different person or different body part is not a conflict.
        other_person = make_shot()
        other_person["framing"]["required_visible_parts"] = [{"actor": "father", "part": "feet"}]
        other_person["framing"]["excluded_parts"] = [{"actor": "daughter", "part": "foot"}]
        self.assertEqual(VALIDATE.validate_shot(other_person)["diagnostics"], [])

        other_part = make_shot()
        other_part["framing"]["required_visible_parts"] = [{"actor": "father", "part": "feet"}]
        other_part["framing"]["excluded_parts"] = [{"actor": "father", "part": "hands"}]
        self.assertEqual(VALIDATE.validate_shot(other_part)["diagnostics"], [])

        # Side-specific parts: right hand required, left hand excluded.
        sides = make_shot()
        sides["framing"]["required_visible_parts"] = ["father's right hand"]
        sides["framing"]["excluded_parts"] = ["father's left hand"]
        self.assertEqual(VALIDATE.validate_shot(sides)["diagnostics"], [])

        # Whole body requirement conflicts with excluding any one part.
        whole = make_shot()
        whole["framing"]["required_visible_parts"] = ["father's whole body"]
        whole["framing"]["excluded_parts"] = ["father's foot"]
        report = VALIDATE.validate_shot(whole)
        self.assertIn("FRAME_REQUIRED_PART_CROPPED", self.error_codes(report))

    def test_single_face_surface_reader_conflict_and_exemptions(self):
        shot = make_shot()
        shot["visibility"]["surface_views"] = [
            {
                "surface": "gauge",
                "observer": "technician",
                "visible_face": "back",
                "must_read": True,
            }
        ]
        report = VALIDATE.validate_shot(shot)
        self.assertFalse(report["valid"])
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))

        front = make_shot()
        front["visibility"]["surface_views"] = [
            {
                "surface": "gauge",
                "observer": "technician",
                "visible_face": "front",
                "must_read": True,
            }
        ]
        self.assertEqual(VALIDATE.validate_shot(front)["diagnostics"], [])

        # Only the camera must read; another person seeing the shell/back is fine.
        camera_only = make_shot()
        camera_only["required_text"] = [
            {
                "text": "18.4 g",
                "placement": "gauge",
                "readers": ["camera"],
                "exact": True,
            }
        ]
        camera_only["visibility"]["surface_views"] = [
            {
                "surface": "gauge",
                "observer": "camera",
                "visible_face": "front",
                "must_read": True,
            },
            {
                "surface": "gauge",
                "observer": "technician",
                "visible_face": "back",
                "must_read": False,
            },
        ]
        self.assertEqual(VALIDATE.validate_shot(camera_only)["diagnostics"], [])

        # A shared reading must work for both observers on the same surface.
        shared = copy.deepcopy(camera_only)
        shared["required_text"][0]["readers"].append("technician")
        reader = shared["visibility"]["surface_views"][1]
        reader.pop("must_read")

        report = VALIDATE.validate_shot(shared)
        self.assertFalse(report["valid"])
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))

        reader["visible_face"] = "front"
        self.assertEqual(VALIDATE.validate_shot(shared)["diagnostics"], [])

        # Required reader in required_text vs explicit back-face view record.
        cross = make_shot()
        cross["required_text"] = [
            {
                "text": "18.4 g",
                "placement": "gauge",
                "readers": ["technician"],
                "exact": True,
            }
        ]
        cross["visibility"]["surface_views"] = [
            {"surface": "gauge", "observer": "technician", "visible_face": "back"}
        ]
        report = VALIDATE.validate_shot(cross)
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))

        # Mapping-shaped surface_views behaves the same way.
        mapping = make_shot()
        mapping["visibility"]["surface_views"] = {
            "gauge": {
                "technician": {
                    "visible_face": "back",
                    "must_read": True,
                }
            }
        }
        report = VALIDATE.validate_shot(mapping)
        self.assertIn("SURFACE_READER_CONFLICT", self.error_codes(report))

    def test_effector_binding_conflict_and_no_global_side_mapping(self):
        single = self.make_shot_with_actions(
            [
                {
                    "id": "push_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "left_hand",
                    "effector_side": "right",
                    "object": "component",
                }
            ]
        )
        report = VALIDATE.validate_shot(single)
        self.assertFalse(report["valid"])
        self.assertIn("EFFECTOR_BINDING_CONFLICT", self.error_codes(report))

        duplicated = self.make_shot_with_actions(
            [
                {
                    "id": "push_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector_side": "left",
                    "object": "component",
                },
                {
                    "id": "push_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector_side": "right",
                    "object": "component",
                },
            ]
        )
        report = VALIDATE.validate_shot(duplicated)
        self.assertIn("EFFECTOR_BINDING_CONFLICT", self.error_codes(report))

        # Different actors or explicit screen projection are not contradictions.
        exempt = self.make_shot_with_actions(
            [
                {
                    "id": "push_component",
                    "kind": "contact",
                    "actor": "father",
                    "effector": "left_hand",
                    "effector_side": "left",
                    "projected_side": "screen_right",
                    "object": "component",
                },
                {
                    "id": "adjust_dial",
                    "kind": "contact",
                    "actor": "father",
                    "effector_side": "right",
                    "object": "dial",
                },
                {
                    "id": "shared_action",
                    "kind": "contact",
                    "actor": "father",
                    "effector_side": "left",
                    "object": "component",
                },
                {
                    "id": "shared_action",
                    "kind": "contact",
                    "actor": "daughter",
                    "effector_side": "right",
                    "object": "component",
                },
            ]
        )
        report = VALIDATE.validate_shot(exempt)
        self.assertTrue(report["valid"], report["diagnostics"])
        self.assertEqual(report["diagnostics"], [])

    def test_risk_routes_are_visible_before_compilation_and_resolve(self):
        entry = (FRAMECRAFT / "SKILL.md").read_text(encoding="utf-8")
        core = (FRAMECRAFT / "references/director-core.md").read_text(encoding="utf-8")
        self.assertNotIn("即可写词", entry)
        for phrase in ("单镜按缺口瘦身", "不受模块数量限制", "单帧风险触发", "原创单镜构图"):
            self.assertIn(phrase, entry)
        routes = (
            "skills/composition-and-blocking/references/spatial-relations.md",
            "skills/framecraft/references/visibility.md",
            "skills/composition-and-blocking/references/observer-and-occlusion.md",
            "skills/composition-and-blocking/references/screen-direction.md",
            "skills/composition-and-blocking/references/visual-hierarchy.md",
            "skills/performance-and-acting/references/behavioral-timing.md",
            "skills/performance-and-acting/references/performance-by-scale.md",
            "skills/set-and-environment-design/references/event-traces.md",
        )
        for route in routes:
            self.assertIn(route, entry, route)
            self.assertTrue((ROOT / route).is_file(), route)
        for phrase in ("镜头事实", "本帧事件", "接触与承重", "观察者与朝向", "取景与辨识", "误读与修正"):
            self.assertIn(phrase, core)
        sunburst_skill = (ROOT / "skills/gpt-image-26-sunburst/SKILL.md").read_text(encoding="utf-8")
        compiler = (ROOT / "skills/gpt-image-26-sunburst/references/prompt-compiler.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("继承导演事实", sunburst_skill)
        for phrase in ("实际接触", "禁裁", "单面信息载体", "不重新设计"):
            self.assertIn(phrase, compiler)


if __name__ == "__main__":
    unittest.main()
