@echo off
title Kova Veltrix
cd /d "%~dp0"

:: Start Ollama in background if not running
tasklist /fi "imagename eq ollama.exe" 2>nul | find /i "ollama.exe" >nul
if %errorlevel% neq 0 (
    start "" /min ollama serve
    timeout /t 2 /nobreak >nul
)

:: Activate venv and start server
call .venv\Scripts\activate.bat
echo.
echo  Kova Veltrix is starting...
echo  Open Godot 4 and enable the plugin to begin.
echo  Server running at http://localhost:5000
echo.
python -m core.server
pause
