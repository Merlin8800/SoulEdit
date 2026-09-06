"""Exact non-tier object identities from Babylon, GodStatues and Bonfires exports."""

IGNORED_OBJECTS = {
    # User-identified variant; possible addon association remains unconfirmed.
    "BP_JianZhu_ShiBei101": "Mysterious Stone Table (ShiBei101 variant)",
    "BP_JianZhu_PaTi_2": "Wooden Ladder",
    "BP_JianZhu_FengChe_1": "Windmill",
    "BP_JianZhu_Armory": "Weapon/Gear Rack",
    "BP_JianZhu_Lighting_BiGuaYouDeng": "Wall Oil Lamp",
    "BP_JianZhu_Lighting_LiShiYouDeng": "Standing Oil Lamp",
    "BP_JianZhu_Lighting_LiShiHuoPen": "Standing Firebowl",
    "BP_JianZhu_GaoShiPai_S": "Small Inscription Plate",
    "BP_JianZhu_GaoShiPai_M": "Medium Inscription Plate",
    "BP_JianZhu_GaoShiPai_L": "Large Inscription Plate",
    "BP_JianZhu_MaoCe_Base": "Outhouse",
    "BP_JianZhu_CanZhuo_Festival": "Holiday Table",
    "BP_JianZhu_CanZhuo_Festival_Spring": "Holiday Table - Spring",
    "BP_JianZhu_Lighting_XuanGuaHuoPen": "Hanging Firebowl",
    "BP_JianZhu_DiaoXiang_ShouWei_3": "Dungeon Guard Statue",
    "BP_JianZhu_Lighting_FirePlace_3": "Blackstone Fireplace",
    "BP_JianZhu_ShuangRenChuang_2": "Luxurious Double Bed",
}

# Tuple order: class, index, original default display label.
STATUES = {
    1: ("BP_JianZhu_BiNanSuo", "248", "Statue of God"),
    2: ("BP_JianZhu_BiNanSuo_Lv2", "640", "Statue of God (Lv. 2)"),
    3: ("BP_JianZhu_BiNanSuo_Lv3", "641", "Statue of God (Lv. 3)"),
    4: ("BP_JianZhu_BiNanSuo_Lv4", "642", "Statue of God (Lv. 4)"),
    5: ("BP_JianZhu_BiNanSuo_Lv5", "643", "Statue of God (Lv. 5)"),
}
BONFIRES = {
    1: ("BP_GongZuoTai_YingHuo", "37", "Bonfire"),
    2: ("BP_GongZuoTai_YingHuo_2", "287", "Bronze Pit Bonfire"),
    3: ("BP_GongZuoTai_YingHuo_3", "288", "Iron Pit Bonfire"),
    4: ("BP_GongZuoTai_YingHuo_4", "289", "Steel Pit Bonfire"),
    5: ("BP_GongZuoTai_YingHuo_5", "290", "Fine Steel Pit Bonfire"),
}
QOL_OBJECTS = {item[0]: item[2] for family in (STATUES, BONFIRES) for item in family.values()}


def upgrade_target(class_name, statue_level=None, bonfire_level=None):
    """Return a rank change in either direction; matching ranks are a no-op."""
    for family, target_level in ((STATUES, statue_level), (BONFIRES, bonfire_level)):
        if target_level is not None:
            for level, item in family.items():
                if item[0] == class_name and level != target_level:
                    return item, family[target_level]
    return None
