#!/usr/bin/env python3
"""
Debug version of test_upload_video.py to identify where it gets stuck
"""

import requests
import json
import time
import os
from pathlib import Path

# Configuration
API_BASE_URL = "http://localhost:8088"
API_ENDPOINT = f"{API_BASE_URL}/api/v1/analyze/video"

def print_step(step_num, description):
    """Print step with timestamp"""
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] Step {step_num}: {description}")

def main():
    """Main function with step-by-step debugging"""
    print("="*60)
    print("  🐛 DEBUG TEST UPLOAD VIDEO")
    print("="*60)
    
    try:
        # Step 1: Check server status
        print_step(1, "Checking server status...")
        try:
            response = requests.get(f"{API_BASE_URL}/docs", timeout=5)
            if response.status_code == 200:
                print("✅ Server OK")
            else:
                print(f"⚠️ Server responded with status {response.status_code}")
        except Exception as e:
            print(f"❌ Server check failed: {e}")
            return
        print()
        
        # Step 2: Find sample video
        print_step(2, "Looking for sample video...")
        sample_video = None
        samples_dir = Path("tests/samples/videos")
        
        if samples_dir.exists():
            for video_file in samples_dir.glob("*.mp4"):
                sample_video = video_file
                break
        
        if sample_video:
            print(f"✅ Found sample video: {sample_video.name}")
            print(f"   Size: {sample_video.stat().st_size / (1024*1024):.2f} MB")
        else:
            print("❌ No sample video found")
            return
        print()
        
        # Step 3: Test simple API call
        print_step(3, "Testing simple API call...")
        try:
            response = requests.get(f"{API_BASE_URL}/api/v1/health", timeout=5)
            print(f"✅ Health check: {response.status_code}")
        except Exception as e:
            print(f"⚠️ Health check failed: {e}")
        print()
        
        # Step 4: Prepare video upload
        print_step(4, "Preparing video upload...")
        if not sample_video.exists():
            print("❌ Sample video file not found")
            return
        
        print(f"   File: {sample_video}")
        print(f"   Size: {sample_video.stat().st_size} bytes")
        print()
        
        # Step 5: Upload video
        print_step(5, "Starting video upload...")
        print("   ⏳ Opening file...")
        
        try:
            with open(sample_video, 'rb') as f:
                print("   ✅ File opened successfully")
                print("   ⏳ Preparing upload data...")
                
                files = {'file': (sample_video.name, f, 'video/mp4')}
                print("   ✅ Upload data prepared")
                
                print("   ⏳ Sending POST request...")
                start_time = time.time()
                
                # Add timeout to prevent hanging
                response = requests.post(API_ENDPOINT, files=files, timeout=30)
                
                upload_time = time.time() - start_time
                print(f"   ✅ Request completed in {upload_time:.2f}s")
                print(f"   📊 Response status: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    print("   ✅ Upload successful!")
                    print(f"   📝 Response keys: {list(result.keys())}")
                    
                    # Check for extracted texts
                    if 'extracted_texts' in result:
                        texts = result['extracted_texts']
                        print(f"   📖 Extracted texts: {len(texts)} items")
                        if texts:
                            for i, text in enumerate(texts[:3]):  # Show first 3
                                print(f"      {i+1}. {text}")
                        else:
                            print("      (No text extracted)")
                    else:
                        print("   ⚠️ No 'extracted_texts' field in response")
                        
                else:
                    print(f"   ❌ Upload failed: {response.text}")
                    
        except requests.exceptions.Timeout:
            print("   ❌ Request timed out after 30 seconds")
        except Exception as e:
            print(f"   ❌ Upload error: {type(e).__name__}: {e}")
        
        print()
        print_step(6, "Test completed")
        
    except Exception as e:
        print(f"❌ Main error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
