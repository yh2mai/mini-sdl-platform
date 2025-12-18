@echo off
REM Validate Docker setup for Mini SDL Platform - Windows version

echo Mini SDL Platform - Docker Setup Validation
echo ===========================================
echo.

REM Check if Docker is installed and running
echo Checking Docker installation...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker is not installed
    pause
    exit /b 1
)

docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker is not running
    pause
    exit /b 1
)

echo ✅ Docker is installed and running

REM Check if Docker Compose is available
echo Checking Docker Compose...
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker Compose is not installed
    pause
    exit /b 1
)

echo ✅ Docker Compose is available

REM Validate docker-compose.yml
echo Validating docker-compose.yml...
docker-compose config >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ docker-compose.yml has configuration errors
    docker-compose config
    pause
    exit /b 1
)

echo ✅ docker-compose.yml is valid

REM Check if .env file exists
echo Checking environment configuration...
if not exist .env (
    echo ⚠️  .env file not found
    echo    Creating .env from .env.example...
    if exist .env.example (
        copy .env.example .env >nul
        echo ✅ Created .env file from template
        echo    Please review and update the values in .env
    ) else (
        echo ❌ .env.example not found
        pause
        exit /b 1
    )
) else (
    echo ✅ .env file exists
)

REM Check required directories
echo Checking required directories...
set "missing_dirs="
if not exist backend set "missing_dirs=%missing_dirs% backend"
if not exist frontend set "missing_dirs=%missing_dirs% frontend"
if not exist database set "missing_dirs=%missing_dirs% database"
if not exist scripts set "missing_dirs=%missing_dirs% scripts"

if not "%missing_dirs%"=="" (
    echo ❌ Required directories missing:%missing_dirs%
    pause
    exit /b 1
)

echo ✅ All required directories exist

REM Check Dockerfiles
echo Checking Dockerfiles...
set "missing_dockerfiles="
if not exist backend\Dockerfile set "missing_dockerfiles=%missing_dockerfiles% backend/Dockerfile"
if not exist backend\Dockerfile.airflow set "missing_dockerfiles=%missing_dockerfiles% backend/Dockerfile.airflow"
if not exist frontend\Dockerfile set "missing_dockerfiles=%missing_dockerfiles% frontend/Dockerfile"

if not "%missing_dockerfiles%"=="" (
    echo ❌ Missing Dockerfiles:%missing_dockerfiles%
    pause
    exit /b 1
)

echo ✅ All Dockerfiles exist

echo.
echo Validation complete!
echo.
echo Next steps:
echo 1. Review and update .env file with your configuration
echo 2. Generate production secrets: scripts\generate-secrets.bat
echo 3. Start services: docker-compose up -d
echo 4. Check service health: docker-compose ps
echo.
echo Access URLs (after starting):
echo - Frontend: http://localhost:3000
echo - Backend API: http://localhost:8000
echo - API Docs: http://localhost:8000/docs
echo - Airflow UI: http://localhost:8080

pause