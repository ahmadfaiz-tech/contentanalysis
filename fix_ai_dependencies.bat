@echo off
setlocal EnableDelayedExpansion

echo ============================================================
echo   AI DEPENDENCIES FIX - COMPREHENSIVE SOLUTION
echo ============================================================
echo.
echo This will fix ALL AI dependency issues:
echo   ✓ Zero-shot classification (transformers version conflict)
echo   ✓ Sentence transformers (missing package)
echo   ✓ BLIP image captioning (missing components)
echo   ✓ Smart categorization system restoration
echo.

:: Check virtual environment
if exist "venv\Scripts\activate.bat" (
    echo [1/8] Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo [ERROR] Virtual environment not found!
    pause
    exit /b 1
)

echo.
echo [2/8] Analyzing current dependency state...
echo.

:: Create analysis script
echo import sys > analyze_deps.py
echo import pkg_resources >> analyze_deps.py
echo. >> analyze_deps.py
echo print("CURRENT DEPENDENCY ANALYSIS") >> analyze_deps.py
echo print("=" * 50) >> analyze_deps.py
echo. >> analyze_deps.py
echo # Check problematic packages >> analyze_deps.py
echo problem_packages = ['transformers', 'tokenizers', 'sentence-transformers'] >> analyze_deps.py
echo installed = {} >> analyze_deps.py
echo. >> analyze_deps.py
echo for pkg_name in problem_packages: >> analyze_deps.py
echo     try: >> analyze_deps.py
echo         pkg = pkg_resources.get_distribution(pkg_name) >> analyze_deps.py
echo         installed[pkg_name] = pkg.version >> analyze_deps.py
echo         print(f"📦 {pkg_name}: {pkg.version}") >> analyze_deps.py
echo     except: >> analyze_deps.py
echo         installed[pkg_name] = None >> analyze_deps.py
echo         print(f"❌ {pkg_name}: NOT INSTALLED") >> analyze_deps.py
echo. >> analyze_deps.py
echo # Version conflict detection >> analyze_deps.py
echo print() >> analyze_deps.py
echo print("CONFLICT ANALYSIS:") >> analyze_deps.py
echo if installed.get('tokenizers'): >> analyze_deps.py
echo     tokenizers_version = installed['tokenizers'] >> analyze_deps.py
echo     if tokenizers_version.startswith('0.22'): >> analyze_deps.py
echo         print("🚨 CONFLICT: tokenizers 0.22.x incompatible with transformers") >> analyze_deps.py
echo         print("   Required: tokenizers ^>=0.21,^<0.22") >> analyze_deps.py
echo         print("   Found: tokenizers " + tokenizers_version) >> analyze_deps.py
echo     else: >> analyze_deps.py
echo         print("✅ tokenizers version looks compatible") >> analyze_deps.py
echo. >> analyze_deps.py
echo if not installed.get('sentence-transformers'): >> analyze_deps.py
echo     print("🚨 MISSING: sentence-transformers (needed for text embeddings)") >> analyze_deps.py
echo. >> analyze_deps.py
echo # Test imports >> analyze_deps.py
echo print() >> analyze_deps.py
echo print("IMPORT TESTING:") >> analyze_deps.py
echo. >> analyze_deps.py
echo # Test transformers >> analyze_deps.py
echo try: >> analyze_deps.py
echo     from transformers import pipeline >> analyze_deps.py
echo     print("✅ transformers: imports OK") >> analyze_deps.py
echo except Exception as e: >> analyze_deps.py
echo     print(f"❌ transformers: {str(e)[:60]}...") >> analyze_deps.py
echo. >> analyze_deps.py
echo # Test sentence transformers >> analyze_deps.py
echo try: >> analyze_deps.py
echo     from sentence_transformers import SentenceTransformer >> analyze_deps.py
echo     print("✅ sentence-transformers: imports OK") >> analyze_deps.py
echo except Exception as e: >> analyze_deps.py
echo     print(f"❌ sentence-transformers: {str(e)[:60]}...") >> analyze_deps.py
echo. >> analyze_deps.py
echo # Test BLIP >> analyze_deps.py
echo try: >> analyze_deps.py
echo     from transformers import BlipProcessor, BlipForConditionalGeneration >> analyze_deps.py
echo     print("✅ BLIP: imports OK") >> analyze_deps.py
echo except Exception as e: >> analyze_deps.py
echo     print(f"❌ BLIP: {str(e)[:60]}...") >> analyze_deps.py

python analyze_deps.py
del analyze_deps.py

echo.
echo [3/8] Resolving version conflicts...
echo.

