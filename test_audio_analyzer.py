#!/usr/bin/env python3
"""
Test Script untuk Audio Analyzer
================================
Script ini akan test audio analyzer tanpa bergantung pada YAMNet.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_audio_analyzer_import():
    """Test audio analyzer import"""
    print("🧪 Testing Audio Analyzer Import...")
    try:
        from analyzers.audio_analyzer import AudioAnalyzer
        print("✅ Audio Analyzer imported successfully")
        
        # Test initialization
        print("🔄 Initializing Audio Analyzer...")
        analyzer = AudioAnalyzer()
        print("✅ Audio Analyzer initialized successfully")
        
        # Check what's available
        print("\n📊 Available Features:")
        print(f"   • YAMNet: {'✅ Available' if analyzer.yamnet_model else '❌ Not available'}")
        print(f"   • Whisper: {'✅ Available' if analyzer.whisper_model else '❌ Not available'}")
        print(f"   • SpeechRecognition: {'✅ Available' if analyzer.sr_recognizer else '❌ Not available'}")
        
        return True
        
    except Exception as e:
        print(f"❌ Audio Analyzer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_tensorflow_availability():
    """Test TensorFlow availability"""
    print("\n🧪 Testing TensorFlow Availability...")
    try:
        import tensorflow as tf
        print(f"✅ TensorFlow available: {tf.__version__}")
        
        # Test basic functionality
        test_tensor = tf.constant([1.0, 2.0, 3.0])
        print(f"✅ TensorFlow basic test passed: {test_tensor}")
        
        return True
        
    except Exception as e:
        print(f"❌ TensorFlow test failed: {e}")
        return False

def test_audio_libraries():
    """Test audio processing libraries"""
    print("\n🧪 Testing Audio Libraries...")
    
    libraries = [
        ("Librosa", "librosa"),
        ("Soundfile", "soundfile"),
        ("Whisper", "whisper"),
        ("SpeechRecognition", "speech_recognition"),
        ("Resampy", "resampy")
    ]
    
    available = 0
    for name, module in libraries:
        try:
            __import__(module)
            print(f"✅ {name}: Available")
            available += 1
        except ImportError:
            print(f"❌ {name}: Not available")
    
    print(f"\n📊 Audio libraries available: {available}/{len(libraries)}")
    return available > 0

def main():
    """Main test function"""
    print("🚀 Starting Audio Analyzer Tests...")
    print("=" * 60)
    
    tests = [
        ("TensorFlow", test_tensorflow_availability),
        ("Audio Libraries", test_audio_libraries),
        ("Audio Analyzer", test_audio_analyzer_import),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All tests passed! Audio analyzer should work properly.")
    else:
        print("⚠️  Some tests failed. Check the errors above.")
    
    print("\n💡 Next steps:")
    if passed == total:
        print("   1. Restart your API server")
        print("   2. Audio analysis should work with fallback methods")
        print("   3. YAMNet warnings should be reduced")
    else:
        print("   1. Check the error messages above")
        print("   2. Verify your Python environment")
        print("   3. Try reinstalling failed packages")

if __name__ == "__main__":
    main()
