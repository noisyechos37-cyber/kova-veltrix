@echo off
title Kova Veltrix Installer
color 0B

echo.
echo  ██╗  ██╗ ██████╗ ██╗   ██╗ █████╗ 
echo  ██║ ██╔╝██╔═══██╗██║   ██║██╔══██╗
echo  █████╔╝ ██║   ██║██║   ██║███████║
echo  ██╔═██╗ ██║   ██║╚██╗ ██╔╝██╔══██║
echo  ██║  ██╗╚██████╔╝ ╚████╔╝ ██║  ██║
echo  ╚═╝  ╚═╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝
echo   Veltrix Installer for Windows
echo.
echo  This will install everything Kova Veltrix needs.
echo  It will NOT affect your other programs.
echo.
pause

:: ── Check for Python ─────────────────────────────────────────────────────────
echo [1/5] Checking for Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found. Opening download page...
    echo Please install Python 3.11 or newer, then run this installer again.
    echo Make sure to tick "Add Python to PATH" during installation!
    start https://www.python.org/downloads/
    pause
    exit /b 1
)
echo       Python found.

:: ── Create virtual environment ────────────────────────────────────────────────
echo [2/5] Setting up Kova environment...
if not exist ".venv" (
    python -m venv .venv
)
call .venv\Scripts\activate.bat

:: ── Install Python packages ───────────────────────────────────────────────────
echo [3/5] Installing AI packages (this may take a few minutes)...
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo ERROR: Package installation failed.
    echo Please check your internet connection and try again.
    pause
    exit /b 1
)
echo       Packages installed.

:: ── Install Ollama ────────────────────────────────────────────────────────────
echo [4/5] Checking for Ollama (the local AI engine)...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Ollama not found. Opening download page...
    echo Please install Ollama, then run this installer again.
    start https://ollama.ai/download/windows
    pause
    exit /b 1
)
echo       Ollama found.

:: ── Pull AI model ─────────────────────────────────────────────────────────────
echo [5/5] Downloading AI model (llama3 - about 4GB, one time only)...
ollama pull llama3
if %errorlevel% neq 0 (
    echo WARNING: Could not download the AI model automatically.
    echo After install, open a terminal and run: ollama pull llama3
)

:: ── Create desktop shortcut ───────────────────────────────────────────────────
echo Creating desktop shortcut...
set SCRIPT_DIR=%~dp0
set SHORTCUT=%USERPROFILE%\Desktop\Kova Veltrix.lnk
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = '%SCRIPT_DIR%run_windows.bat'; $s.WorkingDirectory = '%SCRIPT_DIR%'; $s.Description = 'Start Kova Veltrix AI Studio'; $s.Save()"
echo       Desktop shortcut created.

:: ── Write run script ──────────────────────────────────────────────────────────
echo @echo off > run_windows.bat
echo title Kova Veltrix >> run_windows.bat
echo call .venv\Scripts\activate.bat >> run_windows.bat
echo start "" ollama serve >> run_windows.bat
echo timeout /t 2 /nobreak ^>nul >> run_windows.bat
echo python -m core.server >> run_windows.bat

echo.
echo  ============================================
echo   Installation complete!
echo  ============================================
echo.
echo   To start Kova Veltrix:
echo   - Double-click "Kova Veltrix" on your Desktop
echo   - Or double-click run_windows.bat in this folder
echo.
echo   Then open Godot 4 and enable the plugin:
echo   Project ^> Project Settings ^> Plugins ^> Kova Veltrix
echo.
pause
