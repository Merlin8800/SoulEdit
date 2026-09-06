from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from converter_core import IniDocument, MappingCatalog, analyze_compatibility, convert_file  # noqa: E402


SAMPLE = """[Overview]
IsPingTaiJianZhuData=False
JianZhuNumber=3
NormJianZhuNumber=1
InstJianZhuNumber=2
BP_JianZhu_DiJi_4_1<R>=1
BP_JianZhu_Qiang_4_1<R>=1
BP_JianZhu_HouZiChuWuWo=1

[JiZhunDian]
JiZhunDianLocation=0,0,0
JiZhunDianRotation=0,0,0
JiZhunDianScale=1,1,1

[0]
JianZhuClassName=BP_JianZhu_DiJi_4_1
JianZhuIndex=507
RelativeLocation=0,0,0
RelativeRotation=0,0,0
RelativeScale=1,1,1
HookedJianZhues=1
WhichBuildOnMe=
MeBuildOnWhich=
bIsInstancedJianZhu=True
bIsDiJi=True
bIsJianZhuMirage=False
bJianZhuColorChanged=False
JianZhuColorTypeID=-1
JianZhuDisplayName=Nightstone Foundation
JianZhuPartLevel=0
JianZhuFilterType=15
JianZhuDisablePutItemList=

[1]
JianZhuClassName=BP_JianZhu_Qiang_4_1
JianZhuIndex=519
RelativeLocation=0,0,1
RelativeRotation=0,0,0
RelativeScale=1,1,1
HookedJianZhues=0
WhichBuildOnMe=
MeBuildOnWhich=0
bIsInstancedJianZhu=True
bIsDiJi=False
bIsJianZhuMirage=False
bJianZhuColorChanged=False
JianZhuColorTypeID=-1
JianZhuDisplayName=Nightstone Wall
JianZhuPartLevel=0
JianZhuFilterType=15
JianZhuDisablePutItemList=

[2]
JianZhuClassName=BP_JianZhu_HouZiChuWuWo
JianZhuIndex=306
RelativeLocation=5,5,5
RelativeRotation=0,0,0
RelativeScale=1,1,1
HookedJianZhues=
WhichBuildOnMe=
MeBuildOnWhich=
bIsInstancedJianZhu=False
bIsDiJi=False
bIsJianZhuMirage=False
bJianZhuColorChanged=False
JianZhuColorTypeID=-1
JianZhuDisplayName=Monkey Storage Nest
JianZhuPartLevel=0
JianZhuFilterType=15
JianZhuDisablePutItemList=
"""


def make_sample(items: list[tuple[str, str, str]]) -> str:
    overview = [
        "[Overview]",
        "IsPingTaiJianZhuData=False",
        f"JianZhuNumber={len(items)}",
        f"NormJianZhuNumber={len(items)}",
        "InstJianZhuNumber=0",
        *[f"{class_name}=1" for class_name, _, _ in items],
        "",
        "[JiZhunDian]",
        "JiZhunDianLocation=0,0,0",
        "JiZhunDianRotation=0,0,0",
        "JiZhunDianScale=1,1,1",
        "",
    ]
    records: list[str] = []
    for number, (class_name, index, display_name) in enumerate(items):
        records.extend(
            (
                f"[{number}]",
                f"JianZhuClassName={class_name}",
                f"JianZhuIndex={index}",
                f"RelativeLocation={number},0,0",
                "RelativeRotation=0,0,0",
                "RelativeScale=1,1,1",
                "HookedJianZhues=",
                "WhichBuildOnMe=",
                "MeBuildOnWhich=",
                "bIsInstancedJianZhu=False",
                "bIsDiJi=False",
                "bIsJianZhuMirage=False",
                "bJianZhuColorChanged=False",
                "JianZhuColorTypeID=-1",
                f"JianZhuDisplayName={display_name}",
                "JianZhuPartLevel=0",
                "JianZhuFilterType=15",
                "JianZhuDisablePutItemList=",
                "",
            )
        )
    return "\n".join(overview + records)


