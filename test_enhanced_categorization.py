#!/usr/bin/env python3
"""
Test script for enhanced categorization system
"""

import os
import sys
import time
from pathlib import Path

# Add src to path
sys.path.append('src')

def main():
    print("=" * 70)
    print("🧪 TESTING ENHANCED CATEGORIZATION SYSTEM")
    print("=" * 70)
    print()
    
    # Test 1: Import enhanced analyzer
    print("[1/5] Testing enhanced analyzer import...")
    try:
        from analyzers.enhanced_analyzer import get_enhanced_analyzer
        analyzer = get_enhanced_analyzer()
        print("✅ Enhanced analyzer imported successfully")
        
        # Show available features
        features = analyzer.get_available_features()
        print("\n🔧 Available features:")
        for feature, available in features.items():
            status = "✅" if available else "❌"
            print(f"  {status} {feature}")
            
    except Exception as e:
        print(f"❌ Failed to import enhanced analyzer: {e}")
        return False
    
    print()
    
    # Test 2: Text categorization
    print("[2/5] Testing zero-shot text categorization...")
    try:
        test_text = "The prime minister announced new healthcare policies in parliament today"
        categories = analyzer.categorize_with_zero_shot(test_text)
        
        if categories:
            print("✅ Text categorization working")
            print("📊 Results:")
            for category, score in list(categories.items())[:3]:
                print(f"  - {category}: {score:.3f}")
        else:
            print("⚠️ Text categorization returned empty results")
            
    except Exception as e:
        print(f"❌ Text categorization failed: {e}")
    
    print()
    
    # Test 3: Language detection
    print("[3/5] Testing language detection...")
    try:
        malay_text = "Perdana Menteri mengumumkan dasar kesihatan baru hari ini"
        language = analyzer.detect_language(malay_text)
        
        if language.get('primary_language'):
            print("✅ Language detection working")
            print(f"📍 Detected: {language['primary_language']}")
        else:
            print("⚠️ Language detection returned no results")
            
    except Exception as e:
        print(f"❌ Language detection failed: {e}")
    
    print()
    
    # Test 4: Comprehensive analysis with sample image
    print("[4/5] Testing comprehensive analysis...")
    test_image_path = "tests/samples/images/100 tak cukup.jpeg"
    
    if os.path.exists(test_image_path):
        try:
            print(f"📸 Analyzing: {test_image_path}")
            
            # Test with both text and image
            test_text = "Fuziah Salleh bercakap mengenai RM100 untuk warga emas dalam sidang akhbar"
            
            start_time = time.time()
            results = analyzer.comprehensive_analysis(
                text=test_text,
                image_path=test_image_path
            )
            analysis_time = time.time() - start_time
            
            print(f"✅ Analysis completed in {analysis_time:.2f}s")
            print()
            print("📊 Analysis Results:")
            print("-" * 50)
            
            # Show categorization
            if results.get('categorization'):
                print("🏷️ Categories detected:")
                for cat, score in list(results['categorization'].items())[:3]:
                    print(f"  - {cat}: {score:.3f}")
                print()
            
            # Show language
            if results.get('language', {}).get('primary_language'):
                print(f"🌍 Language: {results['language']['primary_language']}")
                print()
            
            # Show faces
            if results.get('faces'):
                print(f"👥 Faces detected: {len(results['faces'])}")
                for i, face in enumerate(results['faces'][:2]):
                    print(f"  Face {i+1}: confidence={face.get('confidence', 'N/A'):.3f}, method={face.get('method', 'unknown')}")
                print()
            
            # Show objects
            if results.get('objects'):
                print(f"🎯 Objects detected: {len(results['objects'])}")
                for obj in results['objects'][:3]:
                    print(f"  - {obj['object']}: {obj['confidence']:.3f} ({obj.get('model', 'unknown')})")
                print()
            
            # Show person attributes
            if results.get('person_attributes'):
                attrs = results['person_attributes']
                print("👤 Person attributes:")
                if attrs.get('age'):
                    print(f"  Age: {attrs['age']}")
                if attrs.get('gender'):
                    print(f"  Gender: {attrs['gender']}")
                if attrs.get('emotion'):
                    print(f"  Emotion: {attrs['emotion']}")
                print()
            
            # Show enhanced categories
            if results.get('enhanced_categories'):
                print("🎯 Final categories:")
                for cat in results['enhanced_categories']:
                    print(f"  - {cat}")
                print()
            
            # Check if news is detected correctly
            all_categories = list(results.get('categorization', {}).keys()) + results.get('enhanced_categories', [])
            has_news = any('news' in cat.lower() or 'politik' in cat.lower() for cat in all_categories)
            has_education = any('education' in cat.lower() for cat in all_categories)
            
            print("🔍 Categorization Check:")
            if has_news and not has_education:
                print("✅ CORRECT: Detected as NEWS (not education)")
            elif has_news and has_education:
                print("⚠️ MIXED: Detected as both news and education")
            elif has_education and not has_news:
                print("❌ INCORRECT: Still detected as education only")
            else:
                print("❓ UNCLEAR: No clear category detected")
            
        except Exception as e:
            print(f"❌ Comprehensive analysis failed: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"⚠️ Test image not found: {test_image_path}")
    
    print()
    
    # Test 5: Configuration
    print("[5/5] Testing configuration...")
    try:
        config_path = "config/master_categories.json"
        if os.path.exists(config_path):
            print("✅ Master categories configuration found")
            
            # Count categories
            import json
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            categories = config.get('categories', {})
            print(f"📚 Total categories available: {len(categories)}")
            
            # Check if news category exists
            if 'news' in categories:
                news_keywords = categories['news'].get('keywords', [])
                print(f"📰 News keywords: {len(news_keywords)} defined")
                print(f"   Sample: {', '.join(news_keywords[:5])}")
            
        else:
            print(f"⚠️ Configuration file not found: {config_path}")
            
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
    
    print()
    print("=" * 70)
    print("🏁 TESTING COMPLETED")
    print("=" * 70)
    print()
    print("Next steps:")
    print("1. If tests passed, restart your API server")
    print("2. Test with your sample image again")
    print("3. The system should now correctly categorize news vs education")
    print()
    

if __name__ == "__main__":
    main()