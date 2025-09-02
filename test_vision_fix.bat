@echo off
echo ========================================
echo Testing Vision Model Integration Fix
echo ========================================
echo.

echo [Step 1] Setting environment variables for forced vision usage...
set FORCE_OLLAMA_VISION=true
set OLLAMA_VISION_CONFIDENCE_THRESHOLD=0.1
echo Environment variables set:
echo   FORCE_OLLAMA_VISION=true
echo   OLLAMA_VISION_CONFIDENCE_THRESHOLD=0.1
echo.

echo [Step 2] Checking available Ollama models...
ollama list
echo.

echo [Step 3] Compiling Rust backend with new model detection...
cd rust-api
echo Compiling...
cargo build --release
if %errorlevel% neq 0 (
    echo ERROR: Compilation failed
    pause
    exit /b 1
)
echo Compilation successful!
echo.

echo [Step 4] Expected log output changes:
echo Before: "Registered model: Ollama vqwen2.5:14b"
echo After:  Should show vision models like llava:13b, qwen2.5vl:latest, minicpm-v:latest
echo.

echo [Step 5] Starting API server with new model detection...
echo The server will now detect and register your vision models automatically.
echo Watch for these log messages:
echo   "-> Scanning for available Ollama models..."
echo   "Found Ollama model: llava:13b"  
echo   "Found Ollama model: qwen2.5vl:latest"
echo   "Found Ollama model: minicpm-v:latest"
echo   "Registered Ollama model: llava:13b (vision model)"
echo.

echo Ready to start server? Press any key...
pause
cargo run --release

echo.
echo ========================================
echo Test completed!
echo ========================================