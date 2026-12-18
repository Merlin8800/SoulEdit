# SoulEdit v1.1.0 — Source Integration Candidate (December 17, 2026)

**Status: isolated-source regression verified; not a published Windows release.**

## Scope
- Reconciled storage catalog: **2,297 catalog items**, **16 numeric category identifiers** (14 populated; category 8 unused/nonselectable; category 15 Unsorted).
- Independent item icon files, by category and zero-based position; all 2,297 WebPs verified, with 502 obsolete pre-migration paths removed *from this isolated integration copy*.
- Registered Marigolds Dining Table - 1 and - 2 (`BP_Building_DOTD_Table_1`, `BP_Building_DOTD_Table_2`), both locked to Dishes category 13 but individually editable; supported storage classes: **13**.
- Viewer icon registry rebuilt with the migrated data; preserve class-based lookup for placed structures and index-based lookup for stored items.
- Version strings updated to 1.1.0 in the main GUI, archive metadata and About display.
- Historical import tool `build_storage_catalog.py` now refuses to replace a newer catalog with its old 2,238-item source.
- New real-INI table regressions and entire icon/reference integrity tests.

## Tested
`python -m unittest discover -s tests -q`: **78 tests run, 77 passed, 1 skipped, 0 failed** (Linux test runtime). The tests include real Marigolds INI export and copy/paste restrictions. The 2,297 item icons decode and all generated viewer registry icon paths exist.

## Not yet validated
- Windows PyInstaller build, graphical smoke test, GPU WebEngine, and end-to-end in-game INI import.
- `node free-view/test_free_view.cjs --large` (separate JS/WebGL regression suite) has not yet been executed in this integration session.
- Viewer master geometry additions, Carvestone/airship hatch geometry, Icarus airship authoring, and Marigolds comfort values remain future phases.
- Four viewer class entries are intentionally unresolved in the existing registry: `BP_BaoXiang_S_YJ_ManRen_05C`, `BP_Conveyor_DaMuXiang`, `BP_Deck_Dome_1`, and `BP_Deck_Dome_2`; this is not a failure to load the 2,297 storage icons.

## DLC behavior
DLC authorization is enforced by Soulmask on the player's account. SoulEdit does not bypass entitlement checks. An INI containing unowned DLC building items may be rejected on recall by the game. SoulEdit displays items regardless of ownership, matching the game's shared-content approach; no local DLC license-checking feature is planned.

## Safety and provenance
- Original `SoulEdit-1.0.0.zip` and production repository remain untouched.
- No GitHub push/commit, Windows executable build, or user deployment has occurred.
- Package contains only code/assets/data; no keys, tokens, credentials or account information required.

## RC2: Storage setup transfer (December 18, 2026)

- Added **Copy full setup** / **Paste full setup** to Chest Editing. A full setup transfers the stored name, sorting category, and allowed/disallowed item selections. Paste asks for confirmation and is atomic.
- Existing **Copy schema** / **Paste schema** continues to transfer category and restrictions without renaming.
- Both transfer operations enforce separate families for unrestricted containers, locked Dishes tables (including both Marigolds variants), and Ice Cellars; cross-family transfers are rejected, even when category numbers match.
- Never copy blueprint classes, section IDs, positions, orientation, identity, or other construction fields. Original source INIs stay protected.
- Normalization of obsolete out-of-range restrictions during copy follows existing schema-copy behavior.
- Automated regression: 84 Python tests passed (one skipped), plus Free View JavaScript suite passed. Native Windows UI smoke testing is still pending for these new buttons.
