# SoulEdit version history

This document records the project’s two development lines before they converged in SoulEdit 1.0. `CHANGELOG.md` contains the detailed editor releases from 0.1.0 onward.

**December 2026:** v1.1.0 modernized the storage/item catalogs and independent icons, supported two Marigolds Dishes-locked tables, and added family-safe copy/paste of storage filters and full setups to the live PySide6 editor. See `CHANGELOG.md` and `RELEASE_NOTES.md`.

## Blueprint editor line

- **0.1.0 (2026-08-25):** initial validated GUI tier converter with Wood and Nightstone mappings.
- **0.2.0:** complete Thatch, Wood, Stone, Blackstone, and Nightstone catalogs; barriers, traps, compatibility policies, and safe relationship remapping.
- **0.3.0:** Wooden Chest/Metal Chest quality-of-life conversion and interwoven-stack validation.
- **0.4.0:** Sandstone and Carvestone catalogs, turning stairs, fallback aliases, and unsupported-shape reporting.
- **0.5.0–0.5.1:** nonconvertible-object recognition, statue/bonfire upgrades, custom-name preservation, and mixed-operation regression coverage.
- **0.6.0:** bidirectional statue and bonfire rank selection with identity-safe updates.
- **0.7.0:** in-memory chest editor with categories, allowed-item lists, renaming, copy/paste schemas, locks, and separate validated export.
- **0.8.0:** SoulEdit branding, native splash behavior, application icon, and bundled Windows assets.
- **0.9.0:** Soulmask 1.1.0 item catalog, 2,252 item asset records, icon grid/tooltips, and frozen-build asset overrides.
- **0.9.1–0.9.3:** responsive thumbnail batching and complete Tk/frozen-process shutdown fixes.

## SoulEdit3D Labs line

- **0.2.1–0.2.6:** established simplified metric meshes, INI transforms, tier colors, selection, camera controls, cutaway, bonfire ranges, storage markers, and iterative roof/stair/wall orientation calibration.
- **0.2.7:** corrected roof attachment anchors and removed the large-scene camera-fit stack overflow; passed a 12,000-piece synthetic load.
- **0.2.8:** reduced canvas redraw cost, hid expensive optional layers by default, and added unresolved-BP reporting.
- **0.2.9:** added five barrier families, gate frames/panels, beacons, Sandstone height differences, and Carvestone BP/name-swap handling.
- **0.2.10:** added 12m Sandstone beacons, the 4.5m Sandstone door/frame, and 6m Carvestone bottom pillar.
- **0.2.11:** added valve-trap hinge previews and four simplified Sandstone decorative inlay meshes.
- **0.2.12:** added wide Sandstone segmented pillars and heavy cylindrical pillars.
- **0.2.13:** replaced generic storage markers with eleven class-specific selectable storage models/icons.
- **0.2.14:** corrected the full-height Nightstone inverted-gable lower-tip anchor and rotation.
- **0.2.15:** added powered ropeway supports/pillars, Power Mine marker, and a shared visibility category.
- **0.2.16:** added upward-widening ropeway tops, saved-dye visibility, tree/floating foundations, glass walls, and special-object icons.
- **0.2.17:** corrected three Carvestone variant anchors and added click-to-paint preview with undo.
- **0.2.18:** replaced free-form color selection with game dye IDs and unified click-to-dye behavior.
- **0.2.19:** lowered all barrier-family render meshes by 3m to match their saved anchors.
- **0.2.20:** raised the standard roof family by 3m across all seven tiers.
- **0.2.21:** added patrol, arena, parrot, portal, and battle-portal markers plus range controls and category cleanup.
- **0.2.22:** added husbandry, agriculture, temperature-control, and faith-worship categories, icons, and functional ranges.

## Pre-1.0 integration

The unnumbered PySide6 prototypes merged both lines into a single application. This phase added shared BP-class asset resolution, regex world-object recognition, WebGL rendering, distinct chest/dye/spatial/viewer profiles, spatial scoring, comfort groups, Blueprint Archive, application settings, custom chest logic, relation-scale repair, and large-scene recovery fixes. It also incorporated the Soulmask category update that moved Green and Red Dye Balls into Others positions 6 and 9.

## 1.0.0 (2026-09-06)

First unified public release. The PySide6 application and GPU viewer became the primary SoulEdit interface. See `CHANGELOG.md` and `RELEASE_NOTES.md` for the complete feature and safety summary.
