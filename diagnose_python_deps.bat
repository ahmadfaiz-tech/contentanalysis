@echo off
REM ================================================================================
REM Python Dependencies Diagnostic Script
REM ================================================================================
REM Purpose: Diagnose why Python dependencies show as MISSING in Rust logs
REM         even though they are installed
REM ================================================================================

setlocal enabledelayedexpansion

echo.
echo ================================================================================
echo  PYTHON DEPENDENCIES DIAGNOSTIC TOOL
echo ================================================================================
echo.
echo Starting diagnostic at %date% %time%
echo.

REM Set colors for output (if supported)
set "RED=[91m"
set "GREEN=[92m"
set "YELLOW=[93m"
set "BLUE=[94m"
set "RESET=[0m"

REM ================================================================================
REM SECTION 1: Environment Setup
REM ================================================================================

echo ================================================================================
echo SECTION 1: ENVIRONMENT SETUP
echo ================================================================================
echo.

set "PROJECT_ROOT=D:\Projects\contentanalysis"
set "VENV312=%PROJECT_ROOT%\venv312"
set "PYTHON_EXE=%VENV312%\Scripts\python.exe"
set "PIP_EXE=%VENV312%\Scripts\pip.exe"

echo Project Root: %PROJECT_ROOT%
echo Virtual Env:  %VENV312%
echo Python Exe:   %PYTHON_EXE%
echo Pip Exe:      %PIP_EXE%
echo.

REM Check if venv312 exists
if not exist "%VENV312%" (
    echo %RED%ERROR: venv312 directory not found!%RESET%
    echo Expected location: %VENV312%
    echo Please create virtual environment first.
    pause
    exit /b 1
)

if not exist "%PYTHON_EXE%" (
    echo %RED%ERROR: Python executable not found in venv312!%RESET%
    echo Expected location: %PYTHON_EXE%
    pause
    exit /b 1
)

echo %GREEN%OK: Virtual environment found%RESET%
echo.

REM ================================================================================
REM SECTION 2: Python Version Check
REM ================================================================================

echo ================================================================================
echo SECTION 2: PYTHON VERSION CHECK
echo ================================================================================
echo.

echo Checking Python version...
"%PYTHON_EXE%" --version
echo.

echo Checking Python executable location...
"%PYTHON_EXE%" -c "import sys; print('Executable:', sys.executable)"
echo.

echo Checking Python prefix...
"%PYTHON_EXE%" -c "import sys; print('Prefix:', sys.prefix)"
echo.

REM ================================================================================
REM SECTION 3: sys.path Configuration
REM ================================================================================

echo ================================================================================
echo SECTION 3: PYTHON sys.path CONFIGURATION
echo ================================================================================
echo.

echo Current Python sys.path:
"%PYTHON_EXE%" -c "import sys; import pprint; pprint.pprint(sys.path)"
echo.

echo Checking if venv312 site-packages is in sys.path...
"%PYTHON_EXE%" -c "import sys; sp = '%VENV312%\\Lib\\site-packages'; print('Found in sys.path:', sp in sys.path or sp.lower() in [p.lower() for p in sys.path])"
echo.

REM ================================================================================
REM SECTION 4: Installed Packages List
REM ================================================================================

echo ================================================================================
echo SECTION 4: INSTALLED PACKAGES LIST
echo ================================================================================
echo.

echo All installed packages in venv312:
echo.
"%PIP_EXE%" list
echo.

echo Saving package list to diagnose_packages.txt...
"%PIP_EXE%" list > diagnose_packages.txt
echo %GREEN%Saved to: diagnose_packages.txt%RESET%
echo.

REM ================================================================================
REM SECTION 5: Critical Dependencies Check
REM ================================================================================

echo ================================================================================
echo SECTION 5: CRITICAL DEPENDENCIES CHECK
echo ================================================================================
echo.

set "CRITICAL_DEPS=torch torchvision transformers numpy opencv-python pillow librosa pyAudioAnalysis vaderSentiment langdetect"

echo Checking if critical packages are installed...
echo.

for %%D in (%CRITICAL_DEPS%) do (
    echo Checking: %%D
    "%PIP_EXE%" show %%D > nul 2>&1
    if !errorlevel! equ 0 (
        echo   %GREEN%[INSTALLED]%RESET% %%D
    ) else (
        echo   %RED%[MISSING]%RESET% %%D
    )
)
echo.

