"""Experimental repair for legacy blueprints recorded at an obsolete root scale."""
from pathlib import Path
from collections import Counter
from statistics import median
from converter_core import ConverterError, IniDocument


TARGET_SCALE = (1.05, 1.05, 1.05)


def _vector(text: str):
    values = tuple(float(x) for x in text.split(","))
    if len(values) != 3: raise ConverterError("Expected a three-axis transform.")
    return values


def inspect_scale(path: Path):
    doc = IniDocument.load(path)
    root = next(s for s in doc.sections if s.name == "JiZhunDian")
    old = _vector(root.fields()["JiZhunDianScale"])
    factors = tuple(old[i] / TARGET_SCALE[i] for i in range(3))
    return old, TARGET_SCALE, factors, len(doc.records())


def analyze_scale(path: Path) -> str:
    doc = IniDocument.load(path); doc.validate()
    root = next(s for s in doc.sections if s.name == "JiZhunDian")
    old = _vector(root.fields()["JiZhunDianScale"])
    factors = tuple(old[i] / TARGET_SCALE[i] for i in range(3))
    effective, nonuniform, unusual = [], [], []
    for record in doc.records():
        scale = _vector(record.fields().get("RelativeScale", "1,1,1"))
        value = tuple(old[i] * scale[i] for i in range(3)); effective.append(value)
        if max(scale) - min(scale) > 1e-4: nonuniform.append(record.name)
        if any(v < .95 or v > 1.05 for v in value): unusual.append(record.name)
    common = Counter(tuple(round(v, 4) for v in item) for item in effective).most_common(6)
    med = tuple(median(item[i] for item in effective) for i in range(3)) if effective else (0, 0, 0)
    normal = sum(all(.98 <= v <= 1.02 for v in item) for item in effective)
    legacy = any(abs(old[i] - TARGET_SCALE[i]) > 1e-5 for i in range(3)) and bool(effective) and normal / len(effective) >= .8
    lines = [f"Relation-size analysis — {Path(path).name}", f"Records: {len(effective)}",
             f"Root scale: {tuple(round(v, 6) for v in old)}", f"Repair target: {TARGET_SCALE}",
             f"Axis preservation factors: {tuple(round(v, 6) for v in factors)}",
             f"Median effective scale: {tuple(round(v, 6) for v in med)}",
             f"Effective scale near 1.0: {normal}/{len(effective)}" if effective else "Effective scale near 1.0: n/a",
             f"Assessment: {'resembles a legacy root-scale blueprint' if legacy else 'no strong legacy root-scale signature detected'}", "",
             "Most common effective scales:"]
    lines.extend(f"  {scale}: {count}" for scale, count in common)
    lines += ["", f"Nonuniform per-object scales: {len(nonuniform)}", f"Effective scales outside 0.95–1.05: {len(unusual)}"]
    if unusual: lines.append("  Sections: " + ", ".join(unusual[:30]) + (" …" if len(unusual) > 30 else ""))
    lines.append("\nAnalysis is read-only. Unusual records may be intentional and are preserved by the repair.")
    return "\n".join(lines)


def repair_scale(source: Path, output: Path):
    if Path(source).resolve() == Path(output).resolve():
        raise ConverterError("The experimental repair must be saved as a new INI.")
    doc = IniDocument.load(source); doc.validate()
    root = next(s for s in doc.sections if s.name == "JiZhunDian")
    old = _vector(root.fields()["JiZhunDianScale"])
    factors = tuple(old[i] / TARGET_SCALE[i] for i in range(3))
    root.set_field("JiZhunDianScale", ",".join(f"{x:.6f}" for x in TARGET_SCALE))
    for record in doc.records():
        for field in ("RelativeLocation", "RelativeScale"):
            values = _vector(record.fields()[field])
            record.set_field(field, ",".join(f"{values[i] * factors[i]:.6f}" for i in range(3)))
    doc.save(Path(output)); IniDocument.load(Path(output)).validate()
    return len(doc.records()), old, factors
