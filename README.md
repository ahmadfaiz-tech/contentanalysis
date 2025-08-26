# Content Analysis System

AI-powered content analysis for social media recommendation engine using CLIP, ResNet, and PostgreSQL.

## 🚀 Quick Start

### Windows Setup
```bash
# Clone or download the project
cd contentanalysis

# Run the automated setup (installs everything)
setup.bat

# Start analyzing!
python src/main.py analyze --path "your_image.jpg"
```dd

### Manual Setup
```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

taikddjjjjdd
# Configure database (edit config/database.ini)
python src/main.py setup

# Test the system
python test_sample.py
```

## 📊 Features

- **Image Analysis**: CLIP + ResNet models for accurate classification
- **Video Analysis**: Frame extraction and temporal analysis
- **Database Storage**: PostgreSQL with pgAdmin4 support
- **REST API**: FastAPI with auto-generated docs
- **Batch Processing**: Analyze directories of files
- **Similarity Search**: Find similar content using feature vectors
- **Recommendation Engine**: Content-based recommendations

## 📹 Panduan Video Analysis (Bahasa Melayu)

### 🚀 Quick Start untuk Video Analysis

1. **Letakkan video dalam samples folder:**
   ```bash
   # Copy video anda ke folder samples
   cp your_video.mp4 tests/samples/videos/
   ```

2. **Run test script yang auto-detect video:**
   ```bash
   python examples/test_upload_video.py
   ```

3. **Atau run complete workflow (images + videos):**
   ```bash
   python examples/aliran_kerja_video.py
   ```

### 📂 Struktur Folder untuk Testing

```
contentanalysis/
├── tests/
│   └── samples/           # 👈 LETAK MEDIA FILES SINI
│       ├── images/        # Untuk gambar (jpg, png, etc)
│       └── videos/        # Untuk video (mp4, avi, mov)
├── examples/              # Scripts untuk testing
│   ├── test_upload_video.py       # Test single video
│   ├── test_batch_video.py        # Test multiple videos
│   └── aliran_kerja_video.py      # Complete workflow
└── docs/                  # Documentation
    └── panduan_api_video.md       # Panduan lengkap BM
```

### 📊 Contoh Response Video Analysis

```json
{
  "success": true,
  "content_id": 123,
  "category": "sports",
  "labels": {
    "soccer": 0.92,
    "outdoor": 0.85,
    "sports": 0.88
  },
  "metadata": {
    "duration": 30.5,
    "fps": 30,
    "resolution": "1920x1080",
    "scenes_detected": 5
  },
  "processing_time": 8.5
}
```

### 🎯 Video Analysis Use Cases

1. **Upload & Analyze Video:**
   ```bash
   # Guna script yang dah ready
   python examples/test_upload_video.py
   ```

2. **Batch Process Multiple Videos:**
   ```bash
   # Analyze semua videos dalam folder
   python examples/test_batch_video.py
   ```

3. **Find Similar Videos:**
   ```bash
   # API akan return similar content automatically
   curl -X GET "http://localhost:8088/api/v1/recommendations?content_id=123"
   ```

### 📚 Documentation & Guides

