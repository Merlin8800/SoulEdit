from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
import json
import re
from object_catalog import IGNORED_OBJECTS, QOL_OBJECTS, BONFIRES, upgrade_target


FORMAT_VERSION = 1
RELATION_FIELDS = ("HookedJianZhues", "WhichBuildOnMe", "MeBuildOnWhich")
HEADER_FIELDS = {
    "IsPingTaiJianZhuData",
    "JianZhuNumber",
    "NormJianZhuNumber",
    "InstJianZhuNumber",
}
KNOWN_PREFIXES = (
    "Carvestone ",
    "Nightstone ",
    "Blackstone ",
    "Sandstone ",
    "Wooden ",
    "Thatch ",
    "Stone ",
)
SUPPORTED_STRUCTURE_PREFIXES = ("BP_JianZhu_", "BP_XianJingShuangMen")
BARRIER_SHAPES = frozenset({"barrier", "barrier pillar", "gate", "gate frame"})
WOODEN_CHEST_CLASS = "BP_GongZuoTai_DaMuXiang"
METAL_CHEST_CLASS = "BP_GongZuoTai_JinShuXiang"
METAL_CHEST_INDEX = "24"


class ConverterError(Exception):
    """Raised when an INI or mapping cannot be processed safely."""


@dataclass
class Section:
    name: str
    lines: list[str]

    def fields(self) -> dict[str, str]:
        result: dict[str, str] = {}
        for line in self.lines:
            if "=" in line:
                key, value = line.split("=", 1)
                result[key] = value
        return result

    def set_field(self, key: str, value: str) -> None:
        prefix = key + "="
        for pos, line in enumerate(self.lines):
            if line.startswith(prefix):
                self.lines[pos] = prefix + value
                return
        raise ConverterError(f"Section [{self.name}] is missing {key}.")


