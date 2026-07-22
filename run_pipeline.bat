@echo off
cd /d "%~dp0"
echo ============================================================
echo [Short-term Liquidity Monitoring Pipeline]
echo ============================================================
echo.

where py >nul 2>nul
if %errorlevel% equ 0 (
    set PY_CMD=py
) else (
    set PY_CMD=python
)

echo Running pipeline via %PY_CMD%...
echo.

%PY_CMD% run_pipeline.py

echo.
echo ============================================================
echo Pipeline Execution Finished. Press any key to exit.
echo ============================================================
pause
