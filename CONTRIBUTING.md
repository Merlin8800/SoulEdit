# Contributing to SoulEdit

Contributions are welcome for confirmed Soulmask BP mappings, geometry corrections, item catalogs, documentation, tests, and platform fixes.

## Before submitting a change

1. Work from a copy of every INI fixture; never test edits against the only copy of a live blueprint.
2. Match structures and behavior by `JianZhuClassName`, not `JianZhuDisplayName`.
3. Preserve unknown fields and unrelated records.
4. Include the smallest useful INI fixture for a new BP or geometry correction when redistribution is appropriate.
5. Document the game version, map/DLC, observed dimensions, anchor, rotation, and whether the object is player-owned or world-spawned.

## Validation

Run before opening a pull request:

```text
python -m py_compile *.py *.pyw
python -m unittest discover -s tests -q
node free-view/test_free_view.cjs --large
```

The source INI must remain unchanged unless the test specifically validates an export operation. New catalog or transformation behavior should include a regression test.

## Scope

SoulEdit is an independent community utility. Do not submit copyrighted game binaries, extracted executable code, credentials, private server data, or personal blueprint data without permission. Icons and metadata must be distributable under the repository license or clearly documented as belonging to their respective rights holders.
