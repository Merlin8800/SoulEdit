from pathlib import Path
import json
import sys
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from item_assets import ItemAssetCatalog
from storage_core import StorageCatalog


class ItemAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.storage = StorageCatalog.load(ROOT / "storage_catalog.json")
        cls.assets = ItemAssetCatalog.load(cls.storage, ROOT / "item_assets.json")

    def test_complete_position_mapping(self):
        expected = sum(len(self.storage.items(category)) for category in self.storage.categories)
        self.assertEqual(expected, 2297)
        self.assertEqual(len(self.assets.records), expected)

    def test_original_filenames_and_decodable_webps(self):
        for (category, position), asset in self.assets.records.items():
            path = self.assets.icon_path(category, position)
            self.assertEqual(path.name, asset.source_icon_filename)
            self.assertTrue(path.is_file())
            with Image.open(path) as image:
                self.assertEqual(image.format, "WEBP")

    def test_english_and_native_fireworks_labels(self):
        asset = self.assets.get(9, 314)
        self.assertEqual(asset.display_name, "Festival Fireworks_V")
        self.assertEqual(asset.native_name, "节日礼花_V")
        self.assertEqual(asset.name, "Festival Fireworks_V")

    def test_confirmed_new_asset_metadata(self):
        for category, position, expected in (
                (9, 520, "Mist Collector"),
                (9, 524, "Reinforced Mechanical Hatch"),
                (11, 37, "Mastery Training Amnesia Potion"),
                (14, 86, "Shadow Hunter"),
                (0, 480, "Transcript of Seti's Epitaph")):
            asset = self.assets.get(category, position)
            self.assertEqual(asset.display_name, expected)
            self.assertTrue(asset.unreal_class.startswith("/Game/"))
            self.assertTrue(asset.description)

    def test_json_is_external_and_mod_editable(self):
        data = json.loads((ROOT / "item_assets.json").read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["game_version"], "1.1.0")
        self.assertEqual(len(data["records"]), 2297)


if __name__ == "__main__":
    unittest.main()