class ConverterTests(unittest.TestCase):
    def test_complete_catalog_capabilities(self) -> None:
        catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")
        self.assertEqual(
            {tier: len(catalog.data["tiers"][tier]) for tier in catalog.tiers},
            {
                "Thatch": 43, "Wood": 49, "Stone": 52, "Carvestone": 56,
                "Blackstone": 52, "Nightstone": 48, "Sandstone": 86,
            },
        )
        self.assertIsNone(catalog.target("Thatch", "valve trap"))
        self.assertIsNone(catalog.target("Wood", "barrier pillar"))
        self.assertIsNotNone(catalog.target("Stone", "barrier pillar"))
        self.assertIsNotNone(catalog.target("Blackstone", "barrier pillar"))
        self.assertIsNone(catalog.target("Nightstone", "barrier"))
        self.assertEqual(catalog.target("Stone", "window")["display_name"], "Bifold Window")
        self.assertEqual(catalog.target("Stone", "right turning stairs")["index"], "683")
        self.assertEqual(catalog.target("Sandstone", "right turning stairs")["index"], "889")

    def test_carvestone_aliases_and_unique_pillar(self) -> None:
        catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")
        reverse = catalog.reverse_lookup()
        self.assertEqual(reverse["BP_JianZhu_Qiang_b_Aztec"], ("Carvestone", "wall"))
        self.assertEqual(reverse["BP_JianZhu_ChengQiang_Aztec"], ("Carvestone", "barrier"))
        self.assertEqual(
            reverse["BP_JianZhu_ChengQiang_FengHuoTai_Aztec"],
            ("Carvestone", "barrier pillar"),
        )
        self.assertEqual(reverse["BP_JianZhu_Pillar_Aztec"], ("Carvestone", "pillar bottom"))
        self.assertIsNone(catalog.target("Stone", "pillar bottom"))

    def test_sandstone_has_exactly_six_nontransferable_families(self) -> None:
        catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")
        exclusive_shapes = {
            "large double door frame", "large double door", "decoration roof",
            "half height decoration roof", "decoration roof corner",
            "half height decoration roof corner",
        }
        items = []
        for shape in exclusive_shapes:
            item = catalog.target("Sandstone", shape)
            items.append((item["class_name"], str(item["index"]), item["display_name"]))
            self.assertIsNone(catalog.target("Stone", shape))
        with TemporaryDirectory() as folder:
            source = Path(folder) / "sandstone-exclusive.ini"
            source.write_text(make_sample(items), encoding="utf-8")
            compatibility = analyze_compatibility(source, catalog, "Stone")
            self.assertEqual(sum(compatibility.unsupported.values()), 6)
            self.assertEqual(set(compatibility.unsupported), exclusive_shapes)

    def test_nightstone_to_wood_and_remove_neutral(self) -> None:
        with TemporaryDirectory() as folder:
            folder_path = Path(folder)
            source = folder_path / "source.ini"
            output = folder_path / "output.ini"
            source.write_text(SAMPLE, encoding="utf-8")
            catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")

            report = convert_file(
                source,
                output,
                catalog,
                "Wood",
                {"BP_JianZhu_HouZiChuWuWo"},
            )
            self.assertEqual(sum(report.converted.values()), 2)
            self.assertEqual(sum(report.removed.values()), 1)

            document = IniDocument.load(output)
            self.assertEqual(document.validate(), {"total": 2, "normal": 0, "instanced": 2})
            items = [record.fields() for record in document.records()]
            self.assertEqual(items[0]["JianZhuClassName"], "BP_JianZhu_DiJi_2")
            self.assertEqual(items[0]["JianZhuIndex"], "76")
            self.assertEqual(items[1]["JianZhuClassName"], "BP_JianZhu_Qiang_2")
            self.assertEqual(items[1]["JianZhuIndex"], "82")
            self.assertNotIn("Monkey Storage Nest", output.read_text(encoding="utf-8"))

    def test_round_trip_to_nightstone(self) -> None:
        with TemporaryDirectory() as folder:
            folder_path = Path(folder)
            source = folder_path / "source.ini"
            wood = folder_path / "wood.ini"
            restored = folder_path / "nightstone.ini"
            source.write_text(SAMPLE, encoding="utf-8")
            catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")
            convert_file(source, wood, catalog, "Wood")
            report = convert_file(wood, restored, catalog, "Nightstone")
            self.assertEqual(sum(report.converted.values()), 2)
            data = restored.read_text(encoding="utf-8")
            self.assertIn("JianZhuClassName=BP_JianZhu_DiJi_4_1", data)
            self.assertIn("JianZhuClassName=BP_JianZhu_Qiang_4_1", data)

    def test_wood_downgrade_prompts_can_keep_or_remove_barrier_pillar(self) -> None:
        source_text = make_sample(
            [
                ("BP_JianZhu_ChengQiang_FengHuoTai_3", "426", "Stone Barrier Beacon"),
                ("BP_XianJingShuangMen_2", "365", "Stone Valve Trap"),
                ("BP_JianZhu_ChuangHuDuiKai_3", "243", "Bifold Window"),
            ]
        )
        with TemporaryDirectory() as folder:
            folder_path = Path(folder)
            source = folder_path / "stone.ini"
            kept = folder_path / "wood-kept.ini"
            removed = folder_path / "wood-removed.ini"
            source.write_text(source_text, encoding="utf-8")
            catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")

            keep_report = convert_file(source, kept, catalog, "Wood")
            self.assertEqual(sum(keep_report.converted.values()), 2)
            self.assertEqual(sum(keep_report.unmatched.values()), 1)
            self.assertIn("Stone Barrier Beacon", kept.read_text(encoding="utf-8"))

            remove_report = convert_file(
                source,
                removed,
                catalog,
                "Wood",
                remove_unsupported_shapes={"barrier pillar"},
            )
            self.assertEqual(sum(remove_report.removed.values()), 1)
            self.assertEqual(sum(remove_report.unmatched.values()), 0)
            self.assertNotIn("Stone Barrier Beacon", removed.read_text(encoding="utf-8"))
            self.assertEqual(IniDocument.load(removed).validate()["total"], 2)

    def test_remove_all_unsupported_when_converting_to_thatch(self) -> None:
        source_text = make_sample(
            [
                ("BP_JianZhu_ChengQiang_FengHuoTai_3", "426", "Stone Barrier Beacon"),
                ("BP_XianJingShuangMen_2", "365", "Stone Valve Trap"),
                ("BP_JianZhu_ChuangHuDuiKai_3", "243", "Bifold Window"),
            ]
        )
        with TemporaryDirectory() as folder:
            folder_path = Path(folder)
            source = folder_path / "stone.ini"
            output = folder_path / "thatch.ini"
            source.write_text(source_text, encoding="utf-8")
            catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")
            report = convert_file(source, output, catalog, "Thatch", unsupported_policy="remove")
            self.assertEqual(sum(report.converted.values()), 1)
            self.assertEqual(sum(report.removed.values()), 2)
            self.assertEqual(sum(report.unmatched.values()), 0)
            self.assertEqual(IniDocument.load(output).validate()["total"], 1)

    def test_qol_chest_upgrade_can_run_without_structural_conversion(self) -> None:
        source_text = make_sample(
            [
                ("BP_GongZuoTai_DaMuXiang", "48", "Wooden Chest"),
                ("BP_GongZuoTai_DaMuXiang", "48", "Crafting Materials"),
                ("BP_GongZuoTai_JinShuXiang", "24", "Metal Chest"),
            ]
        )
        with TemporaryDirectory() as folder:
            folder_path = Path(folder)
            source = folder_path / "chests.ini"
            output = folder_path / "upgraded.ini"
            source.write_text(source_text, encoding="utf-8")
            catalog = MappingCatalog.load(ROOT / "mapping_catalog.json")

            before = IniDocument.load(source)
            report = convert_file(
                source,
                output,
                catalog,
                None,
                upgrade_wooden_chests=True,
            )
            after = IniDocument.load(output)
            self.assertEqual(sum(report.qol_converted.values()), 2)
            self.assertEqual(sum(report.converted.values()), 0)
            self.assertEqual(report.target_tier, "Unchanged")

            before_items = [record.fields() for record in before.records()]
            after_items = [record.fields() for record in after.records()]
            for old, new in zip(before_items, after_items):
                for field in (
                    "RelativeLocation",
                    "RelativeRotation",
                    "RelativeScale",
                    "HookedJianZhues",
                    "WhichBuildOnMe",
                    "MeBuildOnWhich",
                ):
                    self.assertEqual(old[field], new[field])
            self.assertTrue(all(item["JianZhuClassName"] == "BP_GongZuoTai_JinShuXiang" for item in after_items))
            self.assertEqual([item["JianZhuIndex"] for item in after_items],
                             [item["JianZhuIndex"] for item in before_items])
            self.assertEqual(after_items[0]["JianZhuDisplayName"], "Metal Chest")
            self.assertEqual(after_items[1]["JianZhuDisplayName"], "Crafting Materials")


if __name__ == "__main__":
    unittest.main()
