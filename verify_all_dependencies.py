#!/usr/bin/env python3
"""
Comprehensive dependency verification script for Python 3.13
This script tests all ML and analysis libraries used by the Rust backend.
"""

import sys
import importlib
from typing import List, Tuple

def test_module_import(module_name: str, display_name: str) -> Tuple[bool, str]:
    """Test importing a module and return success status with error message."""
    try:
        module = importlib.import_module(module_name)
        
        # Special tests for certain modules
        if module_name == 'clip':
            # Test CLIP models availability
            models = module.available_models()
            return True, f"Available models: {models[:3]}..."
        elif module_name == 'moviepy.editor':
            # Test VideoFileClip specifically
            VideoFileClip = getattr(module, 'VideoFileClip')
            return True, "VideoFileClip class available"
        elif module_name == 'whisper':
            # Test Whisper models
            return True, f"Version available"
        elif module_name == 'transformers':
            # Test transformers pipeline
            pipeline = getattr(module, 'pipeline')
            return True, "Pipeline function available"
        else:
            return True, "Import successful"
            
    except ImportError as e:
        return False, f"ImportError: {str(e)}"
    except Exception as e:
        return False, f"Error: {str(e)}"

def main():
    print("=" * 70)
    print("Python 3.13 Dependency Verification for Rust Backend")
    print("=" * 70)
    print(f"Python version: {sys.version}")
    print(f"Python executable: {sys.executable}")
    print()
    
    # Define all modules to test (same as in Rust python_embed.rs)
    modules_to_test = [
        # Core ML frameworks
        ('torch', 'PyTorch'),
        ('transformers', 'Transformers'),
        ('clip', 'CLIP'),
        ('cv2', 'OpenCV'),
        ('PIL', 'Pillow'),
        ('numpy', 'NumPy'),
        
        # Audio/Video processing
        ('whisper', 'Whisper'),
        ('librosa', 'Librosa'),
        ('moviepy.editor', 'MoviePy'),
        
        # OCR libraries
        ('paddleocr', 'PaddleOCR'),
        ('easyocr', 'EasyOCR'),
        ('pytesseract', 'Pytesseract'),
        
        # Analysis libraries
        ('langdetect', 'Language Detection'),
        ('ollama', 'Ollama'),
        ('scenedetect', 'Scene Detection'),
        ('detoxify', 'NSFW Detection'),
        ('vaderSentiment', 'Sentiment Analysis'),
        ('pyAudioAnalysis', 'Audio Analysis'),
    ]
    
    successful = []
    failed = []
    
    print("Testing module imports:")
    print("-" * 50)
    
    for module_name, display_name in modules_to_test:
        success, message = test_module_import(module_name, display_name)
        
        if success:
            print(f"SUCCESS {display_name:<20} - {message}")
            successful.append(display_name)
        else:
            print(f"FAIL    {display_name:<20} - {message}")
            failed.append(display_name)
    
    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total modules tested: {len(modules_to_test)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")
    print()
    
    if successful:
        print("Working modules:")
        for module in successful:
            print(f"  - {module}")
        print()
    
    if failed:
        print("Failed modules:")
        for module in failed:
            print(f"  - {module}")
        print()
        print("Note: Some failures may be due to Python path issues when called from Rust.")
    else:
        print("All modules are working correctly!")
    
    # Test specific functionality that Rust uses
    print("=" * 70)
    print("Testing Rust-specific functionality:")
    print("-" * 50)
    
    # Test CLIP model loading
    try:
        import clip
        import torch
        device = "cpu"  # Always use CPU for testing
        model, preprocess = clip.load("ViT-B/32", device=device)
        print("SUCCESS: CLIP ViT-B/32 model loads successfully")
    except Exception as e:
        print(f"FAIL: CLIP model loading failed: {e}")
    
    # Test transformers pipeline
    try:
        from transformers import pipeline
        classifier = pipeline("zero-shot-classification", 
                            model="facebook/bart-large-mnli",
                            device=-1)  # CPU
        print("SUCCESS: Transformers zero-shot classification pipeline works")
    except Exception as e:
        print(f"FAIL: Transformers pipeline failed: {e}")
    
    # Test MoviePy video processing
    try:
        from moviepy.editor import VideoFileClip
        print("SUCCESS: MoviePy VideoFileClip import works")
    except Exception as e:
        print(f"FAIL: MoviePy VideoFileClip failed: {e}")
    
    print()
    print("Verification complete!")

if __name__ == "__main__":
    main()