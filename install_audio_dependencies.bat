@echo off
setlocal EnableDelayedExpansion

echo ======================================================================
echo   AUDIO ANALYSIS DEPENDENCIES INSTALLER
echo ======================================================================
echo.

:: Get current timestamp
for /f "delims=" %%i in ('powershell -command "Get-Date -Format 'yyyy-MM-dd HH:mm:ss'"') do set timestamp=%%i
echo [%timestamp%] Starting audio dependencies installation...
echo.

:: Step 1: Check if we're in virtual environment
echo === Step 1: Checking Python environment ===
if defined VIRTUAL_ENV (
    echo ✅ Virtual environment detected: %VIRTUAL_ENV%
    set "pip_cmd=pip"
) else (
    echo ⚠️  No virtual environment detected, using system Python
    echo    Recommendation: Activate your virtual environment first
    set "pip_cmd=pip"
)
echo.

:: Step 2: Check Python version
echo === Step 2: Checking Python version ===
python --version 2>nul
if errorlevel 1 (
    echo ❌ Python not found or not in PATH
    goto :error
) else (
    echo ✅ Python found
)
echo.

:: Step 3: Upgrade pip first
echo === Step 3: Upgrading pip ===
%pip_cmd% install --upgrade pip
echo.

:: Step 4: Install audio dependencies in order
echo === Step 4: Installing Audio Dependencies ===
echo This may take several minutes, please wait...
echo.

echo [1/8] Installing TensorFlow...
%pip_cmd% install "tensorflow>=2.13.0"
if errorlevel 1 (
    echo ❌ TensorFlow installation failed
    set "error_found=true"
) else (
    echo ✅ TensorFlow installed successfully
)
echo.

echo [2/8] Installing TensorFlow Hub...
%pip_cmd% install "tensorflow-hub>=0.14.0"
if errorlevel 1 (
    echo ❌ TensorFlow Hub installation failed
    set "error_found=true"
) else (
    echo ✅ TensorFlow Hub installed successfully
)
echo.

echo [3/8] Installing Resampy...
%pip_cmd% install "resampy>=0.4.0"
if errorlevel 1 (
    echo ❌ Resampy installation failed
    set "error_found=true"
) else (
    echo ✅ Resampy installed successfully
)
echo.

echo [4/8] Installing SoundFile...
%pip_cmd% install "soundfile>=0.12.0"
if errorlevel 1 (
    echo ❌ SoundFile installation failed
    set "error_found=true"
) else (
    echo ✅ SoundFile installed successfully
)
echo.

echo [5/8] Installing Librosa...
%pip_cmd% install "librosa>=0.10.0"
if errorlevel 1 (
    echo ❌ Librosa installation failed
    set "error_found=true"
) else (
    echo ✅ Librosa installed successfully
)
echo.

echo [6/8] Installing scikit-image...
%pip_cmd% install "scikit-image>=0.21.0"
if errorlevel 1 (
    echo ❌ scikit-image installation failed
    set "error_found=true"
) else (
    echo ✅ scikit-image installed successfully
)
echo.

echo [7/8] Installing Mutagen...
%pip_cmd% install "mutagen>=1.47.0"
if errorlevel 1 (
    echo ❌ Mutagen installation failed
    set "error_found=true"
) else (
    echo ✅ Mutagen installed successfully
)
echo.

echo [8/8] Installing Pandas (if not already installed)...
%pip_cmd% install "pandas>=2.0.0"
if errorlevel 1 (
    echo ❌ Pandas installation failed
    set "error_found=true"
) else (
    echo ✅ Pandas installed successfully
)
echo.

if defined error_found (
    echo ❌ Some packages failed to install. Please check the errors above.
    goto :partial_success
)

:: Step 5: Verify installations
echo === Step 5: Verifying installations ===
echo.

echo Testing TensorFlow...
python -c "import tensorflow as tf; print(f'✅ TensorFlow {tf.__version__} imported successfully')"
if errorlevel 1 (
    echo ❌ TensorFlow verification failed
    set "verify_error=true"
)

echo Testing TensorFlow Hub...
python -c "import tensorflow_hub as hub; print('✅ TensorFlow Hub imported successfully')"
if errorlevel 1 (
    echo ❌ TensorFlow Hub verification failed
    set "verify_error=true"
)

echo Testing Librosa...
python -c "import librosa; print('✅ Librosa imported successfully')"
if errorlevel 1 (
    echo ❌ Librosa verification failed
    set "verify_error=true"
)

