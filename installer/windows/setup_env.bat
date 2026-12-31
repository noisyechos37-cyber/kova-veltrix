@echo off
:: Kova Veltrix — post-install environment setup
:: Runs silently after the Inno Setup installer finishes.

cd /d "%~dp0"

:: Find Python
for /f "delims=" %%i in ('where python 2^>nul') do set PYTHON=%%i
if "%PYTHON%"=="" (
    :: Try common install locations
    if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
        set PYTHON=%LOCALAPPDATA%\Programs\Python\Python311\python.exe
    ) else if exist "C:\Python311\python.exe" (
        set PYTHON=C:\Python311\python.exe
    ) else (
        echo ERROR: Python not found >> "%~dp0install_log.txt"
        exit /b 1
    )
)

:: Create virtual environment
if not exist ".venv" (
    "%PYTHON%" -m venv .venv >> "%~dp0install_log.txt" 2>&1
)

:: Install packages
call .venv\Scripts\activate.bat
pip install --upgrade pip --quiet >> "%~dp0install_log.txt" 2>&1
pip install -r requirements.txt --quiet >> "%~dp0install_log.txt" 2>&1

:: Start Ollama and pull model in background
start "" /min cmd /c "ollama serve > %TEMP%\ollama.log 2>&1"
timeout /t 3 /nobreak >nul
ollama pull llama3 >> "%~dp0install_log.txt" 2>&1

echo Setup complete >> "%~dp0install_log.txt"
exit /b 0
