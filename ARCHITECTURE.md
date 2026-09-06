# SoulEdit architecture

SoulEdit 1.0 keeps blueprint data operations separate from presentation so future game mappings and geometry corrections do not require a renderer rewrite.

## Desktop shell

- `SoulEdit.pyw` owns the PySide6 application, top-level workspaces, shared active INI, embedded viewer lifecycle, local read-only blueprint endpoint, and orderly shutdown.
- `qt_panels.py` contains the conversion, chest, dye, spatial-analysis, archive, settings, custom-logic, and About panels.
- Each viewer profile uses the same renderer and BP registry with profile-specific visibility, picking, and editing restrictions.

## Data cores

- `converter_core.py` parses and validates INIs, converts exact BP classes, rebuilds overview totals, and preserves unrelated serialized fields.
- `storage_core.py` manages storage class restrictions, category-local item positions, names, and disallow lists.
- `dye_core.py` exports staged game dye IDs without allowing arbitrary RGB writes.
- `spatial_analysis.py` computes functional coverage, comfort stack groups, bonuses, and weighted ratings by BP class.
- `archive_core.py` creates checksummed compressed backups and manual archives.
- `legacy_scale.py` detects and repairs the explicitly selected legacy relation-scale condition.

## Catalogs and assets

- `mapping_catalog.json` is the authoritative structural tier/shape mapping.
- `storage_catalog.json` is the built-in chest category and item-position catalog.
- `item_assets.json` and `item-icons/` supply chest item metadata and images.
- `free-view/master-furnishings.js` defines furnishing identity, comfort value, stack group, and icon relationship.
- `viewer_asset_registry.json/js` map exact BP classes to shared icons. Runtime behavior never depends on editable INI display names.
- `free-view/world-objects.js` owns exact and regex world-object recognition rules.

## Renderer

`free-view/viewer.html` and `free-view/webgl-renderer.js` render calibrated simplified geometry, icons, ranges, selections, and analysis overlays. Python remains responsible for validated INI writes. The browser layer requests or stages operations; it does not independently overwrite source files.

Only the active embedded viewer is loaded. Inactive profiles unload to reduce GPU and memory pressure on large blueprints. Renderer termination is detected and the active profile is recoverable.

## Compatibility boundary

SoulEdit edits only catalogued fields and preserves unknown records by default. Game updates, DLC, server changes, and mods can invalidate mappings; users should retain backups and validate edited blueprints away from live bases. Airship editing remains reserved for the planned 2.x series.
