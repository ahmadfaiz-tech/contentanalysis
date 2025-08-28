@echo off
echo ========================================
echo   RESTART AND TEST SERVER
echo ========================================
echo.

echo 🚀 Stopping any existing server processes...
taskkill /f /im python.exe 2>nul
timeout /t 2 /nobreak >nul

echo.
echo 🔄 Starting server with fixed dependencies...
echo.

cd /d "%~dp0"
call venv\Scripts\activate.bat

echo 📊 Starting server...
start "Content Analysis API" cmd /k "python src\main.py"

echo.
echo ⏳ Waiting for server to start...
timeout /t 10 /nobreak >nul

echo.
echo 🧪 Testing server status...
curl -s http://localhost:8088/docs >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Server is running successfully!
    echo.
    echo 🌐 Server URL: http://localhost:8088
    echo 📚 API Docs: http://localhost:8088/docs
    echo.
    echo 💡 The YAMNet warnings should now be resolved.
    echo    Audio analysis will use enhanced fallback methods.
) else (
    echo ❌ Server failed to start or is not responding.
    echo    Check the server window for error messages.
)

echo.
echo Press any key to exit...
pause >nul
