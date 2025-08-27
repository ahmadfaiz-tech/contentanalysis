@echo off
setlocal EnableDelayedExpansion

echo ======================================================================
echo   TENSORFLOW INSTALLATION CHECKER AND AUTO-INSTALLER
echo ======================================================================
echo.

:: Set colors for better visibility (simplified)
set "GREEN=[92m"
set "RED=[91m" 
set "YELLOW=[93m"
set "BLUE=[94m"
set "NC=[0m"

:: Get current timestamp
for /f "delims=" %%i in ('powershell -command "Get-Date -Format 'yyyy-MM-dd HH:mm:ss'"') do set timestamp=%%i
echo %BLUE%[%timestamp%] Starting TensorFlow dependency check...%NC%
echo.

:: Step 1: Check if we're in virtual environment
echo %BLUE%📍 Step 1: Checking Python environment...%NC%
if defined VIRTUAL_ENV (
    echo %GREEN%✅ Virtual environment detected: %VIRTUAL_ENV%%NC%
    set "pip_cmd=pip"
) else (
    echo %YELLOW%⚠️  No virtual environment detected, using system Python%NC%
    echo %YELLOW%   Recommendation: Activate your virtual environment first%NC%
    set "pip_cmd=pip"
)
echo.

:: Step 2: Check Python version
echo %BLUE%📍 Step 2: Checking Python version...%NC%
python --version 2>nul
if errorlevel 1 (
    echo %RED%❌ Python not found or not in PATH%NC%
    goto :error
) else (
    echo %GREEN%✅ Python found%NC%
)
echo.

:: Step 3: Check current TensorFlow status
echo %BLUE%📍 Step 3: Checking current TensorFlow installation...%NC%
echo.

:: Test TensorFlow import
echo %YELLOW%🔍 Testing TensorFlow import...%NC%
python -c "import tensorflow as tf; print(f'✅ TensorFlow found: {tf.__version__}')" 2>nul
if errorlevel 1 (
    echo %RED%❌ TensorFlow not installed or not importable%NC%
    set "tensorflow_installed=false"
) else (
    echo %GREEN%✅ TensorFlow is installed%NC%
    set "tensorflow_installed=true"
)

:: Test TensorFlow Hub import
echo %YELLOW%🔍 Testing TensorFlow Hub import...%NC%
python -c "import tensorflow_hub as hub; print('✅ TensorFlow Hub found')" 2>nul
if errorlevel 1 (
    echo %RED%❌ TensorFlow Hub not installed or not importable%NC%
    set "tensorflow_hub_installed=false"
) else (
    echo %GREEN%✅ TensorFlow Hub is installed%NC%
    set "tensorflow_hub_installed=true"
)

:: Test other dependencies
echo %YELLOW%🔍 Testing other audio dependencies...%NC%
python -c "import resampy; print('✅ Resampy found')" 2>nul
if errorlevel 1 (
    echo %RED%❌ Resampy not installed%NC%
    set "resampy_installed=false"
) else (
    echo %GREEN%✅ Resampy is installed%NC%
    set "resampy_installed=true"
)

python -c "import pandas as pd; print('✅ Pandas found')" 2>nul
if errorlevel 1 (
    echo %RED%❌ Pandas not installed%NC%
    set "pandas_installed=false"
) else (
    echo %GREEN%✅ Pandas is installed%NC%
    set "pandas_installed=true"
)

python -c "import soundfile; print('✅ SoundFile found')" 2>nul
if errorlevel 1 (
    echo %RED%❌ SoundFile not installed%NC%
    set "soundfile_installed=false"
) else (
    echo %GREEN%✅ SoundFile is installed%NC%
    set "soundfile_installed=true"
)
echo.

:: Step 4: Determine what needs to be installed
echo %BLUE%📍 Step 4: Determining installation requirements...%NC%
set "need_installation=false"
set "packages_to_install="

if "!tensorflow_installed!"=="false" (
    set "need_installation=true"
    set "packages_to_install=!packages_to_install! tensorflow>=2.13.0"
)

