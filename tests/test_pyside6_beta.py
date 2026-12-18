from pathlib import Path
import ast
import json
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PySide6BetaTests(unittest.TestCase):
    def test_qt_shell_parses_and_embeds_webengine(self):
        source = (ROOT / "SoulEdit.pyw").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn("QWebEngineView", source)
        self.assertIn("ViewerServer", source)
        self.assertIn("self.web.setUrl", source)
        self.assertIn("self.server.stop()", source)
        self.assertIn('"Airship Blueprint Editor"', source)
        self.assertIn('"INI Conversion"', source)
        self.assertNotIn("Launch existing Tkinter editor", source)
        self.assertIn('VERSION = "1.1.0"', source)

    def test_exact_asset_assignments_are_bp_keyed(self):
        data = json.loads((ROOT / "viewer_asset_registry.json").read_text(encoding="utf-8"))
        expected = {
            "BP_Storage_SaveBox_1": "DaoJu_JianZhu_SaveBox_1.webp",
            "BP_Storage_SaveBox_2": "DaoJu_JianZhu_SaveBox_2.webp",
            "BP_JianZhu_XunLuoDian": "DaoJu_XunLuoDian.webp",
            "BP_SiYangJuan_Ma": "DaoJu_JianZhu_ZhuJuan.webp",
            "BP_SiYangJuan_YangTuo": "DaoJu_JianZhu_ZhuJuan.webp",
        }
        for bp_class, filename in expected.items():
            self.assertTrue(data["by_bp_class"][bp_class]["icon"].endswith(filename))

    def test_icon_rules_and_geometry_storage_exclusion(self):
        html = (ROOT / "free-view" / "viewer.html").read_text(encoding="utf-8")
        self.assertIn('id="iconSize" type="range" min="12" max="64"', html)
        self.assertIn("if(o.bp==='BP_JianZhu_KuaDiTu')return 128", html)
        self.assertIn("if(isFixed96Icon(o))return 96", html)
        self.assertIn("if(o.group==='Chest'&&!ICON_ONLY_STORAGE.has(o.bp))return false", html)

    def test_multi_panel_viewer_layout(self):
        html = (ROOT / "free-view" / "viewer.html").read_text(encoding="utf-8")
        for marker in ("toolbar", "left-panel", "viewport", "selected-panel", "storage-panel", "dye-tools"):
            self.assertIn(marker, html)
        self.assertIn("overflow:hidden", html)
        self.assertIn("overscroll-behavior:contain", html)


if __name__ == "__main__":
    unittest.main()
