# SoulEdit 1.0 integrity record

Release date: 2026-09-06

## Recovery point

An untouched pre-cleanup source archive was created before the v1.0 naming, documentation, and launcher cleanup.

- Archive: `SoulEdit-v1.0.0-PreCleanup-Recovery.tar.gz`
- SHA-256: `7145bd81433126b9c2343959c542e5fd36e994ca9254f42f252ecbeb3fb77aeb`
- Pre-cleanup tree size: approximately 55 MB
- Recovery archive size: approximately 18 MB

## Pre/post validation

- Python syntax compilation: passed.
- Python regression suite: 70/70 passed before and after cleanup.
- JavaScript/WebGL viewer regression suite: passed before and after cleanup.
- Synthetic renderer stress test: 12,000 pieces passed.
- Overlook audit: 6,567/6,567 eligible objects covered; 324 excluded.
- Catalogs, item icons, application assets, INI fixtures, generated viewer registries, geometry/world-object scripts, and editing/analysis cores were byte-compared against the recovery snapshot and remained identical.

Only intentional release identity, launcher/build names, archive metadata version, About/version text, viewer release label, tests that reference the renamed entry point, and documentation changed during cleanup.
