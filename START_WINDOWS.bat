@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 goto pythonpath
py -3 -m venv .venv
if errorlevel 1 goto fail
goto install
:pythonpath
python -m venv .venv
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" start_local.py
if errorlevel 1 goto fail
exit /b 0
:fail
pause
exit /b 1