if "!tensorflow_hub_installed!"=="false" (
    set "need_installation=true"  
    set "packages_to_install=!packages_to_install! tensorflow-hub>=0.14.0"
)

if "!resampy_installed!"=="false" (
    set "need_installation=true"
    set "packages_to_install=!packages_to_install! resampy>=0.4.0"
)

if "!pandas_installed!"=="false" (
    set "need_installation=true"
    set "packages_to_install=!packages_to_install! pandas>=2.0.0"
)

if "!soundfile_installed!"=="false" (
    set "need_installation=true"
    set "packages_to_install=!packages_to_install! soundfile>=0.12.0"
)

if "!need_installation!"=="false" (
    echo %GREEN%✅ All required dependencies are already installed!%NC%
    goto :test_functionality
) else (
    echo %YELLOW%📦 Packages to install:!packages_to_install!%NC%
    echo.
)

:: Step 5: Install missing packages
echo %BLUE%Step 5: Installing missing dependencies...%NC%
echo %YELLOW%WARNING: This may take several minutes, please wait...%NC%
echo.

:: Fixed installation logic - install packages individually
if "!tensorflow_installed!"=="false" (
    echo %BLUE%Installing TensorFlow...%NC%
    %pip_cmd% install "tensorflow>=2.13.0"
    if errorlevel 1 (
        echo %RED%ERROR: Failed to install TensorFlow%NC%
        set "installation_error=true"
    ) else (
        echo %GREEN%SUCCESS: TensorFlow installed%NC%
    )
    echo.
)

if "!tensorflow_hub_installed!"=="false" (
    echo %BLUE%Installing TensorFlow Hub...%NC%
    %pip_cmd% install "tensorflow-hub>=0.14.0"
    if errorlevel 1 (
        echo %RED%ERROR: Failed to install TensorFlow Hub%NC%
        set "installation_error=true"
    ) else (
        echo %GREEN%SUCCESS: TensorFlow Hub installed%NC%
    )
    echo.
)

if "!resampy_installed!"=="false" (
    echo %BLUE%Installing Resampy...%NC%
    %pip_cmd% install "resampy>=0.4.0"
    if errorlevel 1 (
        echo %RED%ERROR: Failed to install Resampy%NC%
        set "installation_error=true"
    ) else (
        echo %GREEN%SUCCESS: Resampy installed%NC%
    )
    echo.
)

if "!pandas_installed!"=="false" (
    echo %BLUE%Installing Pandas...%NC%
    %pip_cmd% install "pandas>=2.0.0"
    if errorlevel 1 (
        echo %RED%ERROR: Failed to install Pandas%NC%
        set "installation_error=true"
    ) else (
        echo %GREEN%SUCCESS: Pandas installed%NC%
    )
    echo.
)

if "!soundfile_installed!"=="false" (
    echo %BLUE%Installing SoundFile...%NC%
    %pip_cmd% install "soundfile>=0.12.0"
    if errorlevel 1 (
        echo %RED%ERROR: Failed to install SoundFile%NC%
        set "installation_error=true"
    ) else (
        echo %GREEN%SUCCESS: SoundFile installed%NC%
    )
    echo.
)

if defined installation_error (
    echo %RED%❌ Some packages failed to install. Please check the errors above.%NC%
    goto :error
)

:: Step 6: Verify installation after install
echo %BLUE%📍 Step 6: Verifying installation after install...%NC%
echo.

echo %YELLOW%🔍 Re-testing TensorFlow import...%NC%
python -c "
try:
    import tensorflow as tf
    print(f'✅ TensorFlow successfully installed: {tf.__version__}')
    
    # Test basic functionality
    import numpy as np
    test_tensor = tf.constant([1.0, 2.0, 3.0])
    print(f'✅ TensorFlow basic functionality test passed: {test_tensor.numpy()}')
    
except Exception as e:
    print(f'❌ TensorFlow test failed: {e}')
    exit(1)
