# 🔧 Panduan Selesaikan Masalah Video Analysis

## 📌 Masalah Biasa & Penyelesaian

### 1. ❌ Server Tidak Dijumpai

**Error Message:**
```
❌ ERROR: Server tidak dijumpai!
Connection refused
```

**Sebab:**
- Server belum start
- Port 8088 sudah digunakan

**Penyelesaian:**
```bash
# 1. Start server
start_server.bat

# 2. Kalau port clash, tukar port dalam .env
PORT=8089

# 3. Check server status
curl http://localhost:8088/docs
```

---

### 2. ❌ Database Connection Failed

**Error Message:**
```
psycopg2.OperationalError: could not connect to server
FATAL: password authentication failed for user "postgres"
```

**Sebab:**
- PostgreSQL service tidak running
- Wrong password/username
- Database belum create

**Penyelesaian:**
```bash
# 1. Check PostgreSQL service
net start postgresql-x64-14  # Windows

# 2. Create database guna pgAdmin
# Buka pgAdmin > Create > Database > Name: content_analysis_db

# 3. Update config/database.ini
[postgresql]
host=localhost
database=content_analysis_db
user=postgres
password=YOUR_PASSWORD  # <-- Update password sini
port=5432
```

---

### 3. ❌ Video File Too Large

**Error Message:**
```
413 File too large
HTTPException: File too large. Maximum size: 500MB
```

**Sebab:**
- Video size > 500MB limit

**Penyelesaian:**

**Option 1: Compress video guna FFmpeg**
```bash
# Install FFmpeg dulu
# Download dari: https://ffmpeg.org/download.html

# Compress video
ffmpeg -i input_video.mp4 -vcodec h264 -acodec mp3 -crf 28 output_video.mp4

# Atau kurangkan resolution
ffmpeg -i input_video.mp4 -vf scale=1280:720 -c:a copy output_720p.mp4
```

**Option 2: Guna Python script untuk compress**
```python
import cv2

def compress_video(input_path, output_path):
    cap = cv2.VideoCapture(input_path)
    
    # Get properties
    fps = 15  # Reduce FPS
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Reduce resolution if needed
    if width > 1280:
        scale = 1280 / width
        width = 1280
        height = int(height * scale)
    
    # Setup writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Resize frame
        resized = cv2.resize(frame, (width, height))
        out.write(resized)
    
    cap.release()
    out.release()
    print(f"✅ Compressed: {output_path}")

compress_video("big_video.mp4", "compressed_video.mp4")
```

---

### 4. ❌ Unsupported Video Format

**Error Message:**
```
400 Unsupported file type. Allowed: ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']
```

**Sebab:**
- Video format tidak disokong

**Penyelesaian:**
```bash
# Convert ke MP4 guna FFmpeg
ffmpeg -i input.wmv -c:v libx264 -c:a aac output.mp4

# Atau guna online converter:
# - CloudConvert.com
# - Convertio.co
# - Online-convert.com
```

---

### 5. ⏱️ Timeout During Upload

**Error Message:**
```
TimeoutError: Request timeout
Read timeout on endpoint
```

**Sebab:**
- Video terlalu besar/complex
- Slow internet connection
- Server overloaded

**Penyelesaian:**

**Option 1: Increase timeout**
```python
# Dalam script, increase timeout
response = requests.post(
    url,
    files=files,
    timeout=600  # 10 minit timeout
)
```

**Option 2: Split video kepada segments**
```python
def split_video(input_path, segment_duration=60):
    """Split video kepada 60-second segments"""
    import subprocess
    
    # Get video duration
    cmd = f'ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "{input_path}"'
    duration = float(subprocess.check_output(cmd, shell=True))
    
    segments = []
    for i in range(0, int(duration), segment_duration):
        output = f"segment_{i//segment_duration}.mp4"
        cmd = f'ffmpeg -i "{input_path}" -ss {i} -t {segment_duration} -c copy "{output}"'
        subprocess.call(cmd, shell=True)
        segments.append(output)
    
    return segments
```

---

### 6. ❌ Out of Memory Error

**Error Message:**
```
RuntimeError: CUDA out of memory
MemoryError: Unable to allocate array
```

**Sebab:**
- Video resolution terlalu tinggi
- Terlalu banyak frames untuk process
- GPU memory tidak cukup

**Penyelesaian:**

**Option 1: Guna CPU instead of GPU**
```python
# Set dalam .env file
MODEL_DEVICE=cpu

# Atau dalam config/models.json
{
  "inference": {
    "enable_gpu": false
  }
}
```

**Option 2: Reduce frame extraction rate**
```python
# Dalam config/models.json
{
  "video": {
    "frame_interval": 2,  # Extract 1 frame every 2 seconds
    "max_frames": 15      # Maximum 15 frames per video
  }
}
```

---

### 7. ❌ CLIP Model Not Loading

**Error Message:**
```
ImportError: cannot import name 'clip' from 'clip'
ModuleNotFoundError: No module named 'clip'
```

**Sebab:**
- CLIP tidak installed properly
- Dependencies conflict

**Penyelesaian:**
```bash
# Reinstall CLIP
pip uninstall clip
pip install git+https://github.com/openai/CLIP.git

# Atau guna alternative
pip install transformers
# Then guna Transformers CLIP instead
```

---

### 8. ❌ No Labels Detected

**Error Message:**
```
{
  "labels": {},
  "confidence_scores": {},
  "category": "unknown"
}
```

**Sebab:**
- Video quality terlalu rendah
- Content tidak clear
- Model confidence threshold terlalu tinggi

**Penyelesaian:**

