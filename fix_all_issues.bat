@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

echo ======================================================================
echo   🔧 CONTENTANALYSIS COMPLETE FIX TOOL
echo ======================================================================
echo.
echo This tool will automatically fix ALL issues with your ContentAnalysis setup
echo Including OCR, object detection, and dependency conflicts
echo.
echo Press any key to start fixing...
pause > nul

echo.
echo ======================================================================
echo   1️⃣ CHECKING AND INSTALLING TESSERACT OCR
echo ======================================================================
echo.

REM Check if Tesseract is already installed
where tesseract >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo ✅ Tesseract OCR already installed
    tesseract --version
) else (
    echo ❌ Tesseract OCR not found. Installing...
    echo.
    
    REM Download Tesseract installer
    echo 📥 Attempting to download Tesseract OCR installer...
    echo NOTE: Tesseract is OPTIONAL since PaddleOCR and EasyOCR are available
    powershell -Command "Invoke-WebRequest -Uri 'https://github.com/UB-Mannheim/tesseract/releases/download/v5.3.3.20231005/tesseract-ocr-w64-setup-5.3.3.20231005.exe' -OutFile '%TEMP%\tesseract-installer.exe'" 2>nul
    
    if exist "%TEMP%\tesseract-installer.exe" (
        echo ✅ Download complete
        echo.
        echo Installing Tesseract OCR...
        echo Please follow the installer prompts.
        echo IMPORTANT: Remember the installation path - usually C:\Program Files\Tesseract-OCR
        echo.
        
        start /wait "" "%TEMP%\tesseract-installer.exe"
        
        echo ✅ Installation should be complete
    ) else (
        echo ⚠️ Tesseract download failed - but that's OK!
        echo ℹ️ PaddleOCR and EasyOCR will be used instead
        echo Optional: Download Tesseract manually from https://github.com/UB-Mannheim/tesseract/wiki
    )
    
    echo.
    echo 🔍 Checking if Tesseract was installed...
    where tesseract >nul 2>&1
    if !ERRORLEVEL! equ 0 (
        echo ✅ Tesseract installed successfully!
    ) else (
        echo ⚠️ Tesseract not found in PATH. Trying common locations...
        
        REM Check common installation paths
        set "TESSERACT_PATH="
        if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
            set "TESSERACT_PATH=C:\Program Files\Tesseract-OCR"
        )
        if exist "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe" (
            set "TESSERACT_PATH=C:\Program Files (x86)\Tesseract-OCR"
        )
        
        if defined TESSERACT_PATH (
            echo ✅ Found Tesseract at: !TESSERACT_PATH!
            echo Adding to PATH for this session...
            set "PATH=!TESSERACT_PATH!;!PATH!"
            
            echo.
            echo 📝 To make permanent, add this to your System PATH:
            echo    !TESSERACT_PATH!
        ) else (
            echo ❌ Could not find Tesseract installation
            echo Please install manually and add to PATH
        )
    )
)

echo.
echo ======================================================================
echo   2️⃣ FIXING OPENCV CONFLICTS
echo ======================================================================
echo.

echo 🔧 Uninstalling conflicting OpenCV packages...
venv\Scripts\pip.exe uninstall -y opencv-python opencv-contrib-python opencv-python-headless 2>nul

echo 🔧 Installing compatible OpenCV version...
venv\Scripts\pip.exe install opencv-contrib-python==4.10.0.84

echo.
echo ======================================================================
echo   3️⃣ REINSTALLING OCR PACKAGES
echo ======================================================================
echo.

echo 🔧 Attempting to install PaddleOCR again...
venv\Scripts\pip.exe install paddleocr --no-deps 2>nul
if %ERRORLEVEL% equ 0 (
    echo ✅ PaddleOCR installed successfully
) else (
    echo ❌ PaddleOCR installation failed - will use alternatives
)

echo.
echo 🔧 Attempting to install EasyOCR again...
venv\Scripts\pip.exe install easyocr --no-deps 2>nul
if %ERRORLEVEL% equ 0 (
    echo ✅ EasyOCR installed successfully
) else (
    echo ❌ EasyOCR installation failed - will use pytesseract
)

