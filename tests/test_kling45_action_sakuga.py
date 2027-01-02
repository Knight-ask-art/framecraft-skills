"""Contract tests for the Kling 4.5 action & sakuga playbook."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK = "skills/kling-video/references/25-kling45-action-sakuga.md"
COMMIT = "879fad56a6358a284addf7ea4f7376fe0cd54573"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class Kling45ActionSakugaTests(unittest.TestCase):
    def test_playbook_covers_structures_consistency_media_and_knobs(self):
        path = ROOT / PLAYBOOK
        raw = path.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        body = raw.decode("utf-8")

        for term in (
            "四行分镜卡",
            "阶段秒表块",
            "管死与放手",
            "规则驱动单元",
            "一致性总账",
            "武器比例锁与数量锁",
            "涂抹帧三分法",
            "3D 写实禁黑白闪帧",
            "物理环境反馈清单",
            "单镜风格破格",
            "慢镜只慢飞溅物",
            "末秒反转双锁",
            "因果账本",
            "焦段当剪辑",
            "环境伏笔三拍",
            "收招留白半秒",
            "480p 样片试拍",
            "单变量排错旋钮",
        ):
            self.assertIn(term, body)

        # Keep links strictly local to skills/kling-video and free of platform syntax flags.
        self.assertIsNone(re.search(r"\]\(\.\./", body))
        self.assertIsNone(re.search(r"(?<![\w-])--(?:ar|v|sref|cref|stylize|no|niji)\b", body))

    def test_wired_and_attributed_without_license_drift(self):
        kling_entry = read("skills/kling-video/SKILL.md")
        self.assertIn("](references/25-kling45-action-sakuga.md)", kling_entry)
        self.assertIn(f"liangdabiao/anime-action-sakuga/tree/{COMMIT}", kling_entry)

        base_play = read("skills/kling-video/references/24-kling45-playbook.md")
        self.assertIn("](25-kling45-action-sakuga.md)", base_play)

        notices = read("NOTICES.md")
        self.assertIn(f"https://github.com/liangdabiao/anime-action-sakuga/tree/{COMMIT}", notices)
        self.assertIn("Copyright (c) 2026 FS Design (Kling Extreme Performance)", notices)
        self.assertIn("Anime Action Sakuga contributors", notices)


if __name__ == "__main__":
    unittest.main()
