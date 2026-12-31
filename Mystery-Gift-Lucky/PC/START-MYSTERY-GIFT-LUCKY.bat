@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 goto use_py
where python >nul 2>nul
if not errorlevel 1 goto use_python
echo Python 3.10 or newer is required.
echo Install Python from https://www.python.org/downloads/ and enable PATH.
pause
exit /b 1

:use_py
py -3 server.py
if errorlevel 1 pause
exit /b

:use_python
python server.py
if errorlevel 1 pause
