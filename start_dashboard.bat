@echo off
setlocal enabledelayedexpansion
title Cognitive Reasoning Engine - Mission Control
echo ========================================================
echo   Cognitive Reasoning Engine - Mission Control Server
echo ========================================================

echo [Port Check] Checking if port 3080 is in use...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /r /c:":3080[ ]"') do (
    if not "%%a"=="" (
        if not "%%a"=="0" (
            echo [Port Check] Port 3080 is held by PID %%a. Freeing port...
            taskkill /F /PID %%a >nul 2>&1
        )
    )
)

echo Starting FastAPI + Uvicorn server on http://127.0.0.1:3080 ...
echo Open your browser to http://127.0.0.1:3080
python web\server.py
pause
