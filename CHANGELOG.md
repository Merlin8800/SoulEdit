# Changelog

## 1.1.0 — 2026-12-18

- Reconciled the December 2026 Soulmask sorting catalogs: 2,297 indexed items across 14 populated categories, retaining all 16 category identifiers (8 unused and nonselectable; 15 Unsorted).
- Migrated and validated 2,297 independently mapped WebP icons and regenerated the placed-object icon registry to match updated file paths. Independently preserve duplicate artwork when item identities differ.
- Added both Marigolds Dining Table variants as editable Dishes-locked storage; decorative food objects remain excluded from chest editing.
- Added **Copy filters / Paste filters** (category and allow/disallow selections) and **Copy full setup / Paste full setup** (also includes name) to the active PySide6 Chest Editing interface.
- Enforced storage-family boundaries: unrestricted containers exchange setups with unrestricted containers, dining tables only with dining tables, and Ice Cellars only with Ice Cellars. Incompatible pastes are rejected; blueprints' physical identity and coordinates never change.
- Preserved legacy out-of-range restrictions in unedited blueprints, with explicit transfer operations able to normalize copied restrictions to present-day indices.
- Guarded the historical storage-catalog generator against overwriting the modernized catalog and expanded source regression coverage.
- Added updated in-application version indicators and release documentation.

**Validation:** Python unit tests: 84 executed, 1 skipped, no failures; Free View JavaScript suite including 12,000-piece synthetic scene and the bundled Overlook fixture passed. Windows GUI smoke testing and full setup transfer were confirmed on Oracle by the project owner. In-game recall for every DLC object was not exhaustively tested. Existing unsupported/deferred 3D variants and airship authoring remain future work.

**Known limitation retained from v1.0.0:** the barrier converter still shows invalid Thatch/Nightstone tier choices, which do not produce a valid barrier conversion.

## 1.0.0 — 2026-09-06

- Replaced the provisional multi-window/Tk workflow with one PySide6 desktop workspace containing INI Conversion, Chest Editing, Dye Control, Spatial Analysis, Free View, Blueprint Archive, Settings, and About.
- Embedded the GPU-accelerated WebGL viewer while retaining the BP-class catalog, calibrated geometry, INI parser, conversion mappings, storage rules, and dye metadata as independently editable data/source layers.
- Added exact BP-driven structure, furnishing, storage, world-object, portal, resource-vein, crop, arena, and regex-family identification. Player-edited display names no longer affect classification, icons, models, comfort groups, or behavior.
- Added calibrated structural geometry for all seven material tiers, barrier families, unusual roofs/slopes, valve traps, tree/floating foundations, glass walls, Sandstone pillars/inlays, ropeways, storage shapes, and selected special objects.
- Added scalable native/custom icon rendering, fixed-size major-object icons, compass orientation, cutaway, ghost view, geometry edges, saved-dye visibility, selectable objects, and profile-specific rendering restrictions.
- Added chest editing with BP/section identity, class-specific 3D storage models, item search, full-tile toggles, native icons/tooltips, rename/category/disallow editing, Ice Cellar non-decay presets, ropeway-chest handling, and custom chest-logic overrides.
- Updated Green and Red Dye Balls from Weapons to Others positions 6 and 9 and retained a built-in catalog fallback when custom logic is disabled.
- Added structural dye preview/export using game dye IDs only, click-to-dye, selection dyeing, reset, undo, protected undyeable objects, and source-preserving validated output.
- Added Spatial Analysis for combined multi-bonfire coverage, animal/agricultural functional ranges, active/passive/reactive defense ratings, bonuses, comfort stack groups, weighted scoring, uncovered-geometry highlighting, and four toggleable 30m comfort hotspot spheres.
- Added compressed Blueprint Archive storage with checksums, unlimited manual archives, optional 300x300 snapshots, 30 rotating automatic backups, guarded restore/delete actions, and reserved Airship archive paths.
- Added an experimental legacy relation-scale analyzer/repair tool with explicit confirmation and separate reporting.
- Added startup branding with a two-second minimum splash, portrait About artwork, optional looping OGG audio, legal/data-risk notices, guarded application-data reset, configurable INI folders, and clean frozen-process shutdown.
- Added large-scene safeguards and regression coverage, including a 12,000-piece synthetic rendering test and the 6,891-object Overlook fixture.
- Promoted the active entry point and Windows build output to `SoulEdit.pyw` and `SoulEdit.exe`; retained the earlier Tk implementation as legacy reference source.

