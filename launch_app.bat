@echo off
echo ========================================
echo    Data Masking Tool v2.0 Launcher
echo ========================================
echo.

echo Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Checking dependencies...
python -c "import streamlit, PIL, torch, transformers" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing dependencies... This may take a few minutes.
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install packages
        pause
        exit /b 1
    )
)

echo.
echo Checking environment configuration...
if not exist ".env" (
    echo [INFO] Creating .env from .env.example...
    copy .env.example .env >nul 2>&1
)

echo.
echo ========================================
echo    Starting the application...
echo    URL: http://localhost:8501
echo    Press Ctrl+C to stop
echo ========================================
echo.

streamlit run src/ui/app.py --server.port 8501

pause