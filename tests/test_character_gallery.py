"""Offline gallery regressions with synthetic catalog entries only."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/character-reference-gallery/scripts/gallery.py"
spec = importlib.util.spec_from_file_location("gallery", SCRIPT)
gallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gallery)

UPPER = """id,分类,姿势名称,角度,图片
A_front,可爱系,手扶帽檐,正面,../../img/A_front.png
A_side,可爱系,手扶帽檐,侧面,../../img/A_side.png
B_side,未开放,手扶帽檐,侧面,../../img/B_side.png
""".encode()


class Gallery(unittest.TestCase):
    def cli(self, *args):
        with patch.object(sys, "argv", [str(SCRIPT), *args]), patch("sys.stdout", new=io.StringIO()) as out:
            gallery.main()
            return json.loads(out.getvalue())

    def test_view_and_pairing_offline(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(gallery, "download") as request:
            root = Path(directory)
            (root / "img").mkdir()
            local = root / "img/A_side.png"
            local.touch()
            (root / "sample.csv").write_bytes(UPPER.replace(b"\n", b"\r\n"))
            with patch.dict(gallery.CATALOGS, upper=("sample", hashlib.sha256(UPPER).hexdigest())):
                def query(*args):
                    return self.cli("--root", directory, "upper", *args)
                data = query("手扶", "帽檐", "--view", "侧面")
                self.assertEqual(data["total"], 1)
                row = data["matches"][0]
                self.assertEqual(row["image"], str(local.resolve()))
                self.assertEqual(row["depth"], gallery.BASE + "/img/depth/A_side.webp")
                self.assertEqual(query("帽檐", "--offset", "1")["matches"], [row])
                self.assertEqual(query("--id", "B_side", "--fetch", directory)["total"], 0)
                self.assertEqual(query("帽檐", "坐下")["total"], 0)
            request.assert_not_called()

    def test_short_csv_rows_keep_optional_fields_without_inventing_assets(self):
        raw = ("id,分类,姿势名称,角度,图片,备注,标签\n"
               "A_front,可爱系,手扶帽檐,正面,../../img/A_front.png\n"
               "B_front,可爱系,手扶帽檐,正面\n"
               "C_front\n"
               ",可爱系,手扶帽檐,正面,../../img/unknown.png\n").encode()
        with tempfile.TemporaryDirectory() as directory, patch.object(gallery, "download") as request:
            (Path(directory) / "sample.csv").write_bytes(raw)
            with patch.dict(gallery.CATALOGS, upper=("sample", hashlib.sha256(raw).hexdigest())):
                data = self.cli("--root", directory, "upper", "帽檐")
                self.assertEqual(data["total"], 1)
                self.assertEqual(data["matches"][0]["id"], "A_front")
                self.assertEqual(data["matches"][0]["备注"], "")
                self.assertEqual(data["matches"][0]["image"], gallery.BASE + "/img/A_front.png")
            request.assert_not_called()

    def test_section_and_english_keywords(self):
        row = {"id": "X", "分区": "正脸参考", "发型名称": "短发", "图片": "../../img/portrait/X.webp"}
        self.assertFalse(list(gallery.search([row], "portrait", ["短发"], section="造型氛围")))
        coat = {"id": "Y", "分类": "冬季", "英文关键词": "blue coat", "图片": "../../img/costume/Y.webp"}
        result = list(gallery.search([coat], "costume", ["冬季", "COAT"]))
        self.assertEqual(result[0]["id"], "Y")
        self.assertNotIn("depth", result[0])

    def test_online_query_never_sends_keywords(self):
        with patch.object(gallery, "download", return_value=UPPER) as request:
            with patch.dict(gallery.CATALOGS, upper=("sample", hashlib.sha256(UPPER).hexdigest())):
                self.assertEqual(self.cli("--online", "upper", "本地检索词")["total"], 0)
            self.assertEqual(request.call_args.args[0], gallery.BASE + "/skills/sample/references/catalog.csv")
            with self.assertRaises(ValueError):
                gallery.catalog("upper", None)

    def test_invalid_requests_do_not_download(self):
        with patch.object(gallery, "download") as request, patch("sys.stderr", new=io.StringIO()):
            for args in (["costume", "蓝", "--view", "正面"], ["upper", "手", "--fetch", "."],
                         ["portrait", "--id", "X", "--fetch", ".", "--depth"]):
                with self.assertRaises(SystemExit):
                    self.cli("--online", *args)
            request.assert_not_called()

    def test_fetch_refuses_overwrite_or_wrong_format(self):
        url = gallery.BASE + "/img/A.png"
        with tempfile.TemporaryDirectory() as directory, patch.object(gallery, "download") as request:
            dest = Path(directory)
            request.return_value = b"<html>"
            with self.assertRaises(ValueError):
                gallery.fetch_picture(url, dest)
            self.assertFalse((dest / "A.png").exists())
            (dest / "A.png").write_bytes(b"approved")
            with self.assertRaises(FileExistsError):
                gallery.fetch_picture(url, dest)
            self.assertEqual((dest / "A.png").read_bytes(), b"approved")
            self.assertEqual(request.call_count, 1)
