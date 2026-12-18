from pathlib import Path
from tempfile import TemporaryDirectory
import copy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converter_core import ConverterError, IniDocument, MappingCatalog, convert_file
from storage_core import StorageCatalog, StorageSession, StorageSchema, EDIT_FIELDS

FIXTURE = ROOT / "tests" / "fixtures" / "ChestTest2.ini"


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.catalog = StorageCatalog.load(ROOT / "storage_catalog.json")
        self.session = StorageSession(FIXTURE, self.catalog)

    def test_catalog_counts_and_duplicate_positions(self):
        expected = {0:483, 1:43, 2:80, 3:128, 4:193, 5:459, 6:56, 7:5,
                    8:0, 9:551, 10:57, 11:38, 12:46, 13:66, 14:92, 15:0}
        self.assertEqual({k:len(self.catalog.items(k)) for k in expected}, expected)
        self.assertEqual(sum(expected.values()), 2297)
        self.assertEqual(self.catalog.items(4)[0], "Wooden Spear")
        self.assertEqual(self.catalog.items(4)[5], "Cannon Shell")
        self.assertEqual(self.catalog.items(0)[3], "Dye Ball - Reset")
        self.assertEqual(self.catalog.items(0)[6], "Dye Ball - Green")
        self.assertEqual(self.catalog.items(0)[9], "Dye Ball - Red")
        self.assertEqual(self.catalog.items(4)[19], "Bow")
        self.assertEqual(self.catalog.items(4)[20], "Wooden Hammer")
        self.assertEqual(self.catalog.items(9)[520], "Mist Collector")
        self.assertEqual(self.catalog.items(11)[37], "Mastery Training Amnesia Potion")
        self.assertEqual(self.catalog.items(14)[89], "Restrictive Module (Ruler of the Barren Sands)")
        self.assertFalse(self.catalog.categories[8]["selectable"])

    def test_detection_and_filter_order(self):
        self.assertEqual(len(self.session.records), 25)
        self.assertEqual(list(self.session.records), [str(x) for x in range(5,19)] + [str(x) for x in range(29,33)] + [str(x) for x in range(42,49)])
        self.assertEqual(self.session.visible("wooden"), ["45", "46"])
        self.assertEqual(self.session.visible("PLANTS"), ["5"])
        self.assertEqual(self.session.visible("missing"), [])
        self.session.rename("45", "Same Name")
        self.session.rename("46", "Same Name")
        self.assertEqual(self.session.visible("same name"), ["45", "46"])

    def test_fixture_ranges_and_holiday_exception(self):
        for key in map(str, range(5,19)):
            items = self.session.editable_items(key)
            disabled = self.session.restrictions(key)
            self.assertEqual(disabled & items.keys(), set(range(min(len(disabled), len(items)))))
        self.assertEqual(self.session.restrictions("30"), set())
        self.assertEqual(len(self.session.editable_items("30")), 66)
        self.assertEqual(self.session.obsolete_restrictions("8"), set(range(193, 205)))

    def test_noop_byte_identical_export_and_original_protection(self):
        with TemporaryDirectory() as td:
            output = Path(td) / "edited.ini"
            self.assertEqual(self.session.save(output), 0)
            self.assertEqual(output.read_bytes(), FIXTURE.read_bytes())
            with self.assertRaises(ConverterError): self.session.save(output)
        with self.assertRaises(ConverterError): self.session.save(FIXTURE, overwrite=True)

    def test_three_field_boundary_and_indices_untouched(self):
        original = self.session.original_bytes
        self.session.change_category("45", 1)
        self.session.set_all_allowed("45", False)
        self.session.set_allowed("45", 1, True)
        self.session.rename("45", self.session.auto_name("45"))
        self.assertTrue(self.session.dirty)
        with TemporaryDirectory() as td:
            output = Path(td) / "edited.ini"
            self.assertEqual(self.session.save(output), 1)
            self.assertFalse(self.session.dirty)
            before = IniDocument.load(FIXTURE)
            after = IniDocument.load(output)
            for a,b in zip(before.sections, after.sections):
                self.assertEqual(a.name,b.name)
                if a.name != "45": self.assertEqual(a.lines,b.lines)
                else:
                    af,bf = a.fields(),b.fields()
                    self.assertEqual({k:v for k,v in af.items() if k not in EDIT_FIELDS},
                                     {k:v for k,v in bf.items() if k not in EDIT_FIELDS})
                    self.assertEqual(bf["JianZhuIndex"], "33")
                    self.assertEqual(bf["JianZhuDisplayName"], "Branch")
        self.assertEqual(FIXTURE.read_bytes(),original)

    def test_categories_reset_and_unused_rejected(self):
        self.session.change_category("5",2)
        self.assertEqual(self.session.restrictions("5"),set())
        for cat in (8, 900):
            with self.assertRaises(ConverterError): self.session.change_category("5",cat)
        self.session.change_category("5",15)
        self.assertEqual(self.session.auto_name("5"),"Metal Chest")

    def test_auto_name_zero_one_many_unsorted_and_long(self):
        self.assertEqual(self.session.auto_name("5"),"Plants")
        self.session.set_allowed("5",1,True)
        self.assertEqual(self.session.auto_name("5"),"Branch")
        self.session.set_allowed("5",0,True)
        self.assertEqual(self.session.auto_name("5"),"Plants")
        self.session.set_all_allowed("18", False)
        self.session.set_allowed("18",343,True)
        proposed = self.session.auto_name("18")
        self.assertEqual(len(proposed),56)
        self.session.rename("18",proposed)
        self.assertEqual(self.session.auto_name("44"),"Thatch Box")

    def test_names_and_injection_and_legacy_length(self):
        for name in ("", "A" * 60, "Merlin's 材料 = supplies"):
            self.session.rename("45",name)
            self.assertEqual(self.session.fields("45")["JianZhuDisplayName"], name)
        for name in ("A" * 61, "bad\n[9]", "bad\rvalue", "bad\x00"):
            with self.assertRaises(ConverterError): self.session.rename("45",name)

    def test_copy_paste_atomic_and_locked_categories(self):
        schema = self.session.copy_schema("5")
        original_name = self.session.fields("45")["JianZhuDisplayName"]
        self.session.paste_schema("45",schema)
        self.assertEqual(self.session.category("45"),1)
        self.assertEqual(self.session.restrictions("45"),set(range(43)))
        self.assertEqual(self.session.fields("45")["JianZhuDisplayName"], original_name)
        for key in ("29","30","31","32"):
            original = self.session.fields(key)
            with self.assertRaises(ConverterError): self.session.paste_schema(key,schema)
            with self.assertRaises(ConverterError): self.session.change_category(key,1)
            self.assertEqual(self.session.fields(key),original)
            self.session.rename(key,"Custom")
            self.session.set_all_allowed(key,True)
        # Cross-family paste is forbidden even if the numeric category matches.
        for dst, src in (("30","14"),("32","13")):
            before=dict(self.session.fields(dst))
            with self.assertRaises(ConverterError):
                self.session.paste_schema(dst,self.session.copy_schema(src))
            self.assertEqual(self.session.fields(dst),before)
        # The same restricted storage type may copy its own current schema.
        self.session.paste_schema("30",self.session.copy_schema("30"))
        self.session.paste_schema("32",self.session.copy_schema("32"))

    def test_unknown_values_preserved_until_explicit_reset(self):
        with TemporaryDirectory() as td:
            src=Path(td)/"unknown.ini"
            raw=FIXTURE.read_bytes().replace(b"JianZhuFilterType=1\r\n", b"JianZhuFilterType=99\r\n",1)
            if raw == FIXTURE.read_bytes():
                raw=FIXTURE.read_bytes().replace(b"JianZhuFilterType=1\n",b"JianZhuFilterType=99\n",1)
            src.write_bytes(raw)
            session=StorageSession(src,self.catalog)
            with self.assertRaises(ConverterError):session.editable_items("5")
            session.rename("5","Unknown preserved")
            out=Path(td)/"out.ini"; session.save(out)
            self.assertEqual(IniDocument.load(out).records()[5].fields()["JianZhuFilterType"],"99")
            session.change_category("5",1)
            self.assertEqual(session.restrictions("5"),set())
        data=copy.deepcopy(self.catalog.data)
        del data["categories"]["1"]["items"]["42"]
        session=StorageSession(FIXTURE,StorageCatalog(data))
        session.set_allowed("5",0,True)
        self.assertIn(42,session.restrictions("5"))
        self.assertEqual(session.obsolete_restrictions("5"), {42})

    def test_bad_schema_or_source_change_rejected(self):
        for schema in (StorageSchema(1,(999,),self.catalog.fingerprint),
                       StorageSchema(1,(0,),"different"),StorageSchema(8,(),self.catalog.fingerprint)):
            before=self.session.fields("45")
            with self.assertRaises(ConverterError):self.session.paste_schema("45",schema)
            self.assertEqual(self.session.fields("45"),before)
        with TemporaryDirectory() as td:
            src=Path(td)/"source.ini";src.write_bytes(FIXTURE.read_bytes())
            session=StorageSession(src,self.catalog)
            src.write_bytes(src.read_bytes()+b"\n")
            with self.assertRaises(ConverterError):session.save(Path(td)/"out.ini")

    def test_new_and_existing_chest_pairs_both_directions(self):
        mapping=MappingCatalog.load(ROOT / "mapping_catalog.json")
        with TemporaryDirectory() as td:
            for pair,members in self.catalog.data["chest_pairs"].items():
                for target in members:
                    output=Path(td)/f"{pair}-{members.index(target)}.ini"
                    kwargs={f"{pair}_chest_target":target}
                    convert_file(FIXTURE,output,mapping,None,storage_catalog=self.catalog,**kwargs)
                    for old,new in zip(IniDocument.load(FIXTURE).records(),IniDocument.load(output).records()):
                        a,b=old.fields(),new.fields()
                        if a["JianZhuClassName"] in members:
                            self.assertEqual(b["JianZhuClassName"],target)
                            if a["JianZhuDisplayName"]==self.catalog.classes[a["JianZhuClassName"]]["default_name"]:
                                self.assertEqual(b["JianZhuDisplayName"],self.catalog.classes[target]["default_name"])
                            else:self.assertEqual(b["JianZhuDisplayName"],a["JianZhuDisplayName"])
                        else:self.assertEqual(a,b)
                        for key in a.keys()-{"JianZhuClassName","JianZhuDisplayName"}:
                            self.assertEqual(a[key],b[key])


if __name__ == "__main__":
    unittest.main()