Known issue: the independent barrier-conversion selectors include Thatch and Nightstone even though those tiers have no barrier family. The invalid choices do not create missing structures and will be removed in a patch release.

## 0.9.3 — 2026-08-31

- Explicitly end Tk's main event loop before destroying the icon grid, preventing a withdrawn window from leaving a live process behind when Tcl teardown fails.
- Decisively exit the frozen application after its event loop ends so both the PyInstaller app child and one-file bootloader parent leave Task Manager.

## 0.9.2 — 2026-08-31

- Withdraw the root window before destroying a populated icon grid so Windows cannot visibly repaint child-by-child teardown.
- Guarantee root destruction even when a tooltip, thumbnail, splash, or other cleanup step raises during shutdown.

## 0.9.1 — 2026-08-31

- Replace hundreds of independent thumbnail idle callbacks with one cancellable eight-icon batch queue.
- Yield between thumbnail batches so close and other window events are handled promptly during large-category rendering.
- Cancel tooltip and thumbnail work before destroying the root window, preventing grid widgets from repainting during shutdown.

## 0.9.0 — 2026-08-31

- Update chest mappings for Soulmask 1.1.0: Weapons 195, Medicines 38, Intelli-mech Type 90, Buildings 511, and Others 478; retain the confirmed unchanged categories.
- Apply confirmed transcription corrections and show `Festival Fireworks_V` in English with the current `节日礼花_V` game label as subtext.
- Add 2,252 category-position asset records with original WebP filenames, Unreal classes, descriptions, and independent icon paths.
- Display lazily loaded 48×48 icons in the allowed-item grid and a delayed 96×96 tooltip with full metadata.
- Preserve inert out-of-range disallow values during ordinary edits while allowing explicit reset/schema actions to normalize current positions.
- Bundle default catalogs and icons in the EXE while copying editable overrides beside the Windows build.

## 0.8.0 — 2026-08-27

- Adopt supplied SoulEdit branding, executable/window icon, and original PNG splash assets.
- Keep the main editor hidden until initialization succeeds AND the splash has displayed for at least two seconds; use a nonblocking event-loop timer.
- Preserve soft PNG transparency with a native Windows layered window; provide dark-backed Tk fallback and safe startup when image assets are unavailable.
- Scale the splash to the screen, clean up on startup failure, and expose a readiness hook for later item-icon loading.
- Bundle assets and Pillow in the Windows build; output `SoulEdit.exe` while retaining the source entry filename and user catalog path.
- No changes to INI transformation or storage-editing logic.

## 0.7.0 — 2026-08-27

- Rename the application window/build output to Soulmask Blueprint INI Editor; retain the source entry filename and existing user tier catalog location for compatibility.
- Add a separate storage tab with an in-memory session, original-order searchable object list, 60-character names, category selector, and scrollable allowed-item grid.
- Add an editable JSON catalog for 11 storage classes and 2,238 explicit item positions; preserve duplicate labels.
- Add copy/paste category-and-restriction schemas, category reset confirmation, table/ice-cellar category locks, and auto naming for single/zero/multiple allowed items and Unsorted.
- Add bidirectional Thatch Box/Small Wooden Chest and Wooden Chest/Metal Chest pair selectors.
- Preserve per-record indices in all chest operations under the requested current policy; defer version-dependent index migrations.
- Export only the three storage fields with all other original bytes preserved; protect the source and detect source changes after load.
- Keep unknown category/index data intact and block unsafe checklist editing.
- Optimize relationship validation to reuse the section-ID set for large bases.

