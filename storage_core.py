"""Storage-only, in-memory edits with byte-preserving field replacement on export."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
import hashlib
import json
import os
import re
import sys

from converter_core import ConverterError, IniDocument

EDIT_FIELDS = frozenset({"JianZhuDisplayName", "JianZhuFilterType", "JianZhuDisablePutItemList"})


class StorageCatalog:
    def __init__(self, data):
        if data.get("format_version") != 1:
            raise ConverterError("Unsupported storage catalog version.")
        self.data = data
        self.classes = data["storage_classes"]
        self.categories = {int(k): v for k, v in data["categories"].items()}
        self.name_limit = data.get("name_limit", 60)
        if type(self.name_limit) is not int or self.name_limit < 1:
            raise ConverterError("Invalid storage name limit.")
        for key, category in self.categories.items():
            if key < 0 or not isinstance(category["name"], str):
                raise ConverterError("Invalid storage category.")
            if not isinstance(category.get("selectable"), bool):
                raise ConverterError("Category selectable must be true or false.")
            for item, name in category["items"].items():
                if str(int(item)) != item or int(item) < 0 or not isinstance(name, str):
                    raise ConverterError("Invalid explicit item index or name.")
            positions = sorted(map(int, category["items"]))
            if positions != list(range(len(positions))):
                raise ConverterError(f"Category {key} item positions must be contiguous from zero.")
        for cl, info in self.classes.items():
            if not cl.startswith("BP_") or not isinstance(info["default_name"], str):
                raise ConverterError("Invalid storage class/default name.")
            fixed = info.get("fixed_filter")
            if fixed is not None and fixed not in self.categories:
                raise ConverterError("Unknown fixed storage category.")
        for pair in data["chest_pairs"].values():
            if len(pair) != 2 or len(set(pair)) != 2 or not set(pair) <= self.classes.keys():
                raise ConverterError("Invalid chest conversion pair.")
            if len({self.classes[cl]["default_name"] for cl in pair}) != 2:
                raise ConverterError("The two members of a chest pair need distinct default names.")
        self.fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    @classmethod
    def load(cls, path=None, override_path=None):
        if path is None:
            # A full editable catalog beside the EXE overrides the bundled copy.
            root = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
            path = root / "storage_catalog.json"
            if not path.exists():
                path = Path(getattr(sys, "_MEIPASS", root)) / "storage_catalog.json"
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
            if override_path and Path(override_path).is_file():
                override = json.loads(Path(override_path).read_text(encoding="utf-8-sig"))
                if override.get("format_version") != 1:
                    raise ValueError("unsupported custom chest logic version")
                for key, value in override.get("categories", {}).items():
                    data.setdefault("categories", {})[str(key)] = value
            return cls(data)
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
            raise ConverterError(f"Invalid storage catalog: {exc}") from exc

    def items(self, category):
        return {int(k): v for k, v in self.categories[category]["items"].items()}

    def chest_change(self, class_name, small_target=None, large_target=None):
        for pair, target in (("small", small_target), ("large", large_target)):
            if target is not None:
                members = self.data["chest_pairs"][pair]
                if target not in members:
                    raise ConverterError(f"Invalid target for the {pair} chest pair.")
                if class_name in members and class_name != target:
                    return target, self.classes[class_name]["default_name"], self.classes[target]["default_name"]
        return None


@dataclass(frozen=True)
class StorageSchema:
    category: int
    disabled: tuple[int, ...]
    catalog_fingerprint: str
    family: str | None = None


@dataclass(frozen=True)
class StorageProfile:
    """A complete user-visible storage setup; physical identity is never copied."""
    schema: StorageSchema
    name: str


class StorageSession:
    def __init__(self, source: Path, catalog: StorageCatalog):
        self.source = Path(source).resolve()
        self.original_bytes = self.source.read_bytes()
        self.catalog = catalog
        self.document = IniDocument.load(self.source)
        self.document.validate()
        self.records = {}
        self.original = {}
        for record in self.document.records():
            fields = record.fields()
            if fields.get("JianZhuClassName") not in catalog.classes:
                continue
            required = EDIT_FIELDS | {"JianZhuClassName", "JianZhuIndex"}
            for key in required:
                if sum(line.startswith(key + "=") for line in record.lines) != 1:
                    raise ConverterError(f"Storage [{record.name}] has a missing/duplicate {key}.")
            self.records[record.name] = record
            self.original[record.name] = dict(fields)
        self.saved_state = self._state()

    def _state(self):
        return {key: record.fields() for key, record in self.records.items()}

    @property
    def dirty(self):
        return self._state() != self.saved_state

    def fields(self, key):
        if key not in self.records:
            raise ConverterError("Select a recognized storage record first.")
        return self.records[key].fields()

    def visible(self, query=""):
        query = query.casefold()
        return [key for key in self.records if query in self.fields(key)["JianZhuDisplayName"].casefold()]

    def category(self, key):
        try:
            return int(self.fields(key)["JianZhuFilterType"])
        except ValueError as exc:
            raise ConverterError("Unknown non-numeric filter. Its original data is preserved.") from exc

    def fixed_filter(self, key):
        return self.catalog.classes[self.fields(key)["JianZhuClassName"]].get("fixed_filter")

    def restrictions(self, key):
        raw = self.fields(key)["JianZhuDisablePutItemList"]
        if not raw:
            return set()
        if not re.fullmatch(r"\d+(,\d+)*", raw):
            raise ConverterError("Unrecognized restriction format; left unchanged. Change category explicitly to reset it.")
        return {int(value) for value in raw.split(",")}

    def editable_items(self, key):
        category = self.category(key)
        info = self.catalog.categories.get(category)
        if not info or not info["selectable"]:
            raise ConverterError("Unknown/unused category: restrictions preserved, item editing disabled.")
        fixed = self.fixed_filter(key)
        if fixed is not None and category != fixed:
            raise ConverterError("This locked storage has an unexpected category; restrictions are read-only.")
        items = self.catalog.items(category)
        return items

    def obsolete_restrictions(self, key):
        """Out-of-range values are inert in Soulmask and remain preserved."""
        items = self.editable_items(key)
        return self.restrictions(key) - items.keys()

    def rename(self, key, name):
        current = self.fields(key)["JianZhuDisplayName"]
        if name == current:
            return  # Preserve legacy names longer than today's UI limit.
        if len(name) > self.catalog.name_limit:
            raise ConverterError(f"Names may contain at most {self.catalog.name_limit} characters.")
        if any(ord(char) < 32 for char in name):
            raise ConverterError("Names cannot contain newlines or control characters.")
        self.records[key].set_field("JianZhuDisplayName", name)

    def change_category(self, key, category):
        info = self.catalog.categories.get(category)
        if not info or not info["selectable"]:
            raise ConverterError("That category is unavailable.")
        fixed = self.fixed_filter(key)
        if fixed is not None:
            if self.fields(key)["JianZhuFilterType"] != str(category) or fixed != category:
                raise ConverterError("The sorting category is locked for this storage class.")
        if self.fields(key)["JianZhuFilterType"] == str(category):
            return
        self.records[key].set_field("JianZhuFilterType", str(category))
        self.records[key].set_field("JianZhuDisablePutItemList", "")

    def _set_disabled(self, key, values):
        self.records[key].set_field("JianZhuDisablePutItemList", ",".join(map(str, sorted(values))))

    def set_allowed(self, key, index, allowed):
        items = self.editable_items(key)
        if index not in items:
            raise ConverterError("Unknown item position.")
        disabled = self.restrictions(key)
        if allowed:
            disabled.discard(index)
        else:
            disabled.add(index)
        self._set_disabled(key, disabled)

    def set_all_allowed(self, key, allowed):
        items = self.editable_items(key)
        self._set_disabled(key, set() if allowed else set(items))

    def storage_family(self, key):
        """Prevent cross-pasting between regular storage, tables and Ice Cellars."""
        fixed = self.fixed_filter(key)
        return "general" if fixed is None else f"locked:{fixed}"

    def copy_profile(self, key):
        """Copy name, category and valid allowed/disallowed positions."""
        name = self.fields(key)["JianZhuDisplayName"]
        return StorageProfile(self.copy_schema(key), name)

    def paste_profile(self, key, profile):
        """Atomically paste a full setup without changing BP identity/placement."""
        if not isinstance(profile, StorageProfile):
            raise ConverterError("Invalid copied storage profile.")
        # Validate every field before writing anything to the INI document.
        if not isinstance(profile.name, str) or len(profile.name) > self.catalog.name_limit or any(ord(char) < 32 for char in profile.name):
            raise ConverterError("Copied storage name is invalid or exceeds the current name limit.")
        self._validate_schema_target(key, profile.schema)
        self.records[key].set_field("JianZhuFilterType", str(profile.schema.category))
        self._set_disabled(key, set(profile.schema.disabled))
        self.records[key].set_field("JianZhuDisplayName", profile.name)

    def copy_schema(self, key):
        items = self.editable_items(key)
        current = self.restrictions(key) & items.keys()
        return StorageSchema(self.category(key), tuple(sorted(current)), self.catalog.fingerprint, self.storage_family(key))

    def _validate_schema_target(self, key, schema):
        self.fields(key)
        if not isinstance(schema, StorageSchema):
            raise ConverterError("Invalid copied sorting schema.")
        if schema.family is not None and schema.family != self.storage_family(key):
            raise ConverterError("Cannot paste between general storage, dining tables and Ice Cellars.")
        if schema.catalog_fingerprint != self.catalog.fingerprint:
            raise ConverterError("The copied schema uses a different item catalog.")
        info = self.catalog.categories.get(schema.category)
        if not info or not info["selectable"]:
            raise ConverterError("Copied category is unavailable.")
        if any(type(x) is not int or x < 0 for x in schema.disabled) or not set(schema.disabled) <= self.catalog.items(schema.category).keys():
            raise ConverterError("Copied restrictions contain unknown positions.")
        fixed = self.fixed_filter(key)
        if fixed is not None and (schema.category != fixed or self.category(key) != fixed):
            raise ConverterError("Copied category conflicts with this table/ice cellar's locked category.")

    def paste_schema(self, key, schema):
        self._validate_schema_target(key, schema)
        self.records[key].set_field("JianZhuFilterType", str(schema.category))
        self._set_disabled(key, set(schema.disabled))

    def auto_name(self, key):
        category = self.category(key)
        if category == 15:
            return self.catalog.classes[self.fields(key)["JianZhuClassName"]]["default_name"]
        items = self.editable_items(key)
        allowed = items.keys() - self.restrictions(key)
        return items[next(iter(allowed))] if len(allowed) == 1 else self.catalog.categories[category]["name"]

    def save(self, output: Path, overwrite=False):
        output = Path(output).resolve()
        if output == self.source or (output.exists() and os.path.samefile(output, self.source)):
            raise ConverterError("Choose a new output file; the source INI is never overwritten.")
        if output.exists() and not overwrite:
            raise ConverterError("The output already exists. Confirm replacement first.")
        if self.source.read_bytes() != self.original_bytes:
            raise ConverterError("The source changed on disk after Scan. Reload it before exporting.")
        patches = {}
        for key in self.records:
            before, after = self.original[key], self.fields(key)
            if {k: v for k, v in before.items() if k not in EDIT_FIELDS} != {k: v for k, v in after.items() if k not in EDIT_FIELDS}:
                raise ConverterError("Storage editing attempted to change protected identity or placement data.")
            for field in EDIT_FIELDS:
                if before[field] != after[field]:
                    patches[(key, field)] = after[field]
        # Preserve every byte except the exact edited field values. In
        # particular: do not rebuild Overview or normalize original indices.
        lines = self.original_bytes.decode("utf-8-sig").splitlines(keepends=True)
        section = None
        for pos, line in enumerate(lines):
            bare = line.rstrip("\r\n")
            match = re.fullmatch(r"\[(.+)]", bare)
            if match:
                section = match[1]
            elif "=" in bare:
                field = bare.split("=", 1)[0]
                if (section, field) in patches:
                    lines[pos] = field + "=" + patches[(section, field)] + line[len(bare):]
        payload = "".join(lines).encode("utf-8")
        if self.original_bytes.startswith(b"\xef\xbb\xbf"):
            payload = b"\xef\xbb\xbf" + payload
        output.parent.mkdir(parents=True, exist_ok=True)
        temp = None
        try:
            with NamedTemporaryFile(dir=output.parent, prefix=output.name + ".", suffix=".tmp", delete=False) as stream:
                temp = Path(stream.name)
                stream.write(payload)
            verified = IniDocument.load(temp)
            verified.validate()
            if [(s.name, s.lines) for s in verified.sections] != [(s.name, s.lines) for s in self.document.sections]:
                raise ConverterError("Serialized storage edits did not match the in-memory document.")
            os.replace(temp, output)
        finally:
            if temp and temp.exists():
                temp.unlink()
        self.saved_state = self._state()
        return len({key for key, _ in patches})
