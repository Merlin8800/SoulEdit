from pathlib import Path
from tempfile import TemporaryDirectory
import ast
import unittest

from converter_core import IniDocument, MappingCatalog, convert_file
from dye_core import export_dyes
from spatial_analysis import SpatialReport, load_master
from storage_core import StorageCatalog

ROOT = Path(__file__).resolve().parents[1]


class ReleaseCandidateTests(unittest.TestCase):
    def test_qt_sources_parse_and_real_tabs_are_present(self):
        for name in ("SoulEdit.pyw", "qt_panels.py", "spatial_analysis.py", "dye_core.py"):
            ast.parse((ROOT / name).read_text(encoding="utf-8"))
        source = (ROOT / "SoulEdit.pyw").read_text(encoding="utf-8")
        for name in ("ConverterTab", "ChestTab", "DyeTab", "SpatialTab", "AboutTab"):
            self.assertIn(name, source)
        self.assertNotIn('"Optimization"', source)

    def test_archive_panel_imports_its_nested_tab_widget(self):
        source = (ROOT / "qt_panels.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = {
            alias.name
            for node in tree.body if isinstance(node, ast.ImportFrom)
            and node.module == "PySide6.QtWidgets"
            for alias in node.names
        }
        self.assertIn("QTabWidget", imported)

    def test_dye_export_changes_only_two_dye_fields(self):
        source = ROOT / "free-view" / "3dHouseTest-Stone.ini"
        original = IniDocument.load(source)
        target = next(record for record in original.records()
                      if record.fields().get("JianZhuClassName") in MappingCatalog.load(ROOT / "mapping_catalog.json").reverse_lookup())
        with TemporaryDirectory() as folder:
            output = Path(folder) / "dyed.ini"
            count = export_dyes(source, output, {target.name: 2},
                                set(MappingCatalog.load(ROOT / "mapping_catalog.json").reverse_lookup()))
            self.assertEqual(count, 1)
            updated = IniDocument.load(output)
            before = {r.name:r.fields() for r in original.records()}[target.name]
            after = {r.name:r.fields() for r in updated.records()}[target.name]
            self.assertEqual(after["bJianZhuColorChanged"], "True")
            self.assertEqual(after["JianZhuColorTypeID"], "2")
            self.assertEqual({k:v for k,v in before.items() if k not in {"bJianZhuColorChanged","JianZhuColorTypeID"}},
                             {k:v for k,v in after.items() if k not in {"bJianZhuColorChanged","JianZhuColorTypeID"}})

    def test_spatial_report_has_final_categories_and_hotspots(self):
        master = load_master(ROOT / "free-view" / "master-furnishings.js")
        mapping = MappingCatalog.load(ROOT / "mapping_catalog.json")
        storage = StorageCatalog.load(ROOT / "storage_catalog.json")
        report = SpatialReport(ROOT / "free-view" / "FloatTest2.ini", master,
                               set(mapping.reverse_lookup()) | set(master) | set(storage.classes))
        text = report.as_text()
        for label in ("Bonfire Protection", "Animal Coverage", "Agricultural Production",
                      "Active Defense", "Passive Defenses", "Reactive Defenses",
                      "Comfort Level Potential"):
            self.assertIn(label, text)
        self.assertLessEqual(len(report.comfort_hotspots), 4)
        self.assertLessEqual(report.score()[2], 100)

    def test_viewer_profiles_and_qt_bridge_are_exported(self):
        html = (ROOT / "free-view" / "viewer.html").read_text(encoding="utf-8")
        for marker in ("profile-chest", "profile-dye", "profile-spatial",
                       "soulEditSelectSection", "soulEditGetPendingDyes", "soulEditBridge"):
            self.assertIn(marker, html)

    def test_conversion_can_limit_changes_to_one_source_tier(self):
        source = ROOT / "free-view" / "MissingPieces2.ini"
        catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")
        reverse = catalog.reverse_lookup()
        before = IniDocument.load(source)
        present = {}
        for record in before.records():
            match = reverse.get(record.fields().get("JianZhuClassName", ""))
            if match:
                present.setdefault(match[0], []).append(record.name)
        self.assertIn("Sandstone", present)
        self.assertIn("Stone", present)
        selected = "Sandstone"
        untouched = "Stone"
        with TemporaryDirectory() as folder:
            output = Path(folder) / "one-tier.ini"
            convert_file(source, output, catalog, "Wood", source_tiers={selected})
            after = {r.name: r.fields().get("JianZhuClassName", "") for r in IniDocument.load(output).records()}
        before_classes = {r.name: r.fields().get("JianZhuClassName", "") for r in before.records()}
        self.assertTrue(any(after[name] != before_classes[name] for name in present[selected]))
        self.assertTrue(all(after[name] == before_classes[name] for name in present[untouched]))


if __name__ == "__main__":
    unittest.main()
