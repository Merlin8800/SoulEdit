from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from converter_core import MappingCatalog  # noqa: E402


catalog = MappingCatalog(
    {
        "format_version": 1,
        "tier_order": [
            "Thatch", "Wood", "Stone", "Carvestone", "Blackstone", "Nightstone", "Sandstone"
        ],
        "tiers": {},
    }
)
workspace = ROOT.parent
references = {
    "Thatch": "AllThatchStructures.ini",
    "Wood": "AllWoodenStructures(1).ini",
    "Stone": "AllStoneStructures.ini",
    "Blackstone": "AllBlackstoneStructures.ini",
    "Nightstone": "AllNightstoneStructures.ini",
    "Carvestone": "AllCarveStone.ini",
    "Sandstone": "AllSandStone.ini",
}
for tier, filename in references.items():
    catalog.import_reference(workspace / "upload" / filename, tier)

# The complete Nightstone test export omitted its fence, but Overlook contains
# hundreds of verified instances of BP_JianZhu_LanGan_4_1 (index 508).
catalog.import_reference(workspace / "upload" / "Base-Overlook.ini", "Nightstone")


def alias(tier: str, source_shape: str, target_shape: str) -> None:
    """Make an alternate source piece convert as a common target shape."""
    catalog.data["tiers"][tier][source_shape]["convert_as"] = target_shape


# Carvestone uses several localized/alternate names for ordinary upgrade paths.
# Its displayed "Barrier Beacon" is actually the flat barrier family.
catalog.data["tiers"]["Carvestone"]["barrier"] = catalog.data["tiers"]["Carvestone"].pop(
    "barrier pillar"
)
for source_shape, target_shape in {
    "single door frame": "door frame",
    "right sloping brick wall": "right sloping wall",
    "left sloping brick wall": "left sloping wall",
    "inverted right sloping brick wall": "inverted right sloping wall",
    "inverted left sloping brick wall": "inverted left sloping wall",
    "pitched brick roof": "pitched roof",
    "stair corner": "stair angle",
    "half height stair corner": "half height stair angle",
    "city wall": "barrier pillar",
}.items():
    catalog.data["tiers"]["Carvestone"][target_shape] = catalog.data["tiers"]["Carvestone"].pop(
        source_shape
    )
for source_shape, target_shape in {
    "lattice wall": "wall",
    "single door frame wall": "door frame",
    "double door frame wall": "double door frame",
    "inverted half height right sloping wall": "half height inverted right sloping wall",
    "inverted half height left sloping wall": "half height inverted left sloping wall",
    "decoration roof": "roof",
    "half height decoration roof": "half height roof",
}.items():
    alias("Carvestone", source_shape, target_shape)

# Sandstone alternates collapse to the ordinary equivalent when leaving the set.
# Its large doors and four standalone decorative roof families deliberately keep
# unique keys, making them unsupported (and therefore kept by default) elsewhere.
for source_shape, target_shape in {
    "decoration valve trap": "valve trap",
    "decoration flooring": "flooring",
    "triangular decoration flooring": "triangular flooring",
    "brick wall": "wall",
    "decoration wall": "wall",
    "striped half wall": "half wall",
    "single door frame wall": "door frame",
    "double door frame wall": "double door frame",
    "right sloping brick wall": "right sloping wall",
    "right sloping decoration wall": "right sloping wall",
    "left sloping brick wall": "left sloping wall",
    "left sloping decoration wall": "left sloping wall",
    "inverted right sloping brick wall": "inverted right sloping wall",
    "inverted right sloping decoration wall": "inverted right sloping wall",
    "inverted left sloping brick wall": "inverted left sloping wall",
    "inverted left sloping decoration wall": "inverted left sloping wall",
    "half height right sloping striped wall": "half height right sloping wall",
    "half height left sloping striped wall": "half height left sloping wall",
    "inverted half height right sloping wall": "half height inverted right sloping wall",
    "inverted half height right sloping striped wall": "half height inverted right sloping wall",
    "inverted half height left sloping wall": "half height inverted left sloping wall",
    "inverted half height left sloping striped wall": "half height inverted left sloping wall",
    "pillar bottom": "pillar",
    "pillar middle": "pillar",
    "pillar top": "pillar",
    "heavy sandstone pillar bottom": "pillar",
    "heavy sandstone pillar middle": "pillar",
    "heavy sandstone pillar top": "pillar",
    "pitched brick roof": "pitched roof",
    "pitched decoration roof": "pitched roof",
    "inverted half height gable roof": "half height inverted gable roof",
}.items():
    alias("Sandstone", source_shape, target_shape)

