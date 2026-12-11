@echo off
title Smart Flight Finder Frontend (Port 5173)
echo ========================================================
echo Starting Smart Flight Finder Frontend on http://localhost:5173
echo ========================================================
cd /d "%~dp0frontend"
npm run dev
pause
