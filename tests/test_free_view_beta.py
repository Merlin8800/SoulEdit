from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import threading
import unittest
from urllib.request import urlopen

from free_view import _ViewerHandler


ROOT = Path(__file__).resolve().parents[1]


class FreeViewBetaTests(unittest.TestCase):
    def test_shared_registry_is_bp_keyed_and_resolves_core_assets(self):
        data = json.loads((ROOT / "viewer_asset_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(data["runtime_key"], "JianZhuClassName")
        self.assertGreaterEqual(data["resolved_count"], 284)
        expected = {
            "BP_SiYangJuan_YeNiu": "Bison Enclosure",
            "BP_GongFang_GuCang": "Granary",
            "BP_GongFang_YangZhiChang": "Breeding Farm",
            "BP_JianZhu_FengChe_1": "Windmill",
            "BP_JianZhuChuanSongMenLevel1": "Basic Portal",
            "BP_JianZhuJingJiChang": "Arena",
        }
        for bp_class, canonical_name in expected.items():
            record = data["by_bp_class"][bp_class]
            self.assertEqual(record["canonical_name"], canonical_name)
            self.assertTrue((ROOT / record["icon"].removeprefix("../")).is_file())
        for name in ("coal ore", "copper ore", "tin ore", "iron ore"):
            record = data["by_canonical_name"][name]
            self.assertTrue((ROOT / record["icon"].removeprefix("../")).is_file())

    def test_viewer_uses_registry_and_souledit_blueprint_endpoint(self):
        html = (ROOT / "free-view" / "viewer.html").read_text(encoding="utf-8")
        self.assertIn('<script src="../viewer_asset_registry.js"></script>', html)
        self.assertIn("VIEWER_ASSET_REGISTRY[bp]", html)
        self.assertIn("fetch(source,{cache:'no-store'})", html)
        self.assertIn("SoulEdit v1.0", html)

    def test_local_endpoint_serves_only_the_selected_blueprint(self):
        ini = ROOT / "tests" / "fixtures" / "ChestTest2.ini"
        _ViewerHandler.blueprint_provider = lambda: ini
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_ViewerHandler, directory=str(ROOT)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{server.server_port}/current-blueprint.ini") as response:
                self.assertEqual(response.read(), ini.read_bytes())
                self.assertEqual(response.headers["Cache-Control"], "no-store")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=1)
