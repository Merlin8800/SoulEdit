@echo off
setlocal
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :failed

rem Keep PyInstaller's work path short to avoid Windows path-length failures.
set "SOULEDIT_BUILD=%TEMP%\SoulEditPyiBuild"
if exist "%SOULEDIT_BUILD%" rmdir /s /q "%SOULEDIT_BUILD%"
mkdir "%SOULEDIT_BUILD%"

py -3 -m PyInstaller --noconfirm --clean --windowed --onedir ^
  --name SoulEdit ^
  --icon assets\SoulEdit.ico ^
  --workpath "%SOULEDIT_BUILD%" ^
  --specpath . ^
  --distpath dist ^
  --exclude-module PySide6.QtQml ^
  --exclude-module PySide6.QtQuick ^
  --exclude-module PySide6.QtQuickControls2 ^
  --add-data "assets;assets" ^
  --add-data "free-view;free-view" ^
  --add-data "item-icons;item-icons" ^
  --add-data "viewer_asset_registry.json;." ^
  --add-data "viewer_asset_registry.js;." ^
  --add-data "item_assets.json;." ^
  --add-data "mapping_catalog.json;." ^
  --add-data "storage_catalog.json;." ^
  SoulEdit.pyw
if errorlevel 1 goto :failed
echo.
echo Build complete: "%~dp0dist\SoulEdit\SoulEdit.exe"
pause
exit /b 0

:failed
echo.
echo SoulEdit build failed. Review the error above.
pause
exit /b 1
