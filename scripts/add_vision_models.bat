@echo off
echo ========================================
echo OLLAMA VISION MODELS INSTALLATION
echo ========================================
echo.
echo This script will install vision-capable AI models to your existing Ollama setup.
echo Total download size: ~19GB
echo.
echo Models to install:
echo - llava:13b (~7.3GB) - Best for detailed image analysis
echo - qwen2.5vl (~5.4GB) - Latest 2025 vision-language specialist  
echo - minicpm-v (~4.7GB) - Compact but powerful vision model
echo.
pause

echo.
echo [1/3] Installing LLaVA 13B (Best for detailed image analysis)...
echo ---------------------------------------------------------------
ollama pull llava:13b
if %errorlevel% neq 0 (
    echo ERROR: Failed to install llava:13b
    echo This model is essential for detailed image analysis.
    pause
    exit /b 1
)
echo ✓ LLaVA 13B installed successfully

echo.
echo [2/3] Installing Qwen2.5-VL (Latest 2025 vision specialist)...
echo ------------------------------------------------------------
ollama pull qwen2.5vl
if %errorlevel% neq 0 (
    echo ERROR: Failed to install qwen2.5vl
    echo This model provides advanced document analysis.
    pause
    exit /b 1
)
echo ✓ Qwen2.5-VL installed successfully

echo.
echo [3/3] Installing MiniCPM-V (Compact vision model)...
echo -------------------------------------------------------
ollama pull minicpm-v
if %errorlevel% neq 0 (
    echo ERROR: Failed to install minicpm-v
    echo This model provides efficient vision processing.
    pause
    exit /b 1
)
echo ✓ MiniCPM-V installed successfully

echo.
echo ========================================
echo INSTALLATION COMPLETE!
echo ========================================
echo.
echo Installed models:
ollama list | findstr /C:"llava" /C:"qwen2.5vl" /C:"minicpm-v"
echo.
echo Your Ollama setup now includes vision capabilities!
echo Next steps:
echo 1. Run the Python integration setup
echo 2. Update the Rust backend
echo 3. Test with your exam paper samples
echo.
echo Press any key to exit...
pause >nul