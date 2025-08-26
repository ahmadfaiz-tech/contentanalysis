#!/usr/bin/env python3
"""
Content Analysis API - Video Analysis Examples
=============================================

This script demonstrates how to use the Content Analysis API for video analysis.
Make sure the server is running before running these examples:
    start_server.bat

Usage:
    python examples/video_analysis_examples.py
"""

import requests
import json
import time
import os
from pathlib import Path
from typing import Dict, List, Optional

# API Configuration
API_BASE_URL = "http://localhost:8088"
HEADERS = {"Content-Type": "application/json"}

class VideoAnalysisClient:
    """Client for Content Analysis API video analysis."""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()
    
    def health_check(self) -> bool:
        """Check if the API server is running."""
        try:
            response = self.session.get(f"{self.base_url}/health")
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False
    
    def analyze_video(self, video_path: str) -> Optional[Dict]:
        """
        Upload and analyze a video file.
        
        Args:
            video_path: Path to the video file
            
        Returns:
            Analysis results dictionary or None if failed
        """
        if not os.path.exists(video_path):
            print(f"❌ Video file not found: {video_path}")
            return None
        
        print(f"📹 Uploading video: {Path(video_path).name}")
        
        try:
            # Upload video for analysis
            with open(video_path, 'rb') as video_file:
                files = {'file': video_file}
                response = self.session.post(
                    f"{self.base_url}/api/v1/analyze/video",
                    files=files
                )
            
            if response.status_code == 200:
                result = response.json()
                content_id = result['content_id']
                print(f"✅ Video uploaded successfully. Content ID: {content_id}")
                
                # Get analysis results (may take a few seconds)
                print("⏳ Waiting for analysis to complete...")
                time.sleep(2)  # Give the server time to process
                
                results_response = self.session.get(
                    f"{self.base_url}/api/v1/content/{content_id}"
                )
                
                if results_response.status_code == 200:
                    analysis = results_response.json()
                    print(f"🎉 Analysis completed in {analysis['processing_time']:.2f} seconds")
                    return analysis
                else:
                    print(f"❌ Failed to get analysis results: {results_response.text}")
                    return None
            else:
                print(f"❌ Upload failed: {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Network error: {e}")
            return None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def get_content(self, content_id: int) -> Optional[Dict]:
        """Get content analysis by ID."""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/content/{content_id}")
            if response.status_code == 200:
                return response.json()
            return None
        except requests.exceptions.RequestException:
            return None
    
    def get_recommendations(self, content_id: int, limit: int = 5) -> List[Dict]:
        """Get content recommendations."""
        try:
            response = self.session.get(
                f"{self.base_url}/api/v1/recommendations",
                params={'content_id': content_id, 'limit': limit}
            )
            if response.status_code == 200:
                return response.json()
            return []
        except requests.exceptions.RequestException:
            return []
    
    def batch_analyze(self, video_directory: str, output_file: str = "batch_results.json") -> List[Dict]:
        """Analyze all videos in a directory."""
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv'}
        video_files = []
        results = []
        
        # Find all video files
        for file_path in Path(video_directory).rglob('*'):
            if file_path.suffix.lower() in video_extensions:
                video_files.append(file_path)
        
        if not video_files:
            print(f"❌ No video files found in {video_directory}")
            return []
        
        print(f"🎥 Found {len(video_files)} videos to analyze")
        
        for i, video_path in enumerate(video_files, 1):
            print(f"\n📹 Processing video {i}/{len(video_files)}: {video_path.name}")
            
            analysis = self.analyze_video(str(video_path))
            if analysis:
                analysis['source_file'] = str(video_path)
                results.append(analysis)
                
                print(f"✅ Category: {analysis['category']}")
                print(f"   Labels: {list(analysis['labels'].keys())[:3]}")
                print(f"   Scenes: {len(analysis.get('scenes', []))}")
            else:
                print("❌ Analysis failed")
            
            # Small delay to avoid overwhelming the server
            time.sleep(1)
        
        # Save results
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\n🎉 Batch analysis completed!")
        print(f"📊 Successfully analyzed: {len(results)}/{len(video_files)} videos")
        print(f"💾 Results saved to: {output_file}")
        
        return results