echo Testing Mutagen...
python -c "import mutagen; print('✅ Mutagen imported successfully')"
if errorlevel 1 (
    echo ❌ Mutagen verification failed
    set "verify_error=true"
)

echo Testing other dependencies...
python -c "
import resampy
import soundfile
import pandas as pd
print('✅ All other dependencies imported successfully')
"
if errorlevel 1 (
    echo ❌ Other dependencies verification failed
    set "verify_error=true"
)

if defined verify_error (
    goto :verification_failed
)

:: Step 6: Test YAMNet functionality
echo.
echo === Step 6: Testing YAMNet model loading ===
echo This will download YAMNet model (~2MB), may take a moment...

python -c "
try:
    print('🔍 Testing YAMNet model download...')
    import tensorflow as tf
    import tensorflow_hub as hub
    import numpy as np
    
    # Test model loading
    print('📥 Loading YAMNet model from TensorFlow Hub...')
    yamnet_model = hub.load('https://tfhub.dev/google/yamnet/1')
    print('✅ YAMNet model loaded successfully')
    
    # Test with dummy audio
    print('🧪 Testing YAMNet with dummy audio...')
    dummy_audio = np.random.normal(0, 0.1, 16000).astype(np.float32)
    scores, embeddings, spectrogram = yamnet_model(dummy_audio)
    print(f'✅ YAMNet functionality test passed: {scores.shape} scores generated')
    
    # Test class names loading
    import pandas as pd
    class_map_path = hub.resolve('https://tfhub.dev/google/yamnet/1') + '/assets/yamnet_class_map.csv'
    class_map = pd.read_csv(class_map_path)
    class_names = class_map['display_name'].values
    print(f'✅ YAMNet class names loaded: {len(class_names)} classes')
    
    print('🎯 YAMNet complete test PASSED!')
    
except Exception as e:
    print(f'❌ YAMNet test failed: {e}')
    print('⚠️  This might be due to internet connection issues')
    exit(1)
"
if errorlevel 1 (
    echo ❌ YAMNet functionality test failed
    echo    This might be due to internet connection issues
    echo    The basic installations are still successful
    goto :partial_success
)

:: Success!
echo.
echo ======================================================================
echo   🎉 INSTALLATION COMPLETELY SUCCESSFUL! 🎉
echo ======================================================================
echo.
echo ✅ All audio dependencies installed and verified:
echo    • TensorFlow + TensorFlow Hub
echo    • YAMNet model tested and working
echo    • Librosa for spectral analysis
echo    • Mutagen for audio metadata
echo    • All supporting libraries
echo.
echo 📍 Next steps:
echo    1. Restart your API server
echo    2. Re-run your video analysis
echo    3. Check logs for improved audio classification
echo.
echo Expected improvements:
echo    ✅ YAMNet-based audio classification
echo    ✅ Spectral analysis fallback
echo    ✅ Enhanced metadata-based heuristics
echo    ✅ Music videos should now detect as "music"
echo.
goto :end

:verification_failed
echo.
echo ======================================================================
echo   ⚠️ INSTALLATION PARTIAL SUCCESS ⚠️  
echo ======================================================================
echo.
echo ✅ Packages installed but some verification tests failed
echo.
echo 📍 Recommended actions:
echo    1. Check internet connection
echo    2. Restart your Python environment
echo    3. Try running your API server anyway - it might still work
echo.
goto :end

:partial_success
echo.
echo ======================================================================
echo   ⚡ PARTIAL SUCCESS ⚡
echo ======================================================================
echo.
echo ⚠️ Some packages installed but there were errors
echo.
echo 📍 Recommended actions:
echo    1. Check the error messages above
echo    2. Try installing failed packages manually
echo    3. Check internet connection
echo    4. Restart your API server and test
echo.
goto :end

:error
echo.
echo ======================================================================
echo   ❌ INSTALLATION FAILED ❌
echo ======================================================================
echo.
echo 📍 Troubleshooting steps:
echo    1. Make sure you're in the correct virtual environment
echo    2. Check internet connection
echo    3. Try running: pip install --upgrade pip
echo    4. Manual installation: pip install tensorflow tensorflow-hub librosa mutagen
echo.
goto :end

:end
for /f "delims=" %%i in ('powershell -command "Get-Date -Format 'yyyy-MM-dd HH:mm:ss'"') do set end_timestamp=%%i
echo [%end_timestamp%] Script completed.
echo.
pause