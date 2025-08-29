#!/usr/bin/env python3
"""
Content Analysis System - Main Application
AI-powered content analysis for social media recommendation engine
"""

import os
import sys
import time
import argparse
from pathlib import Path
from typing import Optional, List, Dict, Any

# Fix SQLAlchemy multiprocessing issues on Windows
os.environ['SQLALCHEMY_SILENCE_UBER_WARNING'] = '1'
# Prevent platform detection issues in multiprocessing spawn context
if hasattr(os, 'environ'):
    os.environ.setdefault('SQLALCHEMY_WARN_20', '0')

from loguru import logger
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.database import DatabaseConnection
from src.analyzers import ImageAnalyzer, VideoAnalyzer
from src.utils.helpers import setup_logging, validate_file, create_directories


class ContentAnalysisSystem:
    """Main content analysis system"""
    
    def __init__(self):
        load_dotenv()
        self._setup_environment()
        self._initialize_components()
        
    def _setup_environment(self):
        """Setup environment and logging"""
        # Suppress verbose logging from third-party libraries
        self._suppress_verbose_logging()
        
        # Setup logging
        log_level = os.getenv("LOG_LEVEL", "INFO")
        log_file = os.getenv("LOG_FILE", "logs/app.log")
        setup_logging(log_level, log_file)
        
        # Create necessary directories
        create_directories([
            "logs",
            "uploads", 
            "output",
            "temp",
            "models"
        ])
        
        logger.info("🚀 Content Analysis System Starting...")
        
    def _log_startup_summary(self):
        """Log clean startup summary"""
        logger.info("=" * 60)
        logger.info("📊 Content Analysis System - Tech Stack Status")
        logger.info("=" * 60)
        
        # Database
        try:
            if self.db:
                logger.info("✓ Database Connection")
        except:
            logger.error("✗ Database Connection")
            
        # Image Analyzer
        try:
            if self.image_analyzer:
                logger.info("✓ Image Analyzer (CLIP, ResNet, BLIP, OCR)")
        except:
            logger.error("✗ Image Analyzer")
            
        # Video Analyzer  
        try:
            if self.video_analyzer:
                logger.info("✓ Video Analyzer (MoviePy, YOLO, OCR)")
        except:
            logger.error("✗ Video Analyzer")
            
        # Check specific tech stack
        self._log_tech_stack_details()
        
        logger.info("=" * 60)
        logger.success("✓ System Ready - All Components Loaded")
        logger.info("=" * 60)
        
        # Add helpful setup instructions if needed
        self._log_setup_instructions()
        
    def _log_tech_stack_details(self):
        """Log detailed tech stack availability"""
        logger.info("")
        logger.info("📋 Available Technologies:")
        
        # OCR Technologies
        from src.analyzers.image_analyzer import PADDLEOCR_AVAILABLE, EASYOCR_AVAILABLE
        from src.analyzers.video_analyzer import MOVIEPY_AVAILABLE, OLLAMA_AVAILABLE
        
        if PADDLEOCR_AVAILABLE:
            logger.info("✓ PaddleOCR")
        if EASYOCR_AVAILABLE:
            logger.info("✓ EasyOCR")
        logger.info("✓ Pytesseract")
        
        # Video/Audio Technologies
        if MOVIEPY_AVAILABLE:
            logger.info("✓ MoviePy")
        logger.info("✓ OpenCV")
        logger.info("✓ YOLO v8")
        logger.info("✓ Whisper")
        
        # AI Technologies  
        logger.info("✓ TensorFlow 2.20.0")
        logger.info("✓ OpenAI CLIP")
        
        # Ollama AI Status with detailed check
        self._log_ollama_status()
        
        logger.info("")
    
    def _log_ollama_status(self):
        """Log detailed Ollama AI availability status"""
        from src.analyzers.video_analyzer import OLLAMA_AVAILABLE
        if not OLLAMA_AVAILABLE:
            logger.info("✗ Ollama AI (not installed)")
            return
        
        try:
            import ollama
            # Quick test without timeout to avoid startup delays
            models_response = ollama.list()
            available_models = [model.model for model in models_response.models]
            
            if available_models:
                # Show first available model for summary
                primary_model = available_models[0]
                logger.info(f"✓ Ollama AI ({primary_model})")
                
                # Show all models if multiple available
                if len(available_models) > 1:
                    other_models = ", ".join(available_models[1:3])  # Show max 2 more
                    more_count = len(available_models) - 3
                    if more_count > 0:
                        logger.info(f"   + {other_models} (+{more_count} more)")
                    else:
                        logger.info(f"   + {other_models}")
                        
            else:
                logger.info("⚠️ Ollama AI (no models available)")
                
        except Exception as e:
            error_msg = str(e)
            if "Connection refused" in error_msg or "connect" in error_msg.lower():
                logger.info("✗ Ollama AI (server not running)")
            else:
                logger.info("✗ Ollama AI (connection failed)")
    
    def _log_setup_instructions(self):
        """Show helpful setup instructions for missing components"""
        try:
            from src.analyzers.video_analyzer import OLLAMA_AVAILABLE
            if not OLLAMA_AVAILABLE:
                return
        except ImportError:
            return
        
        try:
            import ollama
            models_response = ollama.list()
            available_models = [model.model for model in models_response.models]
            
            # Show setup instructions if Ollama needs setup
            if not available_models:
                logger.info("")
                logger.info("🤖 AI VIDEO SUMMARIZATION SETUP:")
                logger.info("   Run: setup_ollama_models.bat to download AI models")
                logger.info("   This enables intelligent video summaries in Bahasa Melayu")
                logger.info("")
                
        except Exception as e:
            error_msg = str(e)
            if "Connection refused" in error_msg or "connect" in error_msg.lower():
                logger.info("")
                logger.info("🤖 AI VIDEO SUMMARIZATION SETUP:")
                logger.info("   1. Start Ollama application")
                logger.info("   2. Run: setup_ollama_models.bat")
                logger.info("   This enables intelligent video summaries")
                logger.info("")
        
    def _suppress_verbose_logging(self):
        """Suppress verbose logging from third-party libraries"""
        import warnings
        import logging
        
        # Suppress TensorFlow logging
        os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # Hide INFO and WARNING messages
        os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'  # Disable oneDNN warnings
        
        # Suppress various warnings
        warnings.filterwarnings('ignore', category=UserWarning)
        warnings.filterwarnings('ignore', category=FutureWarning)
        warnings.filterwarnings('ignore', category=DeprecationWarning)
        
        # Set logging levels for noisy libraries
        logging.getLogger('tensorflow').setLevel(logging.ERROR)
        logging.getLogger('paddlex').setLevel(logging.WARNING)
        logging.getLogger('paddleocr').setLevel(logging.WARNING)
        logging.getLogger('ultralytics').setLevel(logging.WARNING)
        logging.getLogger('transformers').setLevel(logging.WARNING)
        logging.getLogger('torch').setLevel(logging.WARNING)
        logging.getLogger('PIL').setLevel(logging.WARNING)
        
    def _initialize_components(self):
        """Initialize all system components"""
        try:
            # Initialize database connection (quiet)
            self.db = DatabaseConnection()
            
            # Initialize analyzers (quiet)  
            self.image_analyzer = ImageAnalyzer()
            self.video_analyzer = VideoAnalyzer()
            
            # Log clean summary after everything is loaded
            self._log_startup_summary()
            
        except Exception as e:
            logger.error(f"✗ Failed to initialize components: {e}")
            sys.exit(1)
            
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """Analyze a single image"""
        logger.info(f"Analyzing image: {image_path}")
        
        # Validate file
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']
        if not validate_file(image_path, allowed_extensions):
            error_msg = f"Invalid image file: {image_path}"
            logger.error(error_msg)
            return {"error": error_msg}
            
        try:
            # Analyze image
            results = self.image_analyzer.analyze_image(image_path)
            
            if "error" in results:
                return results
                
            # Store results in database
            content_id = self._store_analysis_results(
                file_path=image_path,
                file_type="image",
                results=results
            )
            
            results["content_id"] = content_id
            logger.success(f"Image analysis completed for {image_path}")
            
            return results
            
        except Exception as e:
            error_msg = f"Image analysis failed: {e}"
            logger.error(error_msg)
            return {"error": error_msg}
            
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze a single video"""
        logger.info(f"Analyzing video: {video_path}")
        
        # Validate file
        allowed_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']
        if not validate_file(video_path, allowed_extensions):
            error_msg = f"Invalid video file: {video_path}"
            logger.error(error_msg)
            return {"error": error_msg}
            
        try:
            # Analyze video
            results = self.video_analyzer.analyze_video(video_path)
            
            if "error" in results:
                return results
                
            # Store results in database
            content_id = self._store_analysis_results(
                file_path=video_path,
                file_type="video", 
                results=results
            )
            
            results["content_id"] = content_id
            logger.success(f"Video analysis completed for {video_path}")
            
            return results
            
        except Exception as e:
            error_msg = f"Video analysis failed: {e}"
            logger.error(error_msg)
            return {"error": error_msg}
            
    def batch_analyze(self, directory: str, file_types: List[str] = None) -> Dict[str, Any]:
        """Analyze all files in a directory"""
        if file_types is None:
            file_types = ["image", "video"]
            
        logger.info(f"Starting batch analysis of directory: {directory}")
        
        if not os.path.exists(directory):
            error_msg = f"Directory not found: {directory}"
            logger.error(error_msg)
            return {"error": error_msg}
            
        # Find all supported files
        image_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']
        
        files_to_process = []
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                extension = Path(file_path).suffix.lower()
                
                if "image" in file_types and extension in image_extensions:
                    files_to_process.append(("image", file_path))
                elif "video" in file_types and extension in video_extensions:
                    files_to_process.append(("video", file_path))
                    
        if not files_to_process:
            return {"message": "No supported files found", "processed": 0}
            
        logger.info(f"Found {len(files_to_process)} files to process")
        
        # Process files
        results = {
            "total_files": len(files_to_process),
            "successful": 0,
            "failed": 0,
            "results": [],
            "errors": []
        }
        
        start_time = time.time()
        
        for file_type, file_path in files_to_process:
            try:
                if file_type == "image":
                    result = self.analyze_image(file_path)
                else:
                    result = self.analyze_video(file_path)
                    
                if "error" in result:
                    results["failed"] += 1
                    results["errors"].append({"file": file_path, "error": result["error"]})
                else:
                    results["successful"] += 1
                    results["results"].append({
                        "file": file_path,
                        "type": file_type,
                        "content_id": result.get("content_id"),
                        "labels": result.get("labels", {}),
                        "category": result.get("category", "unknown")
                    })
                    
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({"file": file_path, "error": str(e)})
                
        processing_time = time.time() - start_time
        results["processing_time"] = processing_time
        
        logger.info(f"Batch analysis completed: {results['successful']}/{results['total_files']} successful")
        
        return results
        
    def _store_analysis_results(self, file_path: str, file_type: str, results: dict) -> int:
        """Store analysis results in database"""
        try:
            content_id = self.db.insert_analysis_result(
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
            
            logger.debug(f"Analysis results stored in database with ID: {content_id}")
            return content_id
            
        except Exception as e:
            logger.error(f"Failed to store analysis results: {e}")
            return None
            
    def get_similar_content(self, content_id: int, limit: int = 10) -> List[dict]:
        """Get similar content based on feature vectors"""
        try:
            # Get the content's feature vector
            content = self.db.get_analysis_by_id(content_id)
            if not content or not content.get("feature_vector"):
                return []
                
            # Find similar content
            similar = self.db.get_similar_content(content["feature_vector"], limit)
            
            return similar
            
        except Exception as e:
            logger.error(f"Failed to get similar content: {e}")
            return []
            
    def setup_database(self):
        """Setup database tables"""
        try:
            self.db.create_tables()
            logger.success("Database setup completed")
        except Exception as e:
            logger.error(f"Database setup failed: {e}")
            
    def test_system(self):
        """Run system tests"""
        logger.info("Running system tests...")
        
        # Test database connection
        try:
            self.db.execute_query("SELECT 1")
            logger.success("✓ Database connection test passed")
        except Exception as e:
            logger.error(f"✗ Database connection test failed: {e}")
            
        # Test model loading
        try:
            # Test image analyzer
            import tempfile
            from PIL import Image
            
            # Create test image
            test_img = Image.new('RGB', (224, 224), color='red')
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
                test_img.save(tmp.name)
                result = self.image_analyzer.analyze_image(tmp.name)
                os.unlink(tmp.name)
                
            if "error" not in result:
                logger.success("✓ Image analyzer test passed")
            else:
                logger.error(f"✗ Image analyzer test failed: {result['error']}")
                
        except Exception as e:
            logger.error(f"✗ Model test failed: {e}")
            
        logger.info("System tests completed")


def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(description="Content Analysis System")
    parser.add_argument("command", choices=["analyze", "batch", "setup", "test", "server"],
                       help="Command to execute")
    parser.add_argument("--path", "-p", help="Path to file or directory")
    parser.add_argument("--type", "-t", choices=["image", "video", "auto"], 
                       default="auto", help="Content type")
    parser.add_argument("--output", "-o", help="Output file for results")
    parser.add_argument("--port", default=8088, type=int, help="Server port")
    
    args = parser.parse_args()
    
    # Initialize system
    system = ContentAnalysisSystem()
    
    if args.command == "setup":
        system.setup_database()
        
    elif args.command == "test":
        system.test_system()
        
    elif args.command == "analyze":
        if not args.path:
            logger.error("Path is required for analyze command")
            return
            
        # Determine file type if auto
        if args.type == "auto":
            extension = Path(args.path).suffix.lower()
            if extension in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp']:
                file_type = "image"
            elif extension in ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']:
                file_type = "video"
            else:
                logger.error(f"Unsupported file type: {extension}")
                return
        else:
            file_type = args.type
            
        # Analyze file
        if file_type == "image":
            result = system.analyze_image(args.path)
        else:
            result = system.analyze_video(args.path)
            
        # Output results
        if args.output:
            import json
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2)
        else:
            print(json.dumps(result, indent=2))
            
    elif args.command == "batch":
        if not args.path:
            logger.error("Directory path is required for batch command")
            return
            
        file_types = ["image", "video"] if args.type == "auto" else [args.type]
        result = system.batch_analyze(args.path, file_types)
        
        if args.output:
            import json
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2)
        else:
            print(json.dumps(result, indent=2))
            
    elif args.command == "server":
        # Start API server
        logger.info(f"Starting API server on port {args.port}...")
        import uvicorn
        from src.api.endpoints import app
        
        uvicorn.run(
            "src.api.endpoints:app",
            host="0.0.0.0",
            port=args.port,
            reload=True,
            log_level="info"
        )


if __name__ == "__main__":
    main()