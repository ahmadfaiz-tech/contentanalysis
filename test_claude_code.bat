@echo off
echo ========================================
echo Testing Claude Code Availability
echo ========================================
echo.

echo [1/4] Checking if Claude Code CLI is installed...
where claude >nul 2>&1
if %errorlevel% == 0 (
    echo ✓ Claude Code CLI found in PATH
    claude --version
) else (
    echo ✗ Claude Code CLI not found in PATH
)

echo.
echo [2/4] Checking if Claude Code is in common installation directories...
if exist "%USERPROFILE%\AppData\Local\Programs\Claude\Claude.exe" (
    echo ✓ Claude Code found in: %USERPROFILE%\AppData\Local\Programs\Claude\
) else (
    echo ✗ Claude Code not found in Local Programs
)

if exist "%USERPROFILE%\AppData\Roaming\Claude\Claude.exe" (
    echo ✓ Claude Code found in: %USERPROFILE%\AppData\Roaming\Claude\
) else (
    echo ✗ Claude Code not found in Roaming
)

if exist "C:\Program Files\Claude\Claude.exe" (
    echo ✓ Claude Code found in: C:\Program Files\Claude\
) else (
    echo ✗ Claude Code not found in Program Files
)

if exist "C:\Program Files (x86)\Claude\Claude.exe" (
    echo ✓ Claude Code found in: C:\Program Files (x86)\Claude\
) else (
    echo ✗ Claude Code not found in Program Files (x86)
)

echo.
echo [3/4] Checking Python packages for Claude...
python -c "import anthropic; print('✓ Anthropic Python package found')" 2>nul
if %errorlevel% == 0 (
    python -c "import anthropic; print('Version:', anthropic.__version__)"
) else (
    echo ✗ Anthropic Python package not found
)

echo.
echo [4/4] Checking environment variables...
if defined ANTHROPIC_API_KEY (
    echo ✓ ANTHROPIC_API_KEY environment variable found
    echo   (Length: %ANTHROPIC_API_KEY:~0,10%...)
) else (
    echo ✗ ANTHROPIC_API_KEY environment variable not found
)

if defined CLAUDE_API_KEY (
    echo ✓ CLAUDE_API_KEY environment variable found
    echo   (Length: %CLAUDE_API_KEY:~0,10%...)
) else (
    echo ✗ CLAUDE_API_KEY environment variable not found
)

echo.
echo ========================================
echo Test Complete
echo ========================================
echo.
echo If Claude Code is found, you can use it as an API alternative to Ollama.
echo If not found, you may need to install it from: https://claude.ai/
echo.
pause
