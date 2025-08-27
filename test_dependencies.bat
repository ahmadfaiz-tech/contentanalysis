@echo off
chcp 65001 > nul
echo ======================================================================
echo   🔍 CONTENTANALYSIS DEPENDENCY DIAGNOSTIC TOOL
echo ======================================================================
echo.
echo 📅 Test Time: %date% %time%
echo 📁 Working Directory: %CD%
echo.

echo ======================================================================
echo   1️⃣ SYSTEM INFORMATION
echo ======================================================================
echo.
echo 🐍 Python Version in Virtual Environment:
venv\Scripts\python.exe --version 2>nul || echo "❌ Virtual environment Python not found"
echo.
echo 📦 Pip Version:
venv\Scripts\pip.exe --version 2>nul || echo "❌ Virtual environment Pip not found"
echo.
echo 🌐 System Python Version (Global):
python --version 2>nul || echo "❌ System Python not available in PATH"
echo.

echo ======================================================================
echo   2️⃣ PACKAGE INSTALLATION STATUS
echo ======================================================================
echo.
echo 🔍 Searching for PaddleOCR related packages:
venv\Scripts\pip.exe list | findstr /i paddle
if %ERRORLEVEL% neq 0 echo ❌ No paddle packages found
echo.
echo 🔍 Searching for YOLO/Ultralytics related packages:
venv\Scripts\pip.exe list | findstr /i ultra
if %ERRORLEVEL% neq 0 echo ❌ No ultralytics packages found
echo.
echo 🔍 All AI/ML related packages:
venv\Scripts\pip.exe list | findstr /i "torch opencv numpy pillow transformers"
echo.

echo ======================================================================
echo   3️⃣ DETAILED PACKAGE INFORMATION
echo ======================================================================
echo.
echo 📋 PaddlePaddle Package Details:
venv\Scripts\pip.exe show paddlepaddle 2>nul || echo ❌ paddlepaddle package not found
echo.
echo 📋 PaddleOCR Package Details:
venv\Scripts\pip.exe show paddleocr 2>nul || echo ❌ paddleocr package not found
echo.
echo 📋 Ultralytics Package Details:
venv\Scripts\pip.exe show ultralytics 2>nul || echo ❌ ultralytics package not found
echo.

echo ======================================================================
echo   4️⃣ IMPORT TESTING
echo ======================================================================
echo.
echo 🧪 Testing PaddleOCR Import:
venv\Scripts\python.exe -c "try: import paddleocr; print('✅ paddleocr imported successfully'); print(f'   Version: {paddleocr.__version__}' if hasattr(paddleocr, '__version__') else '   Version: unknown'); except ImportError as e: print(f'❌ paddleocr import failed: {e}'); except Exception as e: print(f'❌ paddleocr error: {e}')"
echo.
echo 🧪 Testing Ultralytics Import:
venv\Scripts\python.exe -c "try: import ultralytics; print('✅ ultralytics imported successfully'); print(f'   Version: {ultralytics.__version__}' if hasattr(ultralytics, '__version__') else '   Version: unknown'); except ImportError as e: print(f'❌ ultralytics import failed: {e}'); except Exception as e: print(f'❌ ultralytics error: {e}')"
echo.
echo 🧪 Testing Individual Components:
venv\Scripts\python.exe -c "try: from paddleocr import PaddleOCR; print('✅ PaddleOCR class import successful'); except ImportError as e: print(f'❌ PaddleOCR class import failed: {e}'); except Exception as e: print(f'❌ PaddleOCR class error: {e}')"
venv\Scripts\python.exe -c "try: from ultralytics import YOLO; print('✅ YOLO class import successful'); except ImportError as e: print(f'❌ YOLO class import failed: {e}'); except Exception as e: print(f'❌ YOLO class error: {e}')"
venv\Scripts\python.exe -c "try: import paddle; print('✅ PaddlePaddle backend available'); print(f'   Version: {paddle.__version__}' if hasattr(paddle, '__version__') else '   Version: unknown'); except ImportError as e: print(f'❌ PaddlePaddle backend failed: {e}'); except Exception as e: print(f'❌ PaddlePaddle backend error: {e}')"
echo.

