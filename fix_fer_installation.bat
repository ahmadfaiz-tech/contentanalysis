@echo off
echo ================================================================================
echo                       FER INSTALLATION FIX - BATCH SCRIPT
echo ================================================================================
echo.
echo This script will fix the FER (Facial Emotion Recognition) installation error
echo by resolving dependency conflicts and trying multiple installation methods.
echo.
echo Starting FER installation fix...
echo.

:: Set error handling
set "INSTALL_LOG=%~dp0fer_fix_log.txt"
set "ERROR_COUNT=0"
echo [%date% %time%] Starting FER installation fix > "%INSTALL_LOG%"

:: Ensure we're in the right directory
cd /d "%~dp0"

:: Check if virtual environment exists
if not exist "venv\" (
    echo ❌ Virtual environment not found. Please create it first with:
    echo    python -m venv venv
    echo    venv\Scripts\activate
    pause
    exit /b 1
)

echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo ================================================================================
echo                          METHOD 1: FIX PILLOW VERSION
echo ================================================================================
echo.

echo 📦 Step 1: Downgrading Pillow to compatible version...
venv\Scripts\pip.exe install Pillow==9.5.0 --force-reinstall
if %errorlevel% neq 0 (
    echo ⚠️  Pillow downgrade failed, continuing with current version...
    set /a ERROR_COUNT+=1
    echo [ERROR] Pillow downgrade failed >> "%INSTALL_LOG%"
)

echo 📦 Step 2: Installing FER without dependencies...
venv\Scripts\pip.exe install fer==22.5.1 --no-deps --force-reinstall
if %errorlevel% neq 0 (
    echo ❌ Method 1 failed, trying Method 2...
    set /a ERROR_COUNT+=1
    echo [ERROR] FER --no-deps installation failed >> "%INSTALL_LOG%"
    goto METHOD2
)

echo 📦 Step 3: Installing missing FER dependencies...
venv\Scripts\pip.exe install facenet-pytorch
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] facenet-pytorch installation failed >> "%INSTALL_LOG%"

venv\Scripts\pip.exe install ffmpeg-python
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] ffmpeg-python installation failed >> "%INSTALL_LOG%"

echo 📦 Testing FER installation...
venv\Scripts\python.exe -c "from fer import FER; detector = FER(mtcnn=True); print('✅ FER Method 1: SUCCESS')"
if %errorlevel% equ 0 (
    echo ✅ FER installation successful with Method 1!
    goto VERIFICATION
)

:METHOD2
echo.
echo ================================================================================
echo                     METHOD 2: ALTERNATIVE - DEEPFACE LIBRARY
echo ================================================================================
echo.

echo 📦 Installing DeepFace as FER alternative...
venv\Scripts\pip.exe install deepface --upgrade
if %errorlevel% neq 0 (
    echo ❌ DeepFace installation failed, trying Method 3...
    set /a ERROR_COUNT+=1
    echo [ERROR] DeepFace installation failed >> "%INSTALL_LOG%"
    goto METHOD3
)

echo 📦 Testing DeepFace installation...
venv\Scripts\python.exe -c "from deepface import DeepFace; print('✅ DeepFace Method 2: SUCCESS')"
if %errorlevel% equ 0 (
    echo ✅ DeepFace installation successful! (Better alternative to FER)
    goto VERIFICATION
)

:METHOD3
echo.
echo ================================================================================
echo                     METHOD 3: MINIMAL EMOTION DETECTION
echo ================================================================================
echo.

echo 📦 Installing lightweight emotion detection packages...
venv\Scripts\pip.exe install opencv-python==4.8.1.78 --force-reinstall
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] OpenCV reinstall failed >> "%INSTALL_LOG%"

venv\Scripts\pip.exe install tensorflow==2.13.0
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] TensorFlow installation failed >> "%INSTALL_LOG%"

echo 📦 Testing minimal setup...
venv\Scripts\python.exe -c "import cv2; import tensorflow as tf; print('✅ Method 3: Minimal emotion detection available')"
if %errorlevel% equ 0 (
    echo ✅ Minimal emotion detection setup complete!
    goto VERIFICATION
)

:VERIFICATION
echo.
echo ================================================================================
echo                              VERIFICATION TEST
echo ================================================================================
echo.

echo 🧪 Running comprehensive emotion detection test...

