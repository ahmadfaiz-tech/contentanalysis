@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

echo ======================================================================
echo   MOVIEPY AND PYAUDIOANALYSIS DEPENDENCY CHECKER
echo ======================================================================
echo.
echo This tool will:
echo   • Test MoviePy installation and functionality
echo   • Test pyAudioAnalysis installation and functionality
echo   • Auto-install/repair if missing or broken
echo   • Skip installation if already working
echo.

REM Get current timestamp
for /f "delims=" %%i in ('powershell -command "Get-Date -Format 'yyyy-MM-dd HH:mm:ss'"') do set timestamp=%%i
echo [%timestamp%] Starting dependency check...
echo.

REM Check if we're in correct directory
if not exist "venv\Scripts\pip.exe" (
    echo ❌ Error: Virtual environment not found at 'venv\'
    echo Please run this script from the ContentAnalysis project folder
    echo.
    pause
    exit /b 1
)

echo ✅ Virtual environment found
echo.

echo ======================================================================
echo   📦 1. TESTING MOVIEPY
echo ======================================================================
echo.

set "moviepy_status=unknown"

echo [Test 1/2] Testing MoviePy basic import...
venv\Scripts\python.exe -c "import moviepy; print('MoviePy basic import: OK')" 2>nul
if %ERRORLEVEL% equ 0 (
    echo ✅ MoviePy basic import: PASSED
    
    echo [Test 2/2] Testing MoviePy editor functionality...
    echo Creating detailed test script...
    (
        echo import sys
        echo try:
        echo     from moviepy import VideoFileClip, AudioFileClip
        echo     print('MoviePy editor import: OK'^)
        echo except ImportError as e:
        echo     print(f'MoviePy ImportError: {e}'^)
        echo     sys.exit(1^)
        echo except Exception as e:
        echo     print(f'MoviePy Error: {e}'^)
        echo     sys.exit(1^)
    ) > temp_moviepy_test.py
    venv\Scripts\python.exe temp_moviepy_test.py
    if !ERRORLEVEL! equ 0 (
        echo ✅ MoviePy editor functionality: PASSED
        echo ✅ MoviePy is FULLY WORKING - no action needed
        set "moviepy_status=working"
        del temp_moviepy_test.py 2>nul
    ) else (
        echo ❌ MoviePy editor functionality: FAILED
        echo ⚠️ MoviePy installed but editor modules broken
        set "moviepy_status=broken"
        del temp_moviepy_test.py 2>nul
    )
) else (
    echo ❌ MoviePy basic import: FAILED
    echo ⚠️ MoviePy not installed
    set "moviepy_status=missing"
)

echo.

REM Install/Repair MoviePy if needed
if "%moviepy_status%"=="missing" (
    echo 🔄 Installing MoviePy...
    echo Installing MoviePy and dependencies...
    venv\Scripts\pip.exe install --upgrade "moviepy>=1.0.3" "imageio-ffmpeg>=0.4.8"
    
    if !ERRORLEVEL! equ 0 (
        echo ✅ MoviePy installation completed
        echo 🧪 Testing installation...
        (
            echo import sys
            echo try:
            echo     from moviepy import VideoFileClip, AudioFileClip
            echo     print('MoviePy installation verified'^)
            echo except ImportError as e:
            echo     print(f'MoviePy ImportError: {e}'^)
            echo     sys.exit(1^)
        ) > temp_moviepy_verify.py
        venv\Scripts\python.exe temp_moviepy_verify.py
        if !ERRORLEVEL! equ 0 (
            echo ✅ MoviePy installation VERIFIED - fully working
            set "moviepy_status=working"
            del temp_moviepy_verify.py 2>nul
        ) else (
            echo ❌ MoviePy installation FAILED verification
            set "moviepy_status=failed"
            del temp_moviepy_verify.py 2>nul
        )
    ) else (
        echo ❌ MoviePy installation FAILED
        set "moviepy_status=failed"
    )
) else if "%moviepy_status%"=="broken" (
    echo 🔄 Repairing MoviePy...
    echo Reinstalling MoviePy to fix broken components...
    venv\Scripts\pip.exe uninstall -y moviepy imageio-ffmpeg 2>nul
    venv\Scripts\pip.exe install --upgrade "moviepy>=1.0.3" "imageio-ffmpeg>=0.4.8"
    
    if !ERRORLEVEL! equ 0 (
        echo ✅ MoviePy repair completed
        echo 🧪 Testing repair...
        (
            echo import sys
            echo try:
            echo     from moviepy import VideoFileClip, AudioFileClip
            echo     print('MoviePy repair verified'^)
            echo except ImportError as e:
            echo     print(f'MoviePy ImportError: {e}'^)
            echo     sys.exit(1^)
        ) > temp_moviepy_repair.py
        venv\Scripts\python.exe temp_moviepy_repair.py
        if !ERRORLEVEL! equ 0 (
            echo ✅ MoviePy repair VERIFIED - fully working
            set "moviepy_status=working"
            del temp_moviepy_repair.py 2>nul
        ) else (
            echo ❌ MoviePy repair FAILED verification
            set "moviepy_status=failed"
            del temp_moviepy_repair.py 2>nul
        )
    ) else (
        echo ❌ MoviePy repair FAILED
        set "moviepy_status=failed"
    )
)

