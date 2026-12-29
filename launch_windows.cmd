@echo off
setlocal
cd /d "%~dp0"
if not exist "build\desktop\SU-Docs.exe" (
  echo Build the development app first. See native\START-KO.md
  pause
  exit /b 2
)
start "" "%~dp0build\desktop\SU-Docs.exe" %*