def print_analysis_summary(analysis: Dict):
    """Print a formatted summary of video analysis results."""
    print("\n" + "="*60)
    print("📊 VIDEO ANALYSIS SUMMARY")
    print("="*60)
    
    print(f"📹 File: {analysis['file_name']}")
    print(f"📂 Category: {analysis['category']}")
    print(f"⏱️  Processing Time: {analysis['processing_time']:.2f} seconds")
    
    # Metadata
    metadata = analysis.get('metadata', {})
    if metadata:
        print(f"\n📋 Video Metadata:")
        print(f"   Resolution: {metadata.get('width', 'N/A')}x{metadata.get('height', 'N/A')}")
        print(f"   Duration: {metadata.get('duration', 'N/A')} seconds")
        print(f"   Frame Rate: {metadata.get('fps', 'N/A')} FPS")
        print(f"   Frame Count: {metadata.get('frame_count', 'N/A')}")
        print(f"   Has Audio: {metadata.get('has_audio', 'N/A')}")
    
    # Top labels
    labels = analysis.get('labels', {})
    if labels:
        print(f"\n🏷️  Top Labels:")
        for i, (label, score) in enumerate(list(labels.items())[:5], 1):
            print(f"   {i}. {label}: {score:.3f}")
    
    # Scenes
    scenes = analysis.get('scenes', [])
    if scenes:
        print(f"\n🎬 Scene Analysis ({len(scenes)} scenes detected):")
        for i, scene in enumerate(scenes[:3], 1):  # Show first 3 scenes
            duration = scene.get('duration', 0)
            dominant = scene.get('dominant_labels', {})
            top_label = list(dominant.keys())[0] if dominant else 'Unknown'
            print(f"   Scene {i}: {duration} frames - {top_label}")
    
    # Temporal features
    temporal = analysis.get('temporal_features', {})
    if temporal:
        coherence = temporal.get('temporal_coherence', 0)
        scene_rate = temporal.get('scene_change_rate', 0)
        print(f"\n⏰ Temporal Analysis:")
        print(f"   Coherence: {coherence:.3f}")
        print(f"   Scene Change Rate: {scene_rate:.3f}")
    
    print("="*60)

def example_single_video_analysis():
    """Example: Analyze a single video."""
    print("🎯 Example 1: Single Video Analysis")
    print("-" * 40)
    
    client = VideoAnalysisClient()
    
    # Check if server is running
    if not client.health_check():
        print("❌ API server is not running!")
        print("   Start the server with: start_server.bat")
        return
    
    # For this example, we'll create a test video path
    # In real usage, replace with your actual video path
    video_path = "path/to/your/video.mp4"
    
    print(f"📹 This example would analyze: {video_path}")
    print("   Replace 'video_path' with your actual video file path")
    
    # Uncomment and modify the following lines to run with real video:
    # analysis = client.analyze_video(video_path)
    # if analysis:
    #     print_analysis_summary(analysis)

def example_batch_analysis():
    """Example: Batch analyze multiple videos."""
    print("\n🎯 Example 2: Batch Video Analysis")
    print("-" * 40)
    
    client = VideoAnalysisClient()
    
    # Check if server is running
    if not client.health_check():
        print("❌ API server is not running!")
        return
    
    video_directory = "path/to/video/directory"
    print(f"📁 This example would analyze all videos in: {video_directory}")
    print("   Replace 'video_directory' with your actual directory path")
    
    # Uncomment and modify the following lines to run with real directory:
    # results = client.batch_analyze(video_directory)
    # 
    # if results:
    #     print(f"\n📈 Batch Analysis Summary:")
    #     categories = {}
    #     for result in results:
    #         category = result['category']
    #         categories[category] = categories.get(category, 0) + 1
    #     
    #     for category, count in sorted(categories.items()):
    #         print(f"   {category}: {count} videos")

