@echo off
echo Testing Claude Code Availability
echo ================================
echo.

echo [1] Checking Claude Code CLI...
where claude >nul 2>&1
if %errorlevel% == 0 (
    echo ✓ Claude Code CLI found
    claude --version
) else (
    echo ✗ Claude Code CLI not found
)

echo.
echo [2] Checking Python anthropic package...
python -c "import anthropic; print('✓ Anthropic package found')" 2>nul
if %errorlevel% == 0 (
    python -c "import anthropic; print('Version:', anthropic.__version__)"
) else (
    echo ✗ Anthropic package not found
)

echo.
echo [3] Checking environment variables...
if defined ANTHROPIC_API_KEY (
    echo ✓ ANTHROPIC_API_KEY found
) else (
    echo ✗ ANTHROPIC_API_KEY not found
)

echo.
echo Test complete!
pause
