"""BP-class driven spatial analysis for SoulEdit blueprint INIs."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import dist
from pathlib import Path
import json
import re

from converter_core import IniDocument


COMFORT_LEVELS = ((9000, 10), (7000, 9), (5500, 8), (4200, 7), (3000, 6),
                  (2000, 5), (1200, 4), (600, 3), (300, 2), (1, 1))
BONFIRE_RADIUS = 50.0
WORLD_PREFIXES = ("BP_BaoXiang_", "BP_SiWangBaoGuo", "BP_DiuQiBaoGuo",
                  "BP_RuinsBox_", "BP_TribeBox_", "BP_Treasure_", "BP_NoteBox_",
                  "BP_ShuJuKu_", "BP_ZhongZhi_ZuoWu_", "BP_Plant_Crop_",
                  "BP_AreaChuanSongMen", "BP_RegionalPortal_", "BP_Portal_DungeonEgypt_",
                  "BP_JianZhu_DiXiaCheng_", "BP_Building_Tablet_", "BP_Building_HolyTablet_",
                  "BP_JianZhu_KuangMai_", "BP_JianZhu_YiJiMianJuXiuFu_",
                  "BP_JianZhuJingJiChang_", "BP_JianZhu_Summon_")
WORLD_EXACT = {"BP_JianZhu_KuaFu", "BP_JianZhu_KuaDiTu", "BP_BuLuo_JiTan_Base",
               "BP_BuLuo_JiTan_DLC", "BP_JianZhu_ShiBei002", "BP_GongZuoTai_GouHuo_YeWai"}
ROPEWAY_BPS = {"BP_FengChe_Conveyor_Supply", "BP_FengChe_Conveyor",
               "BP_FengChe_Conveyor_Box", "BP_JianZhu_ConveyorPillar_1",
               "BP_JianZhu_ConveyorPillar_2", "BP_JianZhu_ConveyorPillar_3",
               "BP_FengChe_Conveyor_High", "BP_Conveyor_DaMuXiang",
               "BP_JianZhu_DongLiKuangChang"}


@dataclass(frozen=True)
class ObjectRecord:
    section: str
    bp: str
    name: str
    point: tuple[float, float, float]


@dataclass(frozen=True)
class Grade:
    name: str
    fraction: float
    detail: str


def _point(value: str) -> tuple[float, float, float]:
    values = [float(item) / 100.0 for item in value.split(",")]
    if len(values) != 3:
        raise ValueError("RelativeLocation must contain three coordinates")
    return values[0], values[1], values[2]


def load_master(path: Path) -> dict[str, dict]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"const MASTER_FURNISHINGS=(\{.*\});\s*$", text, re.S)
    if not match:
        raise ValueError("Could not read master furnishing catalog")
    return json.loads(match.group(1))


def read_objects(path: Path) -> list[ObjectRecord]:
    result = []
    for section in IniDocument.load(path).records():
        fields = section.fields()
        try:
            point = _point(fields.get("RelativeLocation", "0,0,0"))
        except (TypeError, ValueError):
            point = (0.0, 0.0, 0.0)
        result.append(ObjectRecord(section.name, fields.get("JianZhuClassName", ""),
                                   fields.get("JianZhuDisplayName", ""), point))
    return result


def _within(a, b, radius):
    return dist(a, b) <= radius + 1e-9


def _grade_percent(fraction: float, good_limit: float = .90) -> Grade:
    if fraction >= 1:
        return Grade("Excellent", 1.0, "complete")
    if fraction >= good_limit:
        return Grade("Good", 2 / 3, f"{fraction:.1%} covered")
    return Grade("Poor", 1 / 3, f"{fraction:.1%} covered")


def _count_grade(count: int, poor_max: int, good_max: int) -> Grade:
    if count == 0:
        return Grade("None", 0, "none detected")
    if count <= poor_max:
        return Grade("Poor", 1 / 3, f"{count} detected")
    if count <= good_max:
        return Grade("Good", 2 / 3, f"{count} detected")
    return Grade("Excellent", 1, f"{count} detected")


class SpatialReport:
    WEIGHTS = {"Bonfire Protection": 50, "Animal Coverage": 10,
               "Agricultural Production": 10, "Active Defense": 5,
               "Passive Defenses": 5, "Reactive Defenses": 5}

    def __init__(self, path: Path, master: dict[str, dict], known_bps: set[str]):
        self.path = Path(path)
        self.master = master
        self.known_bps = known_bps
        self.objects = read_objects(path)
        self.by_label = [(o, master.get(o.bp, {})) for o in self.objects]
        self.grades: dict[str, Grade | None] = {}
        self.bonfire_details: list[str] = []
        self.bonfire_missed: list[ObjectRecord] = []
        self.comfort_hotspots: list[tuple[ObjectRecord, int, int]] = []
        self.bonuses: list[str] = []
        self._calculate()

    def apply_bonfire_coverage(self, result: dict) -> None:
        """Apply the viewer's measured 70% geometry/cylinder-union result."""
        applicable = int(result.get("applicable", 0)); covered = int(result.get("covered", 0))
        excluded = int(result.get("excluded", 0)); missed_ids = {str(x) for x in result.get("missed", [])}
        self.bonfire_missed = [o for o in self.objects if o.section in missed_ids]
        self.bonfire_details.clear()
        if not applicable:
            self.grades["Bonfire Protection"] = None
            return
        fraction = covered / applicable
        self.grades["Bonfire Protection"] = _grade_percent(fraction)
        self.bonfire_details.append(
            f"Combined cylinder union at {float(result.get('radius', BONFIRE_RADIUS)):g}m; "
            f"70% geometry threshold: {covered}/{applicable} applicable objects ({fraction:.1%}); "
            f"{excluded} excluded, {len(missed_ids)} missed"
        )

    def _objects_named(self, *names):
        wanted = set(names)
        return [o for o, meta in self.by_label if meta.get("label") in wanted]

    def _calculate(self):
        fires = [o for o, meta in self.by_label if "Bonfire" in meta.get("label", "")
                 or meta.get("label") == "Rainproof Campfire"]
        excluded = [o for o in self.objects if o.bp not in self.known_bps or
                    o.bp.startswith(WORLD_PREFIXES) or o.bp in WORLD_EXACT or o.bp in ROPEWAY_BPS]
        applicable = [o for o in self.objects if o not in excluded]
        covered = {o.section for o in applicable if any(_within(o.point, f.point, BONFIRE_RADIUS) for f in fires)}
        self.bonfire_missed = [o for o in applicable if o.section not in covered]
        if not applicable:
            self.grades["Bonfire Protection"] = None
        else:
            frac = len(covered) / len(applicable)
            self.grades["Bonfire Protection"] = _grade_percent(frac)
            self.bonfire_details.append(
                f"Combined union of {len(fires)} bonfire range(s): "
                f"{len(covered)}/{len(applicable)} applicable objects ({frac:.1%}); "
                f"{len(excluded)} excluded, {len(self.bonfire_missed)} missed"
            )

        breeders = self._objects_named("Breeding Farm")
        animal_names = {meta.get("label") for _, meta in self.by_label if any(word in meta.get("label", "")
                        for word in ("Pen", "Coop", "Pool", "Aviary", "Enclosure", "Stable", "Trough", "Parrot Rack"))}
        animals = [o for o, meta in self.by_label if meta.get("label") in animal_names]
        if not breeders and not animals:
            self.grades["Animal Coverage"] = None
        else:
            hit = sum(any(_within(a.point, b.point, 60) for b in breeders) for a in animals)
            missed = len(animals) - hit
            self.grades["Animal Coverage"] = Grade("Excellent", 1, f"{hit}/{len(animals)} centers covered") if missed == 0 else Grade("Good", 2/3, f"one missed; {hit}/{len(animals)} covered") if missed == 1 else Grade("Poor", 1/3, f"{missed} missed; {hit}/{len(animals)} covered")

        granaries = self._objects_named("Granary")
        farms = [(o, 3.0 if meta.get("label") == "Farmland" else 1.5) for o, meta in self.by_label
                 if meta.get("label") in {"Farmland", "Small Farmland"}]
        if not granaries and not farms:
            self.grades["Agricultural Production"] = None
        else:
            scores = []
            obstruction_count = 0
            for farm, half in farms:
                # All four footprint corners must lie within one granary's maximum range.
                corners = [(farm.point[0] + x, farm.point[1] + y, farm.point[2])
                           for x in (-half, half) for y in (-half, half)]
                range_score = 1.0 if all(any(_within(c, g.point, 60) for g in granaries) for c in corners) else 0.0
                blockers = [o for o in applicable if o.section != farm.section and o.point[2] > farm.point[2] + .1
                            and abs(o.point[0] - farm.point[0]) < half and abs(o.point[1] - farm.point[1]) < half]
                if blockers:
                    range_score *= .75
                    obstruction_count += 1
                scores.append(range_score)
            fraction = sum(scores) / len(scores) if scores else 0
            grade = _grade_percent(fraction, .85)
            detail = f"{fraction:.1%} effective coverage"
            if obstruction_count:
                detail += f"; {obstruction_count} farmland plot(s) have overhead structures"
            self.grades["Agricultural Production"] = Grade(grade.name, grade.fraction, detail)

        labels = [meta.get("label", "") for _, meta in self.by_label]
        active = sum(any(term in label for term in ("Siege Ballista", "Great Ballista", "Crossbow Tower", "Archer Tower", "Arrow Tower"))
                     or o.bp.startswith("BP_JianZhu_JianTa") or o.bp.startswith("BP_JianZhuNuPao")
                     for (o, _), label in zip(self.by_label, labels))
        self.grades["Active Defense"] = _count_grade(active, 3, 7)
        passive = sum(any(term in label for term in ("Groundspike", "Ground Spike", "Peg Board", "Anti-climb Thorns", "Roadblock")) for label in labels)
        self.grades["Passive Defenses"] = _count_grade(passive, 30, 80)
        reactive = sum("trap" in label.casefold() or o.bp.startswith("BP_XianJingShuangMen")
                       for (o, _), label in zip(self.by_label, labels))
        self.grades["Reactive Defenses"] = _count_grade(reactive, 2, 4)

        protected = lambda o: any(_within(o.point, f.point, BONFIRE_RADIUS) for f in fires)
        if any(meta.get("label") == "Parrot Rack" and protected(o) for o, meta in self.by_label):
            self.bonuses.append("Early Warning Parrot Detected")
        if any("Statue of God" in meta.get("label", "") and protected(o) for o, meta in self.by_label):
            self.bonuses.append("God Statue Defense Detected")
        temperature = self._objects_named("Cooling Table", "Air Heater")
        if any(_within(t.point, f.point, 30 + half) for t in temperature for f, half in farms):
            self.bonuses.append("Climate Controllable Crops")
        if any(meta.get("label", "").casefold() in {"training dummy", "training ground"} and protected(o) for o, meta in self.by_label):
            self.bonuses.append("Training Facilities Detected")
        if any(meta.get("label") in {"Weapon/Gear Rack", "Weapon Rack"} and protected(o) for o, meta in self.by_label):
            self.bonuses.append("Tribesmen Refitting Station Detected")
        if any(meta.get("label") == "Exploration Checkpoint" and protected(o) for o, meta in self.by_label):
            self.bonuses.append("Expedition Deployment Detected")
        if any(o.bp == "BP_JianZhu_XunLuoDian" and protected(o) for o, _ in self.by_label):
            self.bonuses.append("Patrol Route Supported")

        comfort = [(o, meta) for o, meta in self.by_label if int(meta.get("value") or 0) > 0]
        candidates = comfort + [(f, self.master.get(f.bp, {})) for f in fires]
        seen = set()
        hotspots = []
        for center, _ in candidates:
            grouped: dict[str, list[int]] = {}
            caps = {}
            for obj, meta in comfort:
                if _within(center.point, obj.point, 30):
                    grouped.setdefault(meta["group"], []).append(int(meta["value"]))
                    caps[meta["group"]] = int(meta.get("stack") or len(grouped[meta["group"]]))
            total = sum(sum(sorted(values, reverse=True)[:caps[group]]) for group, values in grouped.items())
            key = (round(center.point[0], 1), round(center.point[1], 1), round(center.point[2], 1), total)
            if key not in seen:
                seen.add(key)
                level = next((lvl for points, lvl in COMFORT_LEVELS if total >= points), 0)
                hotspots.append((center, total, level))
        self.comfort_hotspots = sorted(hotspots, key=lambda item: item[1], reverse=True)[:4]

    @property
    def comfort_level(self):
        return self.comfort_hotspots[0][2] if self.comfort_hotspots else 0

    def score(self):
        # Comfort levels and bonuses are additive offsets and can recover lost
        # sector points, but never increase the displayed result beyond 100%.
        denominator = sum(weight for name, weight in self.WEIGHTS.items() if self.grades[name] is not None) + 15
        earned = sum(self.WEIGHTS[name] * grade.fraction for name, grade in self.grades.items() if grade is not None)
        earned += self.comfort_level * 1.5
        earned += len(self.bonuses) * 2
        percent = min(100.0, earned / denominator * 100 if denominator else 0)
        rating = "Excellent" if percent >= 67 else "Good" if percent >= 34 else "Poor"
        return earned, denominator, percent, rating

    def as_text(self):
        earned, denominator, percent, rating = self.score()
        lines = [f"Spatial Analysis — {self.path.name}", "", f"Overall: {rating} — {percent:.1f}%", f"Weighted points: {earned:.1f} / {denominator}", ""]
        for name in self.WEIGHTS:
            grade = self.grades[name]
            lines.append(f"{name}: Not applicable" if grade is None else f"{name}: {grade.name} — {grade.detail}")
        lines.extend((f"Comfort Level Potential: Level {self.comfort_level}", "", "Highest comfort groupings:"))
        if self.comfort_hotspots:
            lines.extend(f"  [{obj.section}] Level {level} — {total} points" for obj, total, level in self.comfort_hotspots)
        else:
            lines.append("  None detected")
        if self.bonfire_details:
            lines.extend(("", "Combined bonfire coverage:", *("  " + line for line in self.bonfire_details)))
            if self.bonfire_missed:
                lines.append("  Missed: " + ", ".join(
                    f"[{o.section}] {o.name or o.bp}" for o in self.bonfire_missed[:25]
                ) + (" …" if len(self.bonfire_missed) > 25 else ""))
        if self.bonuses:
            lines.extend(("", "Bonus:", *("  • " + item for item in self.bonuses)))
        return "\n".join(lines)
