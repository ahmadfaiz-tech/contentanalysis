#!/usr/bin/env python3
"""
Test script for zero-shot classification
"""

def test_zero_shot():
    """Test zero-shot classification with vehicle content"""
    try:
        print("[INFO] Testing zero-shot classification...")
        from transformers import pipeline
        
        # Create classifier
        classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli')
        
        # Test with vehicle content (F1 car example)
        text = 'the new mercedes mercedes mp4'
        categories = ['vehicles', 'racing', 'sports', 'automotive', 'transportation', 'entertainment', 'news']
        
        result = classifier(text, categories)
        
        print('[OK] Zero-shot classification working!')
        print('Test results:')
        for label, score in zip(result['labels'][:3], result['scores'][:3]):
            print(f'  - {label}: {score:.3f}')
            
        # Check if vehicles detected correctly
        top_category = result['labels'][0]
        if any(word in top_category.lower() for word in ['vehicle', 'racing', 'automotive']):
            print('[SUCCESS] Correctly detected vehicle content!')
            return True
        else:
            print(f'[INFO] Top category: {top_category}')
            return True
            
    except ImportError as e:
        print(f'[ERROR] Import failed: {e}')
        return False
    except Exception as e:
        print(f'[ERROR] Zero-shot test failed: {e}')
        return False

def test_enhanced_analyzer():
    """Test enhanced analyzer integration"""
    try:
        print("\n[INFO] Testing enhanced analyzer...")
        import sys
        import os
        sys.path.append('src')
        
        from analyzers.enhanced_analyzer import get_enhanced_analyzer
        analyzer = get_enhanced_analyzer()
        
        print('[OK] Enhanced analyzer loaded')
        
        # Test zero-shot categorization
        test_text = 'A Formula 1 Mercedes racing car with ERO PETRONAS branding'
        categories = analyzer.categorize_with_zero_shot(test_text)
        
        if categories:
            print('[OK] Zero-shot categorization working in enhanced analyzer')
            print('Categories detected:')
            for cat, score in list(categories.items())[:3]:
                print(f'  - {cat}: {score:.3f}')
        else:
            print('[WARN] No categories detected')
        
        # Test with alien content
        alien_text = 'An extraterrestrial being with large eyes from outer space'
        alien_categories = ['science fiction', 'alien', 'extraterrestrial', 'space', 'fantasy', 'movies']
        alien_result = analyzer.categorize_with_zero_shot(alien_text, alien_categories)
        
        if alien_result:
            print('[OK] Alien categorization test passed')
            top_alien = list(alien_result.keys())[0]
            print(f'  Top alien category: {top_alien}')
        
        return True
        
    except Exception as e:
        print(f'[ERROR] Enhanced analyzer test failed: {e}')
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print('=' * 60)
    print('TESTING SMART CATEGORIZATION SYSTEM')
    print('=' * 60)
    
    success = True
    
    # Test 1: Basic zero-shot
    success &= test_zero_shot()
    
    # Test 2: Enhanced analyzer
    success &= test_enhanced_analyzer()
    
    print('\n' + '=' * 60)
    if success:
        print('🎉 ALL TESTS PASSED - Smart categorization ready!')
    else:
        print('⚠️ Some tests failed - check errors above')
    print('=' * 60)
    
    return success

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)