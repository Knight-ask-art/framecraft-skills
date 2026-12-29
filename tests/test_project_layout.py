import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / "skills/asset-bible/references/project-layout.md"


class ProjectLayoutTests(unittest.TestCase):
    def test_link_and_local_directory_contract(self):
        entry = (LAYOUT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/project-layout.md", entry)
        content = LAYOUT.read_text(encoding="utf-8")
        for directory in ("shots", "refs", "prompt", "attempts", "approved", "voice", "edit"):
            self.assertIn(directory + "/", content)
        for term in ("不自动创建", "不覆盖", "用户明确批准", "不保存 access token",
                     "不在技能源码仓库", "不默认把 attempts 或 draft", "未执行脚本"):
            self.assertIn(term, content)

    def test_examples_match_real_path_array_and_version_contract(self):
        examples = re.findall(r"```json\s+(.*?)\s+```", LAYOUT.read_text(encoding="utf-8"), flags=re.S)
        index, concat = [json.loads(example) for example in examples]
        self.assertEqual(index["shot_id"], "S001")
        self.assertEqual(index["version"], "v001")
        self.assertTrue(index["prompt"].startswith("prompt/"))
        self.assertEqual(index["selection"]["status"], "approved")
        self.assertTrue(index["selection"]["path"].startswith("approved/"))
        # This is exactly the ordered array accepted by roughcut_qc concat --manifest.
        self.assertTrue(2 <= len(concat) <= 32 and all(isinstance(p, str) for p in concat))
        self.assertEqual(concat, ["../approved/S002_v003.mp4", "../approved/S001_v001.mp4"])

    def test_post_edit_bridge_is_reciprocal_and_not_native_project_claim(self):
        edit = (ROOT / "skills/video-roughcut-qc/references/edit-handoff.md").read_text(encoding="utf-8")
        self.assertIn("skills/asset-bible/references/project-layout.md", edit)
        content = LAYOUT.read_text(encoding="utf-8")
        for term in ("framecraft.edit-handoff/1", "timeline.csv", "dialogue.csv", "audio_cues.csv",
                     "不承诺任何 NLE 原生项目导入"):
            self.assertIn(term, content)


if __name__ == "__main__":
    unittest.main()
