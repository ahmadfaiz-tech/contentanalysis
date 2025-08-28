import sys
import os
sys.path.insert(0, 'src')

from analyzers.video_analyzer import VideoAnalyzer

print("Testing Video Analyzer OCR fix with DMA Islam video...")

try:
    # Initialize video analyzer
    analyzer = VideoAnalyzer()
    print(f"OCR Backend: {analyzer.ocr_backend}")
    print(f"OCR Reader: {type(analyzer.ocr_reader)}")
    
    # Test with DMA Islam test video
    video_path = "tests/samples/videos/dma islam test audio and subs.mp4"
    
    if os.path.exists(video_path):
        print(f"Testing with video: {video_path}")
        
        # Run analysis
        result = analyzer.analyze_video(video_path)
        
        if "error" in result:
            print(f"❌ Error: {result['error']}")
        else:
            print(f"✅ Analysis successful")
            print(f"Category: {result.get('category', 'N/A')}")
            print(f"Objects: {result.get('detected_objects', [])}")
            print(f"Text: {result.get('extracted_texts', [])}")
            
    else:
        print(f"Video file not found: {video_path}")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
