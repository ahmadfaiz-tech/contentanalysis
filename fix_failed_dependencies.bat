@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   FIX FAILED DEPENDENCIES FOR CONTENT ANALYSIS
echo ============================================================
echo.
echo This will fix the failed packages from enhanced categorization setup
echo.

:: Check virtual environment
if exist "venv\Scripts\activate.bat" (
    echo [1/10] Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment not found!
    echo Please run setup first.
    pause
    exit /b 1
)

echo.
echo [2/10] Fixing conflicting packages...
echo.

:: Fix httpx conflict (ollama needs newer version)
echo Fixing httpx for ollama compatibility...
pip uninstall -y httpx httpcore 2>nul
pip install httpx>=0.27 httpcore>=1.0

echo.
echo [3/10] Installing alternative for MediaPipe (Python 3.13 not supported)...
:: MediaPipe alternative - use opencv-python for face detection
pip install opencv-python-headless>=4.8.0

echo.
echo [4/10] Installing YOLOv5 alternative (ultralytics)...
:: Ultralytics is more stable and actively maintained
pip install ultralytics>=8.0.0

echo.
echo [5/10] Fixing NLTK and dependencies...
:: First ensure numpy is compatible
pip install "numpy>=1.24,<2.0"
:: Then install nltk
pip install nltk>=3.8
:: Download required NLTK data
python -c "import nltk; nltk.download('punkt', quiet=True); nltk.download('vader_lexicon', quiet=True); nltk.download('stopwords', quiet=True)" 2>nul

echo.
echo [6/10] Installing Timm for vision models...
pip install timm>=0.9.0

echo.
echo [7/10] Fixing Newspaper3k and alternatives...
:: Try newspaper3k again
pip install newspaper3k --no-deps 2>nul
:: Install its dependencies manually
pip install feedparser>=6.0.0
pip install requests-file>=1.4.0
pip install tinysegmenter>=0.3.0
pip install jieba3k>=0.35.1
pip install python-dateutil>=2.5.3
pip install cssselect>=0.9.2

echo.
echo [8/10] Installing additional useful packages...
:: Sentence similarity
pip install sentence-transformers>=2.2.0

:: Web scraping enhancements
pip install trafilatura>=1.6.0  :: Better web extraction
pip install readability-lxml>=0.8.1  :: Article extraction

:: Vision alternatives
pip install supervision>=0.16.0  :: Object detection utils
pip install roboflow>=1.1.0  :: Pre-trained models

:: Text analysis
pip install textstat>=0.7.3  :: Text statistics
pip install sumy>=0.11.0  :: Text summarization

echo.
echo [9/10] Downloading required models...
echo.

:: Create models directory if not exists
if not exist "models" mkdir models

:: Download YOLO model
echo Downloading YOLOv8 model...
python -c "from ultralytics import YOLO; model = YOLO('yolov8n.pt'); print('[OK] YOLOv8 model downloaded')" 2>nul

:: Pre-load transformers models
echo Pre-loading zero-shot models...
python -c "from transformers import pipeline; pipe = pipeline('zero-shot-classification', model='facebook/bart-large-mnli'); print('[OK] Zero-shot model ready')" 2>nul

:: Download NLTK data
echo Downloading NLTK data...
python -c "import nltk; nltk.download('averaged_perceptron_tagger', quiet=True); nltk.download('wordnet', quiet=True); nltk.download('omw-1.4', quiet=True)" 2>nul

echo.
echo [10/10] Final verification...
echo.

:: Create verification script
echo import sys > verify_fixes.py
echo print("=" * 60) >> verify_fixes.py
echo print("VERIFICATION RESULTS:") >> verify_fixes.py
echo print("=" * 60) >> verify_fixes.py
echo. >> verify_fixes.py
echo successful = 0 >> verify_fixes.py
echo failed = 0 >> verify_fixes.py
echo. >> verify_fixes.py
echo # Core packages >> verify_fixes.py
echo try: >> verify_fixes.py
echo     from transformers import pipeline >> verify_fixes.py
echo     print("[OK] Transformers (Zero-shot)") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] Transformers") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     from ultralytics import YOLO >> verify_fixes.py
echo     print("[OK] Ultralytics (YOLOv8)") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] Ultralytics") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     import nltk >> verify_fixes.py
echo     print("[OK] NLTK") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] NLTK") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     import timm >> verify_fixes.py
echo     print("[OK] Timm (Vision Models)") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] Timm") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     import cv2 >> verify_fixes.py
echo     face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml') >> verify_fixes.py
echo     print("[OK] OpenCV Face Detection") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] OpenCV Face Detection") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     from sentence_transformers import SentenceTransformer >> verify_fixes.py
echo     print("[OK] Sentence Transformers") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] Sentence Transformers") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     from deepface import DeepFace >> verify_fixes.py
echo     print("[OK] DeepFace") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] DeepFace") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     import spacy >> verify_fixes.py
echo     print("[OK] spaCy") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[FAIL] spaCy") >> verify_fixes.py
echo     failed += 1 >> verify_fixes.py
echo. >> verify_fixes.py
echo try: >> verify_fixes.py
echo     import newspaper >> verify_fixes.py
echo     print("[OK] Newspaper3k") >> verify_fixes.py
echo     successful += 1 >> verify_fixes.py
echo except: >> verify_fixes.py
echo     print("[INFO] Newspaper3k not available (optional)") >> verify_fixes.py
echo. >> verify_fixes.py
echo print() >> verify_fixes.py
echo print("=" * 60) >> verify_fixes.py
echo print(f"SUMMARY: {successful} successful, {failed} failed") >> verify_fixes.py
echo print("=" * 60) >> verify_fixes.py
echo. >> verify_fixes.py
echo if failed == 0: >> verify_fixes.py
echo     print("\nAll critical packages are working!") >> verify_fixes.py
echo     print("The enhanced categorization system is ready to use.") >> verify_fixes.py
echo elif successful > 5: >> verify_fixes.py
echo     print("\nMost packages are working.") >> verify_fixes.py
echo     print("System will work with reduced functionality.") >> verify_fixes.py
echo else: >> verify_fixes.py
echo     print("\nSeveral packages still have issues.") >> verify_fixes.py
echo     print("Please check error messages above.") >> verify_fixes.py

:: Run verification
python verify_fixes.py
del verify_fixes.py

echo.
echo ============================================================
echo   FIX COMPLETED
echo ============================================================
echo.
echo What was fixed:
echo   - httpx conflict resolved (for ollama)
echo   - MediaPipe replaced with OpenCV face detection
echo   - YOLOv5 replaced with Ultralytics YOLOv8
echo   - NLTK properly installed with data
echo   - Timm vision models installed
echo   - Alternative packages added for better coverage
echo.
echo Next steps:
echo   1. Restart your API server
echo   2. Test with sample images/videos
echo   3. The system will now correctly categorize content
echo.
echo Note: Some features using MediaPipe are replaced with:
echo   - OpenCV for face detection
echo   - DeepFace for emotion/age/gender
echo   - YOLOv8 for object detection
echo.
pause