@echo off
REM ================================================================================
REM Quick Python Dependencies Check
REM ================================================================================
REM Purpose: Fast check for critical dependencies only
REM ================================================================================

setlocal enabledelayedexpansion

set "PYTHON_EXE=D:\Projects\contentanalysis\venv312\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
    echo ERROR: Python not found at %PYTHON_EXE%
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo  QUICK DEPENDENCY CHECK
echo ================================================================================
echo.

echo Python Version:
"%PYTHON_EXE%" --version
echo.

echo --------------------------------------------------------------------------------
echo Testing Critical Dependencies (same as Rust code checks):
echo --------------------------------------------------------------------------------
echo.

REM Test each critical dependency
echo [1/4] Testing PyTorch (torch)...
"%PYTHON_EXE%" -c "import torch; print('  OK - Version:', torch.__version__)" 2>&1
if !errorlevel! neq 0 (
    echo   FAILED - PyTorch not working
    set "PYTORCH_FAIL=1"
)
echo.

echo [2/4] Testing Transformers...
"%PYTHON_EXE%" -c "import transformers; print('  OK - Version:', transformers.__version__)" 2>&1
if !errorlevel! neq 0 (
    echo   FAILED - Transformers not working
    set "TRANSFORMERS_FAIL=1"
)
echo.

echo [3/4] Testing NumPy...
"%PYTHON_EXE%" -c "import numpy; print('  OK - Version:', numpy.__version__)" 2>&1
if !errorlevel! neq 0 (
    echo   FAILED - NumPy not working
    set "NUMPY_FAIL=1"
)
echo.

echo [4/4] Testing VADER Sentiment...
"%PYTHON_EXE%" -c "from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer; print('  OK - VADER Sentiment loaded')" 2>&1
if !errorlevel! neq 0 (
    echo   FAILED - VADER Sentiment not working
    set "VADER_FAIL=1"
)
echo.

echo --------------------------------------------------------------------------------
echo Testing Optional Dependencies:
echo --------------------------------------------------------------------------------
echo.

echo Testing OpenCV (cv2)...
"%PYTHON_EXE%" -c "import cv2; print('  OK - Version:', cv2.__version__)" 2>&1 || echo   Not installed (optional)
echo.

echo Testing Librosa...
"%PYTHON_EXE%" -c "import librosa; print('  OK - Version:', librosa.__version__)" 2>&1 || echo   Not installed (optional)
echo.

echo Testing pyAudioAnalysis...
"%PYTHON_EXE%" -c "import pyAudioAnalysis; print('  OK - pyAudioAnalysis loaded')" 2>&1 || echo   Not installed (optional)
echo.

echo Testing Pillow (PIL)...
"%PYTHON_EXE%" -c "import PIL; print('  OK - Version:', PIL.__version__)" 2>&1 || echo   Not installed (optional)
echo.

echo Testing langdetect...
"%PYTHON_EXE%" -c "import langdetect; print('  OK - langdetect loaded')" 2>&1 || echo   Not installed (optional)
echo.

echo ================================================================================
echo SUMMARY:
echo ================================================================================
echo.

if defined PYTORCH_FAIL (
    echo CRITICAL: PyTorch is NOT working
    echo   Install: venv312\Scripts\pip.exe install torch torchvision
    echo.
)

if defined TRANSFORMERS_FAIL (
    echo CRITICAL: Transformers is NOT working
    echo   Install: venv312\Scripts\pip.exe install transformers
    echo.
)

if defined NUMPY_FAIL (
    echo CRITICAL: NumPy is NOT working
    echo   Install: venv312\Scripts\pip.exe install numpy
    echo.
)

if defined VADER_FAIL (
    echo CRITICAL: VADER Sentiment is NOT working
    echo   Install: venv312\Scripts\pip.exe install vaderSentiment
    echo.
)

if not defined PYTORCH_FAIL if not defined TRANSFORMERS_FAIL if not defined NUMPY_FAIL if not defined VADER_FAIL (
    echo All critical dependencies are working!
    echo.
    echo If Rust still shows MISSING, the issue is likely:
    echo   1. Rust is using a different Python interpreter
    echo   2. PyO3 configuration issue
    echo   3. Need to rebuild: cargo clean ^&^& cargo build
    echo.
)

echo For detailed diagnosis, run: diagnose_python_deps.bat
echo.
pause
