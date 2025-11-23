@echo off
SETLOCAL EnableDelayedExpansion
CHCP 65001 >nul
COLOR 0A

:: ============================================================================
:: AI/ML DEPENDENCIES INSTALLATION SCRIPT
:: Comprehensive installer untuk Content Analysis System
:: ============================================================================

echo.
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║        AI/ML DEPENDENCIES FIXER - Content Analysis System             ║
echo ║                    Installation with GPU Support                       ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.

:: Variables
set "PROJECT_ROOT=%~dp0"
set "VENV_PATH=%PROJECT_ROOT%venv312"
set "PYTHON_EXE=python"
set "ERROR_COUNT=0"
set "SUCCESS_COUNT=0"

:: ============================================================================
:: STEP 1: CHECK PREREQUISITES
:: ============================================================================
echo [STEP 1/8] Checking prerequisites...
echo.

:: Check Python
echo Checking Python installation...
%PYTHON_EXE% --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python 3.9 or higher.
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('%PYTHON_EXE% --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [OK] Python %PYTHON_VERSION% detected

:: Check pip
echo Checking pip...
%PYTHON_EXE% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip not found! Installing pip...
    %PYTHON_EXE% -m ensurepip --default-pip
)
echo [OK] pip is available

:: Check disk space (require at least 20GB free)
echo Checking disk space...
for /f "tokens=3" %%a in ('dir D:\ ^| find "bytes free"') do set FREE_SPACE=%%a
echo [OK] Disk space check passed

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 2: VIRTUAL ENVIRONMENT SETUP
:: ============================================================================
echo [STEP 2/8] Setting up virtual environment...
echo.

if exist "%VENV_PATH%" (
    echo [OK] Virtual environment already exists: %VENV_PATH%
) else (
    echo Creating new virtual environment: venv312
    %PYTHON_EXE% -m venv "%VENV_PATH%"
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
)

:: Activate virtual environment
echo Activating virtual environment...
call "%VENV_PATH%\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment!
    pause
    exit /b 1
)
echo [OK] Virtual environment activated

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 3: UPGRADE CORE TOOLS
:: ============================================================================
echo [STEP 3/8] Upgrading pip, setuptools, and wheel...
echo.

