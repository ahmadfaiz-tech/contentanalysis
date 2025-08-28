#!/usr/bin/env python3
"""
Simple Test Script untuk Audio Analyzer
========================================
Script ini akan test audio analyzer dengan syntax yang simple.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_audio_analyzer():
    """Test audio analyzer functionality"""
    print("🧪 Testing Audio Analyzer...")
    
    try:
        # Test import
        from analyzers.audio_analyzer import AudioAnalyzer
        print("✅ Audio Analyzer imported successfully")
        
        # Test initialization
        print("🔄 Initializing Audio Analyzer...")
        analyzer = AudioAnalyzer()
        print("✅ Audio Analyzer initialized successfully")
        
        # Check what's available
        print("\n📊 Available Features:")
        print(f"   - YAMNet Model: {analyzer.yamnet_model}")
        print(f"   - Whisper Model: {'Yes' if analyzer.whisper_model else 'No'}")
        print(f"   - Speech Recognition: {'Yes' if analyzer.sr_recognizer else 'No'}")
        
        print("\n🎯 YAMNet Status:")
        if analyzer.yamnet_model:
            print("   ✅ Custom TensorFlow-based audio classification available")
        else:
            print("   ❌ Audio classification not available")
        
        print("\n🎵 Audio Classification Methods:")
        print("   1. Custom TensorFlow-based classification")
        print("   2. Spectral analysis (if librosa available)")
        print("   3. Frequency analysis (if scipy available)")
        print("   4. Enhanced heuristics (fallback)")
        
        print("\n✅ Audio Analyzer test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Audio Analyzer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_audio_analyzer()
    sys.exit(0 if success else 1)
