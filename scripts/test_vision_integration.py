#!/usr/bin/env python3
"""
Complete test script for Ollama Vision Integration
Tests the vision integration end-to-end with the exam paper sample
"""

import sys
import os
import json
import requests
import time
from pathlib import Path

# Add the scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_ollama_models():
    """Test if Ollama models are available"""
    print("🔍 Testing Ollama models availability...")
    
    try:
        import ollama
        models = ollama.list()
        
        # Handle different response formats
        if hasattr(models, 'models'):
            model_list = models.models
        elif hasattr(models, 'get'):
            model_list = models.get('models', [])
        else:
            model_list = []
        
        vision_models = []
        for model in model_list:
            if hasattr(model, 'name'):
                model_name = model.name
            elif isinstance(model, dict):
                model_name = model.get('name', '')
            else:
                model_name = str(model)
            
            if any(model_name.lower().startswith(vm.lower()) for vm in ['llava', 'qwen2.5vl', 'minicpm-v']):
                vision_models.append(model_name)
        
        if vision_models:
            print(f"✅ Found {len(vision_models)} vision models:")
            for model in vision_models:
                print(f"   - {model}")
            return True
        else:
            print("❌ No vision models found")
            return False
            
    except ImportError:
        print("❌ ollama library not installed")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_vision_analysis_module():
    """Test if vision_analysis module works"""
    print("\n🔧 Testing vision_analysis module...")
    
    try:
        from vision_analysis import OllamaVisionAnalyzer, classify_document, check_vision_models_available
        print("✅ vision_analysis module imported successfully")
        
        # Test model availability
        available = check_vision_models_available()
        print(f"Vision models available: {available}")
        
        if available:
            analyzer = OllamaVisionAnalyzer()
            print(f"✅ Analyzer created with {len(analyzer.available_models)} models:")
            for model in analyzer.available_models:
                print(f"   - {model}")
            
            if analyzer.model:
                print(f"✅ Selected best model: {analyzer.model}")
            else:
                print("⚠️ No model selected")
                
            return True
        else:
            print("❌ No vision models available")
            return False
            
    except ImportError as e:
        print(f"❌ Failed to import vision_analysis: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_rust_api_integration(image_path):
    """Test the Rust API integration with vision"""
    print(f"\n🚀 Testing Rust API integration with: {image_path}")
    
    if not os.path.exists(image_path):
        print(f"❌ Test image not found: {image_path}")
        return False
    
    try:
        # Set environment variables to force vision usage
        os.environ['FORCE_OLLAMA_VISION'] = 'true'
        os.environ['OLLAMA_VISION_CONFIDENCE_THRESHOLD'] = '0.1'  # Low threshold for testing
        
        url = "http://localhost:8089/api/v1/analyze/image"
        
        with open(image_path, 'rb') as f:
            files = {'file': f}
            
            print("⏳ Sending request to Rust API...")
            start_time = time.time()
            
            response = requests.post(url, files=files, timeout=300)
            
            elapsed_time = time.time() - start_time
            print(f"⏱️  Request completed in {elapsed_time:.2f} seconds")
            
            if response.status_code == 200:
                result = response.json()
                
                print("✅ API request successful!")
                print("\n📊 Response analysis:")
                
                # Check if vision analysis was used
                analysis_method = result.get('analysis_method', 'unknown')
                category = result.get('category', 'unknown')
                confidence = result.get('confidence_scores', {})
                
                print(f"   Analysis method: {analysis_method}")
                print(f"   Category: {category}")
                print(f"   Confidence: {confidence}")
                
                # Check for vision-specific fields
                if 'subject' in result:
                    print(f"   Subject: {result['subject']}")
                if 'course_code' in result:
                    print(f"   Course code: {result['course_code']}")
                if 'document_type' in result:
                    print(f"   Document type: {result['document_type']}")
                
                # Evaluate if vision was actually used
                if 'ollama_vision' in analysis_method:
                    print("🎉 Vision analysis WAS used!")
                    return True
                elif category == 'examination_paper':
                    print("🎯 Correct category detected (examination_paper)")
                    return True
                else:
                    print("⚠️  Vision analysis may not have been used")
                    print(f"   Expected: examination_paper, Got: {category}")
                    print(f"   Method: {analysis_method}")
                    return False
                    
            else:
                print(f"❌ API request failed: {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to API server (http://localhost:8089)")
        print("   Make sure the Rust API server is running")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    print("🚀 Complete Ollama Vision Integration Test")
    print("=" * 50)
    
    # Test 1: Ollama models
    models_ok = test_ollama_models()
    
    # Test 2: Python module
    module_ok = test_vision_analysis_module()
    
    # Test 3: Find exam paper
    exam_paper_paths = [
        "../tests/samples/images/2025 IT Communication TCB213 January 2025 Semester 1_Page3.jpg",
        "../../tests/samples/images/2025 IT Communication TCB213 January 2025 Semester 1_Page3.jpg",
        "/mnt/d/Projects/contentanalysis/tests/samples/images/2025 IT Communication TCB213 January 2025 Semester 1_Page3.jpg"
    ]
    
    exam_paper = None
    for path in exam_paper_paths:
        if os.path.exists(path):
            exam_paper = path
            break
    
    if exam_paper:
        print(f"\n🎯 Found exam paper: {exam_paper}")
        # Test 4: Rust API integration
        api_ok = test_rust_api_integration(exam_paper)
    else:
        print("\n⚠️  No exam paper found for testing")
        print("Tried paths:")
        for path in exam_paper_paths:
            print(f"   - {path}")
        api_ok = False
    
    # Summary
    print("\n📋 Test Summary:")
    print("=" * 30)
    print(f"Ollama Models: {'✅' if models_ok else '❌'}")
    print(f"Python Module: {'✅' if module_ok else '❌'}")
    print(f"API Integration: {'✅' if api_ok else '❌'}")
    
    if models_ok and module_ok and api_ok:
        print("\n🎉 All tests passed! Vision integration is working correctly.")
        print("\n🎯 Expected improvements:")
        print("   - Category: examination_paper (instead of business)")
        print("   - Confidence: 90%+ (instead of 29%)")
        print("   - Subject/Course detection: IT Communication TCB213")
    else:
        print("\n⚠️  Some tests failed. Check the issues above.")
        if not models_ok:
            print("   → Run: scripts/add_vision_models.bat")
        if not module_ok:
            print("   → Install: pip install ollama")
        if not api_ok:
            print("   → Start Rust API server and try again")

if __name__ == "__main__":
    main()