**Option 1: Lower confidence threshold**
```python
# Dalam config/models.json
{
  "clip": {
    "confidence_threshold": 0.1  # Lower dari 0.3
  }
}
```

**Option 2: Improve video quality**
- Guna video dengan better lighting
- Avoid blurry/shaky videos
- Ensure main subject clearly visible

---

### 9. ❌ API Rate Limiting

**Error Message:**
```
429 Too Many Requests
Rate limit exceeded
```

**Sebab:**
- Terlalu banyak requests dalam short time

**Penyelesaian:**
```python
import time

def upload_with_retry(video_path, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = upload_video(video_path)
            if response.status_code == 429:
                # Wait before retry
                wait_time = 30 * (attempt + 1)
                print(f"⏳ Rate limited, waiting {wait_time}s...")
                time.sleep(wait_time)
            else:
                return response
        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")
            time.sleep(5)
    
    return None
```

---

### 10. ❌ Batch Processing Failures

**Error Message:**
```
aiohttp.client_exceptions.ServerDisconnectedError
ConnectionResetError: [Errno 104] Connection reset by peer
```

**Sebab:**
- Server overloaded dengan concurrent requests
- Connection dropped during long processing

**Penyelesaian:**
```python
# Reduce concurrent uploads
analyzer = BatchVideoAnalyzer()
results = await analyzer.analyze_batch(
    video_files,
    max_concurrent=2  # Reduce dari 5 ke 2
)

# Atau process satu-satu
for video in video_files:
    result = analyze_video(video)
    time.sleep(2)  # Delay between uploads
```

---

## 🚀 Performance Optimization Tips

### 1. Pre-process Videos Sebelum Upload

```python
def optimize_video_for_upload(input_path, output_path):
    """Optimize video untuk faster processing"""
    import subprocess
    
    # Optimal settings
    cmd = f"""ffmpeg -i "{input_path}" \
        -vf "scale='min(1280,iw)':'min(720,ih)'" \
        -c:v libx264 -preset fast -crf 28 \
        -c:a aac -b:a 128k \
        -movflags +faststart \
        "{output_path}" """
    
    subprocess.call(cmd, shell=True)
    print(f"✅ Optimized: {output_path}")
```

### 2. Monitor Resource Usage

```python
import psutil

def check_system_resources():
    """Check system resources sebelum processing"""
    
    # CPU usage
    cpu_percent = psutil.cpu_percent(interval=1)
    print(f"CPU Usage: {cpu_percent}%")
    
    # Memory usage
    memory = psutil.virtual_memory()
    print(f"Memory: {memory.percent}% used")
    
    # Disk space
    disk = psutil.disk_usage('/')
    print(f"Disk: {disk.percent}% used")
    
    # Warning kalau resources low
    if memory.percent > 80:
        print("⚠️ WARNING: Low memory, may affect performance")
    if disk.percent > 90:
        print("⚠️ WARNING: Low disk space")
    
    return cpu_percent < 80 and memory.percent < 80
```

### 3. Cache Results untuk Avoid Re-processing

```python
import hashlib
import json

def get_video_hash(video_path):
    """Generate hash untuk video file"""
    hash_md5 = hashlib.md5()
    with open(video_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def check_cache(video_path, cache_dir="cache"):
    """Check kalau video dah pernah di-analyze"""
    video_hash = get_video_hash(video_path)
    cache_file = f"{cache_dir}/{video_hash}.json"
    
    if os.path.exists(cache_file):
        with open(cache_file, 'r') as f:
            print(f"✅ Using cached results for {video_path}")
            return json.load(f)
    
    return None

def save_to_cache(video_path, results, cache_dir="cache"):
    """Save results ke cache"""
    os.makedirs(cache_dir, exist_ok=True)
    video_hash = get_video_hash(video_path)
    cache_file = f"{cache_dir}/{video_hash}.json"
    
    with open(cache_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"💾 Cached results for {video_path}")
```

---

## 📝 Debug Mode

Enable debug logging untuk detailed error info:

```python
# Dalam .env file
LOG_LEVEL=DEBUG

# Atau dalam Python script
import logging
logging.basicConfig(level=logging.DEBUG)

# Untuk API requests
import requests
import http.client as http_client
http_client.HTTPConnection.debuglevel = 1
```

---

## 🆘 Bila Semua Gagal

Kalau masih ada masalah selepas cuba semua solution:

1. **Check logs**
   ```bash
   # API logs
   tail -f logs/api.log
   
   # Error logs
   tail -f logs/error.log
   ```

2. **Test dengan simple video dulu**
   - Download sample video: https://sample-videos.com/
   - Guna video < 10MB, < 30 seconds
   - Format MP4 dengan H.264 codec

3. **Reset environment**
   ```bash
   # Deactivate & delete venv
   deactivate
   rm -rf venv/
   
   # Recreate
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Contact support atau create issue**
   - Include error message penuh
   - System specs (OS, Python version, GPU)
   - Steps untuk reproduce error
   - Sample file yang cause error (kalau boleh)

---

## 📊 Common Success Indicators

Bila everything working properly, anda akan nampak:

```
✅ Server berjaya dikesan pada http://localhost:8088
✅ Found 1 video(s) dalam samples folder
📤 Sedang upload video: sample_video.mp4
   ⏳ Sedang upload dan analyze...
   ✅ Upload dan analysis BERJAYA!
   Content ID: 123
   Category: nature
   Processing time: 8.5s
```

---

*Last updated: January 2025*
*Untuk bantuan lanjut, refer ke [Panduan API Video](panduan_api_video.md)*