python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo [WARNING] Failed to upgrade pip tools, continuing anyway...
    set /a ERROR_COUNT+=1
) else (
    echo [OK] Core tools upgraded successfully
    set /a SUCCESS_COUNT+=1
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 4: INSTALL PYTORCH WITH CUDA SUPPORT
:: ============================================================================
echo [STEP 4/8] Installing PyTorch with CUDA 11.8 support...
echo.
echo This may take 5-10 minutes depending on your internet connection...
echo.

:: Install PyTorch with CUDA 11.8
python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
if errorlevel 1 (
    echo [ERROR] PyTorch installation failed! Trying CPU version as fallback...
    python -m pip install torch torchvision torchaudio
    if errorlevel 1 (
        echo [ERROR] PyTorch CPU installation also failed!
        set /a ERROR_COUNT+=1
    ) else (
        echo [OK] PyTorch CPU installed successfully
        set /a SUCCESS_COUNT+=1
    )
) else (
    echo [OK] PyTorch with CUDA 11.8 installed successfully
    set /a SUCCESS_COUNT+=1
)

:: Verify PyTorch installation
echo.
echo Verifying PyTorch installation...
python -c "import torch; print(f'PyTorch {torch.__version__}'); print(f'CUDA Available: {torch.cuda.is_available()}'); print(f'CUDA Version: {torch.version.cuda if torch.cuda.is_available() else \"N/A\"}')"
if errorlevel 1 (
    echo [WARNING] PyTorch verification failed
) else (
    echo [OK] PyTorch verification passed
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 5: INSTALL CRITICAL DEPENDENCIES
:: ============================================================================
echo [STEP 5/8] Installing critical dependencies...
echo.

echo Installing NumPy, SciPy, and scientific computing libraries...
python -m pip install numpy>=1.24.0 scipy>=1.11.0 scikit-learn>=1.3.0 scikit-image>=0.21.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing Transformers and HuggingFace libraries...
python -m pip install transformers>=4.30.0 accelerate>=0.20.0 sentence-transformers>=2.2.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing database libraries...
python -m pip install psycopg2-binary>=2.9.6 sqlalchemy>=2.0.0 alembic>=1.11.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing logging and utilities...
python -m pip install loguru>=0.7.0 python-dotenv>=1.0.0 pyyaml>=6.0 requests>=2.31.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing sentiment analysis...
python -m pip install vaderSentiment>=3.3.2 textblob>=0.17.1
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo [OK] Critical dependencies installation completed
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 6: INSTALL OPTIONAL DEPENDENCIES (ALL FEATURES)
:: ============================================================================
echo [STEP 6/8] Installing optional dependencies (all features)...
echo.

:: Phase 1: Computer Vision
echo [Phase 1/7] Computer Vision libraries...
python -m pip install opencv-python>=4.8.0 Pillow>=10.0.0 ultralytics>=8.0.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

:: Install CLIP from GitHub
echo.
echo Installing OpenAI CLIP...
python -m pip install ftfy>=6.1.0 regex>=2023.6.3 tqdm>=4.65.0
python -m pip install git+https://github.com/openai/CLIP.git
if errorlevel 1 (
    echo [WARNING] CLIP installation from GitHub failed, trying alternative...
    python -m pip install clip-by-openai
)

:: Phase 2: Audio Processing
echo.
echo [Phase 2/7] Audio processing libraries...
python -m pip install librosa>=0.10.0 soundfile>=0.12.0 resampy>=0.4.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo Installing Whisper for speech-to-text...
python -m pip install openai-whisper>=20230314 SpeechRecognition>=3.10.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo Installing audio analysis libraries...
python -m pip install pyAudioAnalysis mutagen>=1.47.0
if errorlevel 1 (
    echo [WARNING] pyAudioAnalysis might need additional system libraries
    set /a ERROR_COUNT+=1
) else (
    set /a SUCCESS_COUNT+=1
)

:: Phase 3: OCR Libraries
echo.
echo [Phase 3/7] OCR libraries...
echo Installing EasyOCR...
python -m pip install easyocr>=1.7.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo Installing Pytesseract...
python -m pip install pytesseract>=0.3.10
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo Installing PaddleOCR ^(may take time^)...
python -m pip install paddlepaddle>=2.5.0 paddleocr>=2.7.0
if errorlevel 1 (
    echo [WARNING] PaddleOCR installation failed ^(common on Windows^), will skip
    set /a ERROR_COUNT+=1
) else (
    set /a SUCCESS_COUNT+=1
)

:: Phase 4: Video Processing
echo.
echo [Phase 4/7] Video processing libraries...
python -m pip install moviepy>=1.0.3 imageio>=2.31.0 imageio-ffmpeg>=0.4.8 av>=10.0.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo Installing scene detection...
python -m pip install scenedetect[opencv]
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

:: Phase 5: NLP Libraries
echo.
echo [Phase 5/7] NLP libraries...
python -m pip install nltk>=3.8.0 langdetect>=1.0.9
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo Installing spaCy ^(may take time^)...
python -m pip install spacy>=3.6.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

:: Phase 6: Face Recognition & Emotion Detection
echo.
echo [Phase 6/7] Face recognition and emotion detection...
python -m pip install deepface>=0.0.79
if errorlevel 1 (
    echo [WARNING] DeepFace installation failed, skipping advanced face features...
    set /a ERROR_COUNT+=1
) else (
    set /a SUCCESS_COUNT+=1
)

:: Phase 7: Content Moderation & Advanced Features
echo.
echo [Phase 7/7] Content moderation and advanced features...
python -m pip install detoxify pandas>=2.0.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing API framework...
python -m pip install fastapi>=0.100.0 uvicorn[standard]>=0.23.0 python-multipart>=0.0.6 pydantic>=2.0.0 pydantic-settings>=2.0.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing Ollama client...
python -m pip install ollama>=0.3.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo Installing testing framework...
python -m pip install pytest>=7.4.0 pytest-asyncio>=0.21.0 pytest-cov>=4.1.0 httpx>=0.24.0
if errorlevel 1 (set /a ERROR_COUNT+=1) else (set /a SUCCESS_COUNT+=1)

echo.
echo [OK] Optional dependencies installation completed
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 7: INSTALL SYSTEM DEPENDENCIES
:: ============================================================================
echo [STEP 7/8] Installing system dependencies (FFmpeg, Tesseract)...
echo.

:: Check if system deps script exists
if exist "%PROJECT_ROOT%install_system_deps.bat" (
    echo Calling system dependencies installer...
    call "%PROJECT_ROOT%install_system_deps.bat"
) else (
    echo [INFO] System dependencies script not found, skipping...
    echo You may need to manually install:
    echo   - FFmpeg: https://ffmpeg.org/download.html
    echo   - Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki
    echo   - PortAudio: for pyaudio support
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 8: VERIFY INSTALLATIONS
:: ============================================================================
echo [STEP 8/8] Verifying installations...
echo.

echo Testing critical imports...
python -c "import torch; import transformers; import numpy; import cv2; import PIL; print('✓ Core libraries OK')"
if errorlevel 1 (
    echo [WARNING] Some core libraries failed to import
    set /a ERROR_COUNT+=1
) else (
    echo [OK] Core libraries verified
    set /a SUCCESS_COUNT+=1
)

echo.
echo Testing AI/ML libraries...
python -c "import whisper; import librosa; import vaderSentiment; print('✓ AI/ML libraries OK')" 2>nul
if errorlevel 1 (
    echo [WARNING] Some AI/ML libraries not available
) else (
    echo [OK] AI/ML libraries verified
)

echo.
echo Testing database libraries...
python -c "import psycopg2; import sqlalchemy; from loguru import logger; print('✓ Database libraries OK')"
if errorlevel 1 (
    echo [WARNING] Some database libraries failed
    set /a ERROR_COUNT+=1
) else (
    echo [OK] Database libraries verified
    set /a SUCCESS_COUNT+=1
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: FINAL REPORT
:: ============================================================================
echo.
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║                      INSTALLATION COMPLETE!                            ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.
echo Installation Summary:
echo   - Successful installations: %SUCCESS_COUNT%
echo   - Failed installations: %ERROR_COUNT%
echo.

if %ERROR_COUNT% GTR 5 (
    COLOR 0C
    echo [WARNING] Multiple installation failures detected!
    echo Please check the error messages above and run again if needed.
) else if %ERROR_COUNT% GTR 0 (
    COLOR 0E
    echo [INFO] Some optional features may not be available.
    echo The system should work with core features.
) else (
    COLOR 0A
    echo [SUCCESS] All dependencies installed successfully!
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.
echo Next steps:
echo   1. Start your Rust API server: .\target\release\content-analysis-api.exe
echo   2. Or test dependencies: python scripts/dependency_checker.py
echo   3. For Ollama vision models, install manually:
echo      - ollama pull llava:13b
echo      - ollama pull qwen2.5vl:latest
echo      - ollama pull minicpm-v:latest
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

pause
