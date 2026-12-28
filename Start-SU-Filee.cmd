@echo off
setlocal
cd /d "%~dp0"
if not exist "Filee\Filee.exe" (
  echo Windows bundle required. See README.md.
  pause
  exit /b 2
)
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=..\.venv\Scripts\python.exe"
if not exist "%PY%" goto no_python
"%PY%" -I -c "import PySide6.QtWidgets,PySide6.QtSvg,PySide6.QtNetwork,PIL,pypdf,pypdfium2,reportlab,openpyxl"
if errorlevel 1 goto no_python
"%PY%" -I -c "import win32com.client" >nul 2>nul
if errorlevel 1 echo Missing pywin32. Direct ECM registration is unavailable.
"%PY%" -I -c "import importlib.util as u,sys;sys.exit(any(u.find_spec(m) is None for m in ('rapidocr','onnxruntime','numpy')))"
if errorlevel 1 echo Missing OCR packages. See README.md.
goto start_app
:no_python
echo Filee can run, but SU tools require a working Qt environment.
echo Extract SU-Filee-0.5 inside the existing SU folder beside its .venv.
pause
:start_app
start "" "%~dp0Filee\Filee.exe"