@dataclass
class IniDocument:
    sections: list[Section]
    newline: str = "\r\n"
    had_bom: bool = False

    @classmethod
    def load(cls, path: Path) -> "IniDocument":
        raw = path.read_bytes()
        if not raw:
            raise ConverterError("The selected INI is empty.")
        newline = "\r\n" if b"\r\n" in raw else "\n"
        had_bom = raw.startswith(b"\xef\xbb\xbf")
        try:
            text = raw.decode("utf-8-sig").replace("\r\n", "\n")
        except UnicodeDecodeError as exc:
            raise ConverterError("The INI is not valid UTF-8 text.") from exc

        sections: list[Section] = []
        current: Section | None = None
        for line in text.split("\n"):
            match = re.fullmatch(r"\[(.+)]", line)
            if match:
                current = Section(match.group(1), [])
                sections.append(current)
            elif current is not None:
                current.lines.append(line)

        names = {section.name for section in sections}
        if "Overview" not in names or "JiZhunDian" not in names:
            raise ConverterError("This does not look like a Soulmask building-transfer INI.")
        return cls(sections, newline, had_bom)

    def save(self, path: Path) -> None:
        rendered: list[str] = []
        for section in self.sections:
            rendered.append(f"[{section.name}]")
            rendered.extend(section.lines)
        text = self.newline.join(rendered)
        if not text.endswith(self.newline):
            text += self.newline
        payload = text.encode("utf-8")
        if self.had_bom:
            payload = b"\xef\xbb\xbf" + payload
        path.write_bytes(payload)

    def overview(self) -> Section:
        return next(section for section in self.sections if section.name == "Overview")

    def records(self) -> list[Section]:
        return [section for section in self.sections if section.name.isdigit()]

    def rebuild_overview(self) -> None:
        overview = self.overview()
        old = overview.fields()
        records = self.records()
        instanced = sum(record.fields().get("bIsInstancedJianZhu") == "True" for record in records)

        counts: Counter[str] = Counter()
        order: list[str] = []
        for record in records:
            item = record.fields()
            class_name = item.get("JianZhuClassName")
            if not class_name:
                raise ConverterError(f"Section [{record.name}] has no JianZhuClassName.")
            key = class_name + ("<R>" if item.get("bIsInstancedJianZhu") == "True" else "")
            counts[key] += 1
            if key not in order:
                order.append(key)

        overview.lines = [
            f"IsPingTaiJianZhuData={old.get('IsPingTaiJianZhuData', 'False')}",
            f"JianZhuNumber={len(records)}",
            f"NormJianZhuNumber={len(records) - instanced}",
            f"InstJianZhuNumber={instanced}",
            *[f"{key}={counts[key]}" for key in order],
            "",
        ]

    def remove_classes(self, class_names: set[str]) -> Counter[str]:
        if not class_names:
            return Counter()
        numeric = self.records()
        removed = Counter(
            record.fields().get("JianZhuClassName", "")
            for record in numeric
            if record.fields().get("JianZhuClassName", "") in class_names
        )
        if not removed:
            return removed

        kept = [
            record
            for record in numeric
            if record.fields().get("JianZhuClassName", "") not in class_names
        ]
        mapping = {record.name: str(index) for index, record in enumerate(kept)}
        for record in kept:
            for field in RELATION_FIELDS:
                value = record.fields().get(field, "")
                if not value:
                    continue
                remapped = [mapping[item] for item in value.split(",") if item in mapping]
                record.set_field(field, ",".join(remapped))
            record.name = mapping[record.name]

        self.sections = [section for section in self.sections if not section.name.isdigit()] + kept
        return removed

    def validate(self) -> dict[str, int]:
        records = self.records()
        overview = self.overview().fields()
        expected_names = [str(index) for index in range(len(records))]
        actual_names = [record.name for record in records]
        actual_name_set = set(actual_names)
        if actual_names != expected_names:
            raise ConverterError("Numeric object sections are not contiguous or ordered.")
        if int(overview.get("JianZhuNumber", -1)) != len(records):
            raise ConverterError("Overview JianZhuNumber does not match the object records.")

        instanced = sum(record.fields().get("bIsInstancedJianZhu") == "True" for record in records)
        normal = len(records) - instanced
        if int(overview.get("InstJianZhuNumber", -1)) != instanced:
            raise ConverterError("Overview InstJianZhuNumber does not match the object records.")
        if int(overview.get("NormJianZhuNumber", -1)) != normal:
            raise ConverterError("Overview NormJianZhuNumber does not match the object records.")

        actual_counts: Counter[str] = Counter()
        for record in records:
            item = record.fields()
            key = item["JianZhuClassName"] + (
                "<R>" if item.get("bIsInstancedJianZhu") == "True" else ""
            )
            actual_counts[key] += 1
            for field in RELATION_FIELDS:
                value = item.get(field, "")
                if value:
                    for reference in value.split(","):
                        if reference not in actual_name_set:
                            raise ConverterError(
                                f"Section [{record.name}] has an invalid {field} reference: {reference}."
                            )

        reported_counts = Counter(
            {
                key: int(value)
                for key, value in overview.items()
                if key not in HEADER_FIELDS
            }
        )
        if actual_counts != reported_counts:
            raise ConverterError("Overview class counts do not match the object records.")
        return {"total": len(records), "normal": normal, "instanced": instanced}


def canonical_shape(display_name: str, tier_label: str | None = None) -> str:
    name = display_name.strip()
    prefixes: list[str] = []
    if tier_label:
        prefixes.extend((tier_label + " ", tier_label.rstrip("n") + " "))
    prefixes.extend(KNOWN_PREFIXES)
    for prefix in sorted(set(prefixes), key=len, reverse=True):
        if name.casefold().startswith(prefix.casefold()):
            name = name[len(prefix) :]
            break
    key = re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()
    aliases = {
        "barrier beacon": "barrier pillar",
        "bifold window": "window",
        "bifold windows": "window",
        "stairs": "stair",
    }
    return aliases.get(key, key)


