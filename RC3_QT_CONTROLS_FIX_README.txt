SoulEdit v1.1.0 RC3 - Qt Storage Copy/Paste UI Fix

CAUSE
RC2 implemented StorageSession.copy_profile/paste_profile and the optional
Tkinter storage_ui.py controls, but the packaged application uses the
PySide6 ChestTab in qt_panels.py. That native panel had no copy/paste buttons.
The user's screenshot correctly shows missing controls; this is an RC2 UI bug.

FIX
Under Sorting category, beside Auto name/Allow all/Disallow all, RC3 adds:
- Copy filters / Paste filters: category and allowed/disallowed restrictions only.
- Copy full setup / Paste full setup: name, category and restrictions.
The full paste confirms before replacing data. General storage, dining tables,
and Ice Cellars remain isolated by StorageSession family validation. Object
identity, placement, and unrelated INI fields are unchanged.

VALIDATION
Python full existing test suite executed: 84 tests, 83 passed, 1 skipped,
0 failures. qt_panels.py parses successfully. Native Qt Windows GUI build and
click-testing remain to be performed on Oracle. The previous RC2 test suite
focused on the headless data core and a Tkinter UI, missing this active Qt UI.

INSTALL
This archive is a complete updated source. Build using the included
'Build Windows EXE.bat' in a separate Oracle directory. Do not overlay the
previous dist folder. After building, verify all four buttons next to
Auto name, then try copy/paste for general storage, table and Ice Cellar and
verify incompatible family pastes are blocked. Export and re-open an INI.

RC2 source and live v1.0.0 GitHub release remain unchanged.
