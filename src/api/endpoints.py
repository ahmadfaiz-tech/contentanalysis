"""
FastAPI endpoints for Content Analysis System
"""

import os
import sys
import time
import json
import tempfile
from typing import List, Optional, Dict, Any
from pathlib import Path

# Fix multiprocessing issues with SQLAlchemy on Windows
if not os.environ.get('SQLALCHEMY_SILENCE_UBER_WARNING'):
    os.environ['SQLALCHEMY_SILENCE_UBER_WARNING'] = '1'
    os.environ.setdefault('SQLALCHEMY_WARN_20', '0')

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from loguru import logger
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from src.database import DatabaseConnection
from src.analyzers import ImageAnalyzer, VideoAnalyzer, AudioAnalyzer
from src.utils.helpers import setup_logging, validate_file, format_file_size

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Content Analysis API",
    description="AI-powered content analysis for social media recommendation engine",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for components
db_connection: Optional[DatabaseConnection] = None
image_analyzer: Optional[ImageAnalyzer] = None
video_analyzer: Optional[VideoAnalyzer] = None
audio_analyzer: Optional[AudioAnalyzer] = None


# Pydantic models
class AnalysisResponse(BaseModel):
    success: bool
    content_id: Optional[int] = None
    labels: Dict[str, float] = {}
    confidence_scores: Dict[str, float] = {}
    category: Optional[str] = None
    processing_time: float = 0.0
    metadata: Dict[str, Any] = {}
    summary: Optional[Dict[str, Any]] = None  # Added video summary
    caption: Optional[str] = None  # Added image caption
    malay_summary: Optional[str] = None  # Added Malay summary
    extracted_texts: Optional[List[str]] = None  # Added extracted texts from OCR
    audio_analysis: Optional[Dict[str, Any]] = None  # Added audio content analysis
    combined_text_content: Optional[List[str]] = None  # Added visual + audio texts combined
    message: Optional[str] = None
    error: Optional[str] = None


class BatchAnalysisRequest(BaseModel):
    file_paths: List[str]
    priority: int = 5


class SimilarContentRequest(BaseModel):
    content_id: int
    limit: int = 10