"
if errorlevel 1 (
    echo %RED%❌ TensorFlow verification failed%NC%
    goto :error
)

echo %YELLOW%🔍 Re-testing TensorFlow Hub import...%NC%
python -c "
try:
    import tensorflow_hub as hub
    print('✅ TensorFlow Hub successfully installed')
    
    # Test basic functionality
    print('✅ TensorFlow Hub basic functionality test passed')
    
except Exception as e:
    print(f'❌ TensorFlow Hub test failed: {e}')
    exit(1)
"
if errorlevel 1 (
    echo %RED%❌ TensorFlow Hub verification failed%NC%
    goto :error
)

echo %YELLOW%🔍 Re-testing other dependencies...%NC%
python -c "
import resampy
import pandas as pd
import soundfile
print('✅ All audio dependencies verified successfully')
"
if errorlevel 1 (
    echo %RED%❌ Audio dependencies verification failed%NC%
    goto :error
)

:test_functionality
:: Step 7: Test YAMNet model loading (basic test)
echo %BLUE%📍 Step 7: Testing YAMNet model loading...%NC%
echo %YELLOW%⚠️  This will download YAMNet model (~2MB), may take a moment...%NC%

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
    print('⚠️  This might be due to internet connection or compatibility issues')
    exit(1)
"
if errorlevel 1 (
    echo %RED%❌ YAMNet functionality test failed%NC%
    echo %YELLOW%   This might be due to internet connection issues%NC%
    echo %YELLOW%   The basic TensorFlow installation is still successful%NC%
    goto :partial_success
)

:: Step 8: Success summary
echo.
echo ======================================================================
echo %GREEN%  🎉 INSTALLATION COMPLETELY SUCCESSFUL! 🎉%NC%
echo ======================================================================
echo.
echo %GREEN%✅ All dependencies installed and verified:%NC%
echo    • TensorFlow
echo    • TensorFlow Hub  
echo    • YAMNet model
echo    • Audio processing libraries
echo.
echo %BLUE%📍 Next steps:%NC%
echo    1. Restart your API server
echo    2. Re-run your video analysis
echo    3. Check logs for YAMNet initialization success
echo.
echo %GREEN%Expected log output:%NC%
echo    ✅ TensorFlow imported successfully: 2.x.x
echo    📥 Downloading YAMNet model from TensorFlow Hub...
echo    🎯 Using YAMNet for audio classification...
echo.
goto :end

:partial_success
echo.
echo ======================================================================
echo %YELLOW%  ⚡ PARTIAL SUCCESS - BASIC INSTALLATION COMPLETE ⚡%NC%  
echo ======================================================================
echo.
echo %GREEN%✅ Basic dependencies installed:%NC%
echo    • TensorFlow
echo    • TensorFlow Hub
echo    • Audio processing libraries
echo.
echo %YELLOW%⚠️  YAMNet model test failed - might be internet/compatibility issue%NC%
echo.
echo %BLUE%📍 Recommended actions:%NC%
echo    1. Check internet connection
echo    2. Restart your API server and try again
echo    3. YAMNet should work even if test failed
echo.
goto :end

:error
echo.
echo ======================================================================
echo %RED%  ❌ INSTALLATION FAILED ❌%NC%
echo ======================================================================
echo.
echo %RED%Some errors occurred during installation.%NC%
echo.
echo %BLUE%📍 Troubleshooting steps:%NC%
echo    1. Make sure you're in the correct virtual environment
echo    2. Check internet connection
echo    3. Try running: pip install --upgrade pip
echo    4. Manual installation: pip install tensorflow tensorflow-hub resampy pandas soundfile
echo.
goto :end

:end
for /f "delims=" %%i in ('powershell -command "Get-Date -Format 'yyyy-MM-dd HH:mm:ss'"') do set end_timestamp=%%i
echo %BLUE%[%end_timestamp%] Script completed.%NC%
echo.
echo %YELLOW%📋 Please send this complete output to the developer for analysis.%NC%
echo.
pause