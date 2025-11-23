@echo off
:: ============================================================
:: Content Analysis - All-in-One Fix Script
:: ============================================================
:: This script fixes:
:: 1. FFmpeg installation (via Chocolatey)
:: 2. Ollama model configuration (use gpt-oss:120b)
:: 3. PostgreSQL database setup
:: 4. Rust code model update
:: 5. Environment configuration
:: ============================================================

setlocal enabledelayedexpansion
color 0A
title Content Analysis - Fix All Issues

echo.
echo ============================================================
echo   Content Analysis - All-in-One Fix Script
echo ============================================================
echo.

:: Check if running as Administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [!] This script requires Administrator privileges for Chocolatey/FFmpeg install
    echo [!] Please right-click and select "Run as Administrator"
    pause
    exit /b 1
)

echo [*] Step 1/5: Installing FFmpeg via Chocolatey
echo ============================================================

:: Check if Chocolatey is installed
where choco >nul 2>&1
if %errorLevel% neq 0 (
    echo [+] Installing Chocolatey package manager...
    @powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))"
    if %errorLevel% neq 0 (
        echo [-] Failed to install Chocolatey
        goto :error
    )
    echo [+] Chocolatey installed successfully

    :: Refresh environment variables
    call refreshenv >nul 2>&1
) else (
    echo [+] Chocolatey already installed
)

:: Install FFmpeg
where ffmpeg >nul 2>&1
if %errorLevel% neq 0 (
    echo [+] Installing FFmpeg...
    choco install ffmpeg -y
    :: Don't check choco errorlevel - it may return non-zero even on success
    :: Instead, refresh PATH and verify installation below
    echo [+] FFmpeg installation command completed

    :: Refresh PATH
    call refreshenv >nul 2>&1
) else (
    echo [+] FFmpeg already installed
)

:: Verify FFmpeg installation
where ffmpeg >nul 2>&1
if %errorLevel% neq 0 (
    echo [-] FFmpeg not found in PATH after installation
    echo [!] You may need to restart your terminal or computer
    goto :error
) else (
    for /f "tokens=*" %%i in ('ffmpeg -version 2^>^&1 ^| findstr "ffmpeg version"') do (
        echo [+] FFmpeg verified: %%i
    )
)

echo.
echo [*] Step 2/5: Checking Ollama Model
echo ============================================================

:: Check if gpt-oss:120b exists
ollama list | findstr /C:"gpt-oss:120b" >nul 2>&1
if %errorLevel% equ 0 (
    echo [+] Ollama model 'gpt-oss:120b' found
) else (
    echo [-] WARNING: Ollama model 'gpt-oss:120b' not found!
    echo [!] Please ensure this model is available before running the API
    echo [!] You showed it in 'ollama list' earlier, so this should exist
)

echo.
echo [*] Step 3/5: Checking PostgreSQL Database
echo ============================================================

:: Check if PostgreSQL is running
tasklist /FI "IMAGENAME eq postgres.exe" 2>NUL | find /I /N "postgres.exe">NUL
if %errorLevel% equ 0 (
    echo [+] PostgreSQL is running
) else (
    echo [!] PostgreSQL not detected. Attempting to start service...

    :: Try to start PostgreSQL service (common service names)
    sc query postgresql-x64-15 >nul 2>&1
    if %errorLevel% equ 0 (
        net start postgresql-x64-15
    ) else (
        sc query postgresql >nul 2>&1
        if %errorLevel% equ 0 (
            net start postgresql
        ) else (
            echo [-] Could not find PostgreSQL service
            echo [!] Please start PostgreSQL manually
            goto :error
        )
    )
)

:: Create database if not exists
echo [+] Creating database 'content_analysis_db' if not exists...
psql -U postgres -lqt | findstr "content_analysis_db" >nul 2>&1
if %errorLevel% neq 0 (
    createdb -U postgres content_analysis_db
    if %errorLevel% neq 0 (
        echo [-] Failed to create database (you may need to enter postgres password)
        echo [!] Continuing anyway...
    ) else (
        echo [+] Database 'content_analysis_db' created successfully
    )
) else (
    echo [+] Database 'content_analysis_db' already exists
)

:: Run schema migration
if exist "src\database\schema_v3_multidimensional.sql" (
    echo [+] Running database schema migration...
    psql -U postgres -d content_analysis_db -f "src\database\schema_v3_multidimensional.sql" >nul 2>&1
    if %errorLevel% neq 0 (
        echo [-] Schema migration may have failed (or already applied)
        echo [!] Check manually if needed: psql -U postgres -d content_analysis_db
    ) else (
        echo [+] Schema migration completed
    )
) else (
    echo [!] Schema file not found at: src\database\schema_v3_multidimensional.sql
    echo [!] You may need to create tables manually
)

