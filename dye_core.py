"""Safe, byte-preserving dye edits for SoulEdit structural records."""
from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import re

from converter_core import ConverterError, IniDocument

DYE_FIELDS = ("bJianZhuColorChanged", "JianZhuColorTypeID")


def export_dyes(source: Path, output: Path, pending: dict[str, int | None],
                dyeable_bps: set[str], overwrite: bool = False) -> int:
    source, output = Path(source).resolve(), Path(output).resolve()
    if output == source:
        raise ConverterError("Choose a new output file; the source INI is never overwritten.")
    if output.exists() and not overwrite:
        raise ConverterError("The output already exists. Confirm replacement first.")
    original = source.read_bytes()
    document = IniDocument.load(source)
    patches: dict[tuple[str, str], str] = {}
    changed = 0
    records = {record.name: record for record in document.records()}
    for section, dye_id in pending.items():
        record = records.get(str(section))
        if record is None:
            raise ConverterError(f"Dye edit refers to missing section [{section}].")
        fields = record.fields()
        if fields.get("JianZhuClassName") not in dyeable_bps:
            raise ConverterError(f"Section [{section}] is not an approved dyeable structure.")
        if dye_id is not None and (type(dye_id) is not int or dye_id not in {0,1,2,3,4,5,6,7,8,9,10,12}):
            raise ConverterError(f"Section [{section}] has an unsupported dye ID.")
        values = ("False", "-1") if dye_id is None else ("True", str(dye_id))
        if any(fields.get(field) != value for field, value in zip(DYE_FIELDS, values)):
            changed += 1
        for field, value in zip(DYE_FIELDS, values):
            if sum(line.startswith(field + "=") for line in record.lines) != 1:
                raise ConverterError(f"Section [{section}] has a missing or duplicate {field} field.")
            patches[(str(section), field)] = value

    lines = original.decode("utf-8-sig").splitlines(keepends=True)
    current = None
    for index, line in enumerate(lines):
        bare = line.rstrip("\r\n")
        match = re.fullmatch(r"\[(.+)]", bare)
        if match:
            current = match.group(1)
        elif "=" in bare:
            field = bare.split("=", 1)[0]
            value = patches.get((current, field))
            if value is not None:
                lines[index] = f"{field}={value}" + line[len(bare):]
    payload = "".join(lines).encode("utf-8")
    if original.startswith(b"\xef\xbb\xbf"):
        payload = b"\xef\xbb\xbf" + payload
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with NamedTemporaryFile(dir=output.parent, prefix=output.name + ".", suffix=".tmp", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(payload)
        IniDocument.load(temp).validate()
        os.replace(temp, output)
    finally:
        if temp and temp.exists():
            temp.unlink()
    return changed
