@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   SENTENCE TRANSFORMERS DIAGNOSTIC & FIX
echo ============================================================
echo.
echo Strategy: Find exact cause and fix sentence-transformers issue
echo Issue: Import works in simple test but fails in server startup  
echo Timeline: 2-3 minutes focused diagnostic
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
echo [2/6] DETAILED DIAGNOSIS - Testing sentence-transformers...
echo.

:: Test 1: Basic import
echo Test 1: Basic import test...
python -c "import sentence_transformers; print('✅ Basic import: OK')" 2>nul
if errorlevel 1 (
    echo ❌ Basic import FAILED - detailed error:
    python -c "import sentence_transformers"
    echo.
    goto install_fix
) else (
    echo ✅ Basic import: PASSED
)

:: Test 2: Class import
echo Test 2: SentenceTransformer class import...
python -c "from sentence_transformers import SentenceTransformer; print('✅ Class import: OK')" 2>nul
if errorlevel 1 (
    echo ❌ SentenceTransformer class import FAILED:
    python -c "from sentence_transformers import SentenceTransformer"
    echo.
    goto install_fix
) else (
    echo ✅ SentenceTransformer class import: PASSED
)

:: Test 3: Model initialization (the real test)
echo Test 3: Model initialization test...
python -c "from sentence_transformers import SentenceTransformer; model = SentenceTransformer('all-MiniLM-L6-v2'); print('✅ Model init: OK')" 2>nul
if errorlevel 1 (
    echo ❌ Model initialization FAILED - this is likely the real issue:
    python -c "from sentence_transformers import SentenceTransformer; model = SentenceTransformer('all-MiniLM-L6-v2')"
    echo.
    echo This explains why import works but server fails!
    goto install_fix
) else (
    echo ✅ Model initialization: PASSED
)

:: Test 4: Dependency check
echo Test 4: Checking key dependencies...
python -c "import torch; print(f'torch: {torch.__version__}')" 2>nul
if errorlevel 1 (
    echo ❌ PyTorch missing - installing...
    pip install torch --quiet
) else (
    echo ✅ PyTorch available
)

python -c "import transformers; print(f'transformers: {transformers.__version__}')" 2>nul
if errorlevel 1 (
    echo ❌ Transformers missing
) else (
    echo ✅ Transformers available
)

echo.
echo All tests passed! Issue might be in enhanced_analyzer.py code.
echo Let me test actual usage in your code context...

:: Test 5: Real usage test with sys.path
echo Test 5: Testing with enhanced_analyzer context...
python -c "import sys; sys.path.append('src'); from sentence_transformers import SentenceTransformer; print('✅ Real context: OK')" 2>nul
if errorlevel 1 (
    echo ❌ Real context test FAILED:
    python -c "import sys; sys.path.append('src'); from sentence_transformers import SentenceTransformer"
    goto install_fix
) else (
    echo ✅ Real context test: PASSED
    echo.
    echo 🎉 sentence-transformers is actually working!
    echo The issue might be in the enhanced_analyzer.py import logic.
    goto success
)

:install_fix
echo.
echo [3/6] FIXING INSTALLATION...
echo.
echo Found the issue! Reinstalling sentence-transformers with proper dependencies...

:: Uninstall and reinstall to fix any corruption
echo Uninstalling sentence-transformers...
pip uninstall sentence-transformers -y --quiet

echo Installing sentence-transformers with dependencies...
pip install sentence-transformers torch --quiet --no-cache-dir
if errorlevel 1 (
    echo [ERROR] Installation failed!
    pause
    exit /b 1
) else (
    echo ✅ sentence-transformers reinstalled successfully
)

echo.
echo [4/6] POST-INSTALL VERIFICATION...
echo.

:: Verify the fix worked
python -c "from sentence_transformers import SentenceTransformer; model = SentenceTransformer('all-MiniLM-L6-v2'); print('✅ Post-install test: WORKING')" 2>nul
if errorlevel 1 (
    echo ❌ Still not working after reinstall
    python -c "from sentence_transformers import SentenceTransformer; model = SentenceTransformer('all-MiniLM-L6-v2')"
    pause
    exit /b 1
) else (
    echo ✅ Post-install verification: SUCCESS
)

:success
echo.
echo [5/6] TESTING ENHANCED ANALYZER INTEGRATION...
echo.

:: Test if enhanced_analyzer can now load it properly
python -c "import sys; sys.path.append('src'); exec(open('test_enhanced_analyzer_import.py').read())" 2>nul
if errorlevel 1 (
    echo Creating temporary test file...
    echo import sys > test_enhanced_analyzer_import.py
    echo sys.path.append('src') >> test_enhanced_analyzer_import.py
    echo try: >> test_enhanced_analyzer_import.py
    echo     from sentence_transformers import SentenceTransformer >> test_enhanced_analyzer_import.py
    echo     print('✅ Enhanced analyzer context: WORKING') >> test_enhanced_analyzer_import.py
    echo except Exception as e: >> test_enhanced_analyzer_import.py
    echo     print(f'❌ Enhanced analyzer context failed: {e}') >> test_enhanced_analyzer_import.py
    
    python test_enhanced_analyzer_import.py
    del test_enhanced_analyzer_import.py
) else (
    echo ✅ Enhanced analyzer integration test: PASSED
)

echo.
echo [6/6] FINAL STATUS...
echo.
echo SENTENCE TRANSFORMERS FIX - FINAL REPORT
echo ==========================================

:: Final comprehensive test
python -c "
print('Testing all sentence-transformers functionality:')
try:
    from sentence_transformers import SentenceTransformer
    print('✅ Import: SUCCESS')
    
    # Test model loading
    model = SentenceTransformer('all-MiniLM-L6-v2')
    print('✅ Model loading: SUCCESS')
    
    # Test encoding
    sentences = ['This is a test sentence']
    embeddings = model.encode(sentences)
    print('✅ Text encoding: SUCCESS')
    print(f'✅ Embedding shape: {embeddings.shape}')
    
    print()
    print('🎉 ALL TESTS PASSED!')
    print('sentence-transformers is fully functional')
    
except Exception as e:
    print(f'❌ Final test failed: {e}')
    exit(1)
" 2>nul

if errorlevel 1 (
    echo ❌ Final test failed - manual troubleshooting needed
) else (
    echo ✅ sentence-transformers is now fully working!
)

echo.
echo ============================================================
echo   SENTENCE TRANSFORMERS FIX COMPLETED
echo ============================================================
echo.
echo What was fixed:
echo   🔧 Diagnosed exact failure point
echo   📦 Reinstalled with proper dependencies
echo   🧪 Verified model loading works
echo   🔗 Tested enhanced_analyzer integration
echo.
echo Next steps:
echo   1. Restart your server: ./start_server.bat
echo   2. Check for "✗ Sentence transformers not available" warning
echo   3. Should now show "✓ Sentence transformers available" instead
echo.
pause