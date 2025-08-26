@echo off
REM Manual installation for missing dependencies
REM Run this in Windows PowerShell, not WSL

echo ================================================================================
echo                Installing Missing Dependencies
echo ================================================================================

REM Activate virtual environment
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate virtual environment!
    echo Make sure you run this from the project root directory
    pause
    exit /b 1
)

echo [STEP 1] Installing MoviePy and video processing dependencies...
pip install moviepy>=1.0.3
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install moviepy
)

echo [STEP 2] Installing ImageIO dependencies...
pip install imageio>=2.31.0
pip install imageio-ffmpeg>=0.4.8
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install imageio dependencies
)

echo [STEP 3] Installing AV (Python bindings for FFmpeg)...
pip install av>=10.0.0
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install av
)

echo [STEP 4] Installing remaining dependencies from requirements.txt...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [WARNING] Some dependencies may have failed to install
)

echo [STEP 5] Installing CLIP from GitHub...
pip install git+https://github.com/openai/CLIP.git
if %errorlevel% neq 0 (
    echo [WARNING] Failed to install CLIP from GitHub, trying alternative...
    pip install openai-clip
    if %errorlevel% neq 0 (
        echo [WARNING] CLIP installation failed, will use transformers alternative
    )
)

echo.
echo [SUCCESS] Dependency installation completed!
echo.
echo Now try running: start_server.bat
echo Or manually: python src/main.py server
echo.
pause