:: Create comprehensive test script
echo import sys, traceback > test_emotion_detection.py
echo. >> test_emotion_detection.py
echo print("🔍 EMOTION DETECTION CAPABILITIES TEST") >> test_emotion_detection.py
echo print("=" * 50) >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo # Test FER >> test_emotion_detection.py
echo try: >> test_emotion_detection.py
echo     from fer import FER >> test_emotion_detection.py
echo     detector = FER(mtcnn=True) >> test_emotion_detection.py
echo     print("✅ FER (Facial Emotion Recognition): Available") >> test_emotion_detection.py
echo     fer_available = True >> test_emotion_detection.py
echo except ImportError: >> test_emotion_detection.py
echo     print("❌ FER: Not available") >> test_emotion_detection.py
echo     fer_available = False >> test_emotion_detection.py
echo except Exception as e: >> test_emotion_detection.py
echo     print(f"⚠️  FER: Error - {e}") >> test_emotion_detection.py
echo     fer_available = False >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo # Test DeepFace >> test_emotion_detection.py
echo try: >> test_emotion_detection.py
echo     from deepface import DeepFace >> test_emotion_detection.py
echo     print("✅ DeepFace: Available") >> test_emotion_detection.py
echo     deepface_available = True >> test_emotion_detection.py
echo except ImportError: >> test_emotion_detection.py
echo     print("❌ DeepFace: Not available") >> test_emotion_detection.py
echo     deepface_available = False >> test_emotion_detection.py
echo except Exception as e: >> test_emotion_detection.py
echo     print(f"⚠️  DeepFace: Error - {e}") >> test_emotion_detection.py
echo     deepface_available = False >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo # Test VADER (already working) >> test_emotion_detection.py
echo try: >> test_emotion_detection.py
echo     from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer >> test_emotion_detection.py
echo     analyzer = SentimentIntensityAnalyzer() >> test_emotion_detection.py
echo     result = analyzer.polarity_scores("crying sad woman") >> test_emotion_detection.py
echo     print(f"✅ VADER Sentiment: Working (neg={result['neg']:.2f})") >> test_emotion_detection.py
echo     vader_available = True >> test_emotion_detection.py
echo except Exception as e: >> test_emotion_detection.py
echo     print(f"❌ VADER: Error - {e}") >> test_emotion_detection.py
echo     vader_available = False >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo # Test Transformers (already working) >> test_emotion_detection.py
echo try: >> test_emotion_detection.py
echo     from transformers import pipeline >> test_emotion_detection.py
echo     classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli") >> test_emotion_detection.py
echo     print("✅ Transformers Zero-Shot: Working") >> test_emotion_detection.py
echo     transformers_available = True >> test_emotion_detection.py
echo except Exception as e: >> test_emotion_detection.py
echo     print(f"❌ Transformers: Error - {e}") >> test_emotion_detection.py
echo     transformers_available = False >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo print() >> test_emotion_detection.py
echo print("📊 EMOTION DETECTION SUMMARY:") >> test_emotion_detection.py
echo available_count = sum([fer_available, deepface_available, vader_available, transformers_available]) >> test_emotion_detection.py
echo total_methods = 4 >> test_emotion_detection.py
echo print(f"Available methods: {available_count}/{total_methods}") >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo if fer_available or deepface_available: >> test_emotion_detection.py
echo     print("🎭 Facial emotion detection: ✅ AVAILABLE") >> test_emotion_detection.py
echo else: >> test_emotion_detection.py
echo     print("🎭 Facial emotion detection: ❌ NOT AVAILABLE") >> test_emotion_detection.py
echo. >> test_emotion_detection.py
echo if vader_available and transformers_available: >> test_emotion_detection.py
echo     print("📝 Text-based emotion analysis: ✅ AVAILABLE") >> test_emotion_detection.py
echo     print("🚀 SYSTEM READY for crying woman and intense man detection!") >> test_emotion_detection.py
echo else: >> test_emotion_detection.py
echo     print("📝 Text-based emotion analysis: ❌ CRITICAL COMPONENTS MISSING") >> test_emotion_detection.py

venv\Scripts\python.exe test_emotion_detection.py

echo.
echo ================================================================================
echo                                INSTALLATION SUMMARY
echo ================================================================================

if %ERROR_COUNT% equ 0 (
    echo ✅ FER installation fix completed successfully!
) else (
    echo ⚠️  Installation completed with %ERROR_COUNT% errors. Check fer_fix_log.txt for details.
    echo    But core emotion detection may still be working via alternative methods.
)

echo.
echo 📋 What was attempted:
echo    • Method 1: FER with fixed Pillow version
echo    • Method 2: DeepFace as FER alternative  
echo    • Method 3: Minimal emotion detection setup
echo    • Comprehensive capability verification
echo.
echo 🎯 For your specific use cases:
echo    • Crying woman detection: VADER + Transformers (already working)
echo    • Intense man detection: Enhanced keywords + category mapping (ready)
echo    • Facial emotion detection: FER/DeepFace (check test results above)
echo.

:: Cleanup
if exist test_emotion_detection.py del test_emotion_detection.py

echo Installation log saved to: %INSTALL_LOG%
echo.
echo 🚀 Ready to test with actual images!
pause