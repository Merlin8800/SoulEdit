# SoulEdit v1.1.0 — Release Notes

Release date: December 18, 2026

## Highlights

SoulEdit v1.1.0 updates the item sorting catalogs and icon associations for the December 2026 Soulmask content, adds editable Marigolds dining tables, and introduces storage configuration copy/paste directly in the active Windows Chest Editing interface.

- **2,297 catalog entries and 2,297 independent icons:** updated category-local indexing and asset references, with relocated Dye Balls and new Buildings, Others, Medicines, and Intelli-mech items.
- **13 recognized storage object classes:** the two new Marigolds tables are Dishes-locked but their allowed/disallowed dish selections are editable.
- **Copy filters / Paste filters:** copy category and allowed/disallowed selections without changing the chest name.
- **Copy full setup / Paste full setup:** copy the name plus category and item selections. Destination construction identity, orientation, location and section number are not modified. Full setup paste requests confirmation.
- **Family-safe transfers:** ordinary containers only to ordinary containers, tables to tables, and Ice Cellars to Ice Cellars. Cross-family operations cannot override locked sorting.
- **Legacy preservation:** old blueprint restriction positions are not silently reinterpreted or fixed; users must review obsolete category selections and correct them where appropriate.

## Testing and evidence

- Python automated regression: **84 tests run; 1 skipped, 0 failures**.
- JavaScript Free View suite: passed, including a 12,000-piece synthetic test and 6,567-piece Overlook fixture coverage.
- Windows executable smoke tests on Oracle confirmed GUI startup, category/icon display, old Garudia blueprint loading, large-base Free View rendering, Marigolds table editing/export, storage conversions, locked filters and the full setup copy/paste controls.
- Regression results are not a guarantee that every in-game blueprint recall will succeed. Keep source blueprints backed up and test restored copies away from a live base.

## DLC and compatibility

Soulmask enforces DLC entitlement at the game/account level. SoulEdit neither provides DLC access nor bypasses validation. An INI containing unowned DLC objects may be rejected by Soulmask on blueprint recall. Item visibility is not equivalent to ownership.

## Known limitations / deferred features

- Carvestone, UGC furniture, new hatch, and airship deck 3D model expansions are deferred to the upcoming viewer/Project Icarus development work. Inventory/storage support does not imply dedicated 3D geometry support.
- Comfort-level threshold and DLC comfort-group revisions are reserved for a later 3D analysis update.
- Protective-field structural classes may use an existing generic fallback in the 3D viewer until modeled.
- The pre-existing defensive-barrier conversion UI still lists Thatch and Nightstone, which are not valid defensive barrier tiers.
- The Airship Blueprint Editor remains reserved for future work.

## Windows build

The source ZIP does **not** include a compiled Windows executable. On Windows, extract the source and run `Build Windows EXE.bat`. The produced distribution is a **folder** (`dist/SoulEdit/`), not only `SoulEdit.exe`; distribute that complete folder as a separate ZIP. Verify GUI startup on the built system before attaching the distribution to GitHub Releases.

## Release contents

Publish the validated source as tag `v1.1.0`, then attach a separately built-and-smoke-tested Windows distribution archive. Preserve the v1.0.0 release and main branch history. Use standard GitHub browser/credential-manager authentication with 2FA; never share authentication codes or tokens in chat.