REM ================================================================================
REM SECTION 6: Detailed Package Information
REM ================================================================================

echo ================================================================================
echo SECTION 6: DETAILED PACKAGE INFORMATION
echo ================================================================================
echo.

for %%D in (%CRITICAL_DEPS%) do (
    echo --------------------------------------------------------------------------------
    echo Package: %%D
    echo --------------------------------------------------------------------------------
    "%PIP_EXE%" show %%D 2>&1
    echo.
)

REM ================================================================================
REM SECTION 7: Import Tests
REM ================================================================================

echo ================================================================================
echo SECTION 7: PYTHON IMPORT TESTS
echo ================================================================================
echo.

echo Testing imports for each critical dependency...
echo This matches exactly what the Rust code does with PyO3
echo.

REM Create temporary Python script for import testing
set "TEST_SCRIPT=%TEMP%\test_imports.py"
echo import sys > "%TEST_SCRIPT%"
echo import traceback >> "%TEST_SCRIPT%"
echo. >> "%TEST_SCRIPT%"
echo print("=" * 80) >> "%TEST_SCRIPT%"
echo print("IMPORT TEST RESULTS") >> "%TEST_SCRIPT%"
echo print("=" * 80) >> "%TEST_SCRIPT%"
echo print() >> "%TEST_SCRIPT%"
echo. >> "%TEST_SCRIPT%"
echo modules = [ >> "%TEST_SCRIPT%"
echo     ("torch", "PyTorch", True), >> "%TEST_SCRIPT%"
echo     ("torchvision", "TorchVision", False), >> "%TEST_SCRIPT%"
echo     ("transformers", "Transformers", True), >> "%TEST_SCRIPT%"
echo     ("numpy", "NumPy", True), >> "%TEST_SCRIPT%"
echo     ("cv2", "OpenCV", False), >> "%TEST_SCRIPT%"
echo     ("PIL", "Pillow", False), >> "%TEST_SCRIPT%"
echo     ("clip", "CLIP", False), >> "%TEST_SCRIPT%"
echo     ("whisper", "Whisper", False), >> "%TEST_SCRIPT%"
echo     ("librosa", "Librosa", False), >> "%TEST_SCRIPT%"
echo     ("pyAudioAnalysis", "Audio Analysis", False), >> "%TEST_SCRIPT%"
echo     ("paddleocr", "PaddleOCR", False), >> "%TEST_SCRIPT%"
echo     ("easyocr", "EasyOCR", False), >> "%TEST_SCRIPT%"
echo     ("pytesseract", "Pytesseract", False), >> "%TEST_SCRIPT%"
echo     ("vaderSentiment", "VADER Sentiment", True), >> "%TEST_SCRIPT%"
echo     ("textblob", "TextBlob", False), >> "%TEST_SCRIPT%"
echo     ("spacy", "spaCy", False), >> "%TEST_SCRIPT%"
echo     ("nltk", "NLTK", False), >> "%TEST_SCRIPT%"
echo     ("moviepy", "MoviePy", False), >> "%TEST_SCRIPT%"
echo     ("scenedetect", "Scene Detection", False), >> "%TEST_SCRIPT%"
echo     ("langdetect", "Language Detection", False), >> "%TEST_SCRIPT%"
echo     ("ollama", "Ollama", False), >> "%TEST_SCRIPT%"
echo     ("detoxify", "NSFW Detection", False), >> "%TEST_SCRIPT%"
echo     ("fer", "Facial Emotion Recognition", False), >> "%TEST_SCRIPT%"
echo ] >> "%TEST_SCRIPT%"
echo. >> "%TEST_SCRIPT%"
echo loaded_count = 0 >> "%TEST_SCRIPT%"
echo critical_missing = [] >> "%TEST_SCRIPT%"
echo. >> "%TEST_SCRIPT%"
echo for module_name, display_name, is_critical in modules: >> "%TEST_SCRIPT%"
echo     try: >> "%TEST_SCRIPT%"
echo         __import__(module_name) >> "%TEST_SCRIPT%"
echo         print(f"✅ {display_name:<25} LOADED") >> "%TEST_SCRIPT%"
echo         loaded_count += 1 >> "%TEST_SCRIPT%"
echo     except Exception as e: >> "%TEST_SCRIPT%"
echo         if is_critical: >> "%TEST_SCRIPT%"
echo             print(f"❌ {display_name:<25} MISSING (CRITICAL)") >> "%TEST_SCRIPT%"
echo             print(f"   Error: {type(e).__name__}: {e}") >> "%TEST_SCRIPT%"
echo             critical_missing.append(display_name) >> "%TEST_SCRIPT%"
echo         else: >> "%TEST_SCRIPT%"
echo             print(f"⚠️  {display_name:<25} NOT AVAILABLE (optional)") >> "%TEST_SCRIPT%"
echo. >> "%TEST_SCRIPT%"
echo print() >> "%TEST_SCRIPT%"
echo print("=" * 80) >> "%TEST_SCRIPT%"
echo print(f"📊 AI DEPENDENCY SUMMARY: {loaded_count}/{len(modules)} modules loaded ({loaded_count*100/len(modules):.1f}%%)") >> "%TEST_SCRIPT%"
echo if critical_missing: >> "%TEST_SCRIPT%"
echo     print(f"⚠️  MISSING CRITICAL DEPENDENCIES: {', '.join(critical_missing)}") >> "%TEST_SCRIPT%"
echo else: >> "%TEST_SCRIPT%"
echo     print("✅ All critical dependencies loaded successfully!") >> "%TEST_SCRIPT%"
echo print("=" * 80) >> "%TEST_SCRIPT%"

