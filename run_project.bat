@echo off
title Smart Flight Finder
echo ========================================================
echo   SMART FLIGHT FINDER - STARTING FULL-STACK APPLICATION
echo ========================================================
echo.
echo [1/2] Starting Backend Server (Port 8000)...
start "Smart Flight Finder Backend" cmd /k "cd /d "%~dp0backend" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo [2/2] Starting Frontend App (Port 5173)...
start "Smart Flight Finder Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo Application is opening in your browser at http://localhost:5173 ...
timeout /t 4 >nul
start http://localhost:5173
