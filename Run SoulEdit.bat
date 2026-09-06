@echo off
setlocal
cd /d "%~dp0"
where pyw >nul 2>nul
if not errorlevel 1 (
  start "" pyw -3 SoulEdit.pyw
  exit /b 0
)
where pythonw >nul 2>nul
if not errorlevel 1 (
  start "" pythonw SoulEdit.pyw
  exit /b 0
)
echo SoulEdit requires Python's windowless launcher and the dependencies in requirements.txt.
pause