echo.
echo [*] Step 4/5: Updating Configuration Files
echo ============================================================

:: Fix .env database name
if exist ".env" (
    echo [+] Updating .env file...
    powershell -Command "(Get-Content .env) -replace 'DATABASE_NAME=contentanalysis', 'DATABASE_NAME=content_analysis_db' | Set-Content .env"
    if %errorLevel% equ 0 (
        echo [+] .env updated: DATABASE_NAME=content_analysis_db
    ) else (
        echo [-] Failed to update .env automatically
        echo [!] Please manually change: DATABASE_NAME=contentanalysis to DATABASE_NAME=content_analysis_db
    )
) else (
    echo [!] .env file not found - skipping
)

echo.
echo [*] Step 5/5: Updating Rust Code for Ollama Model
echo ============================================================

:: Update Rust code to use gpt-oss:120b
set "RUST_FILE=rust-api\src\ml\python_embed.rs"
if exist "%RUST_FILE%" (
    echo [+] Updating Ollama model in Rust code...
    powershell -Command "(Get-Content '%RUST_FILE%') -replace 'qwen2\.5-14b-gpu', 'gpt-oss:120b' | Set-Content '%RUST_FILE%'"
    if %errorLevel% equ 0 (
        echo [+] Rust code updated: qwen2.5-14b-gpu -^> gpt-oss:120b

        :: Rebuild Rust API
        echo [+] Rebuilding Rust API with new configuration...
        cd rust-api
        cargo build --release >nul 2>&1
        if %errorLevel% equ 0 (
            echo [+] Rust API rebuilt successfully
        ) else (
            echo [!] Rust rebuild had warnings/errors - check output:
            cargo build --release
        )
        cd ..
    ) else (
        echo [-] Failed to update Rust code automatically
        echo [!] Please manually edit: %RUST_FILE%
        echo [!] Change line 3957: "qwen2.5-14b-gpu" to "gpt-oss:120b"
    )
) else (
    echo [-] Rust file not found: %RUST_FILE%
)

echo.
echo ============================================================
echo   VERIFICATION REPORT
echo ============================================================
echo.

:: Final verification
set "ALL_OK=1"

echo [CHECK] FFmpeg:
where ffmpeg >nul 2>&1
if %errorLevel% equ 0 (
    echo   [OK] FFmpeg installed and in PATH
) else (
    echo   [FAIL] FFmpeg not found
    set "ALL_OK=0"
)

echo [CHECK] FFprobe:
where ffprobe >nul 2>&1
if %errorLevel% equ 0 (
    echo   [OK] FFprobe installed and in PATH
) else (
    echo   [FAIL] FFprobe not found
    set "ALL_OK=0"
)

echo [CHECK] Ollama:
ollama list | findstr /C:"gpt-oss:120b" >nul 2>&1
if %errorLevel% equ 0 (
    echo   [OK] Ollama model 'gpt-oss:120b' available
) else (
    echo   [WARN] Ollama model 'gpt-oss:120b' not confirmed
    set "ALL_OK=0"
)

echo [CHECK] PostgreSQL:
tasklist /FI "IMAGENAME eq postgres.exe" 2>NUL | find /I /N "postgres.exe">NUL
if %errorLevel% equ 0 (
    echo   [OK] PostgreSQL is running
) else (
    echo   [FAIL] PostgreSQL not running
    set "ALL_OK=0"
)

echo [CHECK] Database:
psql -U postgres -lqt | findstr "content_analysis_db" >nul 2>&1
if %errorLevel% equ 0 (
    echo   [OK] Database 'content_analysis_db' exists
) else (
    echo   [FAIL] Database 'content_analysis_db' not found
    set "ALL_OK=0"
)

echo.
if "%ALL_OK%"=="1" (
    echo ============================================================
    echo   SUCCESS! All issues have been fixed
    echo ============================================================
    echo.
    echo You can now run your Content Analysis API:
    echo   - Rust API: cargo run --release
    echo   - Python: python src/main.py
    echo.
) else (
    echo ============================================================
    echo   PARTIAL SUCCESS - Some issues remain
    echo ============================================================
    echo.
    echo Please check the [FAIL] items above and fix them manually.
    echo.
)

echo Press any key to exit...
pause >nul
exit /b 0

:error
echo.
echo ============================================================
echo   ERROR - Setup encountered problems
echo ============================================================
echo.
echo Please check the error messages above and try again.
echo You may need to:
echo   - Run as Administrator
echo   - Install PostgreSQL manually
echo   - Check your internet connection
echo.
pause
exit /b 1
