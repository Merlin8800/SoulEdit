from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from archive_core import create_archive, read_archive, restore_archive, automatic_backup, ensure_layout
from converter_core import IniDocument
from legacy_scale import repair_scale

ROOT = Path(__file__).resolve().parents[1]


class ArchiveAndLegacyTests(unittest.TestCase):
    def test_manual_archive_preview_and_verified_restore(self):
        source = ROOT / "tests" / "fixtures" / "ChestTest2.ini"
        with TemporaryDirectory() as folder:
            paths = ensure_layout(Path(folder) / "app")
            archive = create_archive(source, paths["base_archive"], name="Chest sample",
                                     notes="test", tags="one, two", preview=b"preview")
            entry = read_archive(archive)
            self.assertEqual(entry.preview, b"preview")
            self.assertEqual(entry.metadata["tags"], ["one", "two"])
            restored = Path(folder) / "restored.ini"
            restore_archive(entry, restored, paths)
            self.assertEqual(restored.read_bytes(), source.read_bytes())

    def test_automatic_backups_are_deduplicated_and_capped_globally(self):
        source = ROOT / "tests" / "fixtures" / "ChestTest2.ini"
        with TemporaryDirectory() as folder:
            paths = ensure_layout(Path(folder) / "app")
            self.assertIsNotNone(automatic_backup(source, paths))
            self.assertIsNone(automatic_backup(source, paths))
            self.assertIsNone(read_archive(next(paths["base_backup"].glob("*.soularchive"))).preview)

    def test_relation_scale_preserves_effective_transforms(self):
        source = ROOT.parent.parent / "upload" / "Base-Babylon.ini"
        if not source.exists(): self.skipTest("Babylon user fixture not available")
        before = IniDocument.load(source)
        root_before = tuple(map(float, next(s for s in before.sections if s.name=="JiZhunDian").fields()["JiZhunDianScale"].split(",")))
        with TemporaryDirectory() as folder:
            output = Path(folder) / "fixed.ini"; repair_scale(source, output); after = IniDocument.load(output)
            root_after = tuple(map(float, next(s for s in after.sections if s.name=="JiZhunDian").fields()["JiZhunDianScale"].split(",")))
            for old,new in zip(before.records(),after.records()):
                for field in ("RelativeLocation","RelativeScale"):
                    a=tuple(map(float,old.fields()[field].split(","))); b=tuple(map(float,new.fields()[field].split(",")))
                    for axis in range(3): self.assertAlmostEqual(a[axis]*root_before[axis],b[axis]*root_after[axis],places=3)


if __name__ == "__main__": unittest.main()
