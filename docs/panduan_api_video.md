# 📹 Panduan Lengkap API Video Analysis

## 📌 Pengenalan

Panduan ini menerangkan cara guna Content Analysis API untuk analyze video content. API ini menggunakan AI models (CLIP + ResNet) untuk extract insights dari video untuk social media recommendation engine.

## 🚀 Quick Start - Mulakan Cepat

### 1. Start Server
```bash
# Jalankan dalam terminal/command prompt
start_server.bat

# Server akan start pada:
# http://localhost:8088
```

### 2. Check API Documentation
Buka browser dan pergi ke:
```
http://localhost:8088/docs
```

### 3. Test Simple Upload
```python
python examples/test_upload_video.py
```

## 📡 API Endpoints untuk Video

### 1️⃣ Upload & Analyze Video

**Endpoint:** `POST /api/v1/analyze/video`

**Tujuan:** Upload video dan dapatkan analysis hasil

**cURL Command:**
```bash
# Upload video file
curl -X POST "http://localhost:8088/api/v1/analyze/video" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@path/to/your/video.mp4"
```

**Python Example:**
```python
import requests

# Upload video untuk analysis
with open("video.mp4", "rb") as f:
    files = {"file": ("video.mp4", f, "video/mp4")}
    response = requests.post(
        "http://localhost:8088/api/v1/analyze/video",
        files=files
    )
    
result = response.json()
print(f"Content ID: {result['content_id']}")
print(f"Category: {result['category']}")
```

**Response Format:**
```json
{
  "success": true,
  "content_id": 123,
  "labels": {
    "outdoor": 0.85,
    "nature": 0.72,
    "landscape": 0.68,
    "mountain": 0.61,
    "sky": 0.55
  },
  "confidence_scores": {
    "outdoor": 0.85,
    "nature": 0.72
  },
  "category": "nature",
  "processing_time": 12.5,
  "metadata": {
    "duration": 30.5,
    "fps": 30,
    "width": 1920,
    "height": 1080,
    "frames_analyzed": 15,
    "scene_count": 3,
    "format": "mp4",
    "size_mb": 25.3
  },
  "message": "Video analysis completed successfully"
}
```

**Penjelasan Response Fields:**

| Field | Type | Penjelasan |
|-------|------|------------|
| `success` | boolean | Status sama ada analysis berjaya |
| `content_id` | integer | ID unik untuk video dalam database |
| `labels` | object | Tags/labels yang detected dengan confidence score |
| `confidence_scores` | object | Tahap keyakinan untuk setiap detection (0-1) |
| `category` | string | Kategori utama video (nature, sports, technology, etc.) |
| `processing_time` | float | Masa processing dalam saat |
| `metadata` | object | Info teknikal video |

### 2️⃣ Get Video Analysis Results

**Endpoint:** `GET /api/v1/content/{content_id}`

**Tujuan:** Dapatkan hasil analysis untuk video yang dah diproses

**cURL Command:**
```bash
# Get analysis results by content ID
curl -X GET "http://localhost:8088/api/v1/content/123" \
  -H "accept: application/json"
```

**Python Example:**
```python
# Get analysis results
content_id = 123
response = requests.get(f"http://localhost:8088/api/v1/content/{content_id}")
results = response.json()

print(f"File: {results['file_name']}")
print(f"Analyzed on: {results['created_at']}")
print(f"Labels: {results['labels']}")
```

**Response Format:**
```json
{
  "content_id": 123,
  "file_name": "sample_video.mp4",
  "file_type": "video",
  "file_hash": "a1b2c3d4...",
  "labels": {
    "sports": 0.92,
    "soccer": 0.88,
    "outdoor": 0.76
  },
  "confidence_scores": {
    "sports": 0.92,
    "soccer": 0.88
  },
  "category": "sports",
  "feature_vector": [0.123, 0.456, ...],
  "metadata": {
    "duration": 45.2,
    "resolution": "1920x1080",
    "scenes": ["action", "celebration", "crowd"]
  },
  "processing_time": 8.5,
  "created_at": "2025-01-26T10:30:00",
  "updated_at": "2025-01-26T10:30:08"
}
```

### 3️⃣ Get Video Recommendations

**Endpoint:** `GET /api/v1/recommendations`

**Tujuan:** Cari video similar berdasarkan content analysis

**cURL Command:**
```bash
# Get 10 similar videos
curl -X GET "http://localhost:8088/api/v1/recommendations?content_id=123&limit=10" \
  -H "accept: application/json"
```

