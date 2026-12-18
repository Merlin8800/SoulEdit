"""Full storage setup copy/paste: name, category and restrictions, never identity."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from converter_core import ConverterError, IniDocument
from storage_core import StorageCatalog, StorageSession

class FullProfileTests(unittest.TestCase):
    def setUp(self):
        self.catalog=StorageCatalog.load(ROOT/'storage_catalog.json')
        self.source=ROOT/'tests/fixtures/ChestTest2.ini'
        self.session=StorageSession(self.source,self.catalog)

    def test_general_to_general_copies_name_category_restrictions(self):
        src,dst='5','45'
        self.session.rename(src,'Planks Only • Test')
        self.session.change_category(src,9)
        self.session.set_all_allowed(src,False)
        self.session.set_allowed(src,10,True)
        target_before=dict(self.session.fields(dst))
        self.session.paste_profile(dst,self.session.copy_profile(src))
        dest=self.session.fields(dst)
        self.assertEqual(dest['JianZhuDisplayName'],'Planks Only • Test')
        self.assertEqual(self.session.category(dst),9)
        self.assertEqual(set(self.session.editable_items(dst))-self.session.restrictions(dst),{10})
        for field,value in target_before.items():
            if field not in ('JianZhuDisplayName','JianZhuFilterType','JianZhuDisablePutItemList'):
                self.assertEqual(dest[field],value)
        with TemporaryDirectory() as td:
            out=Path(td)/'edited.ini'
            self.assertEqual(self.session.save(out),2)
            loaded=StorageSession(out,self.catalog)
            self.assertEqual(loaded.fields(dst)['JianZhuDisplayName'],'Planks Only • Test')
            self.assertEqual(loaded.category(dst),9)
            self.assertEqual(set(loaded.editable_items(dst))-loaded.restrictions(dst),{10})
            before,after=IniDocument.load(self.source),IniDocument.load(out)
            for a,b in zip(before.records(),after.records()):
                if a.name not in (src,dst): self.assertEqual(a.lines,b.lines)

    def test_cross_family_paste_is_rejected_atomically(self):
        table_source=ROOT/'tests/fixtures/December2026_Marigolds_Tables.ini'
        table_session=StorageSession(table_source,self.catalog)
        tables=[k for k in table_session.records if table_session.fixed_filter(k)==13]
        self.assertEqual(len(tables),4)
        table_profile=table_session.copy_profile(tables[0])
        general_before=dict(self.session.fields('5'))
        with self.assertRaisesRegex(ConverterError,'Cannot paste'):
            self.session.paste_profile('5',table_profile)
        self.assertEqual(self.session.fields('5'),general_before)
        profile=self.session.copy_profile('5')
        before=dict(table_session.fields(tables[0]))
        with self.assertRaisesRegex(ConverterError,'Cannot paste'):
            table_session.paste_profile(tables[0],profile)
        self.assertEqual(table_session.fields(tables[0]),before)
        with self.assertRaisesRegex(ConverterError,'Cannot paste'):
            table_session.paste_schema(tables[0],self.session.copy_schema('5'))
        self.assertEqual(table_session.fields(tables[0]),before)

    def test_marigolds_table_variants_allow_full_profile_copy(self):
        s=StorageSession(ROOT/'tests/fixtures/December2026_Marigolds_Tables.ini',self.catalog)
        tables=[k for k in s.records if s.fixed_filter(k)==13]
        src,dst=tables[0],tables[-1]
        name='Merlin Marigolds Feast'
        s.rename(src,name)
        s.set_allowed(src,0,False)
        s.set_allowed(src,9,False)
        before=dict(s.fields(dst))
        s.paste_profile(dst,s.copy_profile(src))
        self.assertEqual(s.fields(dst)['JianZhuDisplayName'],name)
        self.assertEqual(s.restrictions(dst),{0,9})
        self.assertEqual(s.category(dst),13)
        self.assertEqual(s.fields(dst)['JianZhuClassName'],before['JianZhuClassName'])

    def test_ice_cellars_copy_only_to_ice_cellars(self):
        keys=[k for k in self.session.records if self.session.fixed_filter(k)==10]
        self.assertGreaterEqual(len(keys),1)
        src=keys[0]
        self.session.rename(src,'Ice Cellar - Frozen')
        self.session.set_allowed(src,0,False)
        # An independently loaded Ice Cellar is a valid recipient; this fixture
        # happens to contain only one instance.
        target=StorageSession(self.source,self.catalog)
        target.paste_profile(src,self.session.copy_profile(src))
        self.assertEqual(target.fields(src)['JianZhuDisplayName'],'Ice Cellar - Frozen')
        self.assertEqual(target.category(src),10)
        self.assertIn(0,target.restrictions(src))
        before=dict(self.session.fields('5'))
        with self.assertRaises(ConverterError):self.session.paste_profile('5',self.session.copy_profile(src))
        self.assertEqual(self.session.fields('5'),before)

    def test_validation_failure_never_partially_edits_target(self):
        src,dst='5','45'
        self.session.rename(src,'A'*60)
        p=self.session.copy_profile(src)
        from storage_core import StorageProfile,StorageSchema
        before=dict(self.session.fields(dst))
        with self.assertRaises(ConverterError):self.session.paste_profile(dst,StorageProfile(p.schema,'A'*61))
        self.assertEqual(before,self.session.fields(dst))
        with self.assertRaises(ConverterError):self.session.paste_profile(dst,StorageProfile(p.schema,'bad\nname'))
        self.assertEqual(before,self.session.fields(dst))
        wrong=StorageProfile(StorageSchema(p.schema.category,(999999,),p.schema.catalog_fingerprint,p.schema.family),'test')
        with self.assertRaises(ConverterError):self.session.paste_profile(dst,wrong)
        self.assertEqual(before,self.session.fields(dst))

if __name__=='__main__':unittest.main()
