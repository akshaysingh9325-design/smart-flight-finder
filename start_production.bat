@echo off
title Smart Flight Finder Production Server
echo Starting Smart Flight Finder Production Server...
powershell -ExecutionPolicy Bypass -File "%~dp0deploy_local.ps1"
pause