class StatsResponse(BaseModel):
    total_content: int
    images_analyzed: int
    videos_analyzed: int
    categories: Dict[str, int]
    avg_processing_time: float
    recent_activity: List[Dict]


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize components on startup"""
    global db_connection, image_analyzer, video_analyzer, audio_analyzer
    
    try:
        # Setup logging
        log_level = os.getenv("LOG_LEVEL", "INFO")
        log_file = os.getenv("LOG_FILE", "logs/api.log")
        setup_logging(log_level, log_file)
        
        logger.info("Starting Content Analysis API...")
        
        # Initialize components
        db_connection = DatabaseConnection()
        image_analyzer = ImageAnalyzer()
        video_analyzer = VideoAnalyzer()
        audio_analyzer = AudioAnalyzer()
        
        logger.success("API components initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize API components: {e}")
        raise


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global db_connection
    
    if db_connection:
        db_connection.close()
    
    logger.info("Content Analysis API shutdown")


# Dependency to get database connection
def get_db():
    return db_connection


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "service": "Content Analysis API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        db_connection.execute_query("SELECT 1")
        
        return {
            "status": "healthy",
            "timestamp": time.time(),
            "database": "connected",
            "models": "loaded"
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": time.time()
            }
        )


# Image analysis endpoint
@app.post("/api/v1/analyze/image", response_model=AnalysisResponse)
async def analyze_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: DatabaseConnection = Depends(get_db)
):
    """Analyze uploaded image"""
    start_time = time.time()
    
    # Validate file type
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']
    file_extension = Path(file.filename).suffix.lower()
    
    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {allowed_extensions}"
        )
    
    # Check file size
    max_size = int(os.getenv("MAX_UPLOAD_SIZE", 524288000))  # 500MB default
    if file.size and file.size > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {format_file_size(max_size)}"
        )
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        # Analyze image
        results = image_analyzer.analyze_image(tmp_file_path)
        
        if "error" in results:
            raise HTTPException(status_code=500, detail=results["error"])
        
        # Store results in database
        content_id = db.insert_analysis_result(
            file_name=file.filename,
            file_type="image",
            file_path=tmp_file_path,
            file_hash=results.get("file_hash", ""),
            labels=results.get("labels", {}),
            confidence_scores=results.get("confidence_scores", {}),
            feature_vector=results.get("feature_vector", []),
            metadata=results.get("metadata", {}),
            processing_time=results.get("processing_time", 0.0)
        )
        
        # Clean up temp file with delay to allow processes to release handles
        background_tasks.add_task(delayed_cleanup_temp_file, tmp_file_path, 2.0)
        
        processing_time = time.time() - start_time
        
        return AnalysisResponse(
            success=True,
            content_id=content_id,
            labels=results.get("labels", {}),
            confidence_scores=results.get("confidence_scores", {}),
            category=results.get("category", "unknown"),
            processing_time=processing_time,
            metadata=results.get("metadata", {}),
            caption=results.get("caption"),
            malay_summary=results.get("malay_summary"),
            extracted_texts=results.get("extracted_texts", []),  # Include extracted texts from OCR
            message="Image analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Image analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# Video analysis endpoint
@app.post("/api/v1/analyze/video", response_model=AnalysisResponse)
async def analyze_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: DatabaseConnection = Depends(get_db)
):
    """Analyze uploaded video"""
    start_time = time.time()
    
    # Validate file type
    allowed_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']
    file_extension = Path(file.filename).suffix.lower()
    
    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {allowed_extensions}"
        )
    
    # Check file size
    max_size = int(os.getenv("MAX_UPLOAD_SIZE", 524288000))
    if file.size and file.size > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {format_file_size(max_size)}"
        )
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        # Analyze video
        results = video_analyzer.analyze_video(tmp_file_path)
        
        if "error" in results:
            raise HTTPException(status_code=500, detail=results["error"])
        
        # Store results in database
        content_id = db.insert_analysis_result(
            file_name=file.filename,
            file_type="video",
            file_path=tmp_file_path,
            file_hash=results.get("file_hash", ""),
            labels=results.get("labels", {}),
            confidence_scores=results.get("confidence_scores", {}),
            feature_vector=results.get("feature_vector", []),
            metadata=results.get("metadata", {}),
            processing_time=results.get("processing_time", 0.0)
        )
        
        # Clean up temp file with delay to allow processes to release handles
        background_tasks.add_task(delayed_cleanup_temp_file, tmp_file_path, 2.0)
        
        processing_time = time.time() - start_time
        
        return AnalysisResponse(
            success=True,
            content_id=content_id,
            labels=results.get("labels", {}),
            confidence_scores=results.get("confidence_scores", {}),
            category=results.get("category", "unknown"),
            processing_time=processing_time,
            metadata=results.get("metadata", {}),
            summary=results.get("summary", {}),  # Include video summary
            malay_summary=results.get("malay_summary"),  # Include Malay video summary
            extracted_texts=results.get("extracted_texts", []),  # Include extracted texts from OCR
            audio_analysis=results.get("audio_analysis"),  # Include audio content analysis
            combined_text_content=results.get("combined_text_content", []),  # Include visual + audio texts
            message="Video analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Video analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# Audio analysis endpoint
@app.post("/api/v1/analyze/audio", response_model=AnalysisResponse)
async def analyze_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: DatabaseConnection = Depends(get_db)
):
    """Analyze uploaded audio file for speech-to-text and audio classification"""
    start_time = time.time()
    
    # Validate file type
    allowed_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma', '.mp4']
    file_extension = Path(file.filename).suffix.lower()
    
    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {allowed_extensions}"
        )
    
    # Check file size
    max_size = int(os.getenv("MAX_UPLOAD_SIZE", 524288000))
    if file.size and file.size > max_size:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {format_file_size(max_size)}"
        )
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        # Analyze audio based on file type
        # Pure audio files (.mp3, .wav, etc) vs video files with audio (.mp4)
        pure_audio_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma']
        video_extensions = ['.mp4']
        
        if file_extension in pure_audio_extensions:
            # Use pure audio analysis for audio files
            results = audio_analyzer.analyze_pure_audio(tmp_file_path)
        elif file_extension in video_extensions:
            # Use video-based audio analysis for video files
            results = audio_analyzer.analyze_audio(tmp_file_path)
        else:
            # Fallback - try pure audio first
            results = audio_analyzer.analyze_pure_audio(tmp_file_path)
        
        if "error" in results:
            raise HTTPException(status_code=500, detail=results["error"])
        
        # Store results in database
        content_id = db.insert_analysis_result(
            file_name=file.filename,
            file_type="audio",
            file_path=tmp_file_path,
            file_hash=results.get("file_hash", ""),
            labels=results.get("labels", {}),
            confidence_scores=results.get("confidence_scores", {}),
            feature_vector=results.get("feature_vector", []),
            metadata=results.get("metadata", {}),
            processing_time=results.get("processing_time", 0.0)
        )
        
        # Clean up temp file with delay to allow processes to release handles
        background_tasks.add_task(delayed_cleanup_temp_file, tmp_file_path, 2.0)
        
        processing_time = time.time() - start_time
        
        return AnalysisResponse(
            success=True,
            content_id=content_id,
            labels=results.get("labels", {}),
            confidence_scores=results.get("confidence_scores", {}),
            category=results.get("audio_type", "unknown"),
            processing_time=processing_time,
            metadata=results.get("metadata", {}),
            malay_summary=results.get("malay_summary"),  # Include Malay audio summary
            audio_analysis=results.get("content", {}),
            extracted_texts=results.get("transcription", []) if isinstance(results.get("transcription"), list) else [results.get("transcription", "")] if results.get("transcription") else [],
            message="Audio analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# Get content by ID
@app.get("/api/v1/content/{content_id}")
async def get_content(
    content_id: int,
    db: DatabaseConnection = Depends(get_db)
):
    """Get analysis results by content ID"""
    try:
        result = db.get_analysis_by_id(content_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Content not found")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get content {content_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Get similar content
@app.get("/api/v1/recommendations")
async def get_recommendations(
    content_id: int = Query(..., description="Content ID for similarity search"),
    limit: int = Query(10, le=50, description="Maximum number of results"),
    db: DatabaseConnection = Depends(get_db)
):
    """Get content recommendations based on similarity"""
    try:
        # Get the content's feature vector
        content = db.get_analysis_by_id(content_id)
        if not content:
            raise HTTPException(status_code=404, detail="Content not found")
        
        if not content.get("feature_vector"):
            raise HTTPException(status_code=400, detail="Content has no feature vector for similarity search")
        
        # Find similar content
        similar_content = db.get_similar_content(content["feature_vector"], limit)
        
        # Handle case with insufficient data
        if not similar_content:
            return {
                "query_content_id": content_id,
                "recommendations": [],
                "count": 0,
                "message": "No similar content found. Upload more content to improve recommendations.",
                "suggestion": "Try uploading more videos to build a recommendation database."
            }
        
        return {
            "query_content_id": content_id,
            "recommendations": similar_content,
            "count": len(similar_content),
            "message": f"Found {len(similar_content)} similar content items"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Batch analysis endpoint
@app.post("/api/v1/batch/analyze")
async def batch_analyze(
    request: BatchAnalysisRequest,
    background_tasks: BackgroundTasks,
    db: DatabaseConnection = Depends(get_db)
):
    """Submit files for batch analysis"""
    try:
        # Validate files exist
        valid_files = []
        for file_path in request.file_paths:
            if os.path.exists(file_path):
                valid_files.append(file_path)
                
        if not valid_files:
            raise HTTPException(status_code=400, detail="No valid files found")
        
        # Queue batch processing
        batch_id = int(time.time() * 1000)  # Simple batch ID
        
        # Add background task for processing
        background_tasks.add_task(
            process_batch_files,
            batch_id,
            valid_files,
            request.priority
        )
        
        return {
            "batch_id": batch_id,
            "status": "queued",
            "file_count": len(valid_files),
            "estimated_time": len(valid_files) * 5  # Rough estimate in seconds
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Statistics endpoint
@app.get("/api/v1/stats/dashboard", response_model=StatsResponse)
async def get_dashboard_stats(db: DatabaseConnection = Depends(get_db)):
    """Get dashboard statistics"""
    try:
        # Get total content count
        total_result = db.execute_query(
            "SELECT COUNT(*) as count FROM content_analysis"
        )
        total_count = total_result[0]['count'] if total_result else 0
        
        # Get content by type
        type_results = db.execute_query("""
            SELECT file_type, COUNT(*) as count 
            FROM content_analysis 
            GROUP BY file_type
        """)
        
        images_count = 0
        videos_count = 0
        for result in type_results:
            if result['file_type'] == 'image':
                images_count = result['count']
            elif result['file_type'] == 'video':
                videos_count = result['count']
        
        # Get category distribution
        category_results = db.execute_query("""
            SELECT 
                COALESCE(rf.category, 'uncategorized') as category,
                COUNT(*) as count
            FROM content_analysis ca
            LEFT JOIN recommendation_features rf ON ca.id = rf.content_id
            GROUP BY rf.category
            ORDER BY count DESC
            LIMIT 10
        """)
        
        categories = {result['category']: result['count'] for result in category_results}
        
        # Get average processing time
        avg_time_result = db.execute_query(
            "SELECT AVG(processing_time) as avg_time FROM content_analysis WHERE processing_time > 0"
        )
        avg_processing_time = float(avg_time_result[0]['avg_time'] or 0) if avg_time_result else 0
        
        # Get recent activity
        recent_results = db.execute_query("""
            SELECT file_name, file_type, analysis_date, processing_time
            FROM content_analysis
            ORDER BY analysis_date DESC
            LIMIT 20
        """)
        
        recent_activity = [
            {
                "file_name": result['file_name'],
                "file_type": result['file_type'],
                "analysis_date": result['analysis_date'].isoformat(),
                "processing_time": float(result['processing_time'] or 0)
            }
            for result in recent_results
        ]
        
        return StatsResponse(
            total_content=total_count,
            images_analyzed=images_count,
            videos_analyzed=videos_count,
            categories=categories,
            avg_processing_time=avg_processing_time,
            recent_activity=recent_activity
        )
        
    except Exception as e:
        logger.error(f"Failed to get dashboard stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Delete content endpoint
@app.delete("/api/v1/content/{content_id}")
async def delete_content(
    content_id: int,
    db: DatabaseConnection = Depends(get_db)
):
    """Delete content and its analysis results"""
    try:
        # Check if content exists
        content = db.get_analysis_by_id(content_id)
        if not content:
            raise HTTPException(status_code=404, detail="Content not found")
        
        # Delete from database
        deleted_count = db.execute_update(
            "DELETE FROM content_analysis WHERE id = %s",
            (content_id,)
        )
        
        if deleted_count > 0:
            return {"success": True, "message": f"Content {content_id} deleted successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to delete content")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete content {content_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Utility functions
async def cleanup_temp_file(file_path: str):
    """Clean up temporary file with retry logic for Windows"""
    import asyncio
    max_attempts = 5
    delay = 0.5
    
    for attempt in range(max_attempts):
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
                logger.debug(f"Successfully cleaned up temp file: {file_path}")
                return
            else:
                # File doesn't exist, consider it cleaned up
                return
        except PermissionError as e:
            if attempt < max_attempts - 1:
                logger.debug(f"File still in use, retrying cleanup in {delay}s (attempt {attempt + 1}/{max_attempts})")
                await asyncio.sleep(delay)
                delay *= 2  # Exponential backoff
                continue
            else:
                logger.warning(f"Could not cleanup temp file {file_path} after {max_attempts} attempts: {e}")
                return
        except Exception as e:
            logger.error(f"Failed to cleanup temp file {file_path}: {e}")
            return


async def delayed_cleanup_temp_file(file_path: str, delay: float = 2.0):
    """Clean up temporary file with initial delay to allow processes to release handles"""
    import asyncio
    
    # Wait before attempting cleanup
    await asyncio.sleep(delay)
    
    # Use the regular cleanup function which has retry logic
    await cleanup_temp_file(file_path)


async def process_batch_files(batch_id: int, file_paths: List[str], priority: int):
    """Background task to process batch files"""
    logger.info(f"Starting batch processing {batch_id} with {len(file_paths)} files")
    
    for file_path in file_paths:
        try:
            # Determine file type
            extension = Path(file_path).suffix.lower()
            
            if extension in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
                results = image_analyzer.analyze_image(file_path)
                file_type = "image"
            elif extension in ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']:
                results = video_analyzer.analyze_video(file_path)
                file_type = "video"
            elif extension in ['.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma']:
                results = audio_analyzer.analyze_audio(file_path)
                file_type = "audio"
            else:
                continue
            
            if "error" not in results:
                # Store results
                db_connection.insert_analysis_result(
                    file_name=os.path.basename(file_path),
                    file_type=file_type,
                    file_path=file_path,
                    file_hash=results.get("file_hash", ""),
                    labels=results.get("labels", {}),
                    confidence_scores=results.get("confidence_scores", {}),
                    feature_vector=results.get("feature_vector", []),
                    metadata=results.get("metadata", {}),
                    processing_time=results.get("processing_time", 0.0)
                )
                
        except Exception as e:
            logger.error(f"Failed to process {file_path} in batch {batch_id}: {e}")
    
    logger.info(f"Batch processing {batch_id} completed")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8088)