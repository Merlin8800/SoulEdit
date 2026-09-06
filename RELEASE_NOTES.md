# SoulEdit 1.0 release notes

SoulEdit 1.0 is the first unified public release of the blueprint editor and 3D viewer.

## Included

- INI material-tier and defensive-barrier conversion with mixed-tier targeting.
- Chest naming, category, allowed-item, preset, and custom-logic editing.
- Game-dye preview and validated export for supported structural classes.
- Unrestricted BP-driven 3D inspection with calibrated geometry and shared asset icons.
- Spatial Analysis with functional coverage, defenses, comfort grouping, bonuses, uncovered-object highlighting, and weighted scoring.
- Compressed automatic/manual Blueprint Archives with validation and optional previews.
- Settings, guarded resets, About/credits, startup splash, and optional About music.

## Safety guarantees

- Conversion, chest editing, and dye export write separate outputs; the loaded source is not silently overwritten.
- Object identity is determined by BP class and numeric INI section, not editable display names.
- Unknown and unsupported records are preserved unless the user explicitly chooses a removal operation.
- Archives are checksummed and validated before restoration.
- Ropeway chests are editable as normal storage, but the game/save or private server may require a restart before their chest UI reappears.
- Floating foundations remain visible but undyeable in Dye Control.
- Legacy relation-scale repair is isolated behind analysis, warning, and explicit confirmation.

## Validation baseline

The release is syntax checked and covered by 70 Python regression tests plus the JavaScript/WebGL viewer suite. The viewer suite includes a 12,000-piece synthetic stress test, calibrated geometry checks, BP/regex precedence, storage selection, dye metadata, range overlays, and the bundled Overlook scene.

The packaged Windows executable must still be smoke-tested on Windows after compilation because the development environment does not provide the Windows Qt runtime.

## Deferred

- Airship Blueprint Editor and Airship Archive operations remain visible but disabled pending the 2.x renderer/catalog work.
- Future Soulmask updates, DLC changes, and mod-defined BP/item catalogs may require patch releases or user-provided custom logic.

## Known issues

- **Barrier conversion tier selectors:** Thatch and Nightstone currently appear as source and destination choices even though neither tier has a defensive barrier family. Selecting either is harmless but cannot produce a valid barrier conversion. This low-severity interface issue is scheduled for the next patch.
