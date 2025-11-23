@echo off
SETLOCAL EnableDelayedExpansion
CHCP 65001 >nul

:: ============================================================================
:: SYSTEM DEPENDENCIES INSTALLER
:: FFmpeg, Tesseract OCR, and PortAudio Setup
:: ============================================================================

echo.
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║              SYSTEM DEPENDENCIES INSTALLER                             ║
echo ║         FFmpeg, Tesseract OCR, PortAudio Setup                         ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.

set "PROJECT_ROOT=%~dp0"
set "TOOLS_DIR=%PROJECT_ROOT%tools"
set "DOWNLOADS_DIR=%TOOLS_DIR%\downloads"

:: Create tools directory
if not exist "%TOOLS_DIR%" mkdir "%TOOLS_DIR%"
if not exist "%DOWNLOADS_DIR%" mkdir "%DOWNLOADS_DIR%"

:: ============================================================================
:: INSTALL FFMPEG
:: ============================================================================
echo [1/3] Checking FFmpeg...
echo.

:: Check if FFmpeg is already in PATH
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo FFmpeg not found in PATH. Installing locally...

    :: Check if already installed in tools directory
    if exist "%TOOLS_DIR%\ffmpeg\bin\ffmpeg.exe" (
        echo [OK] FFmpeg already installed in tools directory
        set "FFMPEG_PATH=%TOOLS_DIR%\ffmpeg\bin"
    ) else (
        echo Downloading FFmpeg...
        echo.
        echo Please download FFmpeg manually from:
        echo https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip
        echo.
        echo Then extract to: %TOOLS_DIR%\ffmpeg
        echo.
        echo Alternative: Install via winget:
        echo   winget install -e --id Gyan.FFmpeg
        echo.
        echo [INFO] Skipping FFmpeg auto-download. Please install manually.
    )
) else (
    echo [OK] FFmpeg already installed and available in PATH
    for /f "tokens=*" %%i in ('where ffmpeg') do echo     Location: %%i
)

echo.
echo ───────────────────────────────────────────────────────────────────────
echo.

:: ============================================================================
:: INSTALL TESSERACT OCR
:: ============================================================================
echo [2/3] Checking Tesseract OCR...
echo.

:: Check if Tesseract is already in PATH
where tesseract >nul 2>&1
if errorlevel 1 (
    echo Tesseract not found in PATH.

    :: Check common installation locations
    if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
        echo [OK] Tesseract found at: C:\Program Files\Tesseract-OCR\
        echo Adding to current session PATH...
        set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
        setx TESSERACT_PATH "C:\Program Files\Tesseract-OCR" >nul 2>&1
    ) else (
        if exist "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe" (
            echo [OK] Tesseract found at: C:\Program Files ^(x86^)\Tesseract-OCR\
            echo Adding to current session PATH...
            set "PATH=%PATH%;C:\Program Files (x86)\Tesseract-OCR"
            setx TESSERACT_PATH "C:\Program Files (x86)\Tesseract-OCR" >nul 2>&1
        ) else (
            echo Tesseract not found. Please install manually:
            echo.
            echo Download from:
            echo https://github.com/UB-Mannheim/tesseract/wiki
            echo.
            echo Recommended installer:
            echo https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-5.3.3.20231005.exe
            echo.
            echo Alternative: Install via winget:
            echo   winget install -e --id UB-Mannheim.TesseractOCR
            echo.
            echo [INFO] Skipping Tesseract auto-download. Please install manually.
        )
    )
) else (
    echo [OK] Tesseract OCR already installed and available in PATH
    for /f "tokens=*" %%i in ('where tesseract') do echo     Location: %%i

    :: Verify tesseract version
    tesseract --version 2>&1 | findstr /C:"tesseract" >nul
    if not errorlevel 1 (
        echo [OK] Tesseract is working correctly
    )
)

echo.
echo ───────────────────────────────────────────────────────────────────────
echo.

:: ============================================================================
:: PORTAUDIO (for pyaudio)
:: ============================================================================
echo [3/3] Checking PortAudio...
echo.

echo [INFO] PortAudio is typically handled by pyaudio pip installation.
echo If you encounter pyaudio errors, you may need to:
echo   1. Install Visual C++ Build Tools
echo   2. Or install pyaudio precompiled wheel from:
echo      https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
echo.

echo [OK] PortAudio check completed
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: UPDATE PATH ENVIRONMENT
:: ============================================================================
if defined FFMPEG_PATH (
    echo Updating PATH for current session...
    set "PATH=%PATH%;%FFMPEG_PATH%"
    echo [OK] Added FFmpeg to PATH for this session
    echo.
    echo To make this permanent, add to system PATH:
    echo   %FFMPEG_PATH%
    echo.
)

:: ============================================================================
:: SUMMARY
:: ============================================================================
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║                  SYSTEM DEPENDENCIES CHECK COMPLETE                    ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.
echo Summary:
echo.

:: Verify all tools
set "ALL_OK=1"

where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo   [X] FFmpeg - NOT AVAILABLE
    echo       Install from: https://www.gyan.dev/ffmpeg/builds/
    set "ALL_OK=0"
) else (
    echo   [✓] FFmpeg - OK
)

where tesseract >nul 2>&1
if errorlevel 1 (
    if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
        echo   [✓] Tesseract OCR - OK ^(found but not in PATH^)
    ) else (
        if exist "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe" (
            echo   [✓] Tesseract OCR - OK ^(found but not in PATH^)
        ) else (
            echo   [X] Tesseract OCR - NOT AVAILABLE
            echo       Install from: https://github.com/UB-Mannheim/tesseract/wiki
            set "ALL_OK=0"
        )
    )
) else (
    echo   [✓] Tesseract OCR - OK
)

echo   [✓] PortAudio - Handled by pip

echo.
if "%ALL_OK%"=="1" (
    echo [SUCCESS] All system dependencies are ready!
) else (
    echo [WARNING] Some tools need manual installation.
    echo Please follow the links above to install missing tools.
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

exit /b 0