for source_shape, target_shape in {
    "stair corner": "stair angle",
    "half height stair corner": "half height stair angle",
}.items():
    catalog.data["tiers"]["Sandstone"][target_shape] = catalog.data["tiers"]["Sandstone"].pop(
        source_shape
    )

# Two Sandstone guardrail designs currently share the same localized name.
catalog.data["tiers"]["Sandstone"]["alternate stair guardrail"] = {
    "class_name": "BP_JianZhu_LouTiLanGan_2_Sand",
    "index": "870",
    "display_name": "Sandstone Stair Guardrail",
    "convert_as": "stair guardrail",
}
catalog.data["tiers"]["Sandstone"]["alternate half height stair guardrail"] = {
    "class_name": "BP_JianZhu_LouTiLanGan26_2_Sand",
    "index": "868",
    "display_name": "Sandstone Half-Height Stair Guardrail",
    "convert_as": "half height stair guardrail",
}

# The test-branch display strings incorrectly call StairU pieces "revolving".
# Their blueprint family and contiguous game indices distinguish turning stairs.
turning_stairs = {
    "Stone": {
        "left turning stairs": ("BP_JianZhu_StairU_L_3", "679", "Stone Left-revolving Stairs"),
        "right turning stairs": ("BP_JianZhu_StairU_R_3", "683", "Stone Right-revolving Stairs"),
    },
    "Blackstone": {
        "left turning stairs": ("BP_JianZhu_StairU_L_4", "680", "Blackstone Left-revolving Stairs"),
        "right turning stairs": ("BP_JianZhu_StairU_R_4", "684", "Blackstone Right-revolving Stairs"),
    },
    "Nightstone": {
        "left turning stairs": ("BP_JianZhu_StairU_L_4_1", "681", "Nightstone Left-revolving Stairs"),
        "right turning stairs": ("BP_JianZhu_StairU_R_4_1", "685", "Nightstone Right-revolving Stairs"),
    },
    "Sandstone": {
        "left turning stairs": ("BP_JianZhu_StairU_L_Sand", "888", "Sandstone Left-Turning Stairs"),
        "right turning stairs": ("BP_JianZhu_StairU_R_Sand", "889", "Sandstone Right-Turning Stairs"),
    },
}
for tier, shapes in turning_stairs.items():
    for shape, (class_name, index, display_name) in shapes.items():
        catalog.data["tiers"][tier][shape] = {
            "class_name": class_name,
            "index": index,
            "display_name": display_name,
        }

# Carvestone's turning stairs are directly present in its complete export.
catalog.data["tiers"]["Carvestone"]["left turning stairs"] = catalog.data["tiers"]["Carvestone"].pop(
    "left turning stairs", catalog.data["tiers"]["Carvestone"].pop("left turning stair", None)
) or {
    "class_name": "BP_JianZhu_StairU_L_Aztec", "index": "1088", "display_name": "Carvestone Left-turning Stairs"
}
catalog.data["tiers"]["Carvestone"]["right turning stairs"] = catalog.data["tiers"]["Carvestone"].pop(
    "right turning stairs", catalog.data["tiers"]["Carvestone"].pop("right turning stair", None)
) or {
    "class_name": "BP_JianZhu_StairU_R_Aztec", "index": "1089", "display_name": "Carvestone Right-turning Stairs"
}

(ROOT / "mapping_catalog.json").write_text(
    json.dumps(catalog.data, indent=2, sort_keys=True), encoding="utf-8"
)
print(
    "tiers="
    + ", ".join(
        f"{tier}:{len(mappings)}"
        for tier, mappings in sorted(catalog.data["tiers"].items())
    )
)