echo Running import tests...
"%PYTHON_EXE%" "%TEST_SCRIPT%"
echo.

REM ================================================================================
REM SECTION 8: Deep Dive for Missing Critical Dependencies
REM ================================================================================

echo ================================================================================
echo SECTION 8: DEEP DIVE FOR CRITICAL DEPENDENCIES
echo ================================================================================
echo.

echo Testing PyTorch (torch)...
echo --------------------------------------------------------------------------------
"%PYTHON_EXE%" -c "import torch; print('Version:', torch.__version__); print('CUDA Available:', torch.cuda.is_available()); print('Install Path:', torch.__file__)" 2>&1
echo.

echo Testing Transformers...
echo --------------------------------------------------------------------------------
"%PYTHON_EXE%" -c "import transformers; print('Version:', transformers.__version__); print('Install Path:', transformers.__file__)" 2>&1
echo.

echo Testing NumPy...
echo --------------------------------------------------------------------------------
"%PYTHON_EXE%" -c "import numpy; print('Version:', numpy.__version__); print('Install Path:', numpy.__file__)" 2>&1
echo.

echo Testing VADER Sentiment...
echo --------------------------------------------------------------------------------
"%PYTHON_EXE%" -c "from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer; analyzer = SentimentIntensityAnalyzer(); result = analyzer.polarity_scores('This is a test'); print('Test Result:', result)" 2>&1
echo.

REM ================================================================================
REM SECTION 9: PyO3 Compatibility Check
REM ================================================================================

echo ================================================================================
echo SECTION 9: PyO3 COMPATIBILITY CHECK
echo ================================================================================
echo.

echo Checking Python ABI version (for PyO3 abi3-py39 compatibility)...
"%PYTHON_EXE%" -c "import sys; print('Python Version:', sys.version); print('ABI Version:', sys.abiflags if hasattr(sys, 'abiflags') else 'N/A'); print('API Version:', sys.api_version)"
echo.

echo Checking if Python is compatible with PyO3 abi3-py39 (requires Python 3.9+)...
"%PYTHON_EXE%" -c "import sys; v = sys.version_info; compatible = v.major == 3 and v.minor >= 9; print('Compatible with abi3-py39:', compatible); print('Minimum required: Python 3.9'); print('Current version: Python', f'{v.major}.{v.minor}.{v.micro}')"
echo.

REM ================================================================================
REM SECTION 10: Environment Variables
REM ================================================================================

echo ================================================================================
echo SECTION 10: ENVIRONMENT VARIABLES
echo ================================================================================
echo.

