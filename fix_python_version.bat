@echo off
SETLOCAL EnableDelayedExpansion
CHCP 65001 >nul
COLOR 0C

:: ============================================================================
:: PYTHON VERSION FIX - Downgrade dari 3.14 ke 3.11/3.12
:: ============================================================================

echo.
echo ╔════════════════════════════════════════════════════════════════════════╗
echo ║              PYTHON VERSION COMPATIBILITY FIX                          ║
echo ║         Python 3.14 NOT COMPATIBLE with PyO3 0.20!                     ║
echo ╚════════════════════════════════════════════════════════════════════════╝
echo.

echo ⚠️  CRITICAL ISSUE DETECTED:
echo.
echo Your current Python version (3.14.0) is TOO NEW!
echo.
echo PyO3 0.20 (used by Rust API) only supports Python 3.9-3.12
echo Python 3.14 is bleeding edge and causes import failures in embedded Python.
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

echo 📋 SYMPTOMS YOU'RE EXPERIENCING:
echo    - ❌ PyTorch MISSING (even though installed)
echo    - ❌ Transformers MISSING (even though installed)
echo    - ❌ NumPy MISSING (even though installed)
echo    - ✅ But packages work from command line
echo.
echo This is due to PyO3 ABI incompatibility with Python 3.14!
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

echo 🔧 RECOMMENDED SOLUTION:
echo.
echo Option 1: Install Python 3.12 (RECOMMENDED - Latest Stable)
echo    Download: https://www.python.org/downloads/release/python-3120/
echo    File: Windows installer (64-bit)
echo.
echo Option 2: Install Python 3.11 (Also Stable)
echo    Download: https://www.python.org/downloads/release/python-3110/
echo    File: Windows installer (64-bit)
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

echo 📝 STEPS TO FIX:
echo.
echo 1. Download and install Python 3.12 (or 3.11)
echo    During installation:
echo    - ✓ Check "Add Python to PATH"
echo    - ✓ Choose "Install for all users" (optional)
echo.
echo 2. Verify installation:
echo    Open NEW terminal and run: python --version
echo    Should show: Python 3.12.x or 3.11.x
echo.
echo 3. Recreate virtual environment:
echo    python -m venv venv312 --clear
echo.
echo 4. Run installation script again:
echo    .\fix_dependencies.bat
echo.
echo 5. Rebuild Rust application:
echo    cd rust-api
echo    cargo clean
echo    cargo build --release
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

echo ⚡ QUICK FIX (If you have Python 3.11/3.12 installed):
echo.
echo If you already have Python 3.11 or 3.12 installed somewhere:
echo.
echo 1. Find your Python 3.11/3.12 installation:
echo    where python
echo    or check: C:\Python312\python.exe
echo    or check: C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe
echo.
echo 2. Use that specific Python to create venv:
echo    C:\Python312\python.exe -m venv venv312 --clear
echo.
echo 3. Activate and install:
echo    venv312\Scripts\activate
echo    pip install --upgrade pip
echo    pip install -r requirements.txt
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

echo 🔍 CHECK AVAILABLE PYTHON VERSIONS:
echo.
where python
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

echo ❓ WHY THIS HAPPENS:
echo.
echo Python 3.14 was just released (Oct 2024) and is still very new.
echo Many tools and libraries need time to update for new Python versions:
echo.
echo - PyO3 0.20: Supports Python 3.9-3.12 only
echo - Some ML packages: May have binary compatibility issues
echo - Windows DLL loading: Different in Python 3.14
echo.
echo Using Python 3.11 or 3.12 ensures maximum compatibility!
echo.
echo ═══════════════════════════════════════════════════════════════════════
echo.

pause