**Python Example:**
```python
# Find similar videos
params = {
    "content_id": 123,
    "limit": 5
}
response = requests.get(
    "http://localhost:8088/api/v1/recommendations",
    params=params
)

similar_videos = response.json()
for video in similar_videos:
    print(f"ID: {video['content_id']}, Similarity: {video['similarity_score']:.2%}")
```

**Response Format:**
```json
[
  {
    "content_id": 456,
    "file_name": "similar_video1.mp4",
    "similarity_score": 0.95,
    "category": "sports",
    "labels": {
      "sports": 0.90,
      "soccer": 0.85
    }
  },
  {
    "content_id": 789,
    "file_name": "similar_video2.mp4",
    "similarity_score": 0.88,
    "category": "sports",
    "labels": {
      "sports": 0.88,
      "football": 0.82
    }
  }
]
```

### 4️⃣ Batch Video Analysis

**Endpoint:** `POST /api/v1/analyze/batch`

**Tujuan:** Analyze multiple videos sekaligus

**Python Example:**
```python
import asyncio
import aiohttp

async def batch_analyze_videos(video_paths):
    """Analyze multiple videos concurrently"""
    async with aiohttp.ClientSession() as session:
        tasks = []
        for path in video_paths:
            with open(path, 'rb') as f:
                data = aiohttp.FormData()
                data.add_field('file', f, 
                              filename=Path(path).name,
                              content_type='video/mp4')
                
                task = session.post(
                    "http://localhost:8088/api/v1/analyze/video",
                    data=data
                )
                tasks.append(task)
        
        responses = await asyncio.gather(*tasks)
        results = []
        for resp in responses:
            results.append(await resp.json())
        
        return results

# Run batch analysis
videos = ["video1.mp4", "video2.mp4", "video3.mp4"]
results = asyncio.run(batch_analyze_videos(videos))
```

### 5️⃣ Get Analysis Statistics

**Endpoint:** `GET /api/v1/stats`

**Tujuan:** Dapatkan statistik keseluruhan system

**cURL Command:**
```bash
curl -X GET "http://localhost:8088/api/v1/stats" \
  -H "accept: application/json"
```

**Response Format:**
```json
{
  "total_content": 1250,
  "images_analyzed": 800,
  "videos_analyzed": 450,
  "categories": {
    "sports": 320,
    "nature": 280,
    "technology": 200,
    "entertainment": 450
  },
  "avg_processing_time": 6.8,
  "recent_activity": [
    {
      "content_id": 123,
      "file_type": "video",
      "created_at": "2025-01-26T10:30:00"
    }
  ]
}
```

## 🎯 Video Processing Details

### Apa yang API Analyze dalam Video?

1. **Frame Extraction**
   - Extract keyframes dari video
   - Default: 1 frame per second
   - Maximum: 30 frames per video

2. **Scene Detection**
   - Detect perubahan scene dalam video
   - Identify transition points
   - Group similar frames

3. **Content Analysis**
   - Object detection dalam frames
   - Activity recognition
   - Scene classification

4. **Temporal Features**
   - Motion patterns
   - Activity progression
   - Scene transitions

5. **Audio Analysis** (if available)
   - Speech detection
   - Music genre
   - Sound events

### Format Video yang Disokong

| Format | Extension | Max Size | Recommended |
|--------|-----------|----------|-------------|
| MP4 | .mp4 | 500 MB | ✅ Best |
| AVI | .avi | 500 MB | ✅ Good |
| MOV | .mov | 500 MB | ✅ Good |
| MKV | .mkv | 500 MB | ⚠️ OK |
| WebM | .webm | 200 MB | ⚠️ OK |
| FLV | .flv | 200 MB | ❌ Not recommended |

## 💡 Best Practices

### 1. Video Optimization

```python
# Compress video sebelum upload untuk faster processing
import cv2

def compress_video(input_path, output_path, target_fps=15):
    """Compress video untuk faster upload & processing"""
    cap = cv2.VideoCapture(input_path)
    
    # Get original properties
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Reduce resolution if too large
    if width > 1280:
        scale = 1280 / width
        width = 1280
        height = int(height * scale)
    
    # Setup writer dengan compression
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, target_fps, (width, height))
    
    # Process frames
    frame_interval = int(fps / target_fps)
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_count % frame_interval == 0:
            # Resize frame
            resized = cv2.resize(frame, (width, height))
            out.write(resized)
        
        frame_count += 1
    
    cap.release()
    out.release()
    print(f"✅ Video compressed: {output_path}")
```

