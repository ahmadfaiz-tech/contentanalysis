@echo off
echo ======================================================================
echo   OLLAMA AI MODELS SETUP FOR CONTENT ANALYSIS
echo ======================================================================
echo.

echo [1/5] Checking Ollama installation...
ollama --version
if errorlevel 1 (
    echo ❌ ERROR: Ollama not found! 
    echo Please install Ollama from https://ollama.ai/
    echo Then run this script again.
    pause
    exit /b 1
)
echo ✅ Ollama is installed

echo.
echo [2/5] Installing Python dependencies...
venv\Scripts\pip.exe install ollama>=0.3.0
if errorlevel 1 (
    echo ❌ ERROR: Failed to install ollama Python package
    pause
    exit /b 1
)
echo ✅ Python ollama package installed

echo.
echo [3/5] Checking available models...
ollama list

echo.
echo [4/5] Downloading recommended AI models...
echo This may take several minutes depending on your internet connection...

echo.
echo Downloading llama3.1:8b (4.7GB) - Primary model for video analysis...
ollama pull llama3.1:8b
if errorlevel 1 (
    echo ⚠️ WARNING: Failed to download llama3.1:8b
    echo Trying alternative model...
    
    echo.
    echo Downloading llama3.1:7b (3.8GB) - Alternative model...
    ollama pull llama3.1:7b
    
    if errorlevel 1 (
        echo.
        echo Downloading qwen2.5:7b (4.5GB) - Fallback model with good multilingual support...
        ollama pull qwen2.5:7b
        
        if errorlevel 1 (
            echo ❌ ERROR: Failed to download any suitable models
            echo Please check your internet connection and try again
            pause
            exit /b 1
        )
    )
)

echo.
echo [5/5] Testing AI video analysis...
echo Running connection test...

venv\Scripts\python.exe -c "
try:
    import ollama
    models = ollama.list()
    model_names = [m['name'] for m in models.get('models', [])]
    print('✅ Ollama connection successful!')
    print(f'📦 Available models: {model_names}')
    
    # Test AI generation
    if model_names:
        test_model = model_names[0]
        print(f'🧪 Testing {test_model}...')
        response = ollama.generate(
            model=test_model,
            prompt='Test dalam Bahasa Melayu: Ringkaskan video tentang pembelajaran.',
            options={'num_predict': 50}
        )
        if response and response.get('response'):
            print('✅ AI generation test successful!')
            print(f'📝 Sample output: {response[\"response\"][:100]}...')
        else:
            print('⚠️ WARNING: AI generation test failed')
    else:
        print('❌ No models available')
        
except Exception as e:
    print(f'❌ ERROR: {e}')
    print('Please ensure Ollama is running and models are downloaded')
"

echo.
echo ======================================================================
echo   🎉 OLLAMA SETUP COMPLETED!
echo ======================================================================
echo.
echo ✅ Ready for AI-powered video summarization
echo 🤖 Your content analysis system now includes intelligent summaries
echo 📝 Video analysis will automatically use AI when available
echo.
echo Next steps:
echo 1. Run your video analysis as usual
echo 2. Check the 'malay_summary' field for AI-powered summaries
echo 3. If AI fails, the system will fallback to basic summaries
echo.
echo Available AI models for video analysis:
ollama list
echo.
echo ======================================================================
pause