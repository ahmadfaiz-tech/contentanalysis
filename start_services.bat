@echo off
REM Start Services for Hybrid Architecture on Windows

echo ========================================
echo Starting Content Analysis Services
echo ========================================

REM Check if Redis is running
where redis-server >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Redis is not installed!
    echo Please download Redis for Windows from:
    echo   https://github.com/microsoftarchive/redis/releases
    echo Or use WSL with: wsl sudo apt-get install redis-server
    pause
    exit /b 1
)

REM Kill existing processes
echo Cleaning up existing processes...
taskkill /F /IM redis-server.exe 2>nul
taskkill /F /IM python.exe /FI "WINDOWTITLE eq ml_worker*" 2>nul
timeout /t 2 >nul

REM Create logs directory
if not exist logs mkdir logs

REM Start Redis
echo.
echo 1. Starting Redis server...
start /B redis-server --port 6379 --bind 127.0.0.1 > logs\redis.log 2>&1
timeout /t 2 >nul

REM Check Redis
redis-cli ping >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo    [OK] Redis is running
) else (
    echo    [ERROR] Redis failed to start
    pause
    exit /b 1
)

REM Start Python ML Workers
echo.
echo 2. Starting ML Workers...
echo    This will take 20-30 seconds for model loading...

REM Start Worker 0
start "ML Worker 0" /B cmd /c "set WORKER_ID=0 && set REDIS_URL=redis://localhost:6379 && python ml_worker.py > logs\worker_0.log 2>&1"
echo    Started Worker 0

REM Start Worker 1
start "ML Worker 1" /B cmd /c "set WORKER_ID=1 && set REDIS_URL=redis://localhost:6379 && python ml_worker.py > logs\worker_1.log 2>&1"
echo    Started Worker 1

REM Start Worker 2
start "ML Worker 2" /B cmd /c "set WORKER_ID=2 && set REDIS_URL=redis://localhost:6379 && python ml_worker.py > logs\worker_2.log 2>&1"
echo    Started Worker 2

echo    Waiting for models to load...
timeout /t 10 >nul

REM Build Rust API
echo.
echo 3. Building Rust API server...
cd rust-api
cargo build --release
if %ERRORLEVEL% NEQ 0 (
    echo    [ERROR] Failed to build Rust API
    pause
    exit /b 1
)

REM Start Rust API
echo.
echo 4. Starting Rust API server...
set REDIS_URL=redis://127.0.0.1:6379
set DATABASE_URL=postgresql://user:pass@localhost:5432/content_db
start "Rust API" /B target\release\content-analysis-api.exe > ..\logs\rust_api.log 2>&1
cd ..

timeout /t 2 >nul

echo.
echo ========================================
echo All services started!
echo ========================================
echo.
echo Services:
echo   - Redis:       redis://localhost:6379
echo   - Rust API:    http://localhost:8080
echo   - ML Workers:  3 workers running
echo.
echo Endpoints:
echo   - Health:      http://localhost:8080/health
echo   - Upload:      POST http://localhost:8080/upload
echo   - Status:      GET http://localhost:8080/analysis/{job_id}
echo.
echo Logs located in: logs\
echo.
echo To stop all services, run: stop_services.bat
echo ========================================
echo.
pause