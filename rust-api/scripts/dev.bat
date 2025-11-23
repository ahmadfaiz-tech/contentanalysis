@echo off
REM Development script with hot reload for Rust API on Windows
REM This script uses cargo-watch for automatic recompilation on file changes

echo Starting Rust API with hot reload...
echo Watching for changes in src/ directory
echo.

REM Check if cargo-watch is installed
where cargo-watch >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo cargo-watch is not installed. Installing...
    cargo install cargo-watch
)

REM Set environment variables for development
set RUST_LOG=info
set RUST_BACKTRACE=1
set ENABLE_NATIVE_FALLBACK=true
set WORKER_POOL_SIZE=4

REM Force PyO3 to use Python 3.12 from venv312
set PYO3_PYTHON=D:\Projects\contentanalysis\venv312\Scripts\python.exe

echo Starting cargo-watch...
echo Press Ctrl+C to stop
echo ----------------------------------------

REM Run cargo-watch with the following options:
REM -x run: Execute 'cargo run' on changes
REM -w src: Watch the src directory
REM -w Cargo.toml: Also watch Cargo.toml for dependency changes
REM -c: Clear the screen before each run
REM -q: Quiet mode (less verbose output from cargo-watch itself)

cargo watch -c -q -w src -w Cargo.toml -x run