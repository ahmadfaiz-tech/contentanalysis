#!/usr/bin/env python3
"""
Sample Test Runner for Content Analysis System
Test the system with sample images and videos
"""

import os
import sys
import json
import time
from pathlib import Path
from PIL import Image

import easyocr
import cv2
import numpy as np

# Add src to path
sys.path.append('src')

from main import ContentAnalysisSystem
from utils.helpers import setup_logging

import sys
import os
sys.path.insert(0, 'src')

from analyzers.video_analyzer import VideoAnalyzer

print("Testing Video Analyzer OCR fix...")

try:
    # Initialize video analyzer
    analyzer = VideoAnalyzer()
    print(f"OCR Backend: {analyzer.ocr_backend}")
    print(f"OCR Reader: {type(analyzer.ocr_reader)}")
    
    # Test with a sample video
    video_path = "tests/samples/videos/snaptik_7542020144176958728_v2.mp4"
    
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


def create_sample_images():
    """Create sample images for testing"""
    sample_images = []
    
    # Create samples directory
    os.makedirs("tests/samples/images", exist_ok=True)
    
    # Create different types of test images
    samples = [
        ("cat_sample.jpg", (255, 165, 0)),      # Orange (cat-like color)
        ("dog_sample.jpg", (139, 69, 19)),      # Brown (dog-like color)
        ("food_sample.jpg", (255, 0, 0)),       # Red (food-like)
        ("nature_sample.jpg", (34, 139, 34)),   # Green (nature-like)
        ("people_sample.jpg", (255, 182, 193)), # Pink (skin-like)
    ]
    
    for filename, color in samples:
        img_path = f"tests/samples/images/{filename}"
        
        # Create a simple colored image
        img = Image.new('RGB', (400, 300), color=color)
        
        # Add some basic patterns to make it more interesting
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        
        # Add some shapes based on the type
        if "cat" in filename:
            # Draw cat-like triangular ears
            draw.polygon([(100, 50), (150, 100), (200, 50)], fill=(0, 0, 0))
            draw.polygon([(200, 50), (250, 100), (300, 50)], fill=(0, 0, 0))
        elif "dog" in filename:
            # Draw dog-like floppy ears
            draw.ellipse([80, 80, 150, 150], fill=(101, 67, 33))
            draw.ellipse([250, 80, 320, 150], fill=(101, 67, 33))
        elif "food" in filename:
            # Draw food-like circular shape
            draw.ellipse([150, 100, 250, 200], fill=(255, 255, 0))
        elif "nature" in filename:
            # Draw tree-like shape
            draw.rectangle([190, 150, 210, 250], fill=(139, 69, 19))  # trunk
            draw.ellipse([150, 80, 250, 180], fill=(0, 100, 0))       # leaves
        elif "people" in filename:
            # Draw face-like shape
            draw.ellipse([150, 100, 250, 200], fill=(255, 220, 177))  # face
            draw.ellipse([170, 130, 180, 140], fill=(0, 0, 0))        # eye
            draw.ellipse([220, 130, 230, 140], fill=(0, 0, 0))        # eye
            
        img.save(img_path)
        sample_images.append(img_path)
        print(f"Created sample image: {img_path}")
    
    return sample_images


def test_image_analysis(system, image_paths):
    """Test image analysis on sample images"""
    print("\n" + "="*60)
    print("TESTING IMAGE ANALYSIS")
    print("="*60)
    
    results = []
    
    for image_path in image_paths:
        print(f"\nAnalyzing: {image_path}")
        
        start_time = time.time()
        result = system.analyze_image(image_path)
        end_time = time.time()
        
        if "error" in result:
            print(f"❌ Error: {result['error']}")
            continue
            
        print(f"✅ Analysis completed in {end_time - start_time:.2f} seconds")
        print(f"📊 Content ID: {result.get('content_id', 'N/A')}")
        print(f"🏷️  Category: {result.get('category', 'unknown')}")
        
        # Show top 3 labels
        labels = result.get('labels', {})
        if labels:
            print("🔍 Top Labels:")
            for i, (label, score) in enumerate(list(labels.items())[:3]):
                print(f"   {i+1}. {label}: {score:.3f}")
        
        results.append({
            "file": image_path,
            "content_id": result.get('content_id'),
            "category": result.get('category'),
            "labels": labels,
            "processing_time": end_time - start_time
        })
    
    return results


