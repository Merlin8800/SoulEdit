"""Local, lossless SoulEdit blueprint archives and rotating backups."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
import hashlib
import json
import os
import shutil
import zipfile

from converter_core import IniDocument, ConverterError


ARCHIVE_SUFFIX = ".soularchive"
SCHEMA_VERSION = 1


def app_data_root() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share"))
    return base / "SoulEdit"


def ensure_layout(root: Path | None = None) -> dict[str, Path]:
    root = Path(root or app_data_root())
    paths = {
        "root": root,
        "base_archive": root / "BlueprintArchive" / "Base",
        "airship_archive": root / "BlueprintArchive" / "Airship",
        "base_backup": root / "AutoBackups" / "Base",
        "airship_backup": root / "AutoBackups" / "Airship",
        "config": root / "Config",
        "cache": root / "Cache",
        "logs": root / "Logs",
        "temp": root / "Temp",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def _safe_name(value: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in " ._-" else "_" for c in value).strip(" .")
    return cleaned[:100] or "Blueprint"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_archive(source: Path, destination_dir: Path, *, name: str = "", notes: str = "",
                   tags: str = "", preview: bytes | None = None, automatic: bool = False,
                   app_version: str = "1.0.0", catalog_version: str = "1") -> Path:
    source = Path(source).resolve()
    document = IniDocument.load(source)
    totals = document.validate()
    data = source.read_bytes()
    now = datetime.now(timezone.utc)
    display_name = name.strip() or source.stem
    prefix = "AUTO-" if automatic else ""
    filename = f"{prefix}{now.strftime('%Y%m%d-%H%M%S-%f')}-{_safe_name(display_name)}{ARCHIVE_SUFFIX}"
    destination_dir.mkdir(parents=True, exist_ok=True)
    output = destination_dir / filename
    metadata = {
        "schema_version": SCHEMA_VERSION,
        "archive_type": "automatic" if automatic else "manual",
        "name": display_name,
        "original_filename": source.name,
        "notes": notes,
        "tags": [x.strip() for x in tags.split(",") if x.strip()],
        "archived_utc": now.isoformat(),
        "object_count": totals["total"],
        "normal_count": totals["normal"],
        "instanced_count": totals["instanced"],
        "source_size": len(data),
        "source_sha256": _sha256(data),
        "app_version": app_version,
        "catalog_version": catalog_version,
        "has_preview": bool(preview) and not automatic,
    }
    temp = output.with_suffix(output.suffix + ".tmp")
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            archive.writestr("metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2))
            archive.writestr("blueprint.ini", data)
            if preview and not automatic:
                archive.writestr("preview.png", preview)
        read_archive(temp)  # integrity and checksum verification before publish
        os.replace(temp, output)
    finally:
        if temp.exists():
            temp.unlink()
    return output


@dataclass(frozen=True)
class ArchiveEntry:
    path: Path
    metadata: dict
    preview: bytes | None


def read_archive(path: Path) -> ArchiveEntry:
    path = Path(path)
    try:
        with zipfile.ZipFile(path, "r") as archive:
            if archive.testzip() is not None:
                raise ConverterError("Archive ZIP integrity check failed.")
            metadata = json.loads(archive.read("metadata.json"))
            source = archive.read("blueprint.ini")
            if metadata.get("schema_version") != SCHEMA_VERSION:
                raise ConverterError("Unsupported SoulEdit archive version.")
            if _sha256(source) != metadata.get("source_sha256"):
                raise ConverterError("Archived blueprint checksum does not match.")
            preview = archive.read("preview.png") if "preview.png" in archive.namelist() else None
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        raise ConverterError(f"Invalid SoulEdit archive: {exc}") from exc
    return ArchiveEntry(path, metadata, preview)


def list_archives(manual_dir: Path, backup_dir: Path) -> list[ArchiveEntry]:
    def loaded(folder):
        entries = []
        for path in folder.glob("*" + ARCHIVE_SUFFIX):
            try: entries.append(read_archive(path))
            except ConverterError: pass
        return sorted(entries, key=lambda x: x.metadata.get("archived_utc", ""), reverse=True)
    return loaded(manual_dir) + loaded(backup_dir)


def prune_backups(paths: dict[str, Path], limit: int = 30) -> None:
    candidates = [*paths["base_backup"].glob("*" + ARCHIVE_SUFFIX),
                  *paths["airship_backup"].glob("*" + ARCHIVE_SUFFIX)]
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for path in candidates[limit:]:
        path.unlink()


def automatic_backup(source: Path, paths: dict[str, Path]) -> Path | None:
    data = Path(source).read_bytes()
    digest = _sha256(data)
    newest = sorted(paths["base_backup"].glob("*" + ARCHIVE_SUFFIX),
                    key=lambda p: p.stat().st_mtime, reverse=True)
    if newest:
        try:
            if read_archive(newest[0]).metadata.get("source_sha256") == digest:
                return None
        except ConverterError:
            pass
    result = create_archive(source, paths["base_backup"], automatic=True)
    prune_backups(paths, 30)
    return result


def restore_archive(entry: ArchiveEntry, destination: Path, paths: dict[str, Path], *, overwrite=False) -> None:
    destination = Path(destination).resolve()
    if destination.exists() and not overwrite:
        raise ConverterError("Destination exists; replacement was not confirmed.")
    if destination.exists():
        automatic_backup(destination, paths)
    with zipfile.ZipFile(entry.path, "r") as archive:
        data = archive.read("blueprint.ini")
    if _sha256(data) != entry.metadata["source_sha256"]:
        raise ConverterError("Archived blueprint checksum does not match.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, prefix=destination.name + ".", suffix=".tmp", delete=False) as stream:
        temp = Path(stream.name); stream.write(data)
    try:
        IniDocument.load(temp).validate()
        os.replace(temp, destination)
    finally:
        if temp.exists(): temp.unlink()


def reset_app_data(paths: dict[str, Path], erase_archives: bool = False) -> None:
    targets = [paths["config"], paths["cache"], paths["logs"], paths["temp"]]
    if erase_archives:
        targets += [paths["root"] / "BlueprintArchive", paths["root"] / "AutoBackups"]
    for target in targets:
        if target.exists(): shutil.rmtree(target)
