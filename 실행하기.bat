@echo off
echo ==================================================
echo   WTI Crude Oil COT Dashboard Launcher
echo ==================================================
echo.
echo 1. Updating Data...
py scripts/cot_data_manager.py
echo.
echo 2. Starting Local Dashboard Server...
echo [TIP] Dashboard will open in your default browser.
echo [TIP] Press Ctrl+C in this window to stop the server.
echo.
start http://127.0.0.1:8080
py -m http.server 8080 --bind 127.0.0.1
pause
