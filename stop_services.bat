@echo off
REM Stop all services on Windows

echo Stopping Content Analysis Services...

REM Stop Python workers
taskkill /F /IM python.exe /FI "WINDOWTITLE eq ML Worker*" 2>nul

REM Stop Rust API
taskkill /F /IM content-analysis-api.exe 2>nul

REM Stop Redis
redis-cli shutdown 2>nul
taskkill /F /IM redis-server.exe 2>nul

echo All services stopped.
pause