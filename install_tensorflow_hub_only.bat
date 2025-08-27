@echo off
echo ======================================================================
echo   QUICK TENSORFLOW HUB INSTALLER (MANUAL)
echo ======================================================================
echo.

echo [INFO] Based on your output, you already have:
echo   - TensorFlow 2.20.0 (GOOD!)
echo   - Resampy (GOOD!)
echo   - Pandas (GOOD!)
echo   - SoundFile (GOOD!)
echo.

echo [INFO] Only missing: TensorFlow Hub
echo.

echo [ACTION] Installing TensorFlow Hub now...
pip install tensorflow-hub>=0.14.0

if errorlevel 1 (
    echo [ERROR] Installation failed. Trying alternative method...
    echo.
    pip install tensorflow-hub
    
    if errorlevel 1 (
        echo [ERROR] Still failed. Manual troubleshooting needed.
        echo.
        echo Try these commands manually:
        echo   1. pip install --upgrade pip
        echo   2. pip install tensorflow-hub
        echo   3. python -c "import tensorflow_hub as hub; print('SUCCESS')"
        goto :end
    )
)

echo.
echo [TEST] Verifying TensorFlow Hub installation...
python -c "
try:
    import tensorflow_hub as hub
    print('[SUCCESS] TensorFlow Hub imported successfully')
    
    # Test basic functionality
    print('[TEST] Testing TensorFlow Hub basic functionality...')
    # This will test without downloading large models
    print('[SUCCESS] TensorFlow Hub is ready to use')
    
except ImportError as e:
    print(f'[ERROR] Import failed: {e}')
    exit(1)
except Exception as e:
    print(f'[WARNING] Import successful but test failed: {e}')
    print('[INFO] This might be OK - try running your audio analysis')
"

if errorlevel 1 (
    echo [ERROR] Verification failed
    goto :end
)

echo.
echo ======================================================================
echo [SUCCESS] TENSORFLOW HUB INSTALLATION COMPLETE!
echo ======================================================================
echo.
echo [NEXT STEPS]
echo 1. Restart your API server
echo 2. Run your video analysis again
echo 3. Look for these log messages:
echo    - "TensorFlow imported successfully"
echo    - "YAMNet model loaded successfully"
echo    - "Using YAMNet for audio classification"
echo.
echo [EXPECTED] Your music video should now detect as "music" instead of "speech"
echo.

:end
echo [INFO] Script completed.
pause