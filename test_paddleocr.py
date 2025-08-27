import sys
import os
sys.path.insert(0, 'src')

from analyzers.video_analyzer import VideoAnalyzer
import cv2
import numpy as np

print("Testing PaddleOCR output format...")

# Create a simple test image with text
img = np.ones((100, 300, 3), dtype=np.uint8) * 255
cv2.putText(img, "TEST TEXT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

# Save test image
cv2.imwrite("test_paddleocr.png", img)
print("Created test image: test_paddleocr.png")

try:
    # Initialize video analyzer to get PaddleOCR
    analyzer = VideoAnalyzer()
    print(f"OCR Backend: {analyzer.ocr_backend}")
    
    if analyzer.ocr_backend == "paddleocr":
        # Test PaddleOCR directly
        results = analyzer.ocr_reader.ocr("test_paddleocr.png")
        print(f"\nPaddleOCR Results:")
        print(f"Type: {type(results)}")
        print(f"Length: {len(results)}")
        
        for i, result in enumerate(results):
            print(f"\nResult {i}:")
            print(f"  Type: {type(result)}")
            print(f"  Length: {len(result) if hasattr(result, '__len__') else 'N/A'}")
            print(f"  Content: {result}")
            if hasattr(result, '__len__'):
                print(f"  Content types: {[type(x) for x in result]}")
                print(f"  Content values: {result}")
                
                # Check each line in the result
                for j, line in enumerate(result):
                    print(f"    Line {j}:")
                    print(f"      Type: {type(line)}")
                    print(f"      Length: {len(line) if hasattr(line, '__len__') else 'N/A'}")
                    print(f"      Content: {line}")
                    if hasattr(line, '__len__'):
                        print(f"      Content types: {[type(x) for x in line]}")
                        print(f"      Content values: {line}")
    else:
        print("PaddleOCR not selected as backend")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
