"""Mechanical import of the user's ordered item lists; never deduplicate names."""
import argparse
import json
import re
from pathlib import Path


def build(source: Path, destination: Path):
    text = source.read_text(encoding="utf-8-sig")
    categories = {}
    for block in text.split("---"):
        match = re.search(
            r'^JianZhuFilterType=(\d+)\s*\n"([^"]+)"\s*\n'
            r'Range (\d+)-(\d+)\((\d+) Total\)[^\n]*\n(.*)', block, re.M | re.S)
        if not match:
            continue
        number, name, lo, hi, total, body = match.groups()
        items = [line.strip() for line in body.splitlines() if line.strip()]
        if int(lo) != 0 or len(items) != int(total) or int(hi) + 1 != len(items):
            raise ValueError(f"Invalid count for category {number}")
        categories[number] = {"name": name, "selectable": True,
                              "items": {str(i): value for i, value in enumerate(items)}}
    if len(categories) != 14 or sum(len(c["items"]) for c in categories.values()) != 2238:
        raise ValueError("Incomplete initial reference lists")
    categories["8"] = {"name": "Unused", "selectable": False, "items": {}}
    categories["15"] = {"name": "Unsorted", "selectable": True, "items": {}}
    storage = {}
    for cl, name in re.findall(r'^(BP_\w+) = (.+)$', text, re.M):
        fixed = 10 if cl == "BP_GongZuoTai_BingJiao" else 13 if cl.startswith("BP_JianZhu_CanZhuo_") else None
        storage[cl] = {"default_name": name.strip(), "fixed_filter": fixed}
    if len(storage) != 11:
        raise ValueError("Expected eleven editable storage classes")
    data = {"format_version": 1, "name_limit": 60,
            "notes": "Item keys are category-local positions, NOT global item IDs. Never deduplicate labels or renumber unchanged keys.",
            "categories": dict(sorted(categories.items(), key=lambda p: int(p[0]))),
            "storage_classes": storage,
            "chest_pairs": {
                "small": ["BP_GongZuoTai_MaoCaoKuang", "BP_GongZuoTai_XiaoMuXiang"],
                "large": ["BP_GongZuoTai_DaMuXiang", "BP_GongZuoTai_JinShuXiang"]}}
    # This tool reconstructs the *historical* 2,238-entry baseline only.
    # Prevent accidental replacement of modern 1.1.0 catalogs during future audits.
    if destination.is_file():
        existing = json.loads(destination.read_text(encoding="utf-8-sig"))
        count = sum(len(v["items"]) for v in existing.get("categories", {}).values())
        if count > 2238:
            raise ValueError(
                f"Refusing to replace {count}-entry modern catalog with the "
                "2,238-entry historical source. Use a separate output path."
            )
    destination.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instructions", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.instructions, args.output)
