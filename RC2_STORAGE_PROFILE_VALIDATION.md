# SoulEdit 1.1.0 — RC2 Full Storage Setup Transfer

Source: SoulEdit v1.1.0 Source Integration RC1 (user-verified Windows build)
Date: 2026-12-18

## Change
Adds separate Copy full setup / Paste full setup controls in Chest Editing, preserving existing Copy schema / Paste schema. Full setup transfers display name, sorting category, and current-category restrictions; physical object identity, placement, and any other blueprint fields are preserved. Confirmation before paste.

## Compatibility rules
- General storage to general storage only, regardless of category.
- Any dining table to any dining table, including Marigolds variants (fixed Dishes 13).
- Ice Cellar to Ice Cellar only (fixed Ingredients 10).
- Any cross-family paste rejected atomically for both full setups and sorting-only schemas.
- Copied restrictions include valid category-local indices; legacy obsolete positions are excluded, as in the prior copy-schema implementation.

## Execution evidence
- Python unittest discover: **84 run, 1 skipped, 0 failures**.
- `node free-view/test_free_view.cjs`: **passed**.
- No changes to 3D models, icons, storage catalogs, application version, or DLC entitlement behavior.

## Still pending
- Native Windows compiled GUI inspection for new buttons; export/re-import smoke test on Oracle.
- Stable v1.1.0 GitHub publication only after acceptance.