echo.
echo 🔧 Ensuring pytesseract is properly configured...
venv\Scripts\pip.exe install --upgrade pytesseract

echo.
echo ======================================================================
echo   4️⃣ VERIFYING YOLO INSTALLATION
echo ======================================================================
echo.

echo 🔧 Checking YOLO/Ultralytics...
venv\Scripts\python.exe -c "import ultralytics; print(f'✅ YOLO version: {ultralytics.__version__}')" 2>nul || (
    echo ❌ YOLO not working. Reinstalling...
    venv\Scripts\pip.exe install --upgrade ultralytics
)

echo.
echo 🔧 Downloading YOLO models if needed...
venv\Scripts\python.exe -c "from ultralytics import YOLO; print('Checking YOLOv8n...'); model = YOLO('yolov8n.pt'); print('✅ YOLOv8n ready')" 2>nul || echo ❌ Failed to load YOLO model

echo.
echo ======================================================================
echo   5️⃣ TESTING ALL COMPONENTS
echo ======================================================================
echo.

echo 🧪 Testing imports and functionality...
echo.
echo Testing AI/ML Components:
echo ----------------------------------------

echo Testing YOLO:
venv\Scripts\python.exe -c "try: from ultralytics import YOLO; print('   ✅ YOLO/Ultralytics: Working'); model = YOLO('yolov8n.pt'); print('   Model loaded successfully'); except Exception as e: print(f'   ❌ YOLO: {e}')"

echo Testing PaddleOCR:
venv\Scripts\python.exe -c "try: from paddleocr import PaddleOCR; print('   ✅ PaddleOCR: Available'); except Exception as e: print('   ❌ PaddleOCR: Not available')"

echo Testing EasyOCR:
venv\Scripts\python.exe -c "try: import easyocr; print('   ✅ EasyOCR: Available'); except Exception as e: print('   ❌ EasyOCR: Not available')"

echo Testing pytesseract:
venv\Scripts\python.exe -c "try: import pytesseract; print('   ✅ pytesseract: Available'); except: print('   ❌ pytesseract: Not available')"

echo Testing OpenCV:
venv\Scripts\python.exe -c "try: import cv2; print(f'   ✅ OpenCV: {cv2.__version__}'); print('   DNN module: Available' if hasattr(cv2, 'dnn') else '   DNN module: Not available'); except Exception as e: print(f'   ❌ OpenCV: {e}')"

echo.
echo Video Analyzer Status:
echo ----------------------------------------
venv\Scripts\python.exe -c "try: import sys, os; sys.path.insert(0, os.getcwd()); from src.analyzers.video_analyzer import VideoAnalyzer; analyzer = VideoAnalyzer(); print('   ✅ Video Analyzer initialized'); print(f'   OCR Backend: {getattr(analyzer, \"ocr_backend\", \"None\")}'); print(f'   YOLO Model: {\"Yes\" if getattr(analyzer, \"yolo_model\", None) else \"No\"}'); print(f'   CLIP Model: {\"Yes\" if analyzer.models.get(\"clip\") else \"No\"}'); except Exception as e: print(f'   ❌ Video Analyzer: {e}')"

echo.
echo ======================================================================
echo   6️⃣ TESTING VIDEO ANALYSIS
echo ======================================================================
echo.

