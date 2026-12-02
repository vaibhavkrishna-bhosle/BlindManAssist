@echo off
title BlindAssist
rem BlindAssist — double-click this file to start the app.
rem Optional flags still work:  run.bat --continuous --language hi
setlocal
cd /d "%~dp0"

set "VENV_PY=.venv\Scripts\python.exe"
set "STAMP=.venv\requirements.installed"
set "MODEL=models\yolov8n.pt"
rem The pinned numpy needs Python 3.12+, and torchvision rejects 3.14.1.
set "PYCHECK=import sys; v = sys.version_info[:3]; sys.exit(0 if v >= (3, 12) and v != (3, 14, 1) else 1)"
set "DEPCHECK=import sys; from importlib.util import find_spec as f; sys.exit(any(f(m) is None for m in ('cv2', 'torch', 'torchvision', 'ultralytics', 'numpy', 'yaml', 'pyttsx3', 'win32com')))"

echo.
echo  ========================================
echo   BlindAssist
echo   Smart Blind Assistance System
echo  ========================================
echo.

rem --- 1. Virtual environment ---------------------------------------------
if not exist "%VENV_PY%" goto make_venv
"%VENV_PY%" -c "%PYCHECK%" >nul 2>&1
if not errorlevel 1 goto have_venv
echo  [setup] Rebuilding the app environment...

:make_venv
set "PYTHON="
call :try_python py -3.14
call :try_python py -3.13
call :try_python py -3.12
call :try_python python
call :try_python py -3
if not defined PYTHON goto no_python
echo  [setup] Creating the virtual environment with: %PYTHON%
%PYTHON% -m venv --clear .venv
if errorlevel 1 goto setup_failed

:have_venv
rem --- 2. Dependencies (reinstalled when requirements.txt changes) --------
fc /b requirements.txt "%STAMP%" >nul 2>&1
if errorlevel 1 goto install
"%VENV_PY%" -c "%DEPCHECK%" >nul 2>&1
if not errorlevel 1 goto have_deps

:install
echo  [setup] Installing dependencies. First time downloads several hundred MB...
if exist "%STAMP%" del "%STAMP%"
"%VENV_PY%" -m pip --version >nul 2>&1
if errorlevel 1 "%VENV_PY%" -m ensurepip --upgrade
"%VENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto setup_failed
copy /y requirements.txt "%STAMP%" >nul

:have_deps
rem --- 3. Detection model -------------------------------------------------
if exist "%MODEL%" goto run_app
echo  [setup] Downloading the YOLOv8n model (needs internet once)...
if not exist models mkdir models
"%VENV_PY%" -c "from ultralytics import YOLO; YOLO('models/yolov8n.pt')"
if errorlevel 1 goto setup_failed

:run_app
rem --- 4. Run -------------------------------------------------------------
echo  Starting BlindAssist...
echo  The app window will open shortly. Press Q or close the window to quit.
echo.
"%VENV_PY%" -m blind_assist.main %*
set "CODE=%errorlevel%"
if "%CODE%"=="0" (
  echo.
  echo  BlindAssist closed.
  timeout /t 2 >nul
  exit /b 0
)
echo.
echo  BlindAssist stopped with error code %CODE%.
echo  See the messages above and the logs folder.
pause
exit /b %CODE%

:try_python
if defined PYTHON exit /b 0
%* -c "%PYCHECK%" >nul 2>&1
if not errorlevel 1 set "PYTHON=%*"
exit /b 0

:no_python
echo.
echo  [error] Python 3.12 or newer was not found.
echo          Install it from https://www.python.org/downloads/ and open run.bat again.
pause
exit /b 1

:setup_failed
echo.
echo  [error] Setup failed. Check your internet connection and the messages above,
echo          then open run.bat again.
pause
exit /b 1
