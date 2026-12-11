@echo off
title Smart Flight Finder Backend (Port 8000)
echo ========================================================
echo Starting Smart Flight Finder Backend on http://localhost:8000
echo ========================================================
cd /d "%~dp0backend"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
pause
