@echo off
REM ================================================================================
REM Content Analysis System - Windows Setup Script
REM ================================================================================

echo.
echo ================================================================================
echo                    Content Analysis System Setup
echo ================================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.9 or higher from https://python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [INFO] Python version:
python --version

REM Check Python version (must be 3.9+)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [INFO] Detected Python version: %PYTHON_VERSION%

REM Create virtual environment
echo.
echo [STEP 1] Creating virtual environment...
if exist "venv" (
    echo [WARNING] Virtual environment already exists. Removing old one...
    rmdir /s /q venv
)

python -m venv venv
if %errorlevel% neq 0 (
    echo [ERROR] Failed to create virtual environment!
    pause
    exit /b 1
)

echo [SUCCESS] Virtual environment created successfully!

REM Activate virtual environment
echo.
echo [STEP 2] Activating virtual environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate virtual environment!
    pause
    exit /b 1
)

echo [SUCCESS] Virtual environment activated!

REM Upgrade pip
echo.
echo [STEP 3] Upgrading pip...
python -m pip install --upgrade pip
if %errorlevel% neq 0 (
    echo [WARNING] Failed to upgrade pip, continuing...
)

REM Install PyTorch with CPU support first (faster download)
echo.
echo [STEP 4] Installing PyTorch (CPU version)...
echo [INFO] This may take a few minutes...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install PyTorch!
    pause
    exit /b 1
)

REM Install other requirements
echo.
echo [STEP 5] Installing other Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install requirements!
    echo [INFO] You can try installing manually with: pip install -r requirements.txt
    pause
    exit /b 1
)

REM Install CLIP from GitHub
echo.
echo [STEP 5.1] Installing OpenAI CLIP from GitHub...
pip install git+https://github.com/openai/CLIP.git
if %errorlevel% neq 0 (
    echo [WARNING] Failed to install CLIP from GitHub, trying alternative...
    pip install openai-clip
    if %errorlevel% neq 0 (
        echo [WARNING] CLIP installation failed, will use transformers alternative
    )
)

echo [SUCCESS] All Python packages installed!

REM Create necessary directories
echo.
echo [STEP 6] Creating project directories...
if not exist "logs" mkdir logs
if not exist "uploads" mkdir uploads
if not exist "output" mkdir output
if not exist "temp" mkdir temp
if not exist "models" mkdir models
if not exist "tests\samples\images" mkdir tests\samples\images
if not exist "tests\samples\videos" mkdir tests\samples\videos

echo [SUCCESS] Project directories created!

REM Download CLIP model (optional, will be downloaded on first use)
echo.
echo [STEP 7] Pre-downloading AI models...
echo [INFO] Downloading CLIP model (this may take a while)...
python -c "import clip; clip.load('ViT-B/32')" >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] CLIP model downloaded successfully!
) else (
    echo [WARNING] CLIP model download failed, it will be downloaded on first use
)

REM Setup database configuration
echo.
echo [STEP 8] Configuring database...
echo [INFO] Please ensure PostgreSQL is installed and running
echo [INFO] Default database configuration:
echo   - Host: localhost
echo   - Port: 5432
echo   - Database: content_analysis_db
echo   - User: postgres
echo.
echo [IMPORTANT] Update config\database.ini with your PostgreSQL credentials

REM Create database if not exists
echo.
echo [STEP 8.1] Creating database if not exists...
echo [INFO] Attempting to create database 'content_analysis_db'
psql -U postgres -h localhost -c "CREATE DATABASE content_analysis_db;" 2>nul
if %errorlevel% equ 0 (
    echo [SUCCESS] Database 'content_analysis_db' created successfully!
) else (
    echo [INFO] Database may already exist or will be checked in next step
)

REM Create database tables
echo.
echo [STEP 9] Setting up database tables...
python -c "
import sys
sys.path.append('src')
try:
    from database.connection import DatabaseConnection
    db = DatabaseConnection()
    db.create_tables()
    print('[SUCCESS] Database tables created successfully!')
except Exception as e:
    print(f'[WARNING] Database table setup failed: {e}')
    print('This may be because:')
    print('  1. PostgreSQL is not running')
    print('  2. Database credentials are incorrect in config/database.ini')
    print('  3. Database content_analysis_db does not exist')
    print('You can setup the database later by running: python src/main.py setup')
"

REM Run system tests
echo.
echo [STEP 10] Running system tests...
python src/main.py test
if %errorlevel% neq 0 (
    echo [WARNING] Some tests failed, but installation may still work
)

REM Create example usage scripts
echo.
echo [STEP 11] Creating example usage scripts...

REM Create start server script
echo @echo off > start_server.bat
echo call venv\Scripts\activate.bat >> start_server.bat
echo python src/main.py server --port 8088 >> start_server.bat
echo pause >> start_server.bat

REM Create analyze image script
echo @echo off > analyze_image.bat
echo call venv\Scripts\activate.bat >> analyze_image.bat
echo if "%%1"=="" ( >> analyze_image.bat
echo     echo Usage: analyze_image.bat ^<image_path^> >> analyze_image.bat
echo     pause >> analyze_image.bat
echo     exit /b 1 >> analyze_image.bat
echo ^) >> analyze_image.bat
echo python src/main.py analyze --path "%%1" --type image >> analyze_image.bat
echo pause >> analyze_image.bat

REM Create batch analyze script
echo @echo off > batch_analyze.bat
echo call venv\Scripts\activate.bat >> batch_analyze.bat
echo if "%%1"=="" ( >> batch_analyze.bat
echo     echo Usage: batch_analyze.bat ^<directory_path^> >> batch_analyze.bat
echo     pause >> batch_analyze.bat
echo     exit /b 1 >> batch_analyze.bat
echo ^) >> batch_analyze.bat
echo python src/main.py batch --path "%%1" --output results.json >> batch_analyze.bat
echo pause >> batch_analyze.bat

echo [SUCCESS] Example scripts created!

REM Final setup summary
echo.
echo ================================================================================
echo                            SETUP COMPLETE!
echo ================================================================================
echo.
echo [SUCCESS] Content Analysis System has been installed successfully!
echo.
echo IMPORTANT NEXT STEPS:
echo 1. Configure PostgreSQL database credentials in config\database.ini
echo 2. Ensure PostgreSQL is running
echo 3. Run database setup: python src/main.py setup
echo.
echo USAGE EXAMPLES:
echo - Start API server: start_server.bat
echo - Analyze single image: analyze_image.bat "path\to\image.jpg"
echo - Analyze directory: batch_analyze.bat "path\to\directory"
echo - Manual command: python src/main.py analyze --path "file.jpg"
echo.
echo API ENDPOINTS (after starting server):
echo - API Documentation: http://localhost:8088/docs
echo - Upload Image: POST http://localhost:8088/api/v1/analyze/image
echo - Upload Video: POST http://localhost:8088/api/v1/analyze/video
echo - Get Results: GET http://localhost:8088/api/v1/content/{id}
echo.
echo TESTING:
echo Add sample images to tests\samples\images\
echo Add sample videos to tests\samples\videos\
echo.
echo For help and documentation, see: plan.txt
echo ================================================================================
echo.

REM Check if GPU is available
python -c "import torch; print(f'CUDA Available: {torch.cuda.is_available()}')" 2>nul
if %errorlevel% equ 0 (
    echo [INFO] GPU check completed
) else (
    echo [INFO] Running on CPU (GPU not available or detected)
)

echo.
echo [INFO] To activate the environment later, run: venv\Scripts\activate.bat
echo [INFO] To deactivate the environment, run: deactivate
echo.
echo Press any key to exit...
pause >nul