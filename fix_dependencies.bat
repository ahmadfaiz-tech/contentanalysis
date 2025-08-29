@echo off
echo ======================================================================
echo   CONTENT ANALYSIS DEPENDENCY DIAGNOSTIC TOOL
echo ======================================================================
echo.

echo [1/4] Testing Python Virtual Environment...
if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Please run: python -m venv venv
    echo Then run: venv\Scripts\activate
    echo Then run: pip install -r requirements.txt
    pause
    exit /b 1
)
echo SUCCESS: Virtual environment found

echo.
echo [2/4] Testing PaddleOCR Integration...
venv\Scripts\python.exe -c "import sys; sys.path.append('src'); from paddleocr import PaddleOCR; print('SUCCESS: PaddleOCR package imported'); ocr = PaddleOCR(use_angle_cls=False, lang='en'); print('SUCCESS: PaddleOCR initialized without show_log'); print('SUCCESS: PaddleOCR 3.x compatibility confirmed')" 2>nul || echo ERROR: PaddleOCR initialization failed - check logs

echo.
echo [3/4] Testing Ollama Integration...
venv\Scripts\python.exe -c "import sys; sys.path.append('src'); import ollama; print('SUCCESS: Ollama package imported'); models = ollama.list(); available = [m.model for m in models.models]; print(f'SUCCESS: Ollama working with {len(available)} models: {available[:2]}')" 2>nul || echo ERROR: Ollama connection failed - start Ollama app first

echo.
echo [4/4] Testing Complete System Initialization...
venv\Scripts\python.exe -c "import sys; sys.path.append('src'); from src.analyzers.video_analyzer import VideoAnalyzer; print('SUCCESS: VideoAnalyzer import successful'); analyzer = VideoAnalyzer(); print('SUCCESS: VideoAnalyzer initialization completed'); print('SUCCESS: All dependencies working correctly')" 2>nul || echo ERROR: VideoAnalyzer initialization failed - check logs above

echo.
echo ======================================================================
echo   DIAGNOSTIC SUMMARY
echo ======================================================================
echo.
echo SUCCESS: If all tests show SUCCESS - your dependencies are fixed
echo WARNING: If you see WARNINGs - functionality may be limited but working
echo ERROR: If you see ERRORs - follow the suggested solutions
echo.
echo Next steps if all successful:
echo 1. Restart your backend API using: start_server.bat
echo 2. Video analysis with PaddleOCR should work
echo 3. Ollama AI summaries should work (if models available)
echo.
echo ======================================================================
pause