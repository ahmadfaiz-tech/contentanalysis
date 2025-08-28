import sys
import os
import cv2
import numpy as np
sys.path.insert(0, 'src')

from analyzers.video_analyzer import VideoAnalyzer

print("=== Simple OCR Test ===")

try:
    # Initialize video analyzer
    analyzer = VideoAnalyzer()
    print(f"OCR Backend: {analyzer.ocr_backend}")
    print(f"OCR Reader: {type(analyzer.ocr_reader)}")
    
    # Test OCR functionality
    print("\n=== Testing OCR Functionality ===")
    ocr_working = analyzer.test_ocr_functionality()
    print(f"OCR Test Result: {'✅ PASS' if ocr_working else '❌ FAIL'}")
    
    # Create a simple test image with text
    print("\n=== Creating Test Image ===")
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, "HELLO WORLD", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
    cv2.putText(test_image, "TEST TEXT", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    test_image_path = "test_ocr_simple.png"
    cv2.imwrite(test_image_path, test_image)
    print(f"Test image created: {test_image_path}")
    
    # Test OCR on test image
    print("\n=== Testing OCR on Test Image ===")
    result = analyzer._extract_text_from_frame(test_image_path)
    print(f"OCR Result: '{result}'")
    print(f"OCR Success: {'✅ YES' if result and len(result.strip()) > 0 else '❌ NO'}")
    
    # Clean up
    if os.path.exists(test_image_path):
        os.remove(test_image_path)
        print(f"Cleaned up: {test_image_path}")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
