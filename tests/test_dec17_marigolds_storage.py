"""December 2026 SoulEdit source-level regressions using genuine user-exported INI.
Install as tests/test_dec17_marigolds_storage.py, with fixture in tests/fixtures/.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from converter_core import ConverterError, IniDocument
from storage_core import StorageCatalog, StorageSession

SOURCE = ROOT / 'tests' / 'fixtures' / 'December2026_Marigolds_Tables.ini'
TABLE_CLASSES = {'BP_Building_DOTD_Table_1', 'BP_Building_DOTD_Table_2'}


class DecemberMarigoldsStorageTests(unittest.TestCase):
    def setUp(self):
        self.catalog = StorageCatalog.load(ROOT / 'storage_catalog.json')
        self.session = StorageSession(SOURCE, self.catalog)
        self.tables = [key for key in self.session.records
                       if self.session.fields(key)['JianZhuClassName'] in TABLE_CLASSES]

    def test_four_existing_table_instances_recognized(self):
        self.assertEqual(len(self.tables), 4)
        self.assertEqual({self.session.fields(k)['JianZhuClassName'] for k in self.tables}, TABLE_CLASSES)
        for key in self.tables:
            self.assertEqual(self.session.category(key), 13)
            self.assertEqual(self.session.fixed_filter(key), 13)
            self.assertEqual(len(self.session.editable_items(key)), 66)

    def test_dishes_category_locked_but_individual_items_editable(self):
        for key in self.tables:
            with self.assertRaises(ConverterError):
                self.session.change_category(key, 12)
            self.session.set_allowed(key, 0, False)
            self.session.set_allowed(key, 65, False)
            self.assertEqual(self.session.restrictions(key), {0, 65})
            self.session.set_allowed(key, 0, True)
            self.assertEqual(self.session.restrictions(key), {65})

    def test_schema_copy_between_two_table_variants(self):
        source, target = self.tables[0], self.tables[-1]
        self.session.set_allowed(source, 0, False)
        self.session.set_allowed(source, 10, False)
        self.session.paste_schema(target, self.session.copy_schema(source))
        self.assertEqual(self.session.restrictions(target), {0, 10})
        self.assertEqual(self.session.category(target), 13)

    def test_roundtrip_preserves_nonstorage_objects_and_placement(self):
        source_bytes = SOURCE.read_bytes()
        first = self.tables[0]
        self.session.set_allowed(first, 0, False)
        self.session.set_allowed(first, 65, False)
        with TemporaryDirectory() as td:
            output = Path(td) / 'Marigolds_Tables_Modified.ini'
            self.assertEqual(self.session.save(output), 1)
            exported = StorageSession(output, self.catalog)
            self.assertEqual(exported.restrictions(first), {0, 65})
            self.assertEqual(exported.category(first), 13)
            before = IniDocument.load(SOURCE)
            after = IniDocument.load(output)
            self.assertEqual([r.name for r in before.records()], [r.name for r in after.records()])
            for a, b in zip(before.records(), after.records()):
                if a.name != first:
                    self.assertEqual(a.lines, b.lines)
                else:
                    self.assertEqual(a.fields()['JianZhuClassName'], b.fields()['JianZhuClassName'])
                    self.assertEqual(a.fields()['JianZhuIndex'], b.fields()['JianZhuIndex'])
        self.assertEqual(SOURCE.read_bytes(), source_bytes)

    def test_decorative_food_not_registered_as_editable_storage(self):
        self.assertFalse(any('Bread' in k or 'SugarSkull' in k for k in self.catalog.classes))


if __name__ == '__main__':
    unittest.main()
