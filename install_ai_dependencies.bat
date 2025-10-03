@echo off
echo ================================================================================
echo                   NASI CONTENT ANALYSIS - AI DEPENDENCIES INSTALLER
echo ================================================================================
echo.
echo This script will install and verify all AI/ML dependencies required for
echo accurate content analysis, including emotion detection, sentiment analysis,
echo and natural language processing capabilities.
echo.
echo Starting installation...
echo.

:: Set error handling
set "INSTALL_LOG=%~dp0install_log.txt"
set "ERROR_COUNT=0"
echo [%date% %time%] Starting AI dependencies installation > "%INSTALL_LOG%"

:: Ensure we're in the right directory
cd /d "%~dp0"

:: Check if virtual environment exists
if not exist "venv\" (
    echo ❌ Virtual environment not found. Please create it first with:
    echo    python -m venv venv
    echo    venv\Scripts\activate
    pause
    exit /b 1
)

echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo ================================================================================
echo                             INSTALLING AI PACKAGES
echo ================================================================================
echo.

:: Core Sentiment Analysis
echo 📦 Installing VADER Sentiment Analysis...
venv\Scripts\pip.exe install vaderSentiment==3.3.2 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] VADER Sentiment installation failed >> "%INSTALL_LOG%"

echo 📦 Installing TextBlob (backup sentiment analysis)...
venv\Scripts\pip.exe install textblob==0.17.1 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] TextBlob installation failed >> "%INSTALL_LOG%"

:: Advanced NLP
echo 📦 Installing spaCy for advanced NLP...
venv\Scripts\pip.exe install spacy==3.7.2 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] spaCy installation failed >> "%INSTALL_LOG%"

echo 📦 Installing spaCy English model...
venv\Scripts\python.exe -m spacy download en_core_web_sm
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] spaCy English model download failed >> "%INSTALL_LOG%"

:: Emotion Detection
echo 📦 Installing FER (Facial Emotion Recognition)...
venv\Scripts\pip.exe install fer==22.5.1 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] FER installation failed >> "%INSTALL_LOG%"

:: Enhanced Text Analysis
echo 📦 Installing NLTK for advanced text processing...
venv\Scripts\pip.exe install nltk==3.9.1 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] NLTK installation failed >> "%INSTALL_LOG%"

:: Download NLTK data
echo 📦 Downloading NLTK data packages...
venv\Scripts\python.exe -c "import nltk; nltk.download('punkt', quiet=True); nltk.download('vader_lexicon', quiet=True); nltk.download('stopwords', quiet=True); nltk.download('wordnet', quiet=True)"
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] NLTK data download failed >> "%INSTALL_LOG%"

:: Enhanced Transformers
echo 📦 Upgrading Transformers for better classification...
venv\Scripts\pip.exe install transformers==4.35.2 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] Transformers upgrade failed >> "%INSTALL_LOG%"

:: Computer Vision Enhancement
echo 📦 Installing OpenCV for enhanced image processing...
venv\Scripts\pip.exe install opencv-python==4.8.1.78 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] OpenCV installation failed >> "%INSTALL_LOG%"

:: Audio Emotion Analysis
echo 📦 Installing librosa for audio emotion analysis...
venv\Scripts\pip.exe install librosa==0.10.1 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] librosa installation failed >> "%INSTALL_LOG%"

:: Additional ML tools
echo 📦 Installing scikit-learn for enhanced classification...
venv\Scripts\pip.exe install scikit-learn==1.3.2 --upgrade
if %errorlevel% neq 0 set /a ERROR_COUNT+=1 & echo [ERROR] scikit-learn installation failed >> "%INSTALL_LOG%"

echo.
echo ================================================================================
echo                            VERIFICATION TESTS
echo ================================================================================
echo.

