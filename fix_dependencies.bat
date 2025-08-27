@echo off
chcp 65001 > nul

echo ======================================================================
echo   🔧 FIXING MISSING DEPENDENCIES
echo ======================================================================
echo.
echo Installing missing dependencies for PaddleOCR and EasyOCR...
echo.

echo 🔧 Installing scikit-image (for EasyOCR)...
venv\Scripts\pip.exe install scikit-image
if %ERRORLEVEL% equ 0 (
    echo ✅ scikit-image installed successfully
) else (
    echo ❌ scikit-image installation failed
)

echo.
echo 🔧 Installing paddlex (for PaddleOCR)...
venv\Scripts\pip.exe install paddlex
if %ERRORLEVEL% equ 0 (
    echo ✅ paddlex installed successfully
) else (
    echo ❌ paddlex installation failed
)

echo.
echo ======================================================================
echo   ✅ DEPENDENCY FIX COMPLETE
echo ======================================================================
echo.
echo Restart the server to see the improvements:
echo   ./start_server.bat
echo.
pause