@echo off
echo ===============================================================
echo   Fix Rust Backend Dependencies - Complete Tech Stack Setup
echo ===============================================================
echo.

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo ===============================================================
echo   Step 1: Fix CLIP Installation
echo ===============================================================

echo Uninstalling existing CLIP installations...
pip uninstall -y clip clip-by-openai open-clip-torch

echo.
echo Installing CLIP from OpenAI GitHub (official)...
pip install git+https://github.com/openai/CLIP.git

echo.
echo Verifying CLIP installation...
python -c "import clip; print('✅ CLIP installed successfully:', clip.available_models()[:3])"

echo.
echo ===============================================================
echo   Step 2: Install Missing Analysis Dependencies  
echo ===============================================================

echo Installing language detection...
pip install langdetect

echo Installing scene detection for videos...
pip install scenedetect[opencv]

echo Installing NSFW content detection...
pip install detoxify

echo Installing sentiment analysis...
pip install vaderSentiment

echo Installing translation services...
pip install googletrans==4.0.0rc1

echo.
echo ===============================================================
echo   Step 3: Fix MoviePy Issues
echo ===============================================================

echo Uninstalling problematic MoviePy...
pip uninstall -y moviepy

echo Installing compatible MoviePy version...
pip install moviepy==1.0.3

echo Verifying MoviePy installation...
python -c "from moviepy.editor import VideoFileClip; print('✅ MoviePy VideoFileClip imported successfully')"

echo.
echo ===============================================================
echo   Step 4: Fix Audio Analysis Dependencies
echo ===============================================================

echo Installing pyAudioAnalysis for advanced audio features...
pip install pyAudioAnalysis

echo Installing additional audio processing libraries...
pip install librosa soundfile resampy

echo.
echo ===============================================================
echo   Step 5: Fix OCR and Computer Vision
echo ===============================================================

echo Installing MediaPipe for pose detection...
pip install mediapipe

echo Updating OpenCV to latest compatible version...
pip install --upgrade opencv-python

echo Installing additional NLP libraries...
pip install textblob spacy

echo.
echo ===============================================================
echo   Step 6: Verification Tests
echo ===============================================================

echo.
echo Testing all imports...
python -c "
import sys
print('🐍 Python Version:', sys.version.split()[0])
print()

# Test each module
modules = [
    ('torch', 'PyTorch'),
    ('transformers', 'Transformers'), 
    ('clip', 'CLIP'),
    ('cv2', 'OpenCV'),
    ('PIL', 'Pillow'),
    ('numpy', 'NumPy'),
    ('whisper', 'Whisper'),
    ('librosa', 'Librosa'),
    ('moviepy.editor', 'MoviePy'),
    ('paddleocr', 'PaddleOCR'),
    ('easyocr', 'EasyOCR'),
    ('pytesseract', 'Pytesseract'),
    ('langdetect', 'Language Detection'),
    ('ollama', 'Ollama'),
    ('scenedetect', 'Scene Detection'),
    ('detoxify', 'NSFW Detection'),
    ('vaderSentiment', 'Sentiment Analysis'),
    ('googletrans', 'Translation'),
    ('mediapipe', 'MediaPipe'),
]

loaded = []
failed = []

for module, name in modules:
    try:
        __import__(module)
        loaded.append(name)
        print(f'✅ {name}')
    except ImportError as e:
        failed.append(f'{name}: {e}')
        print(f'❌ {name}: {e}')

print()
print(f'📊 Summary: {len(loaded)}/{len(modules)} modules loaded successfully')
if failed:
    print('❌ Failed modules:')
    for f in failed:
        print(f'   - {f}')
"

echo.
echo ===============================================================
echo   Installation Complete!
echo ===============================================================
echo.
echo Now test Rust backend dengan:
echo   1. Run task: "🦀 Start Rust Backend (All Tech Stacks)"
echo   2. Check status: "📊 Check Rust Tech Stack Status"
echo.
echo If all dependencies installed successfully, Rust backend akan
echo dapat load SEMUA tech stack via embedded Python!
echo.
pause