@echo off
setlocal
cd /d "%~dp0"
set "ENV=.venv\Scripts"
if not exist "%ENV%\python.exe" set "ENV=..\.venv\Scripts"
if not exist "%ENV%\python.exe" (
  echo Install the approved offline wheels into the project-specific .venv first.
  pause
  exit /b 2
)
"%ENV%\python.exe" -c "import su_document_tools.qt_ui"
if errorlevel 1 (
  echo Qt 0.5 startup failed. Check README.md for offline dependencies.
  pause
  exit /b 3
)
if /I "%~1"=="--background" (
  start "" "%ENV%\pythonw.exe" -m su_document_tools.qt_ui --background
) else (
  "%ENV%\python.exe" -m su_document_tools.qt_ui
  if errorlevel 1 pause
)