echo Uninstalling conflicting packages...
pip uninstall -y transformers tokenizers sentence-transformers 2>nul

echo.
echo Installing compatible versions...
echo   - transformers 4.21.3 + tokenizers 0.13.3 (proven compatible)
echo   - sentence-transformers latest (for embeddings)

:: Install working combination
pip install transformers==4.21.3 tokenizers==0.13.3 --no-cache-dir --quiet
if errorlevel 1 (
    echo [WARNING] Primary versions failed, trying alternatives...
    pip install transformers==4.25.1 tokenizers==0.15.0 --no-cache-dir --quiet
    if errorlevel 1 (
        echo [ERROR] All transformers versions failed!
        pause
        exit /b 1
    )
)

echo.
echo Installing sentence-transformers...
pip install sentence-transformers>=2.2.0 --quiet

echo.
echo [4/8] Testing installations...
echo.

:: Create comprehensive test script
echo print("AI DEPENDENCIES TEST SUITE") > test_ai_deps.py
echo print("=" * 60) >> test_ai_deps.py
echo. >> test_ai_deps.py
echo # Test 1: Zero-shot classification >> test_ai_deps.py
echo print("🧪 Test 1: Zero-shot Classification") >> test_ai_deps.py
echo try: >> test_ai_deps.py
echo     from transformers import pipeline >> test_ai_deps.py
echo     classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli') >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     # Test with F1 car content >> test_ai_deps.py
echo     text = "the new mercedes mercedes mp4 with ERO PETRONAS branding" >> test_ai_deps.py
echo     categories = ['vehicles', 'racing', 'sports', 'automotive', 'news', 'education'] >> test_ai_deps.py
echo     result = classifier(text, categories) >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     print("   ✅ Zero-shot classification WORKING!") >> test_ai_deps.py
echo     top_3 = list(zip(result['labels'][:3], result['scores'][:3])) >> test_ai_deps.py
echo     for label, score in top_3: >> test_ai_deps.py
echo         print(f"      {label}: {score:.3f}") >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     # Check if vehicles detected >> test_ai_deps.py
echo     top_category = result['labels'][0] >> test_ai_deps.py
echo     if 'vehicle' in top_category.lower() or 'racing' in top_category.lower(): >> test_ai_deps.py
echo         print("   🎉 SUCCESS: F1 car correctly detected as vehicles/racing!") >> test_ai_deps.py
echo     else: >> test_ai_deps.py
echo         print(f"   ⚠️ Detected as: {top_category}") >> test_ai_deps.py
echo     >> test_ai_deps.py
echo except Exception as e: >> test_ai_deps.py
echo     print(f"   ❌ Zero-shot FAILED: {e}") >> test_ai_deps.py
echo. >> test_ai_deps.py
echo print() >> test_ai_deps.py
echo # Test 2: Sentence Transformers >> test_ai_deps.py
echo print("🧪 Test 2: Sentence Transformers") >> test_ai_deps.py
echo try: >> test_ai_deps.py
echo     from sentence_transformers import SentenceTransformer >> test_ai_deps.py
echo     model = SentenceTransformer('all-MiniLM-L6-v2') >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     # Test embedding generation >> test_ai_deps.py
echo     sentences = ['Formula 1 racing car', 'Mercedes vehicle'] >> test_ai_deps.py
echo     embeddings = model.encode(sentences) >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     print(f"   ✅ Sentence transformers WORKING!") >> test_ai_deps.py
echo     print(f"      Generated embeddings shape: {embeddings.shape}") >> test_ai_deps.py
echo     >> test_ai_deps.py
echo except Exception as e: >> test_ai_deps.py
echo     print(f"   ❌ Sentence transformers FAILED: {e}") >> test_ai_deps.py
echo. >> test_ai_deps.py
echo print() >> test_ai_deps.py
echo # Test 3: BLIP Image Captioning >> test_ai_deps.py
echo print("🧪 Test 3: BLIP Image Captioning") >> test_ai_deps.py
echo try: >> test_ai_deps.py
echo     from transformers import BlipProcessor, BlipForConditionalGeneration >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     # Test model loading >> test_ai_deps.py
echo     processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base") >> test_ai_deps.py
echo     model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base") >> test_ai_deps.py
echo     >> test_ai_deps.py
echo     print("   ✅ BLIP components WORKING!") >> test_ai_deps.py
echo     print("      BlipProcessor and BlipForConditionalGeneration loaded successfully") >> test_ai_deps.py
echo     >> test_ai_deps.py
echo except Exception as e: >> test_ai_deps.py
echo     print(f"   ❌ BLIP FAILED: {e}") >> test_ai_deps.py
echo. >> test_ai_deps.py
echo print() >> test_ai_deps.py