echo Checking Python-related environment variables...
echo.
echo PYTHONPATH: %PYTHONPATH%
echo PYTHONHOME: %PYTHONHOME%
echo PATH (Python-related):
echo %PATH% | findstr /i python
echo.

REM ================================================================================
REM SECTION 11: Binary Dependencies Check
REM ================================================================================

echo ================================================================================
echo SECTION 11: BINARY DEPENDENCIES CHECK
echo ================================================================================
echo.

echo Checking for Visual C++ Redistributables (required by many Python packages)...
echo.

echo Checking if torch DLLs can be loaded...
"%PYTHON_EXE%" -c "import os; import sys; torch_path = os.path.join(sys.prefix, 'Lib', 'site-packages', 'torch'); print('Torch path:', torch_path); print('Exists:', os.path.exists(torch_path)); import glob; dlls = glob.glob(os.path.join(torch_path, '**', '*.dll'), recursive=True) if os.path.exists(torch_path) else []; print(f'Found {len(dlls)} DLL files')" 2>&1
echo.

REM ================================================================================
REM SECTION 12: Summary and Recommendations
REM ================================================================================

echo ================================================================================
echo SECTION 12: SUMMARY AND RECOMMENDATIONS
echo ================================================================================
echo.

echo Creating diagnostic summary report...
echo.

set "REPORT=%PROJECT_ROOT%\diagnostic_report.txt"

echo ================================================================================ > "%REPORT%"
echo PYTHON DEPENDENCIES DIAGNOSTIC REPORT >> "%REPORT%"
echo ================================================================================ >> "%REPORT%"
echo Generated: %date% %time% >> "%REPORT%"
echo. >> "%REPORT%"

echo ENVIRONMENT: >> "%REPORT%"
"%PYTHON_EXE%" --version >> "%REPORT%" 2>&1
echo. >> "%REPORT%"

echo INSTALLED PACKAGES: >> "%REPORT%"
"%PIP_EXE%" list >> "%REPORT%" 2>&1
echo. >> "%REPORT%"

echo IMPORT TEST RESULTS: >> "%REPORT%"
"%PYTHON_EXE%" "%TEST_SCRIPT%" >> "%REPORT%" 2>&1
echo. >> "%REPORT%"

echo ================================================================================ >> "%REPORT%"
echo RECOMMENDATIONS: >> "%REPORT%"
echo ================================================================================ >> "%REPORT%"
echo. >> "%REPORT%"

echo 1. If PyTorch is MISSING: >> "%REPORT%"
echo    - Install: venv312\Scripts\pip.exe install torch torchvision --index-url https://download.pytorch.org/whl/cu118 >> "%REPORT%"
echo    - Or CPU only: venv312\Scripts\pip.exe install torch torchvision >> "%REPORT%"
echo. >> "%REPORT%"

echo 2. If Transformers is MISSING: >> "%REPORT%"
echo    - Install: venv312\Scripts\pip.exe install transformers >> "%REPORT%"
echo. >> "%REPORT%"

echo 3. If NumPy is MISSING: >> "%REPORT%"
echo    - Install: venv312\Scripts\pip.exe install numpy >> "%REPORT%"
echo. >> "%REPORT%"

echo 4. If packages are installed but still showing as MISSING: >> "%REPORT%"
echo    - Check that Rust is using the correct Python executable >> "%REPORT%"
echo    - Verify venv312/Scripts/python.exe is being used >> "%REPORT%"
echo    - Check Cargo.toml pyo3 configuration >> "%REPORT%"
echo    - Rebuild Rust project: cargo clean ^&^& cargo build >> "%REPORT%"
echo. >> "%REPORT%"

echo 5. If binary/DLL errors occur: >> "%REPORT%"
echo    - Install Visual C++ Redistributables >> "%REPORT%"
echo    - Download: https://aka.ms/vs/17/release/vc_redist.x64.exe >> "%REPORT%"
echo. >> "%REPORT%"

echo ================================================================================ >> "%REPORT%"

echo.
echo %GREEN%Diagnostic complete!%RESET%
echo.
echo Results saved to:
echo   - %REPORT%
echo   - diagnose_packages.txt
echo.

echo Opening report file...
notepad "%REPORT%"

echo.
echo ================================================================================
echo Press any key to exit...
pause >nul
