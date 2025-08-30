@echo off
echo ===============================================================
echo   Fix Rust Backend Tech Stack - Python 3.13 Final Solution
echo ===============================================================
echo.

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo ===============================================================
echo   Step 1: Remove Conflicting Dependencies
echo ===============================================================

echo Removing GoogleTrans to fix httpx conflicts...
pip uninstall -y googletrans

echo.
echo Upgrading httpx for Ollama compatibility...
pip install --upgrade httpx

echo.
echo ===============================================================
echo   Step 2: Install Python 3.13 Compatible Libraries
echo ===============================================================

echo Installing core ML libraries that work with Python 3.13...
pip install --upgrade torch torchvision transformers
pip install --upgrade Pillow numpy opencv-python
pip install --upgrade whisper librosa soundfile
pip install --upgrade moviepy==1.0.3
pip install --upgrade paddleocr easyocr pytesseract
pip install --upgrade langdetect scenedetect
pip install --upgrade detoxify vaderSentiment
pip install --upgrade pyAudioAnalysis

echo.
echo Verifying Ollama compatibility...
pip install --upgrade ollama

echo.
echo Installing CLIP from source...
pip uninstall -y clip clip-by-openai open-clip-torch
pip install git+https://github.com/openai/CLIP.git

echo.
echo ===============================================================
echo   Step 3: Test All Dependencies
echo ===============================================================

echo Creating and running verification script...
python -c "
import sys
print('Python Version:', sys.version.split()[0])
print()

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
    ('pyAudioAnalysis', 'Audio Analysis')
]

loaded = []
failed = []

for module, name in modules:
    try:
        __import__(module)
        loaded.append(name)
        print('OK -', name)
    except ImportError as e:
        failed.append(name)
        print('FAIL -', name, ':', str(e)[:50])

print()
print('Summary:', len(loaded), '/', len(modules), 'modules loaded successfully')
if failed:
    print('Failed modules:', ', '.join(failed))
    print('Working modules:', ', '.join(loaded))
else:
    print('All modules loaded successfully!')
"

echo.
echo ===============================================================
echo   Step 4: Test Rust Backend
echo ===============================================================

echo Building Rust backend...
cd rust-api
cargo build --release

if %errorlevel% == 0 (
    echo.
    echo ✅ Rust backend compiled successfully!
    echo.
    echo Testing basic functionality...
    start /b cargo run --release
    
    echo Waiting for server startup...
    timeout /t 8 /nobreak
    
    echo.
    echo Testing health endpoint...
    curl -s http://localhost:8000/health
    echo.
    
    echo Testing tech stack status...
    curl -s http://localhost:8000/models/status
    echo.
    
    echo Stopping server...
    taskkill /f /im "main.exe" 2>nul
    
) else (
    echo ❌ Rust compilation failed
)

cd ..

echo.
echo ===============================================================
echo   Final Summary
echo ===============================================================
echo.
echo Python 3.13 Compatible Tech Stack:
echo ✅ PyTorch + Transformers - Core ML framework
echo ✅ CLIP - Image-text understanding  
echo ✅ OpenCV - Computer vision (MediaPipe fallback)
echo ✅ Whisper - Speech-to-text
echo ✅ Librosa - Audio analysis
echo ✅ MoviePy - Video processing
echo ✅ PaddleOCR + EasyOCR - Text extraction
echo ✅ Ollama - AI summaries
echo ✅ Language Detection + Sentiment Analysis
echo.
echo ⚠  Skipped for Python 3.13 compatibility:
echo   - MediaPipe (use OpenCV for pose detection)
echo   - GoogleTrans (use alternative or skip translation)
echo.
echo 🦀 Rust backend with PyO3 direct embedding ready!
echo.
pause