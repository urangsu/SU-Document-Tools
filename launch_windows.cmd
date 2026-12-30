@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0.tools\dotnet\dotnet.exe" set "DOTNET_ROOT=%~dp0.tools\dotnet"
if not exist "build\SU-Docs-RC\SU-Docs.exe" (
  echo Build the development app first. See native\START-KO.md
  pause
  exit /b 2
)
start "" "%~dp0build\SU-Docs-RC\SU-Docs.exe" %*
