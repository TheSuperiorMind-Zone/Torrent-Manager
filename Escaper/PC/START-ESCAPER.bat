@echo off
setlocal
cd /d "%~dp0"
set "URL=http://127.0.0.1:8766/"
where py >nul 2>nul
if not errorlevel 1 goto use_py
where python >nul 2>nul
if not errorlevel 1 goto use_python
echo Python 3.10 or newer is required to run Escaper.
echo Install Python from https://www.python.org/downloads/ and enable the PATH option.
pause
exit /b 1

:use_py
start "Escaper Browser" powershell -NoProfile -WindowStyle Hidden -Command "$u='%URL%'; for ($i=0; $i -lt 60; $i++) { try { Invoke-WebRequest -UseBasicParsing $u -TimeoutSec 1 | Out-Null; Start-Process $u; exit } catch { Start-Sleep -Milliseconds 500 } }"
py -3 escaper_server.py
if errorlevel 1 pause
exit /b

:use_python
start "Escaper Browser" powershell -NoProfile -WindowStyle Hidden -Command "$u='%URL%'; for ($i=0; $i -lt 60; $i++) { try { Invoke-WebRequest -UseBasicParsing $u -TimeoutSec 1 | Out-Null; Start-Process $u; exit } catch { Start-Sleep -Milliseconds 500 } }"
python escaper_server.py
if errorlevel 1 pause