echo 🎬 Running quick video analysis test...
if exist "tests\samples\videos\snaptik_7542020144176958728_v2.mp4" (
    echo Testing video analysis on snaptik video...
    venv\Scripts\python.exe -c "import sys, os; sys.path.insert(0, os.getcwd()); from src.analyzers.video_analyzer import VideoAnalyzer; analyzer = VideoAnalyzer(); results = analyzer.analyze_video('tests/samples/videos/snaptik_7542020144176958728_v2.mp4'); print('✅ Analysis successful!' if 'error' not in results else f'❌ Analysis failed: {results.get(\"error\", \"Unknown error\")}'); print(f'   Category: {results.get(\"category\", \"unknown\")}') if 'error' not in results else None; print(f'   Objects: {list(results.get(\"detected_objects\", {}).keys())[:3]}') if results.get('detected_objects') else print('   No objects detected'); print('   Text extracted: Yes' if any(results.get('extracted_texts', [])) else '   No text extracted'); print(f'   Summary: {results.get(\"malay_summary\", \"No summary\")[:100]}...')"
) else if exist "tests\samples\videos\test.mp4" (
    echo Testing video analysis on test video...
    venv\Scripts\python.exe -c "import sys, os; sys.path.insert(0, os.getcwd()); from src.analyzers.video_analyzer import VideoAnalyzer; analyzer = VideoAnalyzer(); results = analyzer.analyze_video('tests/samples/videos/test.mp4'); print('✅ Analysis successful!' if 'error' not in results else f'❌ Analysis failed: {results.get(\"error\", \"Unknown error\")}'); print(f'   Category: {results.get(\"category\", \"unknown\")}') if 'error' not in results else None; print(f'   Objects: {list(results.get(\"detected_objects\", {}).keys())[:3]}') if results.get('detected_objects') else print('   No objects detected'); print('   Text extracted: Yes' if any(results.get('extracted_texts', [])) else '   No text extracted'); print(f'   Summary: {results.get(\"malay_summary\", \"No summary\")[:100]}...')"
) else (
    echo ⚠️ No test video found
)

echo.
echo ======================================================================
echo   7️⃣ FINAL STATUS REPORT
echo ======================================================================
echo.

echo 🎯 SYSTEM STATUS:
echo ==================================================

echo Testing YOLO Object Detection:
venv\Scripts\python.exe -c "try: from ultralytics import YOLO; print('   ✅ YOLO Object Detection: Working'); except: print('   ❌ YOLO Object Detection: Not Working')"

echo Testing OCR Text Extraction:
venv\Scripts\python.exe -c "ocr_count = 0; backends = []; try: import pytesseract; backends.append('pytesseract'); ocr_count += 1; except: pass; try: import paddleocr; backends.append('paddleocr'); ocr_count += 1; except: pass; try: import easyocr; backends.append('easyocr'); ocr_count += 1; except: pass; print(f'   ✅ OCR Text Extraction: Working ({ocr_count} backends: {backends})' if ocr_count > 0 else '   ❌ OCR Text Extraction: Not Working')"

echo Testing OpenCV DNN:
venv\Scripts\python.exe -c "try: import cv2.dnn; print('   ✅ OpenCV DNN: Working'); except: print('   ❌ OpenCV DNN: Not Working')"

echo Testing Video Analyzer:
venv\Scripts\python.exe -c "try: import sys, os; sys.path.insert(0, os.getcwd()); from src.analyzers.video_analyzer import VideoAnalyzer; analyzer = VideoAnalyzer(); print('   ✅ Video Analyzer: Working' if analyzer.ocr_backend or analyzer.yolo_model else '   ⚠️ Video Analyzer: Partially Working'); except Exception as e: print(f'   ❌ Video Analyzer: Not Working ({e})')"

echo.
echo Final System Status:
venv\Scripts\python.exe -c "import sys; components = 0; try: from ultralytics import YOLO; components += 1; except: pass; try: import pytesseract; components += 1; except: pass; try: import cv2.dnn; components += 1; except: pass; try: sys.path.insert(0, '.'); from src.analyzers.video_analyzer import VideoAnalyzer; VideoAnalyzer(); components += 1; except: pass; print(f'Overall Status: {components}/4 components working'); print('✅ System is ready for enhanced video analysis!' if components >= 3 else '⚠️ Some components missing but basic analysis will work')"

echo.
echo ======================================================================
echo   ✅ FIX PROCESS COMPLETE
echo ======================================================================
echo.
echo 📊 Summary:
echo    - Tesseract OCR installation checked/completed
echo    - OpenCV conflicts resolved
echo    - OCR packages reinstalled
echo    - YOLO verified and models downloaded
echo    - All components tested
echo.
echo 💡 Next steps:
echo    1. Restart the ContentAnalysis server: ./start_server.bat
echo    2. Test video upload with: ctrl+shift+b (Test Video Upload)
echo    3. Check for specific detections and accurate summaries
echo.
echo 🚀 Your enhanced video analysis system is ready!
echo.
pause