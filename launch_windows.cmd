@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Install the approved offline wheels into the project-specific .venv first.
  echo See README.md. No packages will be downloaded automatically.
  pause
  exit /b 2
)
".venv\Scripts\python.exe" -c "import PySide6.QtWidgets" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m su_document_tools.gui
) else (
  if /I "%~1"=="--background" (
    start "" ".venv\Scripts\pythonw.exe" -m su_document_tools.qt_ui --background
  ) else (
    ".venv\Scripts\python.exe" -m su_document_tools.qt_ui
  )
)
