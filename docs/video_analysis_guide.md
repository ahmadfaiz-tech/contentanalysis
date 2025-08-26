# 🎥 Video Analysis Guide - Content Analysis API

## Overview

This guide provides comprehensive instructions for using the Content Analysis API's video analysis capabilities. Our system uses AI-powered analysis to extract meaningful insights from video content for social media recommendation engines.

## 🚀 Quick Start

### 1. Start the Server
```bash
# Make sure server is running
start_server.bat

# Verify server is accessible
curl http://localhost:8088/health
```

### 2. Upload and Analyze Video
```bash
curl -X POST "http://localhost:8088/api/v1/analyze/video" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@path/to/your/video.mp4"
```

### 3. Get Analysis Results
```bash
curl -X GET "http://localhost:8088/api/v1/content/{content_id}"
```

## 📊 Video Analysis Features

Our video analysis system provides:

### 🎯 Content Detection
- **Scene Recognition**: Identify different scenes (nature, sports, cooking, etc.)
- **Object Detection**: Recognize objects and entities in video frames
- **Action Recognition**: Detect activities and movements
- **Temporal Analysis**: Understand content changes over time

### 🔍 Technical Analysis
- **Frame Extraction**: Smart keyframe selection
- **Motion Analysis**: Camera movement and object motion
- **Scene Segmentation**: Automatic scene boundary detection
- **Feature Extraction**: Generate vectors for similarity search

### 📈 Metadata Extraction
- **Video Properties**: Resolution, duration, frame rate, codec
- **Quality Metrics**: Brightness, contrast, stability
- **Audio Detection**: Presence of audio track (when available)

## 🛠️ API Endpoints for Video Analysis

### POST /api/v1/analyze/video
Upload and analyze a video file.

**Request:**
```bash
curl -X POST "http://localhost:8088/api/v1/analyze/video" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@video.mp4"
```

**Response:**
```json
{
  "content_id": 123,
  "status": "processing",
  "message": "Video uploaded successfully, analysis in progress"
}
```

### GET /api/v1/content/{content_id}
Retrieve video analysis results.

**Response:**
```json
{
  "content_id": 123,
  "file_name": "video.mp4",
  "file_type": "video",
  "analysis_date": "2025-08-26T09:52:44",
  "processing_time": 8.45,
  "labels": {
    "cooking": 0.892,
    "food preparation": 0.678,
    "kitchen": 0.543,
    "chef": 0.421
  },
  "confidence_scores": {
    "cooking": 0.521,
    "food preparation": 0.396,
    "kitchen": 0.317,
    "chef": 0.246
  },
  "metadata": {
    "width": 1920,
    "height": 1080,
    "fps": 30.0,
    "frame_count": 1800,
    "duration": 60.0,
    "has_audio": true,
    "file_size": 52428800
  },
  "scenes": [
    {
      "start": 0,
      "end": 15,
      "duration": 15,
      "dominant_labels": {
        "kitchen setup": 0.85,
        "ingredients": 0.72
      }
    },
    {
      "start": 15,
      "end": 45,
      "duration": 30,
      "dominant_labels": {
        "cooking": 0.92,
        "stirring": 0.68
      }
    }
  ],
  "temporal_features": {
    "scene_change_rate": 0.033,
    "temporal_coherence": 0.78,
    "label_variations": {
      "cooking": {
        "mean": 0.75,
        "std": 0.12,
        "max": 0.92,
        "min": 0.45
      }
    }
  },
  "category": "cooking",
  "feature_vector": [0.123, -0.456, 0.789, ...]
}
```

## 💻 Python Examples

### Basic Video Analysis
```python
import requests
import json

def analyze_video(video_path):
    """Upload and analyze a video file."""
    
    # Upload video for analysis
    with open(video_path, 'rb') as video_file:
        files = {'file': video_file}
        response = requests.post(
            'http://localhost:8088/api/v1/analyze/video',
            files=files
        )
    
    if response.status_code == 200:
        result = response.json()
        content_id = result['content_id']
        print(f"✅ Video uploaded successfully. Content ID: {content_id}")
        
        # Get analysis results
        results_response = requests.get(
            f'http://localhost:8088/api/v1/content/{content_id}'
        )
        
        if results_response.status_code == 200:
            analysis = results_response.json()
            print(f"📊 Analysis completed in {analysis['processing_time']:.2f} seconds")
            print(f"🏷️  Top labels: {list(analysis['labels'].keys())[:3]}")
            print(f"📂 Category: {analysis['category']}")
            print(f"🎬 Scenes detected: {len(analysis['scenes'])}")
            return analysis
        else:
            print("❌ Failed to get analysis results")
            return None
    else:
        print(f"❌ Upload failed: {response.text}")
        return None

# Example usage
if __name__ == "__main__":
    video_path = "path/to/your/video.mp4"
    analysis = analyze_video(video_path)
    
    if analysis:
        # Pretty print results
        print("\n📋 Full Analysis Results:")
        print(json.dumps(analysis, indent=2))
```