class MappingCatalog:
    def __init__(self, data: dict):
        if data.get("format_version") != FORMAT_VERSION:
            raise ConverterError("Unsupported mapping catalog format.")
        self.data = data

    @classmethod
    def load(cls, built_in: Path, user_file: Path | None = None) -> "MappingCatalog":
        data = json.loads(built_in.read_text(encoding="utf-8"))
        if user_file and user_file.exists():
            user = json.loads(user_file.read_text(encoding="utf-8"))
            for tier, mappings in user.get("tiers", {}).items():
                data.setdefault("tiers", {}).setdefault(tier, {}).update(mappings)
        return cls(data)

    @property
    def tiers(self) -> list[str]:
        available = list(self.data.get("tiers", {}))
        preferred = [tier for tier in self.data.get("tier_order", []) if tier in available]
        return preferred + sorted(set(available) - set(preferred))

    def reverse_lookup(self) -> dict[str, tuple[str, str]]:
        result: dict[str, tuple[str, str]] = {}
        for tier, mappings in self.data.get("tiers", {}).items():
            for shape, item in mappings.items():
                if item["class_name"] in IGNORED_OBJECTS or item["class_name"] in QOL_OBJECTS:
                    continue
                # Some DLC/beta tiers contain decorative or alternate pieces
                # that intentionally downgrade to a common base shape.
                result[item["class_name"]] = (tier, item.get("convert_as", shape))
        return result

    def target(self, tier: str, shape: str) -> dict[str, str] | None:
        return self.data.get("tiers", {}).get(tier, {}).get(shape)

    def import_reference(self, path: Path, tier: str) -> tuple[int, list[str]]:
        document = IniDocument.load(path)
        mappings: dict[str, dict[str, str]] = {}
        skipped: list[str] = []
        accepted_prefixes = {tier.casefold() + " "}
        if tier.casefold() == "wood":
            accepted_prefixes.add("wooden ")
        if tier.casefold() == "wooden":
            accepted_prefixes.add("wood ")
        if tier.casefold() == "sandstone":
            accepted_prefixes.add("heavy sandstone ")
        for record in document.records():
            item = record.fields()
            class_name = item.get("JianZhuClassName", "")
            display_name = item.get("JianZhuDisplayName", "")
            index = item.get("JianZhuIndex", "")
            is_unprefixed_stone_window = tier.casefold() == "stone" and display_name.casefold() in {
                "bifold window",
                "bifold windows",
            }
            if (
                not class_name.startswith(SUPPORTED_STRUCTURE_PREFIXES)
                or not display_name
                or not index
                or (
                    not any(display_name.casefold().startswith(prefix) for prefix in accepted_prefixes)
                    and not is_unprefixed_stone_window
                )
            ):
                continue
            shape = canonical_shape(display_name, tier)
            if not shape:
                continue
            candidate = {
                "class_name": class_name,
                "index": index,
                "display_name": display_name,
            }
            existing = mappings.get(shape)
            if existing and existing != candidate:
                skipped.append(
                    f"{display_name}: duplicate shape key '{shape}' with differing class/index"
                )
                continue
            mappings[shape] = candidate
        if not mappings:
            raise ConverterError("No BP_JianZhu structure mappings were found in the reference INI.")
        self.data.setdefault("tiers", {}).setdefault(tier, {}).update(mappings)
        return len(mappings), skipped

    def save_user_catalog(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.data, indent=2, sort_keys=True), encoding="utf-8")


@dataclass
class ConversionReport:
    source: Path
    output: Path
    target_tier: str
    converted: Counter
    unmatched: Counter
    removed: Counter
    qol_converted: Counter
    totals: dict[str, int]

    def as_text(self) -> str:
        lines = [
            "Soulmask Blueprint INI Editor — Conversion Report",
            f"Source: {self.source}",
            f"Output: {self.output}",
            f"Target tier: {self.target_tier}",
            f"Converted structures: {sum(self.converted.values())}",
            f"Unmatched recognized structures left unchanged: {sum(self.unmatched.values())}",
            f"Removed objects: {sum(self.removed.values())}",
            f"Quality-of-life conversions: {sum(self.qol_converted.values())}",
            f"Final objects: {self.totals['total']}",
            "",
            "Converted by shape:",
        ]
        lines.extend(f"  {shape}: {count}" for shape, count in sorted(self.converted.items()))
        if self.unmatched:
            lines.extend(("", "Unmatched source structures:"))
            lines.extend(f"  {name}: {count}" for name, count in sorted(self.unmatched.items()))
        if self.removed:
            lines.extend(("", "Removed classes:"))
            lines.extend(f"  {name}: {count}" for name, count in sorted(self.removed.items()))
        if self.qol_converted:
            lines.extend(("", "Quality-of-life conversions:"))
            lines.extend(f"  {name}: {count}" for name, count in sorted(self.qol_converted.items()))
        return "\n".join(lines) + "\n"