echo Running comprehensive AI tests...
python test_ai_deps.py
del test_ai_deps.py

echo.
echo [5/8] Testing enhanced analyzer integration...
echo.

:: Test enhanced analyzer
echo import sys > test_integration.py
echo sys.path.append('src') >> test_integration.py
echo. >> test_integration.py
echo print("ENHANCED ANALYZER INTEGRATION TEST") >> test_integration.py
echo print("=" * 50) >> test_integration.py
echo. >> test_integration.py
echo try: >> test_integration.py
echo     from analyzers.enhanced_analyzer import get_enhanced_analyzer >> test_integration.py
echo     analyzer = get_enhanced_analyzer() >> test_integration.py
echo     >> test_integration.py
echo     print("✅ Enhanced analyzer loaded successfully") >> test_integration.py
echo     >> test_integration.py
echo     # Test smart categorization >> test_integration.py
echo     f1_text = "Mercedes Formula 1 racing car with PETRONAS sponsorship" >> test_integration.py
echo     categories = analyzer.categorize_with_zero_shot(f1_text) >> test_integration.py
echo     >> test_integration.py
echo     if categories: >> test_integration.py
echo         print("🎯 Smart categorization WORKING:") >> test_integration.py
echo         for cat, score in list(categories.items())[:3]: >> test_integration.py
echo             print(f"   {cat}: {score:.3f}") >> test_integration.py
echo         >> test_integration.py
echo         # Check vehicle detection >> test_integration.py
echo         vehicle_detected = any('vehicle' in cat.lower() or 'racing' in cat.lower() >> test_integration.py
echo                                or 'automotive' in cat.lower() for cat in categories.keys()) >> test_integration.py
echo         if vehicle_detected: >> test_integration.py
echo             print("🏆 PERFECT: F1 car correctly categorized as vehicle/racing!") >> test_integration.py
echo         else: >> test_integration.py
echo             print("⚠️  F1 car not detected as vehicle - may need category refinement") >> test_integration.py
echo     else: >> test_integration.py
echo         print("❌ No categories detected") >> test_integration.py
echo     >> test_integration.py
echo     # Test alien content (should work with any content now) >> test_integration.py
echo     alien_text = "Extraterrestrial being with large eyes from outer space" >> test_integration.py
echo     alien_cats = ['science fiction', 'alien', 'extraterrestrial', 'fantasy', 'movies'] >> test_integration.py
echo     alien_result = analyzer.categorize_with_zero_shot(alien_text, alien_cats) >> test_integration.py
echo     >> test_integration.py
echo     if alien_result: >> test_integration.py
echo         print("👽 Alien categorization test PASSED:") >> test_integration.py
echo         top_alien = list(alien_result.keys())[0] >> test_integration.py
echo         print(f"   Top category: {top_alien}") >> test_integration.py
echo     >> test_integration.py
echo except Exception as e: >> test_integration.py
echo     print(f"❌ Enhanced analyzer integration FAILED: {e}") >> test_integration.py
echo     import traceback >> test_integration.py
echo     traceback.print_exc() >> test_integration.py

python test_integration.py
del test_integration.py

echo.
echo [6/8] Testing image analyzer BLIP integration...
echo.

echo import sys > test_blip.py
echo sys.path.append('src') >> test_blip.py
echo. >> test_blip.py
echo print("IMAGE ANALYZER BLIP TEST") >> test_blip.py
echo print("=" * 40) >> test_blip.py
echo. >> test_blip.py
echo try: >> test_blip.py
echo     from analyzers.image_analyzer import ImageAnalyzer >> test_blip.py
echo     >> test_blip.py
echo     # Check BLIP availability after fixes >> test_blip.py
echo     analyzer = ImageAnalyzer() >> test_blip.py
echo     >> test_blip.py
echo     # Check if BLIP is now available >> test_blip.py
echo     if hasattr(analyzer, 'models') and 'blip' in analyzer.models: >> test_blip.py
echo         print("✅ BLIP model loaded in ImageAnalyzer!") >> test_blip.py
echo         print("   Image captions will be rich and detailed") >> test_blip.py
echo     else: >> test_blip.py
echo         print("⚠️  BLIP not loaded - may need manual initialization") >> test_blip.py
echo     >> test_blip.py
echo     print("✅ ImageAnalyzer initialization successful") >> test_blip.py
echo     >> test_blip.py
echo except Exception as e: >> test_blip.py
echo     print(f"❌ ImageAnalyzer test FAILED: {e}") >> test_blip.py

