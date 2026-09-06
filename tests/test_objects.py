from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converter_core import ConverterError, IniDocument, MappingCatalog, convert_file
from object_catalog import BONFIRES, STATUES, IGNORED_OBJECTS
from test_core import make_sample


class ObjectTests(unittest.TestCase):
    def setUp(self):
        self.catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")

    def run_conversion(self, items, **options):
        with TemporaryDirectory() as folder:
            src, dst = Path(folder) / "source.ini", Path(folder) / "output.ini"
            src.write_text(make_sample(items), encoding="utf-8")
            before = IniDocument.load(src)
            report = convert_file(src, dst, self.catalog, options.pop("target_tier", None), **options)
            after = IniDocument.load(dst)
            after.validate()
            for old, new in zip(before.records(), after.records()):
                old_fields, new_fields = old.fields(), new.fields()
                for key in old_fields.keys() - {"JianZhuClassName", "JianZhuIndex", "JianZhuDisplayName"}:
                    self.assertEqual(old_fields[key], new_fields[key])
            return report, [r.fields() for r in after.records()]

    def test_all_statue_ranks_both_directions(self):
        for level in range(1, 6):
            report, items = self.run_conversion(list(STATUES.values()), statue_level=level)
            self.assertEqual(sum(report.qol_converted.values()), 4)
            self.assertEqual(items[0]["JianZhuClassName"], STATUES[level][0])
            self.assertEqual(items[0]["JianZhuIndex"], STATUES[level][1])
            for old, new in zip(STATUES.values(), items):
                self.assertEqual(new["JianZhuClassName"], STATUES[level][0])
                self.assertEqual(new["JianZhuIndex"], STATUES[level][1])
                self.assertEqual(new["JianZhuDisplayName"], old[2])

    def test_all_bonfire_ranks_both_directions(self):
        for target in range(1, 6):
            report, items = self.run_conversion(list(BONFIRES.values()), bonfire_level=target)
            self.assertEqual(sum(report.qol_converted.values()), 4)
            for source, new in enumerate(items, 1):
                expected = BONFIRES[target]
                self.assertEqual(new["JianZhuClassName"], expected[0])
                self.assertEqual(new["JianZhuIndex"], expected[1])
                self.assertEqual(new["JianZhuDisplayName"], expected[2])

    def test_defaults_and_custom_names(self):
        data = [(*STATUES[1][:2], "My Statue"), (*BONFIRES[1][:2], "Babylon Bonfire")]
        report, items = self.run_conversion(data)
        self.assertFalse(report.qol_converted)
        report, items = self.run_conversion(data, statue_level=5, bonfire_level=5)
        self.assertEqual([x["JianZhuDisplayName"] for x in items], ["My Statue", "Babylon Bonfire"])
        self.assertEqual(sum(report.qol_converted.values()), 2)

    def test_ignored_survive_remove_unsupported(self):
        data = [(cl, "123", name) for cl, name in IGNORED_OBJECTS.items()]
        report, items = self.run_conversion(data, target_tier="Thatch", unsupported_policy="remove")
        self.assertFalse(report.converted)
        self.assertFalse(report.removed)
        self.assertFalse(report.unmatched)
        self.assertEqual(len(items), 17)

    def test_custom_names_preserved_and_defaults_updated(self):
        for name in ("", "Wooden Chest", "Statue of God", "Bonfire", "Merlin's supplies — 材料", " bonfire ", "wooden chest"):
            data = [(*STATUES[1][:2], name), (*BONFIRES[1][:2], name),
                    ("BP_GongZuoTai_DaMuXiang", "48", name)]
            report, items = self.run_conversion(data, statue_level=5, bonfire_level=5,
                                                upgrade_wooden_chests=True)
            self.assertEqual(sum(report.qol_converted.values()), 3)
            self.assertEqual([x["JianZhuDisplayName"] for x in items],
                             [name, BONFIRES[5][2] if name == "Bonfire" else name,
                              "Metal Chest" if name == "Wooden Chest" else name])

    def test_only_structural_tier_conversion_renames(self):
        data = [("BP_JianZhu_DiJi_4_1", "507", "Custom structural label"),
                ("BP_JianZhu_ShiBei101", "-1", ""),
                (*BONFIRES[1][:2], "Babylon Bonfire")]
        with TemporaryDirectory() as folder:
            src, dst = Path(folder) / "source.ini", Path(folder) / "output.ini"
            src.write_text(make_sample(data), encoding="utf-8")
            convert_file(src, dst, self.catalog, "Wood", bonfire_level=5)
            items = [r.fields() for r in IniDocument.load(dst).records()]
            self.assertEqual(items[0]["JianZhuDisplayName"], "Wooden Foundation")
            self.assertEqual(items[1]["JianZhuDisplayName"], "")
            self.assertEqual(items[2]["JianZhuDisplayName"], "Babylon Bonfire")

    def test_invalid_targets(self):
        for options in ({"statue_level": 0}, {"statue_level": 6}, {"statue_level": True}, {"bonfire_level": 0}, {"bonfire_level": True}):
            with self.assertRaises(ConverterError):
                self.run_conversion([STATUES[1]], **options)

    def test_unchanged_and_same_rank_are_noops(self):
        data = list(STATUES.values()) + list(BONFIRES.values())
        report, items = self.run_conversion(data)
        self.assertFalse(report.qol_converted)
        self.assertEqual([(x["JianZhuClassName"], x["JianZhuIndex"], x["JianZhuDisplayName"]) for x in items], data)
        for level in range(1, 6):
            report, items = self.run_conversion([STATUES[level], BONFIRES[level]],
                                                statue_level=level, bonfire_level=level)
            self.assertFalse(report.qol_converted)

    def test_custom_names_survive_every_bonfire_direction(self):
        data = [(cl, index, "Custom: " + name) for cl, index, name in BONFIRES.values()]
        for target in range(1, 6):
            report, items = self.run_conversion(data, bonfire_level=target)
            self.assertEqual([x["JianZhuDisplayName"] for x in items], [x[2] for x in data])


if __name__ == "__main__":
    unittest.main()
