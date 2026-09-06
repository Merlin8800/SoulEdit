"""Build the shared viewer icon registry from SoulEdit's canonical item assets.

English names are used only during this build step. Runtime lookup is always by
the serialized BP class, so player-renamed structures keep the correct icon.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MASTER_SOURCE = ROOT / "free-view" / "master-furnishings.js"
ITEM_ASSETS = ROOT / "item_assets.json"
JSON_OUTPUT = ROOT / "viewer_asset_registry.json"
JS_OUTPUT = ROOT / "viewer_asset_registry.js"

ALIASES = {
    "BP_Storage_SaveBox_1": "Stash Bag",
    "BP_Storage_SaveBox_2": "Stash Box",
    "BP_JianZhu_XunLuoDian": "Patrol Route Checkpoint",
    "BP_SiYangJuan_YangTuo": "Alpaca Pen",
    "BP_FengChe_Conveyor_Box": "Power Ropeway",
    "BP_FengChe_Conveyor_High": "Power Ropeway - Support",
    "BP_FengChe_Conveyor_Supply": "Power Ropeway",
    "BP_JianZhu_ConveyorPillar_1": "Power Ropeway - Pillar",
    "BP_JianZhu_ConveyorPillar_2": "Power Ropeway - Pillar",
    "BP_JianZhu_ConveyorPillar_3": "Power Ropeway - Pillar",
    "BP_ZhongZhi_GengDi_Mini": "Farmland",
    "BP_JianZhu_ZhuangShi_Carpet_1_Tri": "Beast Hide Rug",
    "BP_JianZhu_ZhuangShi_Carpet_2_Tri": "Textile Rug",
    "BP_JianZhu_GaoShiPai_S": "Inscription Plate",
    "BP_JianZhu_GaoShiPai_M": "Inscription Plate",
    "BP_JianZhu_GaoShiPai_L": "Inscription Plate",
    "BP_JianZhu_JianTa": "Archer Tower",
    "BP_JianZhu_PortionFood_Turkey": "Decorative Food - Roasted Turkey",
    "BP_JianZhu_PortionFood_Drink_Spring": "Decorative Food - Spring",
    "BP_JianZhu_PortionFood_Spring_1": "Decorative Food - Spring",
    "BP_JianZhu_PortionFood_Spring_2": "Decorative Food - Spring",
    "BP_JianZhu_PortionFood_Spring_3": "Decorative Food - Spring",
    "BP_JianZhu_PortionFood_Spring_4": "Decorative Food - Spring",
    "BP_JianZhu_PortionFood_Spring_5": "Decorative Food - Spring",
    "BP_JianZhu_PortionFood_Spring_6": "Decorative Food - Spring",
    "BP_JianZhu_BiaoBen_MMX": "Titan Mammoth Specimen",
    "BP_JianZhu_BiaoBen_MMX_R": "Titan Mammoth Specimen",
    "BP_JianZhu_BiaoBen_MMX_2": "Berserk Mammoth Specimen",
    "BP_JianZhu_BiaoBen_MMX_2_R": "Berserk Mammoth Specimen",
    "BP_JianZhu_BiaoBen_MMX_3": "Mammoth of Doom Specimen",
    "BP_JianZhu_BiaoBen_MMX_3_R": "Mammoth of Doom Specimen",
    "BP_GangWay_Ship_02_Dock_onGround": "Falcon-class Airship Ground Mooring System",
    "BP_GangWay_Ship_03_Dock_onGround": "Wooden Boat Ground Mooring System (S)",
    "BP_GangWay_Ship_01_Dock_onGround": "Shark-class Airship Ground Docking System",
}

# Exact BP-to-asset assignments take precedence over English-name matching.
# Some game assets share or omit localized display names, so these must not be
# inferred from a player-editable JianZhuDisplayName at runtime.
EXACT_ASSETS = {
    "BP_GongZuoTai_GouHuo_YeWai": ("item-icons/Buildings/004/DaoJu_GongZuoTai_GouHuo.webp", "Campfire"),
    "BP_JianZhu_HouZiChuWuWo": ("item-icons/Buildings/214/DaoJu_GongZuoTai_HouZiChuWuWo.webp", "Monkey Storage Nest"),
    "BP_Storage_SaveBox_1": ("item-icons/Buildings/274/DaoJu_JianZhu_SaveBox_1.webp", "Stash Bag"),
    "BP_Storage_SaveBox_2": ("item-icons/Buildings/275/DaoJu_JianZhu_SaveBox_2.webp", "Stash Box"),
    "BP_JianZhu_XunLuoDian": ("item-icons/Buildings/167/DaoJu_XunLuoDian.webp", "Patrol Route Checkpoint"),
    "BP_SiYangJuan_Ma": ("item-icons/Buildings/086/DaoJu_JianZhu_ZhuJuan.webp", "Stable"),
    "BP_SiYangJuan_YangTuo": ("item-icons/Buildings/156/DaoJu_JianZhu_ZhuJuan.webp", "Alpaca Pen"),
    "BP_JianZhu_ZhuangShi_Flowers_1": ("item-icons/Buildings/490/DaoJu_JianZhu_ZhuangShi_Flowers_1.webp", "Decorative Greenery - Flowers"),
    "BP_JianZhu_ZhuangShi_Flowers_2": ("item-icons/Buildings/490/DaoJu_JianZhu_ZhuangShi_Flowers_1.webp", "Decorative Greenery - Flowers"),
    "BP_JianZhu_KuaFu_ZhanChangList": ("item-icons/Buildings/252/DaoJu_JianZhu_KuaFuZhanChang.webp", "Cross-Server Battle Portal"),
    "BP_JianZhu_JianTa_Stone": ("item-icons/Buildings/324/DaoJu_JianTa3.webp", "Stone Arrow Tower"),
    "BP_JianZhu_Summon_TribeBoss": ("item-icons/Buildings/290/DaoJu_JianZhu_ShiZhi_LiZhu.webp", "Tribe Leader Duel Platform"),
    "BP_JianZhu_Summon_RobberBoss": ("item-icons/Buildings/291/DaoJu_JianZhu_JuShi_LiZhu.webp", "Plunderer Leader Duel Platform"),
}


def normalized(value: str) -> str:
    value = value.lower().replace("’", "'")
    value = re.sub(r"^lv\.\s*\d+\s*", "", value)
    return re.sub(r"[^a-z0-9]+", "", value)


def load_master() -> dict:
    source = MASTER_SOURCE.read_text(encoding="utf-8")
    match = re.search(r"const MASTER_FURNISHINGS=(\{.*?\});\n", source)
    if not match:
        raise RuntimeError("Could not read MASTER_FURNISHINGS")
    return json.loads(match.group(1))


def main() -> None:
    master = load_master()
    item_data = json.loads(ITEM_ASSETS.read_text(encoding="utf-8"))
    by_name: dict[str, list[dict]] = {}
    for record in item_data["records"]:
        by_name.setdefault(normalized(record["name"]), []).append(record)

    registry = {}
    unresolved = []
    for bp_class, entry in master.items():
        if bp_class in EXACT_ASSETS:
            icon, asset_name = EXACT_ASSETS[bp_class]
            registry[bp_class] = {
                "icon": "../" + icon,
                "canonical_name": entry["label"],
                "asset_name": asset_name,
            }
            continue
        candidates = [ALIASES.get(bp_class), entry.get("label"), entry.get("icon"), entry.get("group")]
        matches = next((by_name.get(normalized(name)) for name in candidates if name and by_name.get(normalized(name))), None)
        if not matches:
            unresolved.append(bp_class)
            continue
        chosen = sorted(matches, key=lambda row: (row["category"] != "Buildings", row["position"]))[0]
        registry[bp_class] = {
            "icon": "../" + chosen["icon"].replace("\\", "/"),
            "canonical_name": entry["label"],
            "asset_name": chosen["name"],
        }


    # Operational viewer objects are not all furnishings, but use the same
    # BP-keyed runtime registry.
    for bp_class, (icon, asset_name) in EXACT_ASSETS.items():
        registry.setdefault(bp_class, {
            "icon": "../" + icon,
            "canonical_name": asset_name,
            "asset_name": asset_name,
        })

    names = {}
    for record in item_data["records"]:
        key = record["name"].casefold()
        current = names.get(key)
        if current is None or (record["category"] == "Buildings" and current["category"] != "Buildings"):
            names[key] = {"icon": "../" + record["icon"].replace("\\", "/"), "category": record["category"]}

    payload = {
        "schema_version": 1,
        "runtime_key": "JianZhuClassName",
        "source_game_version": item_data.get("game_version"),
        "resolved_count": len(registry),
        "unresolved_count": len(unresolved),
        "by_bp_class": registry,
        "by_canonical_name": names,
        "unresolved_bp_classes": unresolved,
    }
    JSON_OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    JS_OUTPUT.write_text(
        "'use strict';\nconst VIEWER_ASSET_REGISTRY=" + json.dumps(registry, ensure_ascii=False, separators=(",", ":")) + ";\n"
        "const VIEWER_ASSET_NAMES=" + json.dumps(names, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"Resolved {len(registry)} of {len(master)} BP classes; {len(unresolved)} remain on custom/catalog markers.")


if __name__ == "__main__":
    main()
