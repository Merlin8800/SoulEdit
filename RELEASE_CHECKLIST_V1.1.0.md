# SoulEdit v1.1.0 — Release checklist

## Verified locally (December 18, 2026)

- [x] Source-level Python regression: 84 run, 1 skipped, 0 failures.
- [x] Free View JavaScript regression with --large: passed.
- [x] Source item metadata: 2,297, matching independent WebP icon files: 2,297.
- [x] All 16 numeric category identifiers and 13 recognized storage classes retained.
- [x] Oracle Windows smoke and storage copy/paste confirmation received from the user.

## Publication still to perform

- [ ] On Oracle, unzip this source package to a clean folder.
- [ ] Optionally re-run `py -m unittest discover -s tests -q` and `node free-view/test_free_view.cjs --large`.
- [ ] Use an authenticated local Git clone of `Merlin8800/SoulEdit`; verify clean `main` and expected base commit before copying updated files. Use a release branch or PR and inspect changed/deleted paths, especially item-icons.
- [ ] Push/merge the v1.1.0 source; verify GitHub Actions pass.
- [ ] Create annotated `v1.1.0` tag on the verified merged commit and push the tag.
- [ ] Run `Build Windows EXE.bat` on Oracle from the exact tagged source.
- [ ] Smoke-test the new `dist/SoulEdit/SoulEdit.exe`, then ZIP the entire `dist/SoulEdit` folder.
- [ ] Create GitHub Release v1.1.0 and attach the full Windows distribution ZIP. Paste release notes from `RELEASE_NOTES.md`.

**Do not push the source ZIP as a lone file instead of the contents. Do not replace the public v1.0.0 release.**

**Authenticated GitHub:** Git Credential Manager or GitHub CLI opens a 2FA-capable browser login; no need to share codes with the assistant.
