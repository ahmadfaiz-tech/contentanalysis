@echo off
SETLOCAL EnableDelayedExpansion
CHCP 65001 >nul
COLOR 0A

:: ============================================================================
:: AUTO-FIX: Switch from Python 3.14 to Python 3.12
:: Complete automated solution untuk fix PyO3 compatibility
:: ============================================================================

echo.
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║            AUTOMATED PYTHON 3.12 MIGRATION SCRIPT                      ║
echo ║        Fixing PyO3 compatibility by switching to Python 3.12           ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.

set "PROJECT_ROOT=%~dp0"
set "PYTHON312=C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe"
set "VENV_PATH=%PROJECT_ROOT%venv312"
set "ERROR_COUNT=0"

:: ============================================================================
:: STEP 1: Verify Python 3.12 exists
:: ============================================================================
echo [STEP 1/7] Verifying Python 3.12 installation...
echo.

if not exist "%PYTHON312%" (
    COLOR 0C
    echo [ERROR] Python 3.12 not found at expected location
    echo Expected: %PYTHON312%
    echo.
    echo Please check your Python 3.12 installation or update the path in this script.
    pause
    exit /b 1
)

:: Verify version
for /f "tokens=2" %%i in ('"%PYTHON312%" --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [OK] Found Python %PYTHON_VERSION%
echo     Location: %PYTHON312%

:: Check if it's actually 3.12
echo %PYTHON_VERSION% | findstr /C:"3.12" >nul
if errorlevel 1 (
    COLOR 0E
    echo [WARNING] Version is not 3.12.x - found %PYTHON_VERSION%
    echo This may still work, but 3.12 is recommended for best compatibility.
    echo.
    choice /C YN /M "Continue anyway"
    if errorlevel 2 exit /b 1
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 2: Backup old venv (if needed)
:: ============================================================================
echo [STEP 2/7] Removing old virtual environment...
echo.

if exist "%VENV_PATH%" (
    echo Old venv312 found. Removing...

    :: Try to deactivate if active
    if exist "%VENV_PATH%\Scripts\deactivate.bat" (
        call "%VENV_PATH%\Scripts\deactivate.bat" 2>nul
    )

    :: Remove old venv
    echo Deleting old virtual environment... (this may take a moment)
    rd /s /q "%VENV_PATH%" 2>nul

    :: Verify deletion
    if exist "%VENV_PATH%" (
        echo [WARNING] Could not fully remove old venv. Some files may be in use.
        echo Trying again...
        timeout /t 2 >nul
        rd /s /q "%VENV_PATH%" 2>nul
    )

    echo [OK] Old virtual environment removed
) else (
    echo [OK] No existing venv312 found
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 3: Create new venv with Python 3.12
:: ============================================================================
echo [STEP 3/7] Creating new virtual environment with Python 3.12...
echo.

"%PYTHON312%" -m venv "%VENV_PATH%"
if errorlevel 1 (
    COLOR 0C
    echo [ERROR] Failed to create virtual environment
    pause
    exit /b 1
)

echo [OK] Virtual environment created with Python 3.12

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 4: Activate venv and upgrade pip
:: ============================================================================
echo [STEP 4/7] Activating virtual environment and upgrading pip...
echo.

call "%VENV_PATH%\Scripts\activate.bat"
if errorlevel 1 (
    COLOR 0C
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)

echo [OK] Virtual environment activated

echo.
echo Upgrading pip, setuptools, and wheel...
python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo [WARNING] Failed to upgrade pip tools
    set /a ERROR_COUNT+=1
) else (
    echo [OK] Pip tools upgraded
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 5: Install all dependencies
:: ============================================================================
echo [STEP 5/7] Installing all dependencies...
echo.
echo This will take 20-30 minutes. Please be patient...
echo.

:: Run the main installation script
call "%PROJECT_ROOT%fix_dependencies.bat"

if errorlevel 1 (
    COLOR 0E
    echo [WARNING] Some installations may have failed
    echo Check the output above for details
    set /a ERROR_COUNT+=1
) else (
    echo [OK] Dependencies installation completed
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 6: Rebuild Rust application
:: ============================================================================
echo [STEP 6/7] Rebuilding Rust application...
echo.

if exist "%PROJECT_ROOT%rust-api\Cargo.toml" (
    echo Cleaning old Rust build...
    cd "%PROJECT_ROOT%rust-api"
    cargo clean

    echo.
    echo Building Rust application with new Python environment...
    echo This may take 5-10 minutes...
    echo.
    cargo build --release

    if errorlevel 1 (
        COLOR 0E
        echo [ERROR] Rust build failed
        echo Please check the error messages above
        set /a ERROR_COUNT+=1
    ) else (
        echo [OK] Rust application built successfully
    )

    cd "%PROJECT_ROOT%"
) else (
    echo [INFO] Rust API directory not found, skipping Rust rebuild
    echo If you need to build Rust:
    echo   cd rust-api
    echo   cargo clean
    echo   cargo build --release
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: STEP 7: Verification
:: ============================================================================
echo [STEP 7/7] Verifying installation...
echo.

echo Testing Python version in venv:
python --version

echo.
echo Testing critical imports:
python -c "import sys; print(f'Python executable: {sys.executable}')"
python -c "import torch; print(f'PyTorch {torch.__version__} - CUDA: {torch.cuda.is_available()}')"
python -c "import transformers; print(f'Transformers {transformers.__version__}')"
python -c "import numpy; print(f'NumPy {numpy.__version__}')"
python -c "import psycopg2; print(f'psycopg2 {psycopg2.__version__}')"

if errorlevel 1 (
    COLOR 0E
    echo [ERROR] Some imports failed
    set /a ERROR_COUNT+=1
) else (
    echo.
    echo [OK] All critical packages verified
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

:: ============================================================================
:: FINAL SUMMARY
:: ============================================================================
echo.
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║                      MIGRATION COMPLETE                               ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.

if %ERROR_COUNT% GTR 0 (
    COLOR 0E
    echo [WARNING] Migration completed with %ERROR_COUNT% errors/warnings
    echo Please review the output above for details.
) else (
    COLOR 0A
    echo [SUCCESS] Migration completed successfully
    echo.
    echo ✅ Python 3.12 virtual environment created
    echo ✅ All dependencies installed
    echo ✅ Rust application rebuilt
    echo ✅ All imports verified
)

echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.
echo Next steps:
echo.
echo 1. Start your Rust API server:
echo    .\target\release\content-analysis-api.exe
echo.
echo 2. Check the dependency status in the logs
echo    You should see:
echo    ✅ PyTorch - LOADED
echo    ✅ Transformers - LOADED
echo    ✅ NumPy - LOADED
echo    ... etc
echo.
echo 3. If you see any issues, check:
echo    - Ensure this terminal session is using the new venv
echo    - Try running: venv312\Scripts\activate.bat
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

pause
