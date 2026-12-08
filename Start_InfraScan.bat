@echo off
title InfraScan Civil AI Inspection Platform
echo ======================================================================
echo    InfraScan - AI-Powered Crack & Damage Assessment Platform
echo ======================================================================
echo.
echo Starting local web server on http://localhost:8000 ...
cd /d "%~dp0"
timeout /t 2 /nobreak >nul
start "" http://localhost:8000/
python run_server.py
pause