## 0.6.0 — 2026-08-27

- Set all bonfires or Statues of God to any selected rank 1–5, including downgrades; Unchanged remains the default.
- Update selectors, confirmation, and preview wording to describe rank changes rather than base-only upgrades.
- Rename converted Wooden Chests and bonfires only when their stored label exactly matches the source type's default; preserve all other names.
- Preserve statue names and all non-identity fields. Objects already at the selected rank are untouched.
- Chest name/sorting/allowed-item editing remains deferred and is not implemented in this release.

## 0.5.1 — 2026-08-27

- Preserve all interactable display names verbatim during chest, statue, and bonfire upgrades, including default-looking and empty names.
- Keep forced target-tier renaming exclusive to structural material conversion.
- Recognize BP_JianZhu_ShiBei101 as a user-identified Mysterious Stone Table variant; leave its name and all data unchanged.
- Add regression coverage for Unicode, blank, default-looking, and custom names, plus mixed structural/QOL conversion.

## 0.5.0 — 2026-08-27

- Recognize 16 explicitly requested nonconvertible object classes in Analyze.
- Add opt-in base Statue of God upgrades to levels 2–5, with mode-specific confirmation.
- Add opt-in lower-bonfire upgrades through Bonfire, Bronze, Iron, Steel, Fine Steel.
- Preserve custom labels and all non-identity serialized fields.
- Show statue/bonfire inventory and upgrade counts in Analyze and conversions in reports.
- Add target validation and regression tests for unchanged defaults, upgrade-only behavior, and ignored objects.

## 0.4.0 — 2026-08-26

- Added the Shifting Sands DLC Sandstone set with 86 verified catalog entries.
- Added the Public Test Beta Carvestone set with 56 verified catalog entries.
- Gated Sandstone behind the DLC checkbox and Carvestone behind both DLC and beta approval.
- Added left/right turning stairs for Stone, Blackstone, Nightstone, Sandstone, and Carvestone.
- Normalized Carvestone's beta Wall/Beacon localization mismatch by blueprint function.
- Added downgrade aliases for Carvestone lattice walls, roof alternates, slopes, and single-door frames.
- Added Sandstone fallback rules for decorative floors, traps, walls, slopes, roofs, and pillar sections.
- Preserved and reports Sandstone's six nontransferable decorative-roof and large-door pieces.
- Preserved the unique double-height Carvestone bottom pillar.

## 0.3.0 — 2026-08-25

- Added an independent Wooden Chest → Metal Chest quality-of-life conversion.
- Added a QOL-only mode that does not alter structural material tiers.
- Preserved chest placement, rotation, scale, stacking hooks, relationships, custom names, and additional serialized fields.
- Added wooden/metal chest inventory counts and upgrade previews to the GUI analysis.
- Added chest conversion totals to output reports.
- Added synthetic and real interwoven-stack regression testing.

## 0.2.0 — 2026-08-25

- Added complete verified Thatch, Wood, Stone, Blackstone, and Nightstone catalogs.
- Added Wooden, Stone, and Blackstone barrier families.
- Added Stone and Blackstone barrier pillars (`Barrier Beacon`).
- Added Wood, Stone, Blackstone, and Nightstone valve traps.
- Added Stone's unprefixed `Bifold Window` alias.
- Added explicit target-tier compatibility previews.
- Added keep, remove, and strict-cancel policies for unsupported pieces.
- Added a focused keep/remove prompt when Stone or Blackstone barrier pillars are downgraded to Wood.
- Added safe removal and reference remapping for any unsupported structure class.
- Expanded cross-tier and exclusion tests.

## 0.1.0 — 2026-08-25

- Initial GUI converter.
- Verified Wood and Nightstone mappings.
- Added conversion validation, report generation, reference-tier imports, and optional Monkey Storage Nest cleanup.
