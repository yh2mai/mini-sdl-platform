@echo off
REM Kubernetes Deployment Script for Mini SDL Platform (Windows)
REM Usage: deploy.bat [environment] [action]
REM Example: deploy.bat production apply

setlocal enabledelayedexpansion

REM Configuration
set ENVIRONMENT=%1
if "%ENVIRONMENT%"=="" set ENVIRONMENT=development

set ACTION=%2
if "%ACTION%"=="" set ACTION=apply

set NAMESPACE=mini-sdl-platform

echo [INFO] Mini SDL Platform Kubernetes Deployment
echo [INFO] Environment: %ENVIRONMENT%
echo [INFO] Action: %ACTION%
echo.

REM Check prerequisites
echo [INFO] Checking prerequisites...
where kubectl >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] kubectl is not installed
    exit /b 1
)

kubectl cluster-info >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Cannot connect to Kubernetes cluster
    exit /b 1
)

echo [INFO] Prerequisites check passed
echo.

REM Validate secrets
echo [INFO] Validating secrets configuration...
findstr /C:"CHANGE_ME" k8s\secrets.yaml >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [ERROR] Secrets contain placeholder values. Please update k8s\secrets.yaml
    echo [ERROR] Run: python scripts\generate-secrets.py
    exit /b 1
)
echo [INFO] Secrets validation passed
echo.

if "%ACTION%"=="apply" goto :deploy
if "%ACTION%"=="deploy" goto :deploy
if "%ACTION%"=="delete" goto :cleanup
if "%ACTION%"=="cleanup" goto :cleanup
if "%ACTION%"=="verify" goto :verify
if "%ACTION%"=="info" goto :show_info

echo [ERROR] Unknown action: %ACTION%
echo Usage: %0 [environment] [action]
echo   environment: development^|production (default: development)
echo   action: apply^|delete^|verify^|info (default: apply)
exit /b 1

:deploy
echo [INFO] Deploying base resources...

REM Create namespace
kubectl apply -f k8s\namespace.yaml

REM Create ConfigMaps and Secrets
kubectl apply -f k8s\configmap.yaml
kubectl apply -f k8s\secrets.yaml

REM Deploy database and cache
kubectl apply -f k8s\postgres-deployment.yaml
kubectl apply -f k8s\redis-deployment.yaml

echo [INFO] Waiting for database to be ready...
kubectl wait --for=condition=ready pod -l app=postgres -n %NAMESPACE% --timeout=300s
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Database failed to become ready
    exit /b 1
)

REM Initialize Airflow
echo [INFO] Initializing Airflow...
kubectl apply -f k8s\airflow-init-job.yaml
kubectl wait --for=condition=complete job/airflow-init -n %NAMESPACE% --timeout=300s
if %ERRORLEVEL% neq 0 (
    echo [WARN] Airflow initialization may have failed, check logs
)

REM Deploy Airflow components
kubectl apply -f k8s\airflow-webserver-deployment.yaml
kubectl apply -f k8s\airflow-scheduler-deployment.yaml

REM Deploy backend and frontend
kubectl apply -f k8s\backend-deployment.yaml
kubectl apply -f k8s\frontend-deployment.yaml

REM Apply optional resources for production
if "%ENVIRONMENT%"=="production" (
    echo [INFO] Applying production resources...
    kubectl apply -f k8s\hpa.yaml
    kubectl apply -f k8s\network-policy.yaml
)

REM Apply ingress if available
if exist k8s\ingress.yaml (
    kubectl apply -f k8s\ingress.yaml
)

echo [INFO] Base deployment completed
echo.

goto :verify

:verify
echo [INFO] Verifying deployment...
echo.

echo [INFO] Pod status:
kubectl get pods -n %NAMESPACE%
echo.

echo [INFO] Services:
kubectl get svc -n %NAMESPACE%
echo.

kubectl get ingress -n %NAMESPACE% >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [INFO] Ingress:
    kubectl get ingress -n %NAMESPACE%
    echo.
)

echo [INFO] Waiting for deployments to be ready...
kubectl wait --for=condition=available deployment --all -n %NAMESPACE% --timeout=300s
if %ERRORLEVEL% neq 0 (
    echo [WARN] Some deployments may not be ready
)

echo [INFO] Deployment verification completed
echo.

if "%ACTION%"=="apply" goto :show_info
if "%ACTION%"=="deploy" goto :show_info
goto :end

:show_info
echo [INFO] Access Information:
echo.
echo To access services locally, use port-forwarding:
echo.
echo   Frontend:
echo     kubectl port-forward svc/frontend-service 3000:80 -n %NAMESPACE%
echo     Access at: http://localhost:3000
echo.
echo   Backend API:
echo     kubectl port-forward svc/backend-service 8000:8000 -n %NAMESPACE%
echo     Access at: http://localhost:8000
echo.
echo   Airflow UI:
echo     kubectl port-forward svc/airflow-webserver-service 8080:8080 -n %NAMESPACE%
echo     Access at: http://localhost:8080
echo     Default credentials: admin/admin
echo.

kubectl get ingress -n %NAMESPACE% >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo Or access via Ingress:
    kubectl get ingress -n %NAMESPACE%
)

goto :end

:cleanup
echo [WARN] Cleaning up deployment...
set /p CONFIRM="Are you sure you want to delete all resources? (y/n) "
if /i "%CONFIRM%"=="y" (
    kubectl delete namespace %NAMESPACE%
    echo [INFO] Cleanup completed
) else (
    echo [INFO] Cleanup cancelled
)
goto :end

:end
endlocal
