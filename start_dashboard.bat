@echo off
cd /d "%~dp0"
echo ============================================================
echo [Short-term Liquidity Monitoring Web Dashboard Server]
echo ============================================================
echo.

where py >nul 2>nul
if %errorlevel% equ 0 (
    set PY_CMD=py
) else (
    set PY_CMD=python
)

echo Starting Dashboard Server at http://localhost:5000 ...
start http://localhost:5000
%PY_CMD% src/dashboard/app.py

echo.
echo ============================================================
echo Dashboard Server Stopped. Press any key to exit.
echo ============================================================
pause