echo ======================================================================
echo   5️⃣ PYTHON COMPATIBILITY CHECK  
echo ======================================================================
echo.
echo 🔍 Checking Python 3.13 Compatibility:
venv\Scripts\python.exe -c "import sys; print(f'🐍 Current Python: {sys.version}'); print(f'📍 Python Executable: {sys.executable}')"
venv\Scripts\python.exe -c "import importlib.util; packages = ['paddleocr', 'ultralytics', 'paddlepaddle']; [print(f'✅ {pkg} found at: {importlib.util.find_spec(pkg).origin}' if importlib.util.find_spec(pkg) else f'❌ {pkg} not found in Python path') for pkg in packages]"
echo.

echo ======================================================================
echo   6️⃣ SITE-PACKAGES VERIFICATION
echo ======================================================================
echo.
echo 📂 Checking site-packages directory:
venv\Scripts\python.exe -c "import site, os; sp = site.getsitepackages()[0] if site.getsitepackages() else 'Not found'; print(f'📁 Site-packages location: {sp}'); dirs = os.listdir(sp) if os.path.exists(sp) else []; paddle_dirs = [d for d in dirs if 'paddle' in d.lower()]; ultra_dirs = [d for d in dirs if 'ultra' in d.lower()]; print(f'🔍 Paddle dirs: {paddle_dirs}' if paddle_dirs else '❌ No paddle directories'); print(f'🔍 Ultra dirs: {ultra_dirs}' if ultra_dirs else '❌ No ultra directories')"
echo.

echo ======================================================================  
echo   7️⃣ REQUIREMENTS.TXT VERIFICATION
echo ======================================================================
echo.
echo 📄 Current requirements.txt content:
type requirements.txt | findstr /i "paddle ultra"
echo.
echo 🔍 Checking if requirements match installed packages:
venv\Scripts\pip.exe freeze | findstr /i "paddle ultra"
echo.

echo ======================================================================
echo   8️⃣ ALTERNATIVE SOLUTIONS CHECK
echo ======================================================================
echo.
echo 🔍 Checking for alternative OCR packages:
venv\Scripts\pip.exe list | findstr /i "tesseract easyocr pytesseract ocr"
echo.
echo 🔍 Checking for alternative object detection packages:  
venv\Scripts\pip.exe list | findstr /i "detectron yolo opencv"
echo.

echo ======================================================================
echo   9️⃣ INSTALLATION RECOMMENDATIONS
echo ======================================================================
echo.
venv\Scripts\python.exe -c "import sys; pv = sys.version_info; print('🎯 RECOMMENDATIONS:'); print(f'   Python {pv.major}.{pv.minor}.{pv.micro}'); print('⚠️  Python 3.13+ COMPATIBILITY ISSUES:' if pv >= (3, 13) else '✅ Python version should be compatible'); print('   - PaddlePaddle may not support Python 3.13 yet'); print('   - Ultralytics may have limited Python 3.13 support'); print('🔧 SUGGESTED FIXES:'); print('   1. Try pip install --pre paddlepaddle paddleocr ultralytics'); print('   2. Create new venv with Python 3.11/3.12'); print('   3. Use alternative packages (EasyOCR, OpenCV DNN)')"
echo.

echo ======================================================================
echo   🔟 ATTEMPTING PRE-RELEASE INSTALLATIONS (Python 3.13 Compatible)
echo ======================================================================
echo.
echo 🔧 Installing PaddlePaddle pre-release for Python 3.13...
echo    This may take a few minutes...
venv\Scripts\pip.exe install --pre paddlepaddle 2>nul
if %ERRORLEVEL% equ 0 (
    echo    ✅ PaddlePaddle pre-release installed successfully
) else (
    echo    ❌ PaddlePaddle pre-release installation failed
    echo    Trying CPU-specific version...
    venv\Scripts\pip.exe install paddlepaddle==2.6.0rc0 --index-url https://pypi.org/simple/ 2>nul
    if %ERRORLEVEL% equ 0 (
        echo    ✅ PaddlePaddle CPU version installed
    ) else (
        echo    ❌ All PaddlePaddle installation attempts failed
    )
)
echo.