@dataclass
class CompatibilityReport:
    recognized: Counter
    convertible: Counter
    unsupported: Counter
    unsupported_classes: dict[str, set[str]]


def analyze_compatibility(
    source: Path,
    catalog: MappingCatalog,
    target_tier: str,
) -> CompatibilityReport:
    document = IniDocument.load(source)
    reverse = catalog.reverse_lookup()
    recognized: Counter[str] = Counter()
    convertible: Counter[str] = Counter()
    unsupported: Counter[str] = Counter()
    unsupported_classes: dict[str, set[str]] = {}
    for record in document.records():
        item = record.fields()
        class_name = item.get("JianZhuClassName", "")
        source_match = reverse.get(class_name)
        if not source_match:
            continue
        _, shape = source_match
        recognized[shape] += 1
        target = catalog.target(target_tier, shape)
        if target is None:
            unsupported[shape] += 1
            unsupported_classes.setdefault(shape, set()).add(class_name)
        elif class_name != target["class_name"]:
            convertible[shape] += 1
    return CompatibilityReport(recognized, convertible, unsupported, unsupported_classes)


def convert_file(
    source: Path,
    output: Path,
    catalog: MappingCatalog,
    target_tier: str | None,
    remove_classes: Iterable[str] = (),
    unsupported_policy: str = "keep",
    remove_unsupported_shapes: Iterable[str] = (),
    upgrade_wooden_chests: bool = False,
    statue_level: int | None = None,
    bonfire_level: int | None = None,
    small_chest_target: str | None = None,
    large_chest_target: str | None = None,
    storage_catalog=None,
    source_tiers: set[str] | None = None,
    barrier_target_tier: str | None = None,
    barrier_source_tiers: set[str] | None = None,
    separate_barriers: bool = False,
) -> ConversionReport:
    if upgrade_wooden_chests:
        if large_chest_target not in (None, METAL_CHEST_CLASS):
            raise ConverterError("Conflicting large chest conversion targets.")
        large_chest_target = METAL_CHEST_CLASS
    if small_chest_target is not None or large_chest_target is not None:
        from storage_core import StorageCatalog
        storage_catalog = storage_catalog or StorageCatalog.load()
        # Validate both targets before touching any data.
        for pair, target in (("small", small_chest_target), ("large", large_chest_target)):
            if target is not None and target not in storage_catalog.data["chest_pairs"][pair]:
                raise ConverterError(f"Invalid {pair} chest target.")
    if statue_level is not None and (type(statue_level) is not int or statue_level not in {1, 2, 3, 4, 5}):
        raise ConverterError("Statue target must be a level from 1 to 5.")
    if bonfire_level is not None and (type(bonfire_level) is not int or bonfire_level not in {1, 2, 3, 4, 5}):
        raise ConverterError("Bonfire target must be a level from 1 to 5.")
    if source.resolve() == output.resolve():
        raise ConverterError("Choose a different output filename; the original is never overwritten.")
    document = IniDocument.load(source)
    reverse = catalog.reverse_lookup()
    converted: Counter[str] = Counter()
    unmatched: Counter[str] = Counter()
    qol_converted: Counter[str] = Counter()
    unsupported_classes: dict[str, set[str]] = {}

    if target_tier is not None or barrier_target_tier is not None:
        for record in document.records():
            item = record.fields()
            class_name = item.get("JianZhuClassName", "")
            source_match = reverse.get(class_name)
            if not source_match:
                continue
            source_tier, shape = source_match
            is_barrier = separate_barriers and shape in BARRIER_SHAPES
            selected_target = barrier_target_tier if is_barrier else target_tier
            selected_sources = barrier_source_tiers if is_barrier else source_tiers
            if selected_target is None or (selected_sources is not None and source_tier not in selected_sources):
                continue
            target = catalog.target(selected_target, shape)
            if target is None:
                unmatched[item.get("JianZhuDisplayName", class_name)] += 1
                unsupported_classes.setdefault(shape, set()).add(class_name)
                continue
            if class_name == target["class_name"]:
                continue
            record.set_field("JianZhuClassName", target["class_name"])
            record.set_field("JianZhuIndex", str(target["index"]))
            record.set_field("JianZhuDisplayName", target["display_name"])
            converted[shape] += 1

    for record in document.records():
        item = record.fields()
        change = upgrade_target(item.get("JianZhuClassName", ""), statue_level, bonfire_level)
        if change:
            old, new = change
            record.set_field("JianZhuClassName", new[0])
            record.set_field("JianZhuIndex", new[1])
            # Exact source-default bonfire names follow the new rank. Statue
            # names and custom/blank bonfire names remain player-owned.
            if old in BONFIRES.values() and item.get("JianZhuDisplayName") == old[2]:
                record.set_field("JianZhuDisplayName", new[2])
            qol_converted[f"{old[2]} → {new[2]}"] += 1

    if small_chest_target is not None or large_chest_target is not None:
        for record in document.records():
            item = record.fields()
            change = storage_catalog.chest_change(item.get("JianZhuClassName"), small_chest_target, large_chest_target)
            if change is None:
                continue
            target_class, old_default, new_default = change
            record.set_field("JianZhuClassName", target_class)
            # Per the user's current policy, chest indices remain per-record.
            # Do not introduce an index migration while adding the editor.
            if item.get("JianZhuDisplayName") == old_default:
                record.set_field("JianZhuDisplayName", new_default)
            qol_converted[f"{old_default} → {new_default}"] += 1

    if unsupported_policy not in {"keep", "remove", "cancel"}:
        raise ConverterError(f"Unknown unsupported-piece policy: {unsupported_policy}")
    if unsupported_policy == "cancel" and unmatched:
        raise ConverterError(
            f"Conversion cancelled because {sum(unmatched.values())} recognized structures "
            "have no verified target-tier equivalent."
        )

    classes_to_remove = set(remove_classes)
    if unsupported_policy == "remove":
        for classes in unsupported_classes.values():
            classes_to_remove.update(classes)
    else:
        for shape in remove_unsupported_shapes:
            classes_to_remove.update(unsupported_classes.get(shape, set()))

    removed_unsupported_names: Counter[str] = Counter()
    if classes_to_remove:
        for record in document.records():
            item = record.fields()
            if item.get("JianZhuClassName", "") in classes_to_remove:
                removed_unsupported_names[item.get("JianZhuDisplayName", item.get("JianZhuClassName", ""))] += 1
    removed = document.remove_classes(classes_to_remove)
    for name, count in removed_unsupported_names.items():
        if name in unmatched:
            unmatched[name] -= count
            if unmatched[name] <= 0:
                del unmatched[name]
    document.rebuild_overview()
    totals = document.validate()
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    document.save(temporary)

    # Reload from bytes and validate once more so encoding/rendering issues are caught.
    try:
        verified = IniDocument.load(temporary)
        verified_totals = verified.validate()
        if verified_totals != totals:
            raise ConverterError("Post-save validation totals changed unexpectedly.")
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()
    return ConversionReport(
        source,
        output,
        " / ".join(x for x in (target_tier, barrier_target_tier and f"barriers→{barrier_target_tier}") if x) or "Unchanged",
        converted,
        unmatched,
        removed,
        qol_converted,
        totals,
    )
