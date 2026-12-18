"""SoulEdit 1.1.0: full catalog, icon and generated viewer consistency."""
from pathlib import Path
import json
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

class DecemberCatalogIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.storage = json.loads((ROOT / 'storage_catalog.json').read_text(encoding='utf-8'))
        cls.assets = json.loads((ROOT / 'item_assets.json').read_text(encoding='utf-8'))
        cls.registry = json.loads((ROOT / 'viewer_asset_registry.json').read_text(encoding='utf-8'))

    def test_exact_bijection_positions_and_files(self):
        expected = {(data['name'],int(pos)) for data in self.storage['categories'].values() for pos in data['items']}
        actual = [(r['category'],r['position']) for r in self.assets['records']]
        self.assertEqual(len(actual),2297)
        self.assertEqual(set(actual),expected)
        self.assertEqual(len(set(actual)),len(actual))
        paths = [r['icon'] for r in self.assets['records']]
        self.assertEqual(len(set(paths)),len(paths))
        disk = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'item-icons').rglob('*.webp')}
        self.assertEqual(disk,set(paths))
        for path in paths:
            with Image.open(ROOT/path) as img:
                self.assertEqual(img.format,'WEBP')

    def test_viewer_registry_files_resolve(self):
        from pathlib import PurePosixPath
        for row in self.registry['by_bp_class'].values():
            p=(ROOT/'free-view'/row['icon']).resolve()
            self.assertTrue(p.is_file(),str(p))
            self.assertTrue(p.is_relative_to(ROOT.resolve()))

    def test_debug_and_unsorted_category_semantics(self):
        self.assertFalse(self.storage['categories']['8']['selectable'])
        self.assertTrue(self.storage['categories']['15']['selectable'])
        self.assertEqual(self.storage['categories']['8']['items'],{})
        self.assertEqual(self.storage['categories']['15']['items'],{})

if __name__=='__main__':unittest.main()