### Batch Video Analysis
```python
import os
import requests
import time
from pathlib import Path

def batch_analyze_videos(video_directory, output_file="video_analysis_results.json"):
    """Analyze all videos in a directory."""
    
    video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv'}
    video_files = []
    results = []
    
    # Find all video files
    for file_path in Path(video_directory).rglob('*'):
        if file_path.suffix.lower() in video_extensions:
            video_files.append(file_path)
    
    print(f"🎥 Found {len(video_files)} videos to analyze")
    
    for i, video_path in enumerate(video_files, 1):
        print(f"\n📹 Processing video {i}/{len(video_files)}: {video_path.name}")
        
        try:
            # Upload video
            with open(video_path, 'rb') as video_file:
                files = {'file': video_file}
                response = requests.post(
                    'http://localhost:8088/api/v1/analyze/video',
                    files=files
                )
            
            if response.status_code == 200:
                result = response.json()
                content_id = result['content_id']
                
                # Get analysis results
                analysis_response = requests.get(
                    f'http://localhost:8088/api/v1/content/{content_id}'
                )
                
                if analysis_response.status_code == 200:
                    analysis = analysis_response.json()
                    analysis['source_file'] = str(video_path)
                    results.append(analysis)
                    
                    print(f"✅ Analysis completed: {analysis['category']}")
                    print(f"   Labels: {list(analysis['labels'].keys())[:3]}")
                else:
                    print("❌ Failed to get analysis results")
                    
            else:
                print(f"❌ Upload failed: {response.text}")
                
        except Exception as e:
            print(f"❌ Error processing {video_path}: {e}")
        
        # Add small delay to avoid overwhelming the server
        time.sleep(1)
    
    # Save results
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n🎉 Batch analysis completed! Results saved to: {output_file}")
    print(f"📊 Successfully analyzed: {len(results)}/{len(video_files)} videos")
    
    return results

# Example usage
if __name__ == "__main__":
    results = batch_analyze_videos("path/to/video/directory")
```

### Video Similarity Search
```python
import requests
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

def find_similar_videos(target_video_id, limit=5):
    """Find videos similar to the target video."""
    
    # Get target video analysis
    target_response = requests.get(
        f'http://localhost:8088/api/v1/content/{target_video_id}'
    )
    
    if target_response.status_code != 200:
        print("❌ Failed to get target video analysis")
        return None
    
    target_analysis = target_response.json()
    target_features = np.array(target_analysis['feature_vector'])
    
    # Get recommendations
    recommendations_response = requests.get(
        f'http://localhost:8088/api/v1/recommendations',
        params={'content_id': target_video_id, 'limit': limit}
    )
    
    if recommendations_response.status_code == 200:
        recommendations = recommendations_response.json()
        
        print(f"🎯 Found {len(recommendations)} similar videos to:")
        print(f"   📹 {target_analysis['file_name']} ({target_analysis['category']})")
        print("\n🔍 Similar videos:")
        
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. {rec['file_name']}")
            print(f"   Category: {rec['category']}")
            print(f"   Similarity: {rec['similarity_score']:.3f}")
            print(f"   Labels: {list(rec['labels'].keys())[:3]}")
            print()
        
        return recommendations
    else:
        print("❌ Failed to get recommendations")
        return None

# Example usage
if __name__ == "__main__":
    similar_videos = find_similar_videos(target_video_id=123, limit=5)
```

## 🎛️ Configuration Options

### Video Processing Settings
Edit `config/models.json` to customize video analysis:

```json
{
  "video": {
    "frame_rate": 1.0,
    "max_frames": 100,
    "scene_threshold": 0.7,
    "max_duration": 300
  },
  "inference": {
    "confidence_threshold": 0.3,
    "max_labels": 10,
    "enable_gpu": true
  },
  "custom_labels": [
    "a video of cooking",
    "a video of sports",
    "a video of nature",
    "a video of music",
    "a video of pets",
    "a video of travel"
  ]
}
```