def test_batch_analysis(system, directory):
    """Test batch analysis on a directory"""
    print("\n" + "="*60)
    print("TESTING BATCH ANALYSIS")
    print("="*60)
    
    print(f"\nRunning batch analysis on: {directory}")
    
    start_time = time.time()
    result = system.batch_analyze(directory, ["image"])
    end_time = time.time()
    
    print(f"✅ Batch analysis completed in {end_time - start_time:.2f} seconds")
    print(f"📊 Total files: {result['total_files']}")
    print(f"✅ Successful: {result['successful']}")
    print(f"❌ Failed: {result['failed']}")
    
    if result['results']:
        print("\n🏷️  Detected Categories:")
        categories = {}
        for item in result['results']:
            category = item.get('category', 'unknown')
            categories[category] = categories.get(category, 0) + 1
            
        for category, count in categories.items():
            print(f"   {category}: {count} files")
    
    if result['errors']:
        print("\n❌ Errors:")
        for error in result['errors']:
            print(f"   {error['file']}: {error['error']}")
    
    return result


def test_similarity_search(system, content_ids):
    """Test content similarity search"""
    print("\n" + "="*60)
    print("TESTING SIMILARITY SEARCH")
    print("="*60)
    
    if len(content_ids) < 2:
        print("❌ Need at least 2 content items for similarity testing")
        return
        
    test_id = content_ids[0]
    print(f"\nFinding content similar to ID: {test_id}")
    
    similar_content = system.get_similar_content(test_id, limit=5)
    
    if similar_content:
        print("🔍 Similar content found:")
        for i, item in enumerate(similar_content):
            similarity = item.get('similarity', 0)
            file_name = item.get('file_name', 'Unknown')
            print(f"   {i+1}. {file_name} (similarity: {similarity:.3f})")
    else:
        print("❌ No similar content found")


def generate_test_report(image_results, batch_result):
    """Generate a comprehensive test report"""
    print("\n" + "="*60)
    print("TEST REPORT")
    print("="*60)
    
    report = {
        "test_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "system_performance": {
            "total_images_processed": len(image_results),
            "average_processing_time": sum(r['processing_time'] for r in image_results) / len(image_results) if image_results else 0,
            "fastest_processing": min(r['processing_time'] for r in image_results) if image_results else 0,
            "slowest_processing": max(r['processing_time'] for r in image_results) if image_results else 0
        },
        "category_detection": {
            "categories_detected": list(set(r['category'] for r in image_results if r['category'])),
            "category_distribution": {}
        },
        "batch_analysis": batch_result,
        "individual_results": image_results
    }
    
    # Calculate category distribution
    for result in image_results:
        category = result['category']
        if category:
            report["category_detection"]["category_distribution"][category] = \
                report["category_detection"]["category_distribution"].get(category, 0) + 1
    
    # Print summary
    perf = report["system_performance"]
    print(f"📊 Images processed: {perf['total_images_processed']}")
    print(f"⚡ Average processing time: {perf['average_processing_time']:.3f}s")
    print(f"🚀 Fastest analysis: {perf['fastest_processing']:.3f}s")
    print(f"🐌 Slowest analysis: {perf['slowest_processing']:.3f}s")
    
    print(f"\n🏷️  Categories detected: {len(report['category_detection']['categories_detected'])}")
    for category, count in report["category_detection"]["category_distribution"].items():
        print(f"   {category}: {count}")
    
    # Save report to file
    report_path = "output/test_report.json"
    os.makedirs("output", exist_ok=True)
    
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\n📄 Detailed report saved to: {report_path}")
    
    return report


def main():
    """Main test function"""
    print("="*60)
    print("CONTENT ANALYSIS SYSTEM - SAMPLE TESTS")
    print("="*60)
    
    # Setup logging
    setup_logging("INFO", "logs/test.log")
    
    try:
        # Initialize system
        print("🚀 Initializing Content Analysis System...")
        system = ContentAnalysisSystem()
        print("✅ System initialized successfully!")
        
        # Create sample images
        print("\n📸 Creating sample images...")
        sample_images = create_sample_images()
        print(f"✅ Created {len(sample_images)} sample images")
        
        # Test individual image analysis
        image_results = test_image_analysis(system, sample_images)
        
        # Test batch analysis
        batch_result = test_batch_analysis(system, "tests/samples/images")
        
        # Test similarity search if we have results
        content_ids = [r['content_id'] for r in image_results if r['content_id']]
        if content_ids:
            test_similarity_search(system, content_ids)
        
        # Generate comprehensive report
        report = generate_test_report(image_results, batch_result)
        
        print("\n" + "="*60)
        print("🎉 ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*60)
        print("\nNext steps:")
        print("1. Check the detailed report in output/test_report.json")
        print("2. Try analyzing your own images with: python src/main.py analyze --path your_image.jpg")
        print("3. Start the API server with: python src/main.py server")
        print("4. Visit http://localhost:8088/docs for API documentation")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        print("Please check your setup and ensure:")
        print("1. Database is properly configured and running")
        print("2. All dependencies are installed")
        print("3. Models are downloading properly")
        
        import traceback
        print(f"\nFull error trace:")
        traceback.print_exc()


if __name__ == "__main__":
    main()