echo.

echo ======================================================================
echo   📦 2. TESTING PYAUDIOANALYSIS
echo ======================================================================
echo.

set "pyaudio_status=unknown"

echo [Test 1/2] Testing pyAudioAnalysis basic import...
venv\Scripts\python.exe -c "import pyAudioAnalysis; print('pyAudioAnalysis basic import: OK')" 2>nul
if %ERRORLEVEL% equ 0 (
    echo ✅ pyAudioAnalysis basic import: PASSED
    
    echo [Test 2/2] Testing pyAudioAnalysis functionality...
    (
        echo import sys
        echo try:
        echo     from pyAudioAnalysis import audioTrainTest, audioSegmentation
        echo     print('pyAudioAnalysis modules: OK'^)
        echo except ImportError as e:
        echo     print(f'pyAudioAnalysis ImportError: {e}'^)
        echo     sys.exit(1^)
        echo except Exception as e:
        echo     print(f'pyAudioAnalysis Error: {e}'^)
        echo     sys.exit(1^)
    ) > temp_pyaudio_test.py
    venv\Scripts\python.exe temp_pyaudio_test.py
    if !ERRORLEVEL! equ 0 (
        echo ✅ pyAudioAnalysis functionality: PASSED
        echo ✅ pyAudioAnalysis is FULLY WORKING - no action needed
        set "pyaudio_status=working"
        del temp_pyaudio_test.py 2>nul
    ) else (
        echo ❌ pyAudioAnalysis functionality: FAILED
        echo ⚠️ pyAudioAnalysis installed but modules broken
        set "pyaudio_status=broken"
        del temp_pyaudio_test.py 2>nul
    )
) else (
    echo ❌ pyAudioAnalysis basic import: FAILED
    echo ⚠️ pyAudioAnalysis not installed
    set "pyaudio_status=missing"
)

echo.

REM Install/Repair pyAudioAnalysis if needed
if "%pyaudio_status%"=="missing" (
    echo 🔄 Installing pyAudioAnalysis...
    echo Installing pyAudioAnalysis and ALL required dependencies...
    venv\Scripts\pip.exe install --upgrade "pyAudioAnalysis>=0.3.0" "scipy>=1.10.0" "scikit-learn>=1.3.0" "matplotlib>=3.5.0"
    echo Installing additional pyAudioAnalysis dependencies...
    venv\Scripts\pip.exe install --upgrade "imbalanced-learn" "eyed3" "pydub" "plotly" "hmmlearn"
    
    if !ERRORLEVEL! equ 0 (
        echo ✅ pyAudioAnalysis installation completed
        echo 🧪 Testing installation...
        (
            echo import sys
            echo try:
            echo     from pyAudioAnalysis import audioTrainTest, audioSegmentation
            echo     print('pyAudioAnalysis installation verified'^)
            echo except ImportError as e:
            echo     print(f'pyAudioAnalysis ImportError: {e}'^)
            echo     sys.exit(1^)
        ) > temp_pyaudio_verify.py
        venv\Scripts\python.exe temp_pyaudio_verify.py
        if !ERRORLEVEL! equ 0 (
            echo ✅ pyAudioAnalysis installation VERIFIED - fully working
            set "pyaudio_status=working"
            del temp_pyaudio_verify.py 2>nul
        ) else (
            echo ❌ pyAudioAnalysis installation FAILED verification
            set "pyaudio_status=failed"
            del temp_pyaudio_verify.py 2>nul
        )
    ) else (
        echo ❌ pyAudioAnalysis installation FAILED
        set "pyaudio_status=failed"
    )
) else if "%pyaudio_status%"=="broken" (
    echo 🔄 Repairing pyAudioAnalysis...
    echo Reinstalling pyAudioAnalysis to fix broken components...
    venv\Scripts\pip.exe uninstall -y pyAudioAnalysis 2>nul
    venv\Scripts\pip.exe install --upgrade "pyAudioAnalysis>=0.3.0" "scipy>=1.10.0" "scikit-learn>=1.3.0" "matplotlib>=3.5.0"
    echo Installing missing pyAudioAnalysis dependencies...
    venv\Scripts\pip.exe install --upgrade "imbalanced-learn" "eyed3" "pydub" "plotly" "hmmlearn"
    
    if !ERRORLEVEL! equ 0 (
        echo ✅ pyAudioAnalysis repair completed
        echo 🧪 Testing repair...
        (
            echo import sys
            echo try:
            echo     from pyAudioAnalysis import audioTrainTest, audioSegmentation
            echo     print('pyAudioAnalysis repair verified'^)
            echo except ImportError as e:
            echo     print(f'pyAudioAnalysis ImportError: {e}'^)
            echo     sys.exit(1^)
        ) > temp_pyaudio_repair.py
        venv\Scripts\python.exe temp_pyaudio_repair.py
        if !ERRORLEVEL! equ 0 (
            echo ✅ pyAudioAnalysis repair VERIFIED - fully working
            set "pyaudio_status=working"
            del temp_pyaudio_repair.py 2>nul
        ) else (
            echo ❌ pyAudioAnalysis repair FAILED verification
            set "pyaudio_status=failed"
            del temp_pyaudio_repair.py 2>nul
        )
    ) else (
        echo ❌ pyAudioAnalysis repair FAILED
        set "pyaudio_status=failed"
    )
)