## 📝 Supported Video Formats

### Supported Formats
- **MP4** (recommended)
- **AVI**
- **MOV**
- **MKV** 
- **WebM**
- **FLV**

### Recommended Specifications
- **Resolution**: Up to 4K (3840x2160)
- **Duration**: Up to 10 minutes
- **File Size**: Up to 500MB
- **Frame Rate**: 24-60 FPS
- **Codec**: H.264/H.265 (recommended)

## ⚡ Performance Tips

### Optimization Guidelines
1. **Use MP4 format** with H.264 codec for best compatibility
2. **Limit video duration** to under 5 minutes for faster processing
3. **Consider frame rate**: Higher FPS = longer processing time
4. **GPU acceleration**: Enable GPU in config for faster processing
5. **Batch processing**: Use batch endpoints for multiple videos

### Expected Processing Times
- **Short video (30s)**: 2-5 seconds
- **Medium video (2min)**: 5-15 seconds  
- **Long video (5min)**: 15-45 seconds
- **Batch processing**: +20% overhead per additional video

## 🛠️ Troubleshooting

### Common Issues

#### Video Upload Failed
```bash
# Check file size (max 500MB)
ls -lh video.mp4

# Verify format is supported
ffprobe video.mp4

# Test with smaller video
ffmpeg -i large_video.mp4 -t 30 -c copy small_test.mp4
```

#### Analysis Taking Too Long
```bash
# Check server logs
tail -f logs/app.log

# Monitor system resources
htop

# Try with lower quality video
ffmpeg -i original.mp4 -vf scale=720:480 smaller.mp4
```

#### MoviePy Not Available Warning
This is expected - the system gracefully falls back to OpenCV-only processing:
```
WARNING | MoviePy not available, using OpenCV only for video processing
```

Video analysis will still work, but with limited metadata extraction.

## 🔄 Integration Examples

### Social Media Platform Integration
```python
class SocialMediaContentAnalyzer:
    def __init__(self, api_base_url="http://localhost:8088"):
        self.api_base_url = api_base_url
    
    def analyze_user_video(self, user_id, video_path):
        """Analyze video uploaded by user."""
        
        # Upload and analyze
        with open(video_path, 'rb') as video_file:
            files = {'file': video_file}
            response = requests.post(
                f"{self.api_base_url}/api/v1/analyze/video",
                files=files
            )
        
        if response.status_code == 200:
            result = response.json()
            content_id = result['content_id']
            
            # Get analysis
            analysis_response = requests.get(
                f"{self.api_base_url}/api/v1/content/{content_id}"
            )
            
            if analysis_response.status_code == 200:
                analysis = analysis_response.json()
                
                # Store in user's content database
                self.store_user_content(user_id, content_id, analysis)
                
                # Generate recommendations
                recommendations = self.get_recommendations(content_id)
                
                return {
                    'content_id': content_id,
                    'analysis': analysis,
                    'recommendations': recommendations
                }
        
        return None
    
    def get_recommendations(self, content_id, limit=10):
        """Get content recommendations."""
        response = requests.get(
            f"{self.api_base_url}/api/v1/recommendations",
            params={'content_id': content_id, 'limit': limit}
        )
        
        if response.status_code == 200:
            return response.json()
        return []
```

## 📊 Understanding Analysis Results

### Label Interpretation
- **Labels**: Detected content categories with confidence scores
- **Confidence Scores**: Normalized probabilities (sum to 1.0)
- **Category**: Primary content classification
- **Scenes**: Temporal segmentation with dominant content per scene

### Feature Vector Usage
- **Length**: 512 dimensions (CLIP embeddings)
- **Purpose**: Similarity search and recommendations
- **Usage**: Cosine similarity for content matching

### Temporal Features
- **Scene Change Rate**: Frequency of scene transitions
- **Temporal Coherence**: Consistency across frames
- **Label Variations**: Statistical analysis of content over time

## 🎉 Next Steps

1. **Test the examples** above with your own videos
2. **Explore the interactive API docs** at http://localhost:8088/docs
3. **Integrate video analysis** into your application
4. **Set up batch processing** for large video collections
5. **Configure custom labels** for your specific use case

---

## 📞 Support

For issues or questions:
1. Check the **troubleshooting section** above
2. Review **server logs** in `logs/app.log`
3. Test with **sample videos** using `python test_sample.py`
4. Consult the **full API documentation** at `/docs`

**Happy analyzing!** 🚀