echo 🔧 Installing PaddleOCR pre-release...
venv\Scripts\pip.exe install --pre paddleocr 2>nul
if %ERRORLEVEL% equ 0 (
    echo    ✅ PaddleOCR pre-release installed successfully
) else (
    echo    ❌ PaddleOCR pre-release installation failed
)
echo.

echo 🔧 Installing Ultralytics pre-release...
venv\Scripts\pip.exe install --pre ultralytics 2>nul
if %ERRORLEVEL% equ 0 (
    echo    ✅ Ultralytics pre-release installed successfully
) else (
    echo    ❌ Ultralytics pre-release installation failed
)
echo.

echo ======================================================================
echo   1️⃣1️⃣ ALTERNATIVE PACKAGES INSTALLATION (Fallback Options)
echo ======================================================================
echo.
echo 🔧 Installing EasyOCR (Python 3.13 compatible OCR alternative)...
venv\Scripts\pip.exe install easyocr 2>nul
if %ERRORLEVEL% equ 0 (
    echo    ✅ EasyOCR installed successfully
) else (
    echo    ❌ EasyOCR installation failed
    echo    Trying pytesseract as secondary fallback...
    venv\Scripts\pip.exe install pytesseract 2>nul
    if %ERRORLEVEL% equ 0 (
        echo    ✅ pytesseract installed as OCR fallback
    ) else (
        echo    ❌ All OCR alternatives failed
    )
)
echo.

echo 🔧 Checking OpenCV DNN for object detection...
venv\Scripts\python.exe -c "import cv2; print('✅ OpenCV DNN available for object detection') if hasattr(cv2, 'dnn') else print('❌ OpenCV DNN not available')"
echo.

echo 🔧 Installing supervision for better object tracking...
venv\Scripts\pip.exe install supervision 2>nul
if %ERRORLEVEL% equ 0 (
    echo    ✅ Supervision installed for enhanced detection
) else (
    echo    ❌ Supervision installation failed
)
echo.

echo ======================================================================
echo   1️⃣2️⃣ POST-INSTALLATION VERIFICATION
echo ======================================================================
echo.
echo 🧪 Re-testing imports after installation attempts...
echo.

echo Testing PaddleOCR:
venv\Scripts\python.exe -c "import paddleocr; print('   ✅ PaddleOCR now available!')" 2>nul || echo    ❌ PaddleOCR still not available

echo Testing Ultralytics:
venv\Scripts\python.exe -c "import ultralytics; print('   ✅ Ultralytics now available!')" 2>nul || echo    ❌ Ultralytics still not available

echo Testing EasyOCR:
venv\Scripts\python.exe -c "import easyocr; print('   ✅ EasyOCR available as alternative!')" 2>nul || echo    ❌ EasyOCR not available

echo Testing pytesseract:
venv\Scripts\python.exe -c "import pytesseract; print('   ✅ pytesseract available as fallback!')" 2>nul || echo    ❌ pytesseract not available

echo Testing OpenCV DNN:
venv\Scripts\python.exe -c "import cv2.dnn; print('   ✅ OpenCV DNN ready for object detection!')" 2>nul || echo    ❌ OpenCV DNN not available
echo.

echo 📋 Final Package Status:
venv\Scripts\pip.exe list | findstr /i "paddle ultra easy tesseract supervision"
echo.

echo ======================================================================
echo   ✅ INSTALLATION & DIAGNOSTIC COMPLETE  
echo ======================================================================
echo.
echo 📊 Summary:
echo    - Diagnostic completed
echo    - Installation attempts completed
echo    - Check above for what packages are now available
echo.
echo 💡 Next steps:
echo    1. Restart the ContentAnalysis server
echo    2. Test video analysis with available packages
echo    3. System will use whatever OCR/detection tools are available
echo.
echo 🚀 Ready to test enhanced video analysis!
echo.
pause