echo.

echo ======================================================================
echo   📊 FINAL STATUS REPORT
echo ======================================================================
echo.

echo 🎯 DEPENDENCY STATUS:
echo ================================================

REM MoviePy Status
if "%moviepy_status%"=="working" (
    echo ✅ MoviePy: WORKING - Video/audio extraction available
) else if "%moviepy_status%"=="failed" (
    echo ❌ MoviePy: FAILED - Will use ffmpeg fallback
    echo    → Try manual install: venv\Scripts\pip.exe install moviepy
) else (
    echo ⚠️ MoviePy: UNKNOWN STATUS
)

REM pyAudioAnalysis Status
if "%pyaudio_status%"=="working" (
    echo ✅ pyAudioAnalysis: WORKING - Advanced audio analysis available
) else if "%pyaudio_status%"=="failed" (
    echo ❌ pyAudioAnalysis: FAILED - Basic audio analysis only
    echo    → Try manual install: venv\Scripts\pip.exe install pyAudioAnalysis
) else (
    echo ⚠️ pyAudioAnalysis: UNKNOWN STATUS
)

echo.

REM Overall status
if "%moviepy_status%"=="working" (
    if "%pyaudio_status%"=="working" (
        echo 🎉 SUCCESS: Both dependencies are fully working!
        echo    Your audio/video analysis system is optimized.
        echo.
        echo ✅ Available Features:
        echo    • MoviePy video/audio extraction
        echo    • pyAudioAnalysis advanced audio processing  
        echo    • Full content analysis capabilities
    ) else (
        echo ⚠️ PARTIAL: MoviePy working, pyAudioAnalysis issues
        echo    Basic video/audio analysis available.
    )
) else (
    if "%pyaudio_status%"=="working" (
        echo ⚠️ PARTIAL: pyAudioAnalysis working, MoviePy issues  
        echo    Advanced audio analysis available, video limited.
    ) else (
        echo ❌ ATTENTION NEEDED: Both dependencies have issues
        echo    System will use fallback methods only.
    )
)

echo.

REM Get end timestamp
for /f "delims=" %%i in ('powershell -command "Get-Date -Format 'yyyy-MM-dd HH:mm:ss'"') do set end_timestamp=%%i
echo [%end_timestamp%] Dependency check completed.
echo.

echo ======================================================================
echo   💡 NEXT STEPS
echo ======================================================================
echo.

if "%moviepy_status%"=="working" (
    if "%pyaudio_status%"=="working" (
        echo 🚀 Ready to use! You can:
        echo   1. Start the server: python src/main.py server
        echo   2. Test audio analysis with MP3 files
        echo   3. Test video analysis with MP4 files
        echo   4. Use the /api/v1/analyze/audio endpoint
    ) else (
        echo 🔧 MoviePy ready, fix pyAudioAnalysis:
        echo   1. Try: venv\Scripts\pip.exe install pyAudioAnalysis
        echo   2. Or continue with basic audio analysis
    )
) else (
    echo 🔧 Issues detected, manual intervention may be needed:
    echo   1. Check internet connection
    echo   2. Try running this script again
    echo   3. Manual install: venv\Scripts\pip.exe install moviepy pyAudioAnalysis
)

echo.
echo Press any key to continue...
pause > nul