### 2. Error Handling

```python
def safe_video_upload(video_path, max_retries=3):
    """Upload dengan retry mechanism"""
    for attempt in range(max_retries):
        try:
            with open(video_path, 'rb') as f:
                files = {'file': (Path(video_path).name, f, 'video/mp4')}
                response = requests.post(
                    "http://localhost:8088/api/v1/analyze/video",
                    files=files,
                    timeout=300  # 5 minit timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 413:
                    print("❌ Video terlalu besar, cuba compress dulu")
                    return None
                elif response.status_code == 429:
                    print(f"⏳ Rate limited, tunggu {30 * (attempt + 1)} saat...")
                    time.sleep(30 * (attempt + 1))
                else:
                    print(f"⚠️ Attempt {attempt + 1} failed: {response.status_code}")
                    
        except requests.exceptions.Timeout:
            print(f"⏱️ Timeout on attempt {attempt + 1}")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        if attempt < max_retries - 1:
            time.sleep(5 * (attempt + 1))
    
    return None
```

### 3. Performance Tips

1. **Pre-process videos sebelum upload:**
   - Compress large videos
   - Convert ke MP4 format
   - Reduce resolution kalau > 1080p

2. **Batch processing untuk multiple videos:**
   - Guna async/concurrent uploads
   - Process dalam chunks (5-10 videos per batch)

3. **Cache results:**
   - Store content_id untuk reuse
   - Avoid re-analyzing same videos

4. **Monitor processing time:**
   ```python
   # Track performance
   import time
   
   start = time.time()
   result = upload_video("video.mp4")
   duration = time.time() - start
   
   print(f"Processing rate: {os.path.getsize('video.mp4') / (1024*1024) / duration:.2f} MB/s")
   ```

## 🔧 Troubleshooting

### Common Errors & Solutions

| Error | Sebab | Solution |
|-------|-------|----------|
| `413 File too large` | Video > 500MB | Compress video atau kurangkan resolution |
| `400 Unsupported format` | Format tak disokong | Convert ke MP4 guna FFmpeg |
| `500 Analysis failed` | Memory insufficient | Restart server, kurangkan video size |
| `Connection refused` | Server tak running | Run `start_server.bat` |
| `Timeout error` | Video terlalu complex | Split video kepada segments |

### Debug Mode

Enable debug logging untuk troubleshoot:

```python
import logging

# Enable debug mode
logging.basicConfig(level=logging.DEBUG)

# Atau set dalam environment
os.environ['LOG_LEVEL'] = 'DEBUG'
```

## 📊 Sample Use Cases

### 1. Content Moderation System

```python
def moderate_video(video_path):
    """Check video untuk inappropriate content"""
    result = upload_video(video_path)
    
    # Check for inappropriate labels
    inappropriate = ["violence", "explicit", "nsfw"]
    detected = [label for label in result['labels'] if label in inappropriate]
    
    if detected:
        print(f"⚠️ Warning: Inappropriate content detected: {detected}")
        return False
    
    print("✅ Video safe for platform")
    return True
```

### 2. Auto-Tagging System

```python
def auto_tag_video(video_path, min_confidence=0.7):
    """Generate tags automatically untuk video"""
    result = upload_video(video_path)
    
    # Filter high-confidence tags
    tags = []
    for label, score in result['labels'].items():
        if score >= min_confidence:
            tags.append(label)
    
    print(f"📌 Generated tags: {', '.join(tags)}")
    return tags
```

### 3. Video Search Engine

```python
def search_similar_videos(query_video, limit=10):
    """Cari video similar dalam database"""
    # Upload query video
    result = upload_video(query_video)
    content_id = result['content_id']
    
    # Get recommendations
    response = requests.get(
        f"http://localhost:8088/api/v1/recommendations",
        params={"content_id": content_id, "limit": limit}
    )
    
    similar = response.json()
    print(f"🔍 Found {len(similar)} similar videos")
    
    return similar
```

## 📝 Kesimpulan

API Video Analysis ni powerful tool untuk:
- Extract insights dari video content
- Auto-categorize dan tag videos
- Find similar content untuk recommendations
- Build intelligent video search systems

Untuk bantuan lanjut, refer ke:
- API Docs: http://localhost:8088/docs
- GitHub Issues: [Project Repository]
- Examples folder: `/examples/`

---

*Last updated: January 2025*
*Version: 1.0.0*