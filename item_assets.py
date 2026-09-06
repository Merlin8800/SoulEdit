"""Validated item metadata and icon paths for the storage editor."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sys

from converter_core import ConverterError


@dataclass(frozen=True)
class ItemAsset:
    category: str
    position: int
    name: str
    display_name: str
    native_name: str | None
    unreal_class: str | None
    description: str | None
    icon: str
    source_icon_filename: str


class ItemAssetCatalog:
    def __init__(self, data, root: Path, storage_catalog):
        if data.get("schema_version") != 1:
            raise ConverterError("Unsupported item asset catalog version.")
        self.data = data
        self.root = Path(root)
        self.fallback = self.root / data.get("fallback_icon", "assets/T_UE4Logo_Mask.webp")
        self.records = {}
        category_by_name = {value["name"]: key for key, value in storage_catalog.categories.items()}
        for raw in data.get("records", []):
            category_name = raw.get("category")
            if category_name not in category_by_name:
                raise ConverterError(f"Unknown asset category: {category_name}")
            position = raw.get("position")
            if type(position) is not int or position < 0:
                raise ConverterError("Invalid item asset position.")
            key = (category_by_name[category_name], position)
            if key in self.records:
                raise ConverterError(f"Duplicate item asset record: {category_name} {position}")
            source_filename = raw.get("source_icon_filename")
            icon = raw.get("icon")
            if not isinstance(icon, str) or not isinstance(source_filename, str) or Path(icon).name != source_filename:
                raise ConverterError(f"Item asset filename was changed: {category_name} {position}")
            self.records[key] = ItemAsset(
                category=category_name,
                position=position,
                name=raw.get("name", ""),
                display_name=raw.get("display_name") or raw.get("name", ""),
                native_name=raw.get("native_name"),
                unreal_class=raw.get("class"),
                description=raw.get("description"),
                icon=icon,
                source_icon_filename=source_filename,
            )
        expected = {(category, position)
                    for category, info in storage_catalog.categories.items()
                    for position in storage_catalog.items(category)}
        missing = expected - self.records.keys()
        extra = self.records.keys() - expected
        if missing or extra:
            raise ConverterError(f"Item asset catalog does not match storage positions: {len(missing)} missing, {len(extra)} extra.")

    @classmethod
    def load(cls, storage_catalog, path=None):
        bundled_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        if path is None:
            executable_root = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
            external = executable_root / "item_assets.json"
            path = external if external.exists() else bundled_root / "item_assets.json"
        path = Path(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            root = path.parent
            fallback = data.get("fallback_icon", "T_UE4Logo_Mask.webp")
            fallback_path = root / fallback
            if not fallback_path.exists():
                data["fallback_icon"] = "assets/T_UE4Logo_Mask.webp"
            return cls(data, root, storage_catalog)
        except ConverterError:
            raise
        except (OSError, TypeError, ValueError, KeyError, AttributeError) as exc:
            raise ConverterError(f"Invalid item asset catalog: {exc}") from exc

    def get(self, category, position):
        return self.records[(category, position)]

    def icon_path(self, category, position):
        asset = self.get(category, position)
        path = self.root / asset.icon
        if path.is_file():
            return path
        if self.fallback.is_file():
            return self.fallback
        bundled = Path(getattr(sys, "_MEIPASS", self.root)) / "assets" / "T_UE4Logo_Mask.webp"
        return bundled
