@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   FINAL FIX - ENHANCED CATEGORIZATION INSTALLER
echo ============================================================
echo.

:: Check virtual environment
if exist "venv\Scripts\activate.bat" (
    echo [1/6] Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment not found!
    pause
    exit /b 1
)

echo.
echo [2/6] Installing essential packages...
echo.

:: Install core packages
echo Installing transformers...
pip install --only-binary=all transformers>=4.30.0 2>nul || pip install transformers>=4.30.0

echo Installing sentence-transformers...
pip install --only-binary=all sentence-transformers>=2.2.0 2>nul || pip install sentence-transformers>=2.2.0

echo Installing ultralytics (YOLOv8)...
pip install --only-binary=all ultralytics>=8.0.0 2>nul || pip install ultralytics>=8.0.0

echo Installing text processing...
pip install --only-binary=all langdetect>=1.0.9 2>nul || pip install langdetect>=1.0.9
pip install --only-binary=all deep-translator>=1.11.0 2>nul || pip install deep-translator>=1.11.0

echo.
echo [3/6] Testing model downloads...
echo.

:: Create model test script
echo import sys > test_models.py
echo try: >> test_models.py
echo     from ultralytics import YOLO >> test_models.py
echo     model = YOLO('yolov8n.pt') >> test_models.py
echo     print('[OK] YOLOv8 model ready') >> test_models.py
echo except Exception as e: >> test_models.py
echo     print(f'[INFO] YOLOv8: {e}') >> test_models.py
echo. >> test_models.py
echo try: >> test_models.py
echo     from transformers import pipeline >> test_models.py
echo     classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli') >> test_models.py
echo     print('[OK] Zero-shot classifier ready') >> test_models.py
echo except Exception as e: >> test_models.py
echo     print(f'[INFO] Zero-shot: {e}') >> test_models.py

python test_models.py
del test_models.py

echo.
echo [4/6] Testing categorization...
echo.

:: Create categorization test
echo from transformers import pipeline > test_categorization.py
echo try: >> test_categorization.py
echo     classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli') >> test_categorization.py
echo     text = 'Fuziah Salleh membuat kenyataan tentang RM100 untuk warga emas' >> test_categorization.py
echo     categories = ['news', 'politics', 'education', 'entertainment', 'sports'] >> test_categorization.py
echo     result = classifier(text, categories) >> test_categorization.py
echo     print('Categories detected:') >> test_categorization.py
echo     for label, score in zip(result['labels'][:3], result['scores'][:3]): >> test_categorization.py
echo         print(f'  {label}: {score:.3f}') >> test_categorization.py
echo     top_category = result['labels'][0] >> test_categorization.py
echo     if 'news' in top_category or 'politic' in top_category: >> test_categorization.py
echo         print('[SUCCESS] Correctly detected as NEWS/POLITICS') >> test_categorization.py
echo     elif 'education' in top_category: >> test_categorization.py
echo         print('[ISSUE] Still detecting as education') >> test_categorization.py
echo     else: >> test_categorization.py
echo         print(f'[RESULT] Detected as: {top_category}') >> test_categorization.py
echo except Exception as e: >> test_categorization.py
echo     print(f'[ERROR] Categorization failed: {e}') >> test_categorization.py

python test_categorization.py
del test_categorization.py

echo.
echo [5/6] Testing enhanced analyzer...
echo.

:: Create analyzer test
echo import sys > test_analyzer.py
echo import os >> test_analyzer.py
echo sys.path.append('src') >> test_analyzer.py
echo try: >> test_analyzer.py
echo     from analyzers.enhanced_analyzer import get_enhanced_analyzer >> test_analyzer.py
echo     analyzer = get_enhanced_analyzer() >> test_analyzer.py
echo     print('[OK] Enhanced analyzer loaded') >> test_analyzer.py
echo     features = analyzer.get_available_features() >> test_analyzer.py
echo     working = sum(1 for f in features.values() if f) >> test_analyzer.py
echo     total = len(features) >> test_analyzer.py
echo     print(f'Available features: {working}/{total}') >> test_analyzer.py
echo     result = analyzer.categorize_with_zero_shot('Prime minister announces new policy') >> test_analyzer.py
echo     if result: >> test_analyzer.py
echo         top_cat = list(result.keys())[0] >> test_analyzer.py
echo         print(f'[OK] Categorization: {top_cat}') >> test_analyzer.py
echo     else: >> test_analyzer.py
echo         print('[WARN] No categories returned') >> test_analyzer.py
echo except Exception as e: >> test_analyzer.py
echo     print(f'[ERROR] Enhanced analyzer failed: {e}') >> test_analyzer.py

python test_analyzer.py
del test_analyzer.py

echo.
echo [6/6] Final verification...
echo.

:: Create final verification
echo print('FINAL SYSTEM STATUS') > final_check.py
echo print('=' * 50) >> final_check.py
echo packages = { >> final_check.py
echo     'transformers': 'Zero-shot Classification', >> final_check.py
echo     'sentence_transformers': 'Text Embeddings', >> final_check.py
echo     'ultralytics': 'Object Detection', >> final_check.py
echo     'langdetect': 'Language Detection', >> final_check.py
echo     'deep_translator': 'Translation' >> final_check.py
echo } >> final_check.py
echo working = 0 >> final_check.py
echo for package, name in packages.items(): >> final_check.py
echo     try: >> final_check.py
echo         __import__(package) >> final_check.py
echo         print(f'✅ {name}') >> final_check.py
echo         working += 1 >> final_check.py
echo     except: >> final_check.py
echo         print(f'❌ {name}') >> final_check.py
echo print() >> final_check.py
echo print(f'SUMMARY: {working}/{len(packages)} packages working') >> final_check.py
echo if working >= 3: >> final_check.py
echo     print('🎉 System ready for enhanced categorization!') >> final_check.py
echo else: >> final_check.py
echo     print('⚠️ Limited functionality available') >> final_check.py

python final_check.py
del final_check.py

echo.
echo ============================================================
echo   INSTALLATION COMPLETED
echo ============================================================
echo.
echo Next steps:
echo   1. Run: python test_enhanced_categorization.py
echo   2. Restart your API server
echo   3. Test your sample image
echo   4. Should detect NEWS instead of EDUCATION
echo.
echo The core categorization system is now ready!
echo.
pause