import sys
import os
import cv2
import numpy as np
sys.path.insert(0, 'src')

from analyzers.video_analyzer import VideoAnalyzer

print("=== OCR Debug Test ===")

try:
    # Initialize analyzer
    analyzer = VideoAnalyzer()
    print(f"OCR Backend: {analyzer.ocr_backend}")
    print(f"OCR Reader: {type(analyzer.ocr_reader)}")
    
    # Test with a simple test image first
    print("\n=== Creating Test Image ===")
    test_image = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(test_image, "DMA ISLAM", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
    cv2.putText(test_image, "TEST AUDIO", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    test_image_path = "test_ocr_debug.png"
    cv2.imwrite(test_image_path, test_image)
    print(f"Test image created: {test_image_path}")
    
    # Test OCR on test image
    print("\n=== Testing OCR on Test Image ===")
    result = analyzer._extract_text_from_frame(test_image_path)
    print(f"OCR Result: '{result}'")
    print(f"OCR Success: {'✅ YES' if result and len(result.strip()) > 0 else '❌ NO'}")
    
    # Now test with actual video frame
    print("\n=== Testing OCR on Video Frame ===")
    video_path = "tests/samples/videos/dma islam test audio and subs.mp4"
    
    if os.path.exists(video_path):
        print(f"Video exists: {video_path}")
        
        # Extract first frame manually
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        if ret:
            frame_path = "test_video_frame.png"
            cv2.imwrite(frame_path, frame)
            print(f"First frame extracted: {frame_path}")
            
            # Test OCR on video frame
            print("Testing OCR on video frame...")
            video_result = analyzer._extract_text_from_frame(frame_path)
            print(f"Video Frame OCR Result: '{video_result}'")
            print(f"Video OCR Success: {'✅ YES' if video_result and len(video_result.strip()) > 0 else '❌ NO'}")
            
            # Cleanup
            if os.path.exists(frame_path):
                os.remove(frame_path)
        else:
            print("Failed to read video frame")
        cap.release()
    else:
        print(f"Video not found: {video_path}")
    
    # Cleanup test image
    if os.path.exists(test_image_path):
        os.remove(test_image_path)
        print(f"Cleaned up: {test_image_path}")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
