import sys
import os
import cv2
import numpy as np

print("=== Testing PaddleOCR Methods Directly ===")

try:
    # Import PaddleOCR directly
    from paddleocr import PaddleOCR
    print("✅ PaddleOCR imported successfully")
    
    # Create PaddleOCR instance with correct parameters
    ocr = PaddleOCR(use_textline_orientation=False, lang='en')
    print(f"✅ PaddleOCR instance created: {type(ocr)}")
    
    # Check available methods
    print(f"Available methods: {[method for method in dir(ocr) if not method.startswith('_')]}")
    
    # Create test image
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, "HELLO WORLD", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
    test_image_path = "test_paddleocr.png"
    cv2.imwrite(test_image_path, test_image)
    print(f"✅ Test image created: {test_image_path}")
    
    # Test different method calls
    print("\n=== Testing Method Calls ===")
    
    # Method 1: ocr() with cls=True
    try:
        print("Testing ocr() with cls=True...")
        result1 = ocr.ocr(test_image_path, cls=True)
        print(f"✅ ocr(cls=True) result: {result1}")
    except Exception as e:
        print(f"❌ ocr(cls=True) failed: {type(e).__name__}: {e}")
    
    # Method 2: ocr() with cls=False
    try:
        print("Testing ocr() with cls=False...")
        result2 = ocr.ocr(test_image_path, cls=False)
        print(f"✅ ocr(cls=False) result: {result2}")
    except Exception as e:
        print(f"❌ ocr(cls=False) failed: {type(e).__name__}: {e}")
    
    # Method 3: ocr() without cls parameter
    try:
        print("Testing ocr() without cls parameter...")
        result3 = ocr.ocr(test_image_path)
        print(f"✅ ocr() result: {result3}")
    except Exception as e:
        print(f"❌ ocr() failed: {type(e).__name__}: {e}")
    
    # Method 4: predict() method (if exists)
    if hasattr(ocr, 'predict'):
        try:
            print("Testing predict() method...")
            result4 = ocr.predict(test_image_path)
            print(f"✅ predict() result: {result4}")
        except Exception as e:
            print(f"❌ predict() failed: {type(e).__name__}: {e}")
    else:
        print("❌ predict() method not available")
    
    # Cleanup
    if os.path.exists(test_image_path):
        os.remove(test_image_path)
        print(f"✅ Cleaned up: {test_image_path}")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
