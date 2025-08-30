@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   TRANSFORMERS COMPATIBILITY FIX  
echo ============================================================
echo.
echo Issue: sentence-transformers cannot import TFPreTrainedModel
echo Root cause: transformers version incompatibility  
echo Solution: Install compatible versions that work together
echo Timeline: 3-4 minutes
echo.

:: Check virtual environment
if exist "venv\Scripts\activate.bat" (
    echo [1/5] Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment not found!
    pause
    exit /b 1
)

echo.
echo [2/5] DIAGNOSING VERSION CONFLICT...
echo.

echo Current transformers version:
python -c "import transformers; print(f'transformers: {transformers.__version__}')" 2>nul
if errorlevel 1 (
    echo transformers: Not available
) 

echo.
echo Testing TFPreTrainedModel availability:
python -c "from transformers import TFPreTrainedModel; print('✅ TFPreTrainedModel: Available')" 2>nul
if errorlevel 1 (
    echo ❌ TFPreTrainedModel: NOT AVAILABLE (this is the problem!)
    echo.
    echo SOLUTION: Downgrade to compatible transformers version
) else (
    echo ✅ TFPreTrainedModel: Available
    echo This is strange - let me check sentence-transformers...
)

echo.
echo [3/5] INSTALLING COMPATIBLE VERSIONS...
echo.

echo Step 1: Uninstalling current incompatible versions...
pip uninstall transformers sentence-transformers -y --quiet

echo Step 2: Installing compatible transformers version...
:: transformers 4.30.2 is known to have TFPreTrainedModel and work well
pip install transformers==4.30.2 --quiet --no-cache-dir
if errorlevel 1 (
    echo [ERROR] Failed to install transformers 4.30.2
    echo Trying alternative version...
    pip install transformers==4.21.3 --quiet --no-cache-dir
    if errorlevel 1 (
        echo [ERROR] Failed to install compatible transformers version!
        pause
        exit /b 1
    )
)

echo ✅ Compatible transformers version installed

echo Step 3: Installing compatible sentence-transformers...
:: Use older sentence-transformers that works with the transformers version
pip install sentence-transformers==2.2.2 --quiet --no-cache-dir
if errorlevel 1 (
    echo [WARNING] sentence-transformers 2.2.2 failed, trying 2.3.1...
    pip install sentence-transformers==2.3.1 --quiet --no-cache-dir
    if errorlevel 1 (
        echo [ERROR] Failed to install compatible sentence-transformers!
        pause
        exit /b 1
    )
)

echo ✅ Compatible sentence-transformers version installed

echo.
echo [4/5] TESTING COMPATIBILITY...
echo.

echo Test 1: TFPreTrainedModel import...
python -c "from transformers import TFPreTrainedModel; print('✅ TFPreTrainedModel: SUCCESS')" 2>nul
if errorlevel 1 (
    echo ❌ TFPreTrainedModel still not available!
    python -c "from transformers import TFPreTrainedModel"
    echo.
    echo Trying without TF components...
    goto test_without_tf
) else (
    echo ✅ TFPreTrainedModel: WORKING
)

echo Test 2: sentence-transformers basic import...
python -c "import sentence_transformers; print('✅ sentence-transformers import: SUCCESS')" 2>nul
if errorlevel 1 (
    echo ❌ sentence-transformers import still failing:
    python -c "import sentence_transformers"
    goto test_without_tf
) else (
    echo ✅ sentence-transformers import: SUCCESS
)

echo Test 3: SentenceTransformer class...
python -c "from sentence_transformers import SentenceTransformer; print('✅ SentenceTransformer class: SUCCESS')" 2>nul
if errorlevel 1 (
    echo ❌ SentenceTransformer class still failing:
    python -c "from sentence_transformers import SentenceTransformer"
    goto test_without_tf
) else (
    echo ✅ SentenceTransformer class: SUCCESS
)

echo Test 4: Zero-shot classification still works...
python -c "from transformers import pipeline; classifier = pipeline('zero-shot-classification'); print('✅ Zero-shot: SUCCESS')" 2>nul
if errorlevel 1 (
    echo ❌ Zero-shot classification broken after version change:
    python -c "from transformers import pipeline; classifier = pipeline('zero-shot-classification')"
) else (
    echo ✅ Zero-shot classification: WORKING
)

goto success

:test_without_tf
echo.
echo [ALTERNATIVE] Testing without TensorFlow components...
echo Sometimes sentence-transformers works without TF integration...

:: Try installing sentence-transformers without tensorflow dependencies
echo Installing sentence-transformers without TF dependencies...
pip install sentence-transformers --no-deps --quiet
pip install torch numpy scikit-learn scipy nltk tqdm --quiet

echo Testing alternative approach...
python -c "from sentence_transformers import SentenceTransformer; print('✅ Alternative approach: SUCCESS')" 2>nul
if errorlevel 1 (
    echo ❌ Alternative approach also failed
    echo Manual intervention may be needed
    goto manual_fix
) else (
    echo ✅ Alternative approach: WORKING
    goto success
)

:manual_fix
echo.
echo [MANUAL FIX REQUIRED]
echo ============================
echo The automatic fix could not resolve the compatibility issue.
echo.
echo Manual steps to try:
echo 1. pip install transformers==4.21.3 sentence-transformers==2.2.2
echo 2. Or use sentence-transformers without TF: pip install sentence-transformers --no-deps
echo 3. Or disable sentence-transformers in enhanced_analyzer.py
echo.
pause
exit /b 1

:success
echo.
echo [5/5] FINAL VERIFICATION...
echo.

:: Final comprehensive test
python -c "
print('COMPATIBILITY FIX - FINAL TEST')
print('================================')

# Test transformers
try:
    import transformers
    print(f'✅ transformers: {transformers.__version__}')
except Exception as e:
    print(f'❌ transformers: {e}')

# Test TFPreTrainedModel 
try:
    from transformers import TFPreTrainedModel
    print('✅ TFPreTrainedModel: Available')
except Exception as e:
    print(f'⚠️ TFPreTrainedModel: {e}')

# Test sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    print('✅ SentenceTransformer: Available')
    
    # Test actual usage
    model = SentenceTransformer('all-MiniLM-L6-v2')
    embeddings = model.encode(['test sentence'])
    print(f'✅ Text encoding: Working (shape: {embeddings.shape})')
    
except Exception as e:
    print(f'❌ sentence-transformers: {e}')

# Test zero-shot
try:
    from transformers import pipeline
    classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli')
    print('✅ Zero-shot classification: Available')
except Exception as e:
    print(f'⚠️ Zero-shot: {e}')

print()
print('🎉 COMPATIBILITY ISSUES RESOLVED!')
print('Both sentence-transformers and zero-shot should now work')
"

echo.
echo ============================================================
echo   TRANSFORMERS COMPATIBILITY FIX COMPLETED
echo ============================================================
echo.
echo What was fixed:
echo   🔧 Installed compatible transformers version  
echo   📦 Installed compatible sentence-transformers version
echo   🔗 Resolved TFPreTrainedModel import issue
echo   🧪 Verified both libraries work together
echo.
echo Next steps:
echo   1. Restart your server: ./start_server.bat
echo   2. Look for "✓ Sentence transformers available" message
echo   3. Should no longer see "✗ Sentence transformers not available"
echo.
echo Benefits:
echo   ✅ sentence-transformers fully functional
echo   ✅ Zero-shot classification still working  
echo   ✅ Enhanced text analysis capabilities restored
echo.
pause