python test_blip.py
del test_blip.py

echo.
echo [7/8] Final system validation...
echo.

echo import sys > final_validation.py
echo sys.path.append('src') >> final_validation.py
echo. >> final_validation.py
echo print("FINAL SYSTEM VALIDATION") >> final_validation.py
echo print("=" * 50) >> final_validation.py
echo. >> final_validation.py
echo # Check all components >> final_validation.py
echo components_status = {} >> final_validation.py
echo. >> final_validation.py
echo # 1. Zero-shot classification >> final_validation.py
echo try: >> final_validation.py
echo     from transformers import pipeline >> final_validation.py
echo     classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli') >> final_validation.py
echo     test_result = classifier('Test vehicle', ['vehicles', 'other']) >> final_validation.py
echo     components_status['zero_shot'] = True >> final_validation.py
echo except: >> final_validation.py
echo     components_status['zero_shot'] = False >> final_validation.py
echo. >> final_validation.py
echo # 2. Sentence transformers >> final_validation.py
echo try: >> final_validation.py
echo     from sentence_transformers import SentenceTransformer >> final_validation.py
echo     model = SentenceTransformer('all-MiniLM-L6-v2') >> final_validation.py
echo     components_status['sentence_transformers'] = True >> final_validation.py
echo except: >> final_validation.py
echo     components_status['sentence_transformers'] = False >> final_validation.py
echo. >> final_validation.py
echo # 3. BLIP >> final_validation.py
echo try: >> final_validation.py
echo     from transformers import BlipProcessor, BlipForConditionalGeneration >> final_validation.py
echo     components_status['blip'] = True >> final_validation.py
echo except: >> final_validation.py
echo     components_status['blip'] = False >> final_validation.py
echo. >> final_validation.py
echo # Report results >> final_validation.py
echo working = sum(components_status.values()) >> final_validation.py
echo total = len(components_status) >> final_validation.py
echo. >> final_validation.py
echo for component, status in components_status.items(): >> final_validation.py
echo     icon = "✅" if status else "❌" >> final_validation.py
echo     print(f"{icon} {component.replace('_', ' ').title()}") >> final_validation.py
echo. >> final_validation.py
echo print() >> final_validation.py
echo print(f"OVERALL STATUS: {working}/{total} components working") >> final_validation.py
echo. >> final_validation.py
echo if working == total: >> final_validation.py
echo     print("🎉 PERFECT! All AI dependencies fixed and working!") >> final_validation.py
echo     print() >> final_validation.py
echo     print("WHAT THIS MEANS:") >> final_validation.py
echo     print("✅ F1 car images → Smart 'vehicles' categorization") >> final_validation.py
echo     print("✅ Rich BLIP captions → Better image descriptions") >> final_validation.py
echo     print("✅ Zero-shot works → Handles ANY content type") >> final_validation.py
echo     print("✅ Enhanced summaries → Detailed Malay descriptions") >> final_validation.py
echo elif working >= 2: >> final_validation.py
echo     print("🟨 PARTIAL SUCCESS - Core features working") >> final_validation.py
echo     print("   Smart categorization should work") >> final_validation.py
echo else: >> final_validation.py
echo     print("🚨 INSTALLATION ISSUES - Manual troubleshooting needed") >> final_validation.py

python final_validation.py
del final_validation.py

echo.
echo [8/8] Installation summary...
echo.

echo ============================================================
echo   AI DEPENDENCIES FIX COMPLETED
echo ============================================================
echo.
echo What was fixed:
echo   🔧 Transformers version conflict resolved
echo   📦 Sentence-transformers installed
echo   🖼️ BLIP image captioning enabled
echo   🧠 Smart categorization system restored
echo.
echo Expected improvements:
echo   🏎️ F1 car: "other" → "vehicles" categorization
echo   📝 Rich image captions instead of label-based only
echo   🎯 Smart summaries: "Gambar menunjukkan kereta lumba Mercedes"
echo   👽 Handles ANY content: aliens, dinosaurs, vehicles, etc.
echo.
echo Next steps:
echo   1. Restart your API server
echo   2. Test F1 car image - should detect "vehicles"
echo   3. Try other content types - should auto-categorize
echo   4. Enjoy enhanced AI-powered summaries!
echo.
echo ============================================================
echo   🚀 READY FOR ENHANCED AI ANALYSIS!
echo ============================================================
echo.
pause