def example_recommendations():
    """Example: Get video recommendations."""
    print("\n🎯 Example 3: Video Recommendations")
    print("-" * 40)
    
    client = VideoAnalysisClient()
    
    # Check if server is running
    if not client.health_check():
        print("❌ API server is not running!")
        return
    
    content_id = 123  # Replace with actual content ID from previous analysis
    print(f"🔍 This example would find videos similar to content ID: {content_id}")
    print("   Replace with actual content_id from your video analysis")
    
    # Uncomment and modify the following lines to run with real content_id:
    # recommendations = client.get_recommendations(content_id, limit=5)
    # 
    # if recommendations:
    #     print(f"\n📋 Found {len(recommendations)} similar videos:")
    #     for i, rec in enumerate(recommendations, 1):
    #         print(f"{i}. {rec['file_name']} ({rec['category']})")
    #         print(f"   Similarity: {rec['similarity_score']:.3f}")
    #         print(f"   Labels: {list(rec['labels'].keys())[:2]}")
    # else:
    #     print("❌ No recommendations found")

def example_curl_commands():
    """Show equivalent cURL commands for API usage."""
    print("\n🎯 Example 4: cURL Commands")
    print("-" * 40)
    
    print("📤 Upload and analyze video:")
    print('curl -X POST "http://localhost:8088/api/v1/analyze/video" \\')
    print('     -H "Content-Type: multipart/form-data" \\')
    print('     -F "file=@path/to/your/video.mp4"')
    
    print("\n📥 Get analysis results:")
    print('curl -X GET "http://localhost:8088/api/v1/content/123"')
    
    print("\n🔍 Get recommendations:")
    print('curl -X GET "http://localhost:8088/api/v1/recommendations?content_id=123&limit=5"')
    
    print("\n❤️  Health check:")
    print('curl -X GET "http://localhost:8088/health"')

def create_sample_video():
    """Create a simple test video using OpenCV (if available)."""
    print("\n🎯 Creating Sample Test Video")
    print("-" * 40)
    
    try:
        import cv2
        import numpy as np
        
        # Create sample video
        output_path = "sample_test_video.mp4"
        width, height = 640, 480
        fps = 30
        duration = 5  # seconds
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        print(f"🎬 Creating {duration}s test video: {output_path}")
        
        for frame_num in range(fps * duration):
            # Create colorful frame
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Add some colorful patterns
            color = (
                int(127 + 127 * np.sin(frame_num * 0.1)),
                int(127 + 127 * np.sin(frame_num * 0.1 + 2)),
                int(127 + 127 * np.sin(frame_num * 0.1 + 4))
            )
            
            cv2.rectangle(frame, (50, 50), (width-50, height-50), color, -1)
            cv2.putText(frame, f"Frame {frame_num}", (100, height//2), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            video_writer.write(frame)
        
        video_writer.release()
        print(f"✅ Sample video created: {output_path}")
        
        # Analyze the sample video
        client = VideoAnalysisClient()
        if client.health_check():
            print("🔬 Analyzing sample video...")
            analysis = client.analyze_video(output_path)
            if analysis:
                print_analysis_summary(analysis)
            else:
                print("❌ Sample video analysis failed")
        else:
            print("❌ Server not running - cannot analyze sample video")
            
    except ImportError:
        print("❌ OpenCV not available - cannot create sample video")
        print("   Install OpenCV with: pip install opencv-python")
    except Exception as e:
        print(f"❌ Error creating sample video: {e}")

def main():
    """Run all examples."""
    print("🎥 Content Analysis API - Video Analysis Examples")
    print("=" * 60)
    
    # Run examples
    example_single_video_analysis()
    example_batch_analysis()
    example_recommendations()
    example_curl_commands()
    
    # Ask if user wants to create and analyze a sample video
    print("\n" + "="*60)
    response = input("🤔 Would you like to create and analyze a sample video? (y/N): ").strip().lower()
    if response in ['y', 'yes']:
        create_sample_video()
    
    print("\n🎉 Examples completed!")
    print("📚 For more detailed information, see: docs/video_analysis_guide.md")
    print("🌐 Interactive API docs: http://localhost:8088/docs")

if __name__ == "__main__":
    main()