- **[Panduan API Video (BM)](docs/panduan_api_video.md)** - Complete guide dalam Bahasa Melayu
- **[Video Analysis Guide](docs/video_analysis_guide.md)** - English documentation
- **[API Docs](http://localhost:8088/docs)** - Interactive API documentation

### ⚡ Tips untuk Better Performance

1. **Compress video sebelum upload:**
   - Max recommended size: 100MB
   - Optimal resolution: 720p atau 1080p
   - Format terbaik: MP4

2. **Guna batch processing untuk multiple files:**
   - Script `test_batch_video.py` support concurrent uploads
   - Auto-save results dalam CSV/JSON format

3. **Monitor processing time:**
   - Video < 1 minit: ~5-10 saat processing
   - Video 1-5 minit: ~15-30 saat processing

## 🎯 Usage Examples

### CLI Commands
```bash
# Analyze single image
python src/main.py analyze --path "cat.jpg" --type image

# Analyze single video
python src/main.py analyze --path "video.mp4" --type video

# Batch analyze directory
python src/main.py batch --path "media_folder" --output results.json

# Start API server
python src/main.py server --port 8088

# Setup database
python src/main.py setup

# Run system tests
python src/main.py test
```

### API Usage
```python
import requests

# Upload and analyze image
files = {'file': open('cat.jpg', 'rb')}
response = requests.post('http://localhost:8088/api/v1/analyze/image', files=files)
result = response.json()

# Get analysis results
response = requests.get(f'http://localhost:8088/api/v1/content/{result["content_id"]}')

# Get recommendations
response = requests.get(f'http://localhost:8088/api/v1/recommendations?content_id=1&limit=10')
```

## 🏗️ Project Structure

```
contentanalysis/
├── plan.txt                    # Complete project documentation
├── setup.bat                   # Windows automated setup
├── requirements.txt            # Python dependencies
├── test_sample.py              # Sample testing script
├── config/
│   ├── database.ini           # PostgreSQL configuration
│   ├── models.json            # AI model settings
│   └── .env                   # Environment variables
├── src/
│   ├── main.py                # Main CLI application
│   ├── database/              # Database connection & schema
│   ├── analyzers/             # Image & video analysis modules
│   ├── api/                   # FastAPI REST endpoints
│   └── utils/                 # Utility functions
├── tests/                     # Unit tests and samples
├── output/                    # Analysis results
└── logs/                      # Application logs
```

## 🧠 How It Works

1. **Upload Content**: Images/videos uploaded via CLI or API
2. **AI Analysis**: 
   - Images: CLIP zero-shot classification + ResNet features
   - Videos: Frame extraction + temporal analysis
3. **Feature Extraction**: Generate vectors for similarity search
4. **Database Storage**: Store results in PostgreSQL
5. **Recommendations**: Find similar content using feature vectors

## 🔧 Configuration

### Database Setup (PostgreSQL)
1. Install PostgreSQL 14+
2. Create database: `content_analysis_db`
3. Update `config/database.ini` with your credentials
4. Run: `python src/main.py setup`

### Model Configuration
Edit `config/models.json` to customize:
- CLIP model variant
- Confidence thresholds  
- Custom classification labels
- Video processing parameters

## 📈 API Endpoints

- `POST /api/v1/analyze/image` - Analyze image
- `POST /api/v1/analyze/video` - Analyze video
- `GET /api/v1/content/{id}` - Get analysis results
- `GET /api/v1/recommendations` - Get similar content
- `GET /api/v1/stats/dashboard` - System statistics
- `GET /docs` - Interactive API documentation

## 🧪 Testing

```bash
# Run unit tests
pytest tests/

# Run sample tests with generated images
python test_sample.py

# Test individual components
python src/main.py test
```

## 🚀 Example: Cat Detection

```bash
# Upload a cat image
python src/main.py analyze --path "cat.jpg"
```

Output:
```json
{
  "content_id": 123,
  "labels": {
    "cat": 0.892,
    "pet": 0.678,
    "animal": 0.543
  },
  "category": "animals",
  "confidence_scores": {
    "cat": 0.521,
    "pet": 0.396,
    "animal": 0.317
  },
  "processing_time": 1.23
}
```

## 📋 Requirements

- Python 3.9+
- PostgreSQL 14+
- 4GB+ RAM
- GPU recommended (but CPU works)

## 🔍 Supported Formats

**Images**: JPG, PNG, WebP, GIF, BMP  
**Videos**: MP4, AVI, MOV, MKV, WebM, FLV

## 📚 Documentation

- **Complete Plan**: See `plan.txt` for full technical specifications
- **API Docs**: http://localhost:8088/docs (when server is running)
- **Database Schema**: `src/database/schema.sql`

## 🛠️ Troubleshooting

**Database Connection Failed**
- Ensure PostgreSQL is running
- Check credentials in `config/database.ini`
- Verify database exists: `content_analysis_db`

**Model Download Issues**
- Check internet connection
- Models download automatically on first use
- Manual download: `python -c "import clip; clip.load('ViT-B/32')"`

**Out of Memory**
- Reduce batch size in `config/models.json`
- Use CPU instead of GPU: Set `MODEL_DEVICE=cpu` in `.env`

## 🎉 Success Test

Run this to verify everything works:
```bash
python test_sample.py
```

You should see:
- ✅ System initialized successfully
- ✅ Sample images created and analyzed  
- ✅ Categories detected (animals, food, nature, etc.)
- 📊 Performance statistics
- 🎉 All tests completed successfully

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Test your changes: `python test_sample.py`
4. Submit pull request

## 📄 License

This project is licensed under the MIT License.

---

**Ready to analyze content? Start with `setup.bat` and then `python test_sample.py`!** 🚀