:: Create verification script
echo import sys, traceback > verify_deps.py
echo. >> verify_deps.py
echo def test_import(module_name, display_name): >> verify_deps.py
echo     try: >> verify_deps.py
echo         exec(f"import {module_name}") >> verify_deps.py
echo         print(f"✅ {display_name}: Available") >> verify_deps.py
echo         return True >> verify_deps.py
echo     except ImportError as e: >> verify_deps.py
echo         print(f"❌ {display_name}: MISSING - {e}") >> verify_deps.py
echo         return False >> verify_deps.py
echo     except Exception as e: >> verify_deps.py
echo         print(f"⚠️  {display_name}: ERROR - {e}") >> verify_deps.py
echo         return False >> verify_deps.py
echo. >> verify_deps.py
echo def test_vader(): >> verify_deps.py
echo     try: >> verify_deps.py
echo         from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer >> verify_deps.py
echo         analyzer = SentimentIntensityAnalyzer() >> verify_deps.py
echo         result = analyzer.polarity_scores("This is a great day!") >> verify_deps.py
echo         print(f"✅ VADER Sentiment: Working (pos={result['pos']:.2f})") >> verify_deps.py
echo         return True >> verify_deps.py
echo     except Exception as e: >> verify_deps.py
echo         print(f"❌ VADER Sentiment: FAILED - {e}") >> verify_deps.py
echo         return False >> verify_deps.py
echo. >> verify_deps.py
echo def test_spacy(): >> verify_deps.py
echo     try: >> verify_deps.py
echo         import spacy >> verify_deps.py
echo         nlp = spacy.load("en_core_web_sm") >> verify_deps.py
echo         doc = nlp("This is a test sentence.") >> verify_deps.py
echo         print(f"✅ spaCy + English Model: Working ({len(doc)} tokens)") >> verify_deps.py
echo         return True >> verify_deps.py
echo     except Exception as e: >> verify_deps.py
echo         print(f"❌ spaCy + English Model: FAILED - {e}") >> verify_deps.py
echo         return False >> verify_deps.py
echo. >> verify_deps.py
echo def test_transformers(): >> verify_deps.py
echo     try: >> verify_deps.py
echo         from transformers import pipeline >> verify_deps.py
echo         classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli") >> verify_deps.py
echo         print("✅ Transformers Zero-Shot: Working") >> verify_deps.py
echo         return True >> verify_deps.py
echo     except Exception as e: >> verify_deps.py
echo         print(f"⚠️  Transformers Zero-Shot: Limited - {e}") >> verify_deps.py
echo         return False >> verify_deps.py
echo. >> verify_deps.py
echo print("🔍 DEPENDENCY VERIFICATION REPORT") >> verify_deps.py
echo print("=" * 50) >> verify_deps.py
echo. >> verify_deps.py
echo success_count = 0 >> verify_deps.py
echo total_tests = 0 >> verify_deps.py
echo. >> verify_deps.py
echo tests = [ >> verify_deps.py
echo     ("vaderSentiment", "VADER Sentiment"), >> verify_deps.py
echo     ("textblob", "TextBlob"), >> verify_deps.py
echo     ("spacy", "spaCy"), >> verify_deps.py
echo     ("fer", "FER Emotion Detection"), >> verify_deps.py
echo     ("nltk", "NLTK"), >> verify_deps.py
echo     ("transformers", "Transformers"), >> verify_deps.py
echo     ("cv2", "OpenCV"), >> verify_deps.py
echo     ("librosa", "Librosa"), >> verify_deps.py
echo     ("sklearn", "scikit-learn"), >> verify_deps.py
echo ] >> verify_deps.py
echo. >> verify_deps.py
echo for module, name in tests: >> verify_deps.py
echo     if test_import(module, name): >> verify_deps.py
echo         success_count += 1 >> verify_deps.py
echo     total_tests += 1 >> verify_deps.py
echo. >> verify_deps.py
echo print() >> verify_deps.py
echo print("🧪 FUNCTIONAL TESTS") >> verify_deps.py
echo print("-" * 30) >> verify_deps.py
echo if test_vader(): success_count += 1 >> verify_deps.py
echo total_tests += 1 >> verify_deps.py
echo if test_spacy(): success_count += 1 >> verify_deps.py
echo total_tests += 1 >> verify_deps.py
echo if test_transformers(): success_count += 1 >> verify_deps.py
echo total_tests += 1 >> verify_deps.py
echo. >> verify_deps.py
echo print() >> verify_deps.py
echo print(f"📊 OVERALL RESULT: {success_count}/{total_tests} tests passed ({success_count/total_tests*100:.1f}%%)") >> verify_deps.py
echo. >> verify_deps.py
echo if success_count == total_tests: >> verify_deps.py
echo     print("🎉 ALL DEPENDENCIES SUCCESSFULLY INSTALLED AND VERIFIED!") >> verify_deps.py
echo elif success_count ^>= total_tests * 0.8: >> verify_deps.py
echo     print("⚠️  MOSTLY SUCCESSFUL - Some optional components may be missing") >> verify_deps.py
echo else: >> verify_deps.py
echo     print("❌ INSTALLATION INCOMPLETE - Please check error messages above") >> verify_deps.py

echo Running verification tests...
venv\Scripts\python.exe verify_deps.py

echo.
echo ================================================================================
echo                                INSTALLATION SUMMARY
echo ================================================================================

if %ERROR_COUNT% equ 0 (
    echo ✅ Installation completed successfully with no errors!
) else (
    echo ⚠️  Installation completed with %ERROR_COUNT% errors. Check install_log.txt for details.
)

echo.
echo 📋 What was installed:
echo    • VADER Sentiment Analysis - for accurate emotion detection
echo    • TextBlob - backup sentiment analysis
echo    • spaCy + English model - advanced NLP processing
echo    • FER - facial emotion recognition
echo    • NLTK + data packages - text processing utilities
echo    • Enhanced Transformers - better zero-shot classification
echo    • OpenCV - advanced image processing
echo    • librosa - audio emotion analysis
echo    • scikit-learn - enhanced ML classification
echo.
echo 🚀 Your content analysis system is now enhanced for maximum accuracy!
echo.
echo Check the verification report above to ensure all components are working.
echo If any component shows as FAILED, please run this script again or install manually.
echo.

:: Cleanup
if exist verify_deps.py del verify_deps.py

echo Installation log saved to: %INSTALL_LOG%
echo.
pause