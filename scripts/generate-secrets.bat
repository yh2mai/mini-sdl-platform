@echo off
REM Generate secure secrets for Mini SDL Platform production deployment
REM Windows batch file version

echo Mini SDL Platform - Production Secrets Generator
echo ================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is required but not found in PATH
    echo Please install Python and try again
    pause
    exit /b 1
)

REM Check if cryptography module is available
python -c "import cryptography" >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: cryptography module not found
    echo Installing cryptography...
    pip install cryptography
    if %errorlevel% neq 0 (
        echo Failed to install cryptography module
        pause
        exit /b 1
    )
)

REM Run the Python script
python scripts/generate-secrets.py

pause