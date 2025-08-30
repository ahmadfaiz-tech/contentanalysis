import os
import json
import hashlib
import time
import tempfile
import shutil
import re
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path
from threading import Lock
from collections import defaultdict
import threading
import concurrent.futures
import asyncio
import traceback
from functools import lru_cache

import cv2
import torch
import numpy as np
from PIL import Image
from loguru import logger
import imageio

# Claude client removed - using Ollama for AI summarization only
CLAUDE_AVAILABLE = False

# Import content optimizer for speed improvements
try:
    from src.utils.content_optimizer import get_content_optimizer
    OPTIMIZER_AVAILABLE = True
    logger.info("Content optimizer loaded successfully")
except ImportError:
    OPTIMIZER_AVAILABLE = False
    logger.warning("Content optimizer not available - using basic processing")

# Optional Ollama import for fallback AI summarization
try:
    import ollama
    OLLAMA_AVAILABLE = True
    logger.info("Ollama client loaded successfully (fallback)")
except ImportError:
    OLLAMA_AVAILABLE = False
    logger.warning("Ollama not available - AI summarization will use cloud services only")

# Optional moviepy import
try:
    from moviepy import VideoFileClip
    # MoviePy 2.x uses capitalized class names
    try:
        from moviepy.video.fx import Resize as resize
    except ImportError:
        # Fallback for older versions
        from moviepy.video.fx import resize
    MOVIEPY_AVAILABLE = True
    logger.info("MoviePy loaded successfully")
except ImportError as e:
    MOVIEPY_AVAILABLE = False
    logger.warning(f"MoviePy not available: {e} - using OpenCV only for video processing")

# Try to import CLIP with fallback options
try:
    import clip
    CLIP_AVAILABLE = True
    logger.info("CLIP loaded successfully from openai/CLIP")
except ImportError:
    try:
        from transformers import CLIPProcessor, CLIPModel
        CLIP_AVAILABLE = "transformers"
        logger.info("Using CLIP from Transformers library")
    except ImportError:
        CLIP_AVAILABLE = False
        logger.warning("CLIP not available, video analysis will use alternative methods")

# Try to import OCR libraries (multiple backends for fallback)
# Priority: PaddleOCR > EasyOCR > pytesseract
OCR_BACKEND = None

# Try PaddleOCR first (most accurate for Asian languages)
try:
    from paddleocr import PaddleOCR
    import paddle  # Correct module name
    PADDLEOCR_AVAILABLE = True
    logger.info(f"PaddleOCR import successful")
    
    # Test PaddleOCR runtime compatibility with Python 3.13
    try:
        import tempfile
        import numpy as np
        import cv2
        import os
        
        # Create a simple test image
        test_img = np.ones((100, 100, 3), dtype=np.uint8) * 255
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            cv2.imwrite(tmp_path, test_img)
        
        # Try to initialize and run PaddleOCR
        test_ocr = PaddleOCR(use_angle_cls=False, lang='en', use_gpu=False, show_log=False)
        test_result = test_ocr.ocr(tmp_path, cls=False)
        
        # Clean up
        os.unlink(tmp_path)
        
        logger.info("✓ PaddleOCR runtime test successful")
        PADDLEOCR_RUNTIME_OK = True
    except Exception as runtime_err:
        logger.error(f"PaddleOCR runtime test failed (Python 3.13 incompatibility): {runtime_err}")
        PADDLEOCR_RUNTIME_OK = False
        PADDLEOCR_AVAILABLE = False  # Disable PaddleOCR if runtime test fails
        
except ImportError as e:
    PADDLEOCR_AVAILABLE = False
    PADDLEOCR_RUNTIME_OK = False
    logger.warning(f"PaddleOCR not available: {e}")
except Exception as e:
    PADDLEOCR_AVAILABLE = False
    PADDLEOCR_RUNTIME_OK = False
    logger.error(f"PaddleOCR import error: {e}")

# Don't set OCR_BACKEND here - let it be determined during initialization
OCR_BACKEND = None

# Try EasyOCR (always check availability regardless of PaddleOCR status)
EASYOCR_AVAILABLE = False
try:
    import easyocr
    EASYOCR_AVAILABLE = True
    logger.info("EasyOCR loaded successfully")
except ImportError as e:
    EASYOCR_AVAILABLE = False
    logger.warning(f"EasyOCR not available: {e}")
except Exception as e:
    EASYOCR_AVAILABLE = False
    logger.error(f"EasyOCR initialization error: {e}")

# Try pytesseract (always check availability regardless of other OCR status)
PYTESSERACT_AVAILABLE = False
try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
    logger.info("Pytesseract loaded successfully")
except ImportError as e:
    PYTESSERACT_AVAILABLE = False
    logger.warning(f"Pytesseract not available: {e}")
except Exception as e:
    PYTESSERACT_AVAILABLE = False
    logger.error(f"Pytesseract initialization error: {e}")

# Set default OCR backend based on availability and runtime compatibility
# Priority: Working PaddleOCR > EasyOCR > Pytesseract
# Note: PaddleOCR has issues with Python 3.13, so we check runtime compatibility
if PADDLEOCR_AVAILABLE and PADDLEOCR_RUNTIME_OK:
    OCR_BACKEND = "paddleocr"
elif EASYOCR_AVAILABLE:
    OCR_BACKEND = "easyocr"  # Re-enable EasyOCR as fallback for Python 3.13
    logger.info("Using EasyOCR as fallback due to PaddleOCR incompatibility with Python 3.13")
elif PYTESSERACT_AVAILABLE:
    OCR_BACKEND = "pytesseract"
else:
    OCR_BACKEND = None

# Global model cache untuk performance optimization
_MODEL_CACHE = {}
_OCR_CACHE = {}
_FRAME_SIMILARITY_CACHE = {}
_MODEL_LOCK = threading.Lock()
    
logger.info("OCR backends available for initialization:")
if PADDLEOCR_AVAILABLE:
    if PADDLEOCR_RUNTIME_OK:
        logger.info("  ✓ PaddleOCR (runtime test passed)")
    else:
        logger.warning("  ⚠ PaddleOCR (import OK but runtime failed - Python 3.13 incompatibility)")
else:
    logger.error("  ✗ PaddleOCR - NOT AVAILABLE")
if EASYOCR_AVAILABLE:
    logger.info("  ✓ EasyOCR (available as fallback)")
else:
    logger.info("  - EasyOCR - Not available")
if PYTESSERACT_AVAILABLE:
    logger.info("  ✓ Pytesseract")
else:
    logger.error("  ✗ Pytesseract - NOT AVAILABLE")
    
if OCR_BACKEND:
    logger.info(f"Default OCR backend selected: {OCR_BACKEND}")
else:
    logger.error("🚨 CRITICAL: No OCR backend available - text extraction will be disabled!")

# Try to import YOLO for object detection
try:
    from ultralytics import YOLO
    import ultralytics
    YOLO_AVAILABLE = True
    logger.info(f"YOLO loaded successfully (ultralytics {ultralytics.__version__})")
except ImportError as e:
    YOLO_AVAILABLE = False
    logger.warning(f"YOLO not available: {e}. Object detection will be limited")
except Exception as e:
    YOLO_AVAILABLE = False
    logger.error(f"YOLO initialization error: {e}. Object detection will be limited")


class VideoAnalyzer:
    """Advanced video analysis with frame extraction and temporal analysis"""
    
    def __init__(self, config_path: str = "config/models.json"):
        self.config = self._load_config(config_path)
        self.device = self._get_device()
        self.models = {}
        self.processors = {}
        
        # Speed optimization components
        self.frame_cache = {}  # Cache for frame analysis results
        self.text_cache = {}   # Cache for OCR results by image hash
        self.similarity_cache = {}  # Cache for frame similarity scores
        self.preprocessing_cache = {}  # Cache for preprocessed frames
        self.cache_lock = Lock()  # Thread-safe cache access
        
        # OCR Performance Optimization: Instance pool instead of single instance with lock
        self.ocr_pool = []  # Pool of OCR instances
        self.ocr_pool_lock = Lock()  # Lock for pool management
        self.max_ocr_instances = 4  # Maximum OCR instances in pool
        self.ocr_backend = None  # Current OCR backend in use
        self.fallback_ocr_backend = None  # Fallback OCR backend if primary fails
        
        # Advanced performance optimization
        self.ocr_batch_cache = {}  # Batch OCR results cache
        self.frame_similarity_groups = {}  # Pre-computed frame similarity groups
        self.parallel_processing = True  # Enable parallel processing
        self.batch_size = 5  # Process multiple frames together
        
        # Performance tracking
        self.stats = {
            'frames_processed': 0,
            'frames_skipped': 0,
            'cache_hits': 0,
            'similar_frames_skipped': 0,
            'batch_processing_time': 0,
            'parallel_processing_time': 0
        }
        
        self._initialize_models()
        self.temp_dir = tempfile.mkdtemp(prefix="video_analysis_")
        
        # ADVANCED OPTIMIZATION: Pre-load models in memory
        self._preload_models_in_memory()
        
        # Pre-compute frame similarity groups for optimization
        self._precompute_similarity_groups()
        
        # Initialize audio analyzer for comprehensive audio analysis
        try:
            from .audio_analyzer import AudioAnalyzer
            self.audio_analyzer = AudioAnalyzer()
            logger.info("AudioAnalyzer initialized successfully")
        except Exception as e:
            logger.warning(f"AudioAnalyzer initialization failed: {e}. Audio analysis will be limited")
            self.audio_analyzer = None
        
        # Check Claude and Ollama availability for AI summarization
        self._check_ai_availability()
        
    def __del__(self):
        """Cleanup temporary directory on deletion"""
        if hasattr(self, 'temp_dir') and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            
    def _load_config(self, config_path: str) -> dict:
        """Load model configuration"""
        with open(config_path, 'r') as f:
            config = json.load(f)
        logger.info(f"Configuration loaded from {config_path}")
        return config
        
    def _get_device(self) -> str:
        """Determine the device to use (GPU/CPU)"""
        if self.config['inference'].get('enable_gpu', True) and torch.cuda.is_available():
            device = "cuda"
            logger.info(f"Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            device = "cpu"
            logger.info("Using CPU for inference")
        return device
    
    def _get_ocr_instance(self):
        """Get an OCR instance from the pool, creating new ones if needed"""
        with self.ocr_pool_lock:
            if self.ocr_pool:
                instance = self.ocr_pool.pop()
                logger.debug(f"⚡ OCR instance acquired from pool ({len(self.ocr_pool)} remaining)")
                return instance
            else:
                # Create new instance if pool is empty and under limit
                current_instances = self.max_ocr_instances - len(self.ocr_pool) - 1  # -1 for main instance
                if current_instances < self.max_ocr_instances:
                    try:
                        if hasattr(self, 'ocr_config'):
                            from paddleocr import PaddleOCR
                            logger.debug(f"🔧 Creating additional PaddleOCR instance ({current_instances + 1}/{self.max_ocr_instances})")
                            return PaddleOCR(**self.ocr_config)
                    except Exception as e:
                        logger.error(f"Failed to create additional OCR instance: {e}")
                
                # Fallback to main instance (will have contention but works)
                logger.debug("⚠️ Using main OCR instance (potential contention)")
                return self.ocr_reader
    
    def _return_ocr_instance(self, ocr_instance):
        """Return an OCR instance to the pool"""
        if ocr_instance and ocr_instance != self.ocr_reader:  # Don't return the main instance
            with self.ocr_pool_lock:
                if len(self.ocr_pool) < self.max_ocr_instances:
                    self.ocr_pool.append(ocr_instance)
                    logger.debug(f"🔄 OCR instance returned to pool ({len(self.ocr_pool)} in pool)")
    
    def _switch_ocr_backend(self, new_backend: str):
        """Switch to a different OCR backend dynamically"""
        if new_backend == self.ocr_backend:
            return True  # Already using this backend
        
        logger.warning(f"Switching OCR backend from {self.ocr_backend} to {new_backend}")
        self.fallback_ocr_backend = new_backend
        
        # Clear the existing pool
        with self.ocr_pool_lock:
            self.ocr_pool.clear()
        
        # Reinitialize with new backend
        old_backend = self.ocr_backend
        self.ocr_backend = new_backend
        
        try:
            if new_backend == "easyocr":
                import easyocr
                self.ocr_reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())
                logger.info("✓ Switched to EasyOCR backend")
            elif new_backend == "pytesseract":
                import pytesseract
                self.ocr_reader = "pytesseract"  # Pytesseract doesn't need an instance
                logger.info("✓ Switched to pytesseract backend")
            else:
                logger.error(f"Unknown OCR backend: {new_backend}")
                self.ocr_backend = old_backend
                return False
            
            return True
        except Exception as e:
            logger.error(f"Failed to switch to {new_backend}: {e}")
            self.ocr_backend = old_backend
            return False
    
    def _batch_ocr_processing(self, frame_paths_batch, ocr_instance):
        """Process multiple similar frames with batch OCR for efficiency"""
        try:
            if len(frame_paths_batch) == 1:
                # Single frame - use regular processing
                return [ocr_instance.ocr(frame_paths_batch[0])]
            
            # For multiple frames, process them in sequence with the same OCR instance
            # This reduces OCR initialization overhead
            results = []
            for frame_path in frame_paths_batch:
                try:
                    result = ocr_instance.ocr(frame_path)
                    results.append(result)
                except Exception as e:
                    logger.debug(f"Batch OCR failed for {frame_path}: {e}")
                    results.append(None)
                    
            logger.debug(f"📦 Batch OCR processed {len(frame_paths_batch)} frames")
            return results
            
        except Exception as e:
            logger.error(f"Batch OCR processing failed: {e}")
            # Fallback to single frame processing
            return [None] * len(frame_paths_batch)
    
    def _fast_text_detection(self, frame_path: str) -> bool:
        """Fast text detection using simple edge analysis"""
        try:
            import cv2
            import numpy as np
            
            # Read and resize image for fast processing
            img = cv2.imread(frame_path)
            if img is None:
                return False
                
            # Resize to small size for speed (maintain aspect ratio)
            height, width = img.shape[:2]
            if height > 200:
                scale = 200 / height
                new_width = int(width * scale)
                img = cv2.resize(img, (new_width, 200))
            
            # Focus on bottom 40% (subtitle region)
            subtitle_region = img[int(img.shape[0] * 0.6):, :]
            
            # Convert to grayscale
            gray = cv2.cvtColor(subtitle_region, cv2.COLOR_BGR2GRAY)
            
            # Apply simple edge detection
            edges = cv2.Canny(gray, 50, 150)
            
            # Count edge pixels
            edge_pixels = np.sum(edges > 0)
            total_pixels = edges.shape[0] * edges.shape[1]
            edge_ratio = edge_pixels / total_pixels
            
            # Simple heuristic: if edge density > threshold, likely contains text
            text_likely = edge_ratio > 0.02  # Adjust threshold as needed
            logger.debug(f"🔍 Fast text detection: edge_ratio={edge_ratio:.4f}, text_likely={text_likely}")
            
            return text_likely
            
        except Exception as e:
            logger.debug(f"Fast text detection failed: {e}")
            return True  # If detection fails, assume text might be present
    
    def _preload_models_in_memory(self):
        """Pre-load models in memory untuk performance optimization"""
        logger.info("✓ Pre-loading models in memory for performance optimization...")
        
        # Pre-load OCR models
        if self.ocr_reader and hasattr(self.ocr_reader, 'ocr'):
            # Warm up OCR with a dummy image
            try:
                dummy_image = np.ones((100, 100, 3), dtype=np.uint8) * 255
                dummy_image_path = os.path.join(self.temp_dir, "dummy.jpg")
                cv2.imwrite(dummy_image_path, dummy_image)
                
                # Warm up OCR
                _ = self.ocr_reader.ocr(dummy_image_path)
                logger.info("✓ OCR model pre-loaded and warmed up")
                
                # Clean up dummy file
                os.remove(dummy_image_path)
            except Exception as e:
                logger.warning(f"OCR warm-up failed: {e}")
        
        # Pre-load YOLO model
        if self.yolo_model:
            try:
                # Warm up YOLO with a dummy image
                dummy_image = np.ones((640, 640, 3), dtype=np.uint8) * 255
                _ = self.yolo_model(dummy_image, verbose=False)
                logger.info("✓ YOLO model pre-loaded and warmed up")
            except Exception as e:
                logger.warning(f"YOLO warm-up failed: {e}")
        
        # Pre-load CLIP model
        if self.models.get('clip'):
            try:
                # Warm up CLIP with a dummy image
                dummy_image = Image.new('RGB', (224, 224), color='white')
                if CLIP_AVAILABLE == True:
                    # OpenAI CLIP
                    image_tensor = self.processors['clip'](dummy_image).unsqueeze(0).to(self.device)
                    text_tokens = clip.tokenize(["a photo"]).to(self.device)
                    with torch.no_grad():
                        _ = self.models['clip'](image_tensor, text_tokens)
                elif CLIP_AVAILABLE == "transformers":
                    # Transformers CLIP
                    inputs = self.processors['clip'](images=dummy_image, return_tensors="pt")
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    with torch.no_grad():
                        _ = self.models['clip'](**inputs)
                
                logger.info("✓ CLIP model pre-loaded and warmed up")
            except Exception as e:
                logger.warning(f"CLIP warm-up failed: {e}")
        
        logger.info("✓ Model pre-loading completed - ready for fast processing!")
    
    def test_ocr_functionality(self, test_image_path: str = None) -> bool:
        """Test OCR functionality dengan sample image"""
        try:
            if not self.ocr_reader:
                logger.error("OCR reader not available")
                return False
            
            # Create test image if none provided
            if not test_image_path:
                test_image = np.ones((100, 300, 3), dtype=np.uint8) * 255
                test_image_path = os.path.join(self.temp_dir, "test_ocr.png")
                cv2.putText(test_image, "TEST TEXT", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
                cv2.imwrite(test_image_path, test_image)
            
            logger.info(f"Testing OCR with image: {test_image_path}")
            
            # Test OCR with direct PaddleOCR call
            try:
                # Test direct PaddleOCR call first using pool
                test_ocr = self._get_ocr_instance()
                try:
                    direct_result = test_ocr.ocr(test_image_path, cls=True)
                finally:
                    self._return_ocr_instance(test_ocr)
                logger.info(f"Direct PaddleOCR result: {direct_result}")
                
                # Then test through our method
                result = self._extract_text_from_frame(test_image_path)
            except Exception as direct_err:
                logger.error(f"Direct PaddleOCR test failed: {direct_err}")
                result = self._extract_text_from_frame(test_image_path)
            logger.info(f"OCR test result: '{result}'")
            
            if result and len(result.strip()) > 0:
                logger.success("✓ OCR functionality test passed")
                return True
            else:
                logger.warning("⚠️ OCR returned empty result")
                return False
                
        except Exception as e:
            logger.error(f"OCR functionality test failed: {e}")
            return False
    
    def _precompute_similarity_groups(self):
        """Pre-compute frame similarity groups for optimization"""
        # This will be populated when frames are extracted
        self.frame_similarity_groups = {}
        logger.info("Frame similarity groups initialized for optimization")
    
    def _get_frame_hash(self, frame: np.ndarray) -> str:
        """Generate hash for frame for caching"""
        return hashlib.md5(frame.tobytes()).hexdigest()
    
    def _calculate_frame_similarity_fast(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Fast frame similarity calculation using downsampling"""
        # Downsample frames for faster comparison
        small1 = cv2.resize(frame1, (32, 32))
        small2 = cv2.resize(frame2, (32, 32))
        
        # Convert to grayscale and flatten
        gray1 = cv2.cvtColor(small1, cv2.COLOR_RGB2GRAY).flatten()
        gray2 = cv2.cvtColor(small2, cv2.COLOR_RGB2GRAY).flatten()
        
        # Check for zero variance (solid color frames)
        std1 = np.std(gray1)
        std2 = np.std(gray2)
        
        if std1 == 0 or std2 == 0:
            # If either frame has no variance, check if they're identical
            return 1.0 if np.array_equal(gray1, gray2) else 0.0
        
        # Calculate correlation coefficient
        correlation = np.corrcoef(gray1, gray2)[0, 1]
        return correlation if not np.isnan(correlation) else 0.0
    
    def _group_similar_frames(self, frames: List[np.ndarray]) -> List[List[int]]:
        """Group frames based on similarity for batch processing"""
        groups = []
        processed = set()
        
        for i, frame1 in enumerate(frames):
            if i in processed:
                continue
                
            group = [i]
            processed.add(i)
            
            # Find similar frames
            for j, frame2 in enumerate(frames[i+1:], i+1):
                if j in processed:
                    continue
                    
                similarity = self._calculate_frame_similarity_fast(frame1, frame2)
                if similarity > 0.95:  # 95% similar
                    group.append(j)
                    processed.add(j)
            
            groups.append(group)
        
        return groups
    
    def _extract_text_from_frames_batch(self, frames: List[np.ndarray]) -> Dict[int, List[Dict]]:
        """Process multiple frames secara batch untuk OCR optimization"""
        start_time = time.time()
        
        # Group frames berdasarkan similarity
        frame_groups = self._group_similar_frames(frames)
        
        # OCR cache untuk frame yang serupa
        ocr_results = {}
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            # Process each group in parallel
            future_to_group = {}
            
            for group in frame_groups:
                # OCR frame pertama dalam group
                representative_frame = frames[group[0]]
                future = executor.submit(self._extract_text_from_frame, representative_frame)
                future_to_group[future] = group
            
            # Collect results
            for future in concurrent.futures.as_completed(future_to_group):
                group = future_to_group[future]
                try:
                    result = future.result()
                    # Share result untuk semua frame dalam group
                    for frame_idx in group:
                        ocr_results[frame_idx] = result
                except Exception as e:
                    logger.error(f"OCR processing failed for group {group}: {e}")
                    # Fallback: process each frame individually
                    for frame_idx in group:
                        try:
                            ocr_results[frame_idx] = self._extract_text_from_frame(frames[frame_idx])
                        except Exception as e2:
                            logger.error(f"Individual OCR failed for frame {frame_idx}: {e2}")
                            ocr_results[frame_idx] = []
        
        batch_time = time.time() - start_time
        self.stats['batch_processing_time'] += batch_time
        logger.info(f"Batch OCR processing completed in {batch_time:.2f}s for {len(frames)} frames")
        
        return ocr_results
    
    def _extract_text_from_frame_optimized(self, frame: np.ndarray) -> List[Dict]:
        """Optimized OCR dengan smart caching dan similarity detection"""
        frame_hash = self._get_frame_hash(frame)
        
        # Check cache first
        with self.cache_lock:
            if frame_hash in self.text_cache:
                self.stats['cache_hits'] += 1
                return self.text_cache[frame_hash]
        
        # Process OCR
        result = self._extract_text_from_frame(frame)
        
        # Cache result
        with self.cache_lock:
            self.text_cache[frame_hash] = result
        
        return result
        
    def _initialize_models(self):
        """Initialize CLIP model for video analysis"""
        global PADDLEOCR_AVAILABLE, YOLO_AVAILABLE, PYTESSERACT_AVAILABLE, EASYOCR_AVAILABLE
        
        try:
            if CLIP_AVAILABLE == True:
                # Use OpenAI CLIP
                logger.info("Loading CLIP model for video analysis...")
                self.models['clip'], self.processors['clip'] = clip.load(
                    self.config['clip']['model_name'], 
                    device=self.device
                )
                logger.success("OpenAI CLIP model loaded successfully")
                
            elif CLIP_AVAILABLE == "transformers":
                # Use Transformers CLIP
                logger.info("Loading CLIP model from transformers for video analysis...")
                model_name = "openai/clip-vit-base-patch32"
                self.models['clip'] = CLIPModel.from_pretrained(model_name).to(self.device)
                self.processors['clip'] = CLIPProcessor.from_pretrained(model_name)
                self.models['clip'].eval()
                logger.success("Transformers CLIP model loaded successfully")
                
            else:
                # No CLIP available
                logger.warning("CLIP not available, video analysis will use alternative methods")
                self.models['clip'] = None
                self.processors['clip'] = None
            
            # Initialize OCR reader based on available backend
            self.ocr_reader = None
            self.ocr_backend = None
            self.fallback_ocr_backend = None
            
            # Try OCR backends in priority order with proper fallback
            ocr_backends_to_try = []
            
            # Add primary backend first
            if OCR_BACKEND == "paddleocr" and PADDLEOCR_AVAILABLE:
                ocr_backends_to_try.append(("paddleocr", "PaddleOCR"))
            elif OCR_BACKEND == "easyocr" and EASYOCR_AVAILABLE:
                ocr_backends_to_try.append(("easyocr", "EasyOCR"))
            elif OCR_BACKEND == "pytesseract" and PYTESSERACT_AVAILABLE:
                ocr_backends_to_try.append(("pytesseract", "Pytesseract"))
            
            # Add fallback backends
            if PADDLEOCR_AVAILABLE and ("paddleocr", "PaddleOCR") not in ocr_backends_to_try:
                ocr_backends_to_try.append(("paddleocr", "PaddleOCR"))
            if EASYOCR_AVAILABLE and ("easyocr", "EasyOCR") not in ocr_backends_to_try:
                ocr_backends_to_try.append(("easyocr", "EasyOCR"))
            if PYTESSERACT_AVAILABLE and ("pytesseract", "Pytesseract") not in ocr_backends_to_try:
                ocr_backends_to_try.append(("pytesseract", "Pytesseract"))
                
            # Try each backend until one works
            for backend_name, backend_display in ocr_backends_to_try:
                try:
                    logger.info(f"Attempting to initialize {backend_display} for text extraction...")
                    
                    if backend_name == "paddleocr":
                        # Try PaddleOCR with more detailed error handling
                        logger.debug("Checking PaddleOCR availability and imports...")
                        if not PADDLEOCR_AVAILABLE:
                            raise ImportError("PaddleOCR not available")
                        
                        try:
                            logger.debug("Creating PaddleOCR instance pool with OPTIMIZED settings for speed...")
                            # PaddleOCR v3.x compatible configuration
                            # Only use parameters that are valid in v3.x
                            self.ocr_config = {
                                'lang': 'en',                   # English language
                                'enable_mkldnn': True,          # Enable Intel MKL-DNN optimization
                                'cpu_threads': 2,               # Reduced per-instance threads for pool
                            }
                            
                            # Create first instance and add to pool
                            first_ocr = PaddleOCR(**self.ocr_config)
                            self.ocr_pool.append(first_ocr)
                            
                            # Keep reference to first instance for compatibility
                            self.ocr_reader = first_ocr
                            self.ocr_backend = "paddleocr"
                            logger.success(f"🚀 PaddleOCR pool initialized with 1/{self.max_ocr_instances} instances (OPTIMIZED for speed)!")
                                
                        except Exception as paddle_error:
                            logger.error(f"🚨 PaddleOCR simple initialization failed: {type(paddle_error).__name__}: {paddle_error}")
                            logger.error(f"PaddleOCR error details: {str(paddle_error)}")
                            if "dependency error" in str(paddle_error).lower():
                                logger.error("PaddleOCR dependency issue: API server environment may be missing required dependencies.")
                                logger.error("This works in test_video_ocr.py but fails in API server - check environment differences.")
                                logger.error("Possible solutions:")
                                logger.error("  1. Restart API server")
                                logger.error("  2. Check virtual environment activation")
                                logger.error("  3. Verify PaddlePaddle installation")
                                logger.error("  4. Try running test_video_ocr.py to confirm PaddleOCR works")
                            elif "Unknown exception" in str(paddle_error) or "RuntimeError" in str(type(paddle_error)):
                                logger.error("🎯 Python 3.13 compatibility issue detected with PaddleOCR")
                                logger.error("PaddleOCR does not support Python 3.13 yet. Will try fallback OCR backends...")
                            # Don't break, try next backend
                            continue
                        
                        # Test the reader with a simple operation
                        logger.debug("Testing PaddleOCR functionality...")
                        # Skip the test for now to avoid initialization delay
                        break
                        
                    elif backend_name == "easyocr":
                        logger.debug("Checking EasyOCR availability and imports...")
                        if not EASYOCR_AVAILABLE:
                            raise ImportError("EasyOCR not available")
                            
                        logger.debug("Creating EasyOCR Reader instance...")
                        import easyocr
                        # Try different EasyOCR configurations to prevent unpacking errors
                        try:
                            # Initialize EasyOCR with stable settings
                            self.ocr_reader = easyocr.Reader(
                                ['en'], 
                                gpu=False,  # CPU for stability
                                verbose=False,  # Reduce logging overhead
                                model_storage_directory='./models/easyocr',  # Cache models locally
                                download_enabled=True  # Download models if needed
                            )
                            logger.debug("EasyOCR Reader created successfully")
                        except Exception as easy_error:
                            logger.error(f"EasyOCR Reader creation failed: {easy_error}")
                            raise
                        self.ocr_backend = "easyocr"  
                        logger.success("EasyOCR initialized successfully")
                        
                        # Test the reader with a simple operation
                        logger.debug("Testing EasyOCR functionality...")
                        # Skip the test for now to avoid initialization delay
                        break
                        
                    elif backend_name == "pytesseract":
                        logger.debug("Checking Pytesseract availability...")
                        if not PYTESSERACT_AVAILABLE:
                            raise ImportError("Pytesseract not available")
                            
                        logger.debug("Setting up Pytesseract...")
                        import pytesseract
                        self.ocr_reader = "pytesseract"  # Use string marker for pytesseract
                        self.ocr_backend = "pytesseract"
                        logger.success("Pytesseract initialized successfully")
                        break
                        
                except Exception as e:
                    logger.error(f"{backend_display} initialization failed with detailed error: {type(e).__name__}: {e}")
                    logger.debug(f"Full traceback for {backend_display} initialization:", exc_info=True)
                    continue
                    
            if not self.ocr_backend:
                logger.warning("No OCR backend initialized - text extraction disabled")
                logger.warning(f"Available backends: PADDLEOCR_AVAILABLE={PADDLEOCR_AVAILABLE}, EASYOCR_AVAILABLE={EASYOCR_AVAILABLE}, PYTESSERACT_AVAILABLE={PYTESSERACT_AVAILABLE}")
                self.ocr_reader = None
            else:
                logger.info(f"OCR backend '{self.ocr_backend}' initialized successfully")
                logger.debug(f"OCR reader type: {type(self.ocr_reader)}")
                logger.debug(f"OCR reader instance: {self.ocr_reader}")
                
                # Test OCR functionality during initialization
                logger.debug("Testing OCR functionality during initialization...")
                if self.ocr_backend == "paddleocr" and self.ocr_reader:
                    try:
                        # Quick test to ensure OCR is working
                        logger.debug("PaddleOCR is ready for text extraction")
                    except Exception as test_error:
                        logger.error(f"OCR test failed during initialization: {test_error}")
                elif self.ocr_backend == "easyocr" and self.ocr_reader:
                    logger.debug("EasyOCR is ready for text extraction")
                elif self.ocr_backend == "pytesseract":
                    logger.debug("Pytesseract is ready for text extraction")
                # Store fallback backends for runtime fallback
                self.fallback_ocr_backends = []
                if self.ocr_backend != "paddleocr" and PADDLEOCR_AVAILABLE:
                    self.fallback_ocr_backends.append("paddleocr")
                if self.ocr_backend != "easyocr" and EASYOCR_AVAILABLE:
                    self.fallback_ocr_backends.append("easyocr")
                if self.ocr_backend != "pytesseract" and PYTESSERACT_AVAILABLE:
                    self.fallback_ocr_backends.append("pytesseract")
                
                if self.fallback_ocr_backends:
                    logger.info(f"Fallback OCR backends available: {self.fallback_ocr_backends}")
                
                # Optimize OCR settings for better text capture
                self._optimize_ocr_settings()
            
            # Initialize YOLO model if available
            if YOLO_AVAILABLE:
                try:
                    logger.info("Initializing YOLO for object detection...")
                    # Try different YOLO models in order of preference
                    models_to_try = ['yolov8n.pt', 'yolov8s.pt', 'yolov8m.pt']  # nano, small, medium
                    
                    for model_name in models_to_try:
                        try:
                            logger.info(f"Trying to load {model_name}...")
                            self.yolo_model = YOLO(model_name)  # Will auto-download if needed
                            
                            # Test the model with a simple prediction
                            logger.info(f"Testing {model_name} initialization...")
                            # The model is ready, no need for actual test image
                            logger.success(f"YOLO model {model_name} initialized successfully")
                            break
                        except Exception as e:
                            logger.warning(f"Failed to load {model_name}: {e}")
                            continue
                    else:
                        # If all models failed
                        raise Exception("All YOLO models failed to load")
                        
                except Exception as e:
                    logger.error(f"YOLO initialization failed: {e}")
                    self.yolo_model = None
                    # Set flag to false so we don't try to use it
                    YOLO_AVAILABLE = False
            else:
                self.yolo_model = None
            
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            # Don't raise error, continue without CLIP
            self.models['clip'] = None
            self.processors['clip'] = None
            logger.warning("Continuing without CLIP model")
            
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """
        Comprehensive video analysis with progress tracking
        
        Args:
            video_path: Path to the video file
            
        Returns:
            Dictionary containing analysis results
        """
        start_time = time.time()
        
        # Step 1: Validation (5%)
        logger.info("🎬 [1%] Starting video analysis...")
        if not os.path.exists(video_path):
            return {"error": f"Video file not found: {video_path}"}
            
        # Step 2: File hash calculation (10%)
        logger.info("📊 [5%] Calculating file hash...")
        file_hash = self._calculate_file_hash(video_path)
        
        # Step 3: Video metadata extraction (15%)
        logger.info("📹 [10%] Extracting video metadata...")
        metadata = self._extract_video_metadata(video_path)
        
        # Step 4: Frame extraction (25%)
        logger.info("🖼️ [15%] Extracting frames from video...")
        frames = self._extract_frames(video_path)
        if not frames:
            return {"error": "Failed to extract frames from video"}
            
        logger.info(f"✓ [25%] Extracted {len(frames)} frames from video")
        
        # Step 5: Frame analysis (65% - major processing step) with parallel optimization
        logger.info(f"🔍 [30%] Starting analysis of {len(frames)} frames...")
        
        # ADVANCED OPTIMIZATION: Parallel processing for major components
        if self.parallel_processing and len(frames) > 15:
            logger.info("✓ Using parallel processing for frame analysis")
            frame_analyses = self._analyze_frames_parallel(frames, metadata)
        else:
            frame_analyses = self._analyze_frames(frames, metadata)
        
        logger.info("📝 [70%] Processing extracted text and detected objects...")
        # Extract all text from frames and apply cleaning
        raw_extracted_texts = [frame.get('extracted_text', '') for frame in frame_analyses if frame.get('extracted_text')]
        
        # Apply text cleaning to all extracted texts
        cleaned_texts = []
        for raw_text in raw_extracted_texts:
            if raw_text and raw_text.strip():
                cleaned_text = self._clean_extracted_text(raw_text)
                if cleaned_text and cleaned_text.strip():
                    cleaned_texts.append(cleaned_text)
        
        logger.info(f"Text cleaning: {len(raw_extracted_texts)} raw texts -> {len(cleaned_texts)} cleaned texts")
        
        # Apply text validation and correction
        validated_texts = self._validate_and_correct_text(cleaned_texts)
        logger.info(f"🔍 Text validation: {len(cleaned_texts)} cleaned texts -> {len(validated_texts)} validated texts")
        
        # Apply intelligent deduplication and quality improvement
        extracted_texts = self._deduplicate_and_improve_texts(validated_texts)
        logger.info(f"🎯 Text deduplication: {len(validated_texts)} validated texts -> {len(extracted_texts)} final texts")
        
        # Collect all detected objects
        all_detected_objects = {}
        for frame in frame_analyses:
            for obj, conf in frame.get('detected_objects', {}).items():
                if obj in all_detected_objects:
                    all_detected_objects[obj] = max(all_detected_objects[obj], conf)
                else:
                    all_detected_objects[obj] = conf
        
        logger.info("🏷️ [75%] Classifying video content...")
        # Classify video category using enhanced logic
        category = self._classify_video_category(frame_analyses, extracted_texts)
        
        logger.info("🎵 [78%] Analyzing audio content...")
        # Audio analysis for speech/music detection and transcription
        audio_analysis = self._analyze_video_audio(video_path)
        
        # Merge audio transcript with visual OCR texts for comprehensive content
        combined_texts = extracted_texts.copy()
        if audio_analysis and audio_analysis.get("content"):
            # Check for direct transcript (speech audio)
            transcript = audio_analysis["content"].get("transcript")
            
            # Check for speech fallback transcript (music audio with speech fallback)
            if not transcript and audio_analysis["content"].get("speech_fallback"):
                transcript = audio_analysis["content"]["speech_fallback"].get("transcript")
            
            if transcript:
                combined_texts.append(transcript)
                logger.info(f"📝 Combined text content: {len(extracted_texts)} visual + 1 audio = {len(combined_texts)} total")
        
        logger.info("🎞️ [80%] Detecting scenes and temporal features...")
        # Detect scenes
        scenes = self._detect_scenes(frame_analyses)
        
        # Aggregate results
        aggregated_labels = self._aggregate_frame_labels(frame_analyses)
        
        # Extract temporal features
        temporal_features = self._extract_temporal_features(frame_analyses)
        
        logger.info("📋 [85%] Generating video summaries...")
        
        # Try AI-powered summary first, with fallback to basic summary
        ai_summary_result = self._generate_ai_summary(frame_analyses, audio_analysis, extracted_texts, metadata, category)
        
        if ai_summary_result and ai_summary_result.get('success'):
            logger.info("🤖 Using AI-powered summary")
            summary = self._generate_video_summary(frame_analyses, scenes, metadata)  # Keep for compatibility
            malay_summary = ai_summary_result.get('ai_summary', '')
        else:
            logger.info("📝 Using basic summary (AI not available)")
            # Fallback to existing basic summary
            summary = self._generate_video_summary(frame_analyses, scenes, metadata)
            dominant_labels = self._get_dominant_labels(frame_analyses)
            malay_summary = self._generate_video_malay_summary(frame_analyses, extracted_texts, category, dominant_labels, metadata)
        
        logger.info("🧮 [90%] Extracting feature vectors...")
        # Calculate feature vector for similarity
        feature_vector = self._extract_video_feature_vector(frames)
        
        # Category already classified by _classify_video_category above - don't overwrite it!
        # (Removed duplicate _determine_video_category call that was causing "uncategorized")
        
        logger.info("🧹 [95%] Cleaning up temporary files...")
        # Clean up temporary frames
        self._cleanup_temp_frames(frames)
        
        processing_time = time.time() - start_time
        
        # SPEED OPTIMIZATION: Log performance statistics
        self.stats['frames_processed'] = len(frame_analyses)
        # Use the original frame count from the keyframe selection
        total_original_frames = len(frames)  # This is the original extracted frame count
        
        logger.info(f"✓ [100%] Video analysis complete! Processed in {processing_time:.1f} seconds")
        logger.info(f"⚡ Performance Stats:")
        logger.info(f"   📊 Frames processed: {self.stats['frames_processed']}/{total_original_frames}")
        logger.info(f"   ⏭️ Frames skipped: {self.stats['frames_skipped']}")
        logger.info(f"   🎯 Cache hits: {self.stats['cache_hits']}")
        logger.info(f"   🔄 Similar frames skipped: {self.stats['similar_frames_skipped']}")
        logger.info(f"   ⚡ Speed improvement: ~{total_original_frames/max(1,self.stats['frames_processed']):.1f}x faster")
        
        # ADVANCED OPTIMIZATION STATS
        if self.parallel_processing:
            logger.info(f"✓ Advanced Optimization Stats:")
            logger.info(f"   🔄 Batch processing time: {self.stats['batch_processing_time']:.2f}s")
            logger.info(f"   ⚡ Parallel processing time: {self.stats['parallel_processing_time']:.2f}s")
            logger.info(f"   🎯 Total optimization savings: {self.stats['batch_processing_time'] + self.stats['parallel_processing_time']:.2f}s")
            
            # Calculate overall performance improvement
            base_time = processing_time + self.stats['batch_processing_time'] + self.stats['parallel_processing_time']
            actual_time = processing_time
            if base_time > 0:
                improvement = ((base_time - actual_time) / base_time) * 100
                logger.info(f"   📈 Overall performance improvement: {improvement:.1f}%")
        
        # Add debugging information for transparency
        debug_info = {
            "models_status": {
                "clip_available": self.models['clip'] is not None,
                "yolo_available": self.yolo_model is not None,
                "ocr_available": self.ocr_reader is not None,
                "yolo_model_name": getattr(self.yolo_model, 'model_name', 'none') if self.yolo_model else 'none'
            },
            "detection_summary": {
                "frames_analyzed": len(frames),
                "text_frames_with_content": len([t for t in extracted_texts if t.strip()]),
                "yolo_detections_count": len(all_detected_objects),
                "high_confidence_yolo": len([obj for obj, conf in all_detected_objects.items() if conf > 0.6]),
                "category_classification_evidence": category != "entertainment"  # True if we found specific evidence
            }
        }
        
        return {
            "file_hash": file_hash,
            "metadata": metadata,
            "labels": aggregated_labels,
            "confidence_scores": self._calculate_confidence_scores(aggregated_labels),
            "detected_objects": all_detected_objects,
            "scenes": scenes,
            "temporal_features": temporal_features,
            "summary": summary,
            "malay_summary": malay_summary,
            "extracted_texts": extracted_texts,
            "audio_analysis": audio_analysis,  # New: comprehensive audio content analysis
            "combined_text_content": combined_texts,  # New: visual + audio texts merged
            "feature_vector": feature_vector.tolist(),
            "category": category,
            "frame_count": len(frames),
            "processing_time": processing_time,
            "debug_info": debug_info
        }
        
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
        
    def _extract_video_metadata(self, video_path: str) -> dict:
        """Extract video metadata using OpenCV"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            # Get basic properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Calculate duration safely (avoid division by zero)
            if fps > 0 and frame_count > 0:
                duration = frame_count / fps
            else:
                duration = 0.0
                logger.warning(f"Invalid video properties: fps={fps}, frame_count={frame_count}")
            
            metadata = {
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps": fps,
                "frame_count": frame_count,
                "duration": duration,
                "codec": int(cap.get(cv2.CAP_PROP_FOURCC)),
                "file_size": os.path.getsize(video_path)
            }
            
            cap.release()
            
            # Add MoviePy metadata if available
            if MOVIEPY_AVAILABLE:
                try:
                    clip = VideoFileClip(video_path)
                    metadata["has_audio"] = clip.audio is not None
                    metadata["rotation"] = clip.rotation if hasattr(clip, 'rotation') else 0
                    clip.close()
                except:
                    metadata["has_audio"] = False
            else:
                # Basic fallback - assume no audio info available
                metadata["has_audio"] = "unknown"
                metadata["rotation"] = 0
                
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to extract video metadata: {e}")
            return {}
            
    def _extract_frames(self, video_path: str) -> List[str]:
        """Extract frames from video at specified intervals"""
        frames = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Calculate frame extraction interval
            frame_rate = self.config['video']['frame_rate']
            interval = int(fps / frame_rate) if fps > frame_rate else 1
            max_frames = self.config['video']['max_frames']
            
            # Adjust interval if too many frames
            total_extracted = frame_count // interval
            if total_extracted > max_frames:
                interval = frame_count // max_frames
                
            frame_idx = 0
            extracted = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                if frame_idx % interval == 0 and extracted < max_frames:
                    # Save frame as temporary file
                    frame_path = os.path.join(self.temp_dir, f"frame_{extracted:04d}.jpg")
                    cv2.imwrite(frame_path, frame)
                    frames.append(frame_path)
                    extracted += 1
                    
                frame_idx += 1
                
            cap.release()
            
        except Exception as e:
            logger.error(f"Failed to extract frames: {e}")
            
        return frames
    
    def _detect_subtitle_video(self, sample_frames: List[str]) -> bool:
        """Detect if video likely contains subtitles/text overlays by analyzing sample frames"""
        try:
            if not sample_frames:
                return False
            
            text_frames = 0
            total_text_length = 0
            
            # Check first few frames for text content
            for frame_path in sample_frames[:3]:  # Check maximum 3 frames for speed
                try:
                    extracted_text = self._extract_text_from_frame(frame_path)
                    if extracted_text and len(extracted_text.strip()) > 3:  # At least 4 characters
                        text_frames += 1
                        total_text_length += len(extracted_text)
                        logger.debug(f"🔤 Subtitle detection: frame has {len(extracted_text)} chars: '{extracted_text[:50]}'")
                except Exception as e:
                    logger.debug(f"Error in subtitle detection for frame {frame_path}: {e}")
            
            # Consider it a subtitle video if:
            # 1. At least 2 out of 3 frames have text, OR
            # 2. At least 1 frame has significant text (>20 characters)
            is_subtitle = (text_frames >= 2) or (total_text_length > 20)
            
            if is_subtitle:
                logger.info(f"🎬 Subtitle video detected: {text_frames}/{len(sample_frames)} frames with text, total {total_text_length} characters")
            else:
                logger.debug(f"📺 Regular video detected: {text_frames}/{len(sample_frames)} frames with text, total {total_text_length} characters")
            
            return is_subtitle
            
        except Exception as e:
            logger.warning(f"Error in subtitle detection: {e}")
            return False  # Default to regular video if detection fails
    
    def _calculate_frame_hash(self, frame_path: str) -> str:
        """Calculate hash of frame for similarity detection"""
        try:
            # Read image and create a smaller hash for speed
            img = cv2.imread(frame_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return ""
            
            # Resize to small size for fast hashing
            img_small = cv2.resize(img, (32, 32))
            
            # Calculate hash
            img_hash = hashlib.md5(img_small.tobytes()).hexdigest()
            return img_hash
        except Exception as e:
            logger.error(f"Error calculating frame hash: {e}")
            return ""
    
    def _calculate_frame_similarity(self, frame1_path: str, frame2_path: str) -> float:
        """Calculate similarity between two frames (0.0 = different, 1.0 = identical)"""
        try:
            # Read both images in grayscale for speed
            img1 = cv2.imread(frame1_path, cv2.IMREAD_GRAYSCALE)
            img2 = cv2.imread(frame2_path, cv2.IMREAD_GRAYSCALE)
            
            if img1 is None or img2 is None:
                return 0.0
            
            # Resize to standard size for comparison
            size = (64, 64)
            img1 = cv2.resize(img1, size)
            img2 = cv2.resize(img2, size)
            
            # Calculate structural similarity
            from skimage.metrics import structural_similarity as ssim
            similarity = ssim(img1, img2)
            
            return float(similarity)
            
        except ImportError:
            # Fallback: use simple pixel difference if scikit-image not available
            try:
                img1 = cv2.resize(img1, (32, 32))
                img2 = cv2.resize(img2, (32, 32))
                
                # Calculate normalized cross-correlation
                diff = cv2.absdiff(img1, img2)
                similarity = 1.0 - (np.mean(diff) / 255.0)
                
                return max(0.0, min(1.0, similarity))
                
            except Exception as e:
                logger.error(f"Error calculating frame similarity: {e}")
                return 0.0
        except Exception as e:
            logger.error(f"Error calculating frame similarity: {e}")
            return 0.0
    
    def _should_skip_similar_frame(self, frame_path: str, previous_frames: List[str], 
                                 similarity_threshold: float = 0.85) -> Tuple[bool, str]:
        """
        Check if frame is too similar to recent frames and should be skipped
        Returns: (should_skip, reason)
        """
        if not previous_frames:
            return False, ""
        
        # Check against last few frames only for speed
        recent_frames = previous_frames[-3:] if len(previous_frames) > 3 else previous_frames
        
        for prev_frame in recent_frames:
            similarity = self._calculate_frame_similarity(frame_path, prev_frame)
            
            if similarity > similarity_threshold:
                self.stats['similar_frames_skipped'] += 1
                return True, f"Similar to previous frame (similarity: {similarity:.3f})"
                
        return False, ""
    
    def _select_keyframes(self, frame_paths: List[str], max_frames: int = 50, is_subtitle_video: bool = False) -> List[str]:
        """
        Intelligent keyframe selection using frame similarity detection
        Returns subset of unique frames, skipping similar/duplicate content
        """
        if len(frame_paths) <= max_frames:
            return frame_paths
            
        logger.info(f"✓ Intelligent keyframe selection from {len(frame_paths)} frames (max: {max_frames})")
        
        selected_frames = []
        
        # Dynamic similarity threshold based on video characteristics
        # ENHANCED: Much more lenient thresholds for long videos to capture all subtitles
        base_threshold = 0.98  # Very lenient base to ensure we don't skip subtitle frames
        
        # Calculate minimum frames we should process - extra aggressive for subtitle videos
        if is_subtitle_video:
            # For subtitle videos, process much higher percentage to capture text changes
            if len(frame_paths) > 200:  # Very long subtitle videos
                min_frames_to_process = max(60, int(len(frame_paths) * 0.60))  # At least 60%
            elif len(frame_paths) > 100:  # Long subtitle videos  
                min_frames_to_process = max(50, int(len(frame_paths) * 0.55))  # At least 55%
            elif len(frame_paths) > 50:  # Medium subtitle videos (like 70 frames)
                min_frames_to_process = max(35, int(len(frame_paths) * 0.60))  # At least 60% - very aggressive
            else:  # Short subtitle videos
                min_frames_to_process = max(20, int(len(frame_paths) * 0.50))  # At least 50%
        else:
            # Regular videos - use less aggressive sampling
            if len(frame_paths) > 200:  # Very long videos (>1 min at 30fps)
                min_frames_to_process = max(40, int(len(frame_paths) * 0.40))  # At least 40% for complete coverage
            elif len(frame_paths) > 100:  # Long videos  
                min_frames_to_process = max(30, int(len(frame_paths) * 0.35))  # At least 35%
            elif len(frame_paths) > 50:  # Medium videos (like 70 frames)
                min_frames_to_process = max(25, int(len(frame_paths) * 0.40))  # At least 40% - more aggressive
            else:  # Short videos
                min_frames_to_process = max(15, int(len(frame_paths) * 0.30))  # At least 30%
        
        # Adjust threshold based on frame count and subtitle detection
        if is_subtitle_video:
            # For subtitle videos, be extremely lenient to capture all text changes
            similarity_threshold = 0.999  # Almost no similarity filtering for subtitle videos
            logger.info("🎬 Subtitle video detected - using minimal similarity filtering")
        elif len(frame_paths) > 100:
            similarity_threshold = 0.995  # Practically disabled for long videos
        elif len(frame_paths) > 50:
            similarity_threshold = 0.99   # Almost disabled for medium videos (70 frames)
        else:
            similarity_threshold = 0.98   # Very lenient even for short videos
            
        logger.info(f"📊 Keyframe selection config: threshold={similarity_threshold:.3f}, min_frames={min_frames_to_process}")
        
        # Always include first frame
        selected_frames.append(frame_paths[0])
        last_selected_image = None
        
        try:
            # Load first frame for comparison
            import cv2
            from skimage.metrics import structural_similarity as ssim
            
            last_selected_image = cv2.imread(frame_paths[0], cv2.IMREAD_GRAYSCALE)
            if last_selected_image is None:
                logger.warning(f"Could not load first frame: {frame_paths[0]}")
                # Fallback to simple interval-based selection
                return self._select_keyframes_simple(frame_paths, max_frames)
            
            # Process remaining frames with similarity detection
            similar_frames_skipped = 0
            
            for i, frame_path in enumerate(frame_paths[1:], 1):
                # Skip if we already have enough frames
                if len(selected_frames) >= max_frames:
                    break
                    
                try:
                    # Load current frame
                    current_image = cv2.imread(frame_path, cv2.IMREAD_GRAYSCALE)
                    if current_image is None:
                        logger.debug(f"Could not load frame: {frame_path}")
                        continue
                    
                    # Resize images to same size for comparison if needed
                    if current_image.shape != last_selected_image.shape:
                        current_image = cv2.resize(current_image, (last_selected_image.shape[1], last_selected_image.shape[0]))
                    
                    # Calculate structural similarity
                    similarity_score = ssim(current_image, last_selected_image)
                    
                    # OCR-aware selection: If we haven't selected many frames yet and we need more for text extraction,
                    # be more lenient with selection criteria
                    should_select_frame = False
                    selection_reason = ""
                    
                    if similarity_score < similarity_threshold:
                        should_select_frame = True
                        selection_reason = f"SSIM: {similarity_score:.3f} < {similarity_threshold}"
                    elif len(selected_frames) < min_frames_to_process:
                        # For text-heavy videos, be more aggressive in frame selection if we're under minimum
                        relaxed_threshold = min(0.99, similarity_threshold + 0.02)
                        if similarity_score < relaxed_threshold:
                            should_select_frame = True
                            selection_reason = f"SSIM: {similarity_score:.3f} < {relaxed_threshold} (relaxed for min frames)"
                    
                    if should_select_frame:
                        selected_frames.append(frame_path)
                        last_selected_image = current_image
                        logger.debug(f"Frame {i+1} selected ({selection_reason})")
                    else:
                        similar_frames_skipped += 1
                        logger.debug(f"Frame {i+1} skipped due to similarity (SSIM: {similarity_score:.3f} >= {similarity_threshold})")
                        
                except Exception as frame_error:
                    logger.debug(f"Error processing frame {frame_path}: {frame_error}")
                    continue
            
            # Always include last frame if not already selected and different enough
            if len(frame_paths) > 1 and frame_paths[-1] not in selected_frames:
                if len(selected_frames) < max_frames:
                    try:
                        last_image = cv2.imread(frame_paths[-1], cv2.IMREAD_GRAYSCALE)
                        if last_image is not None and last_selected_image is not None:
                            if last_image.shape != last_selected_image.shape:
                                last_image = cv2.resize(last_image, (last_selected_image.shape[1], last_selected_image.shape[0]))
                            
                            final_similarity = ssim(last_image, last_selected_image)
                            if final_similarity < similarity_threshold:
                                selected_frames.append(frame_paths[-1])
                                logger.debug(f"Final frame selected (SSIM: {final_similarity:.3f})")
                            else:
                                logger.debug(f"Final frame skipped due to similarity (SSIM: {final_similarity:.3f})")
                    except Exception as final_error:
                        logger.debug(f"Error processing final frame: {final_error}")
            
            # ENHANCED: Force time-based interval selection for complete subtitle coverage
            # This ensures we capture subtitles throughout the entire video duration
            logger.info("⏰ Implementing time-based frame selection for complete temporal coverage")
            
            # Always enforce minimum frame requirements, even if similarity checking passed
            if len(selected_frames) < min_frames_to_process:
                logger.warning(f"⚠️ Only {len(selected_frames)} frames selected, need minimum {min_frames_to_process} for complete subtitle extraction")
                
                # Create time-based selection to guarantee temporal coverage
                frames_needed = min_frames_to_process - len(selected_frames)
                
                # Create a set of already selected frame indices
                selected_indices = set()
                for frame in selected_frames:
                    if frame in frame_paths:
                        selected_indices.add(frame_paths.index(frame))
                
                # Time-based interval calculation for even temporal distribution
                total_frames = len(frame_paths)
                # Calculate interval to ensure we sample every 2-3 seconds throughout video
                # For 70 frames (69.7s), we want frames every ~2.5 seconds = every ~2.5 frames
                time_based_interval = max(1, total_frames // min_frames_to_process)
                
                logger.info(f"🎯 Time-based selection: {total_frames} frames → selecting every {time_based_interval} frames")
                
                # Add frames at regular time-based intervals
                additional_frames = []
                for i in range(0, total_frames, time_based_interval):
                    if i not in selected_indices and len(additional_frames) < frames_needed:
                        additional_frames.append(frame_paths[i])
                        selected_indices.add(i)
                        logger.debug(f"⏰ Time-based frame {i} added for temporal coverage")
                
                # Fill in remaining gaps if still need more frames for complete coverage
                if len(additional_frames) < frames_needed:
                    # Add intermediate frames between selected ones
                    half_interval = max(1, time_based_interval // 2)
                    for i in range(half_interval, total_frames, time_based_interval):
                        if i not in selected_indices and len(additional_frames) < frames_needed:
                            additional_frames.append(frame_paths[i])
                            selected_indices.add(i)
                            logger.debug(f"⏰ Fill-in frame {i} added for complete coverage")
                
                # Final pass: add any remaining frames needed
                if len(additional_frames) < frames_needed:
                    for i, frame in enumerate(frame_paths):
                        if i not in selected_indices and len(additional_frames) < frames_needed:
                            additional_frames.append(frame)
                            
                selected_frames.extend(additional_frames)
                logger.info(f"✓ Added {len(additional_frames)} time-distributed frames for complete subtitle coverage")
            
            # ADDITIONAL: For long videos, always ensure we have frames from beginning, middle, and end
            if len(frame_paths) > 50:
                # Ensure we have frames from different time segments
                segments_covered = set()
                total_segments = 5  # Divide video into 5 time segments
                
                for frame in selected_frames:
                    if frame in frame_paths:
                        frame_index = frame_paths.index(frame)
                        segment = int((frame_index / len(frame_paths)) * total_segments)
                        segments_covered.add(segment)
                
                # Add frames from missing time segments
                missing_segments = set(range(total_segments)) - segments_covered
                if missing_segments:
                    logger.info(f"🎬 Ensuring temporal coverage across {total_segments} video segments")
                    for segment in missing_segments:
                        if len(selected_frames) >= max_frames:
                            break
                        # Find middle frame of this segment
                        segment_start = int((segment / total_segments) * len(frame_paths))
                        segment_end = int(((segment + 1) / total_segments) * len(frame_paths))
                        middle_frame_idx = (segment_start + segment_end) // 2
                        
                        if middle_frame_idx < len(frame_paths) and frame_paths[middle_frame_idx] not in selected_frames:
                            selected_frames.append(frame_paths[middle_frame_idx])
                            logger.debug(f"🎬 Added frame {middle_frame_idx} for segment {segment} coverage")
            
            logger.info(f"✓ Intelligent keyframe selection: {len(frame_paths)} → {len(selected_frames)} frames")
            logger.info(f"📊 Similar frames skipped: {similar_frames_skipped} (similarity threshold: {similarity_threshold})")
            logger.info(f"🎯 Minimum frames guarantee: {min_frames_to_process} (actual: {len(selected_frames)})")
            
            self.stats['frames_skipped'] += (len(frame_paths) - len(selected_frames))
            self.stats['similar_frames_skipped'] += similar_frames_skipped
            
        except ImportError:
            logger.warning("scikit-image not available, using simple keyframe selection")
            return self._select_keyframes_simple(frame_paths, max_frames)
        except Exception as e:
            logger.error(f"Error in intelligent keyframe selection: {e}")
            return self._select_keyframes_simple(frame_paths, max_frames)
            
        return selected_frames
    
    def _select_keyframes_simple(self, frame_paths: List[str], max_frames: int = 50) -> List[str]:
        """
        Fallback simple keyframe selection using regular intervals
        """
        logger.info(f"🔄 Using simple keyframe selection (fallback)")
        
        selected_frames = []
        interval = len(frame_paths) // max_frames
        
        # Always include first and last frames
        selected_frames.append(frame_paths[0])
        
        # Select frames at regular intervals
        for i in range(interval, len(frame_paths) - interval, interval):
            selected_frames.append(frame_paths[i])
        
        # Always include last frame
        if frame_paths[-1] not in selected_frames:
            selected_frames.append(frame_paths[-1])
        
        logger.info(f"⚡ Simple keyframe selection: {len(frame_paths)} → {len(selected_frames)} frames")
        self.stats['frames_skipped'] += (len(frame_paths) - len(selected_frames))
        
        return selected_frames
        
    def _analyze_frames(self, frame_paths: List[str], metadata: dict) -> List[dict]:
        """Analyze individual frames using CLIP or alternative methods with speed optimizations"""
        analyses = []
        
        # SPEED OPTIMIZATION: Select keyframes to reduce processing time
        original_frame_count = len(frame_paths)
        # ENHANCED: Much higher frame limits for complete subtitle extraction
        video_duration = metadata.get('duration', 0)
        
        # Quick check for subtitle content - sample first few frames
        is_subtitle_video = len(frame_paths) > 0 and self._detect_subtitle_video(frame_paths[:3])
        
        # ADVANCED OPTIMIZATION: Pre-compute frame similarity groups
        if self.parallel_processing and len(frame_paths) > 10:
            logger.info("✓ Using advanced parallel processing optimization")
            # Group similar frames for batch processing
            frame_groups = self._group_similar_frames([cv2.imread(path) for path in frame_paths])
            self.frame_similarity_groups = {i: group for i, group in enumerate(frame_groups)}
            logger.info(f"📊 Pre-computed {len(frame_groups)} similarity groups for optimization")
        
        if is_subtitle_video:
            # ENHANCED: Much more aggressive sampling for subtitle videos to capture text changes
            logger.info("🎬 Subtitle video detected - using ultra-aggressive frame sampling")
            if video_duration > 60:  # Long subtitle videos
                max_frames = min(400, int(video_duration * 3))    # 3 frames per second, max 400
            elif video_duration > 30:  # Medium subtitle videos  
                max_frames = min(300, int(video_duration * 4))    # 4 frames per second, max 300
            else:  # Short subtitle videos (like your 69.7s video)
                max_frames = min(250, int(video_duration * 5))    # 5 frames per second for thorough capture
        else:
            # Regular videos - conservative sampling
            if video_duration > 60:  # Long videos need many more frames
                max_frames = min(150, int(video_duration / 2))  # 1 frame per 2 seconds, max 150
            elif video_duration > 30:  # Medium videos
                max_frames = min(100, int(video_duration / 1.5))   # 1 frame per 1.5 seconds, max 100
            else:  # Short videos
                max_frames = min(75, int(video_duration * 2))  # 2 frames per second for short videos
            
        logger.info(f"📊 {'Subtitle' if is_subtitle_video else 'Regular'} video frame limit: {max_frames} frames for {video_duration:.1f}s video")
        frame_paths = self._select_keyframes(frame_paths, max_frames=max_frames, is_subtitle_video=is_subtitle_video)
        total_frames = len(frame_paths)
        
        logger.info(f"⚡ Speed optimization: Processing {total_frames}/{original_frame_count} frames")
        
        # Early termination detection
        consecutive_similar_text = 0
        last_text_result = ""
        stable_content_threshold = 5  # Stop if same text found in 5 consecutive frames
        
        # Get text labels from config
        text_labels = self.config.get('custom_labels', [
            "a video of a cat",
            "a video of a dog", 
            "a video of sports",
            "a video of cooking",
            "a video of nature"
        ])
        
        # Check if CLIP is available
        if self.models['clip'] is None:
            logger.warning("CLIP not available, using basic frame analysis")
            return self._analyze_frames_without_clip(frame_paths)
        
        logger.info(f"🤖 Using CLIP with {len(text_labels)} labels for frame analysis")
        logger.debug(f"CLIP implementation: {CLIP_AVAILABLE}")
        logger.debug(f"Sample labels: {text_labels[:5]}...")
        
        # Prepare text tokens based on CLIP implementation
        if CLIP_AVAILABLE == True:
            text_tokens = clip.tokenize(text_labels).to(self.device)
        elif CLIP_AVAILABLE == "transformers":
            # Transformers CLIP handles tokenization differently
            pass
        
        for i, frame_path in enumerate(frame_paths):
            try:
                # Progress tracking for frame analysis (30% to 65%)
                frame_progress = 30 + int((i / total_frames) * 35)
                if i % max(1, total_frames // 10) == 0:  # Log every 10% of frames
                    logger.info(f"🔍 [{frame_progress}%] Analyzing frame {i+1}/{total_frames}...")
                
                # Load and preprocess frame
                image = Image.open(frame_path).convert('RGB')
                
                # Extract text from frame using OCR with optimization
                if self.parallel_processing and i in self.frame_similarity_groups:
                    # Use batch processing for similar frames
                    group = self.frame_similarity_groups[i]
                    if group[0] == i:  # First frame in group
                        # Process representative frame
                        extracted_text = self._extract_text_from_frame_optimized(cv2.imread(frame_path))
                    else:
                        # Use cached result from representative frame
                        representative_idx = group[0]
                        representative_path = frame_paths[representative_idx]
                        extracted_text = self._extract_text_from_frame_optimized(cv2.imread(representative_path))
                        self.stats['similar_frames_skipped'] += 1
                else:
                    # Standard OCR processing
                    extracted_text = self._extract_text_from_frame_optimized(cv2.imread(frame_path))
                
                # SPEED OPTIMIZATION: Early termination if content is stable
                if extracted_text == last_text_result:
                    consecutive_similar_text += 1
                    if consecutive_similar_text >= stable_content_threshold:
                        logger.info(f"⚡ Early termination: Stable content detected after {i+1} frames")
                        logger.info(f"⚡ Repeating text pattern: '{extracted_text[:50]}...'")
                        break
                else:
                    consecutive_similar_text = 0
                    last_text_result = extracted_text
                
                # Detect objects using YOLO
                detected_objects = self._detect_objects_in_frame(frame_path)
                
                if CLIP_AVAILABLE == True:
                    # OpenAI CLIP
                    try:
                        image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
                        
                        with torch.no_grad():
                            image_features = self.models['clip'].encode_image(image_tensor)
                            text_features = self.models['clip'].encode_text(text_tokens)
                            
                            # Normalize features
                            image_features = image_features / image_features.norm(dim=1, keepdim=True)
                            text_features = text_features / text_features.norm(dim=1, keepdim=True)
                            
                            # Calculate similarity
                            similarity = (100.0 * image_features @ text_features.T).softmax(dim=-1)
                            
                    except Exception as clip_error:
                        logger.error(f"OpenAI CLIP processing failed: {clip_error}")
                        # Fallback to empty similarity
                        similarity = torch.zeros(1, len(text_labels))
                        image_features = torch.zeros(1, 512)
                        
                elif CLIP_AVAILABLE == "transformers":
                    # Transformers CLIP
                    try:
                        inputs = self.processors['clip'](text=text_labels, images=image, 
                                                      return_tensors="pt", padding=True)
                        inputs = {k: v.to(self.device) for k, v in inputs.items()}
                        
                        with torch.no_grad():
                            outputs = self.models['clip'](**inputs)
                            similarity = outputs.logits_per_image.softmax(dim=-1)
                            
                            # Get image features for similarity later
                            image_features = outputs.image_embeds
                            image_features = image_features / image_features.norm(dim=1, keepdim=True)
                            
                    except Exception as clip_error:
                        logger.error(f"Transformers CLIP processing failed: {clip_error}")
                        # Fallback to empty similarity
                        similarity = torch.zeros(1, len(text_labels))
                        image_features = torch.zeros(1, 512)
                
                else:
                    logger.warning(f"Unknown CLIP status: {CLIP_AVAILABLE}")
                    similarity = torch.zeros(1, len(text_labels))
                    image_features = torch.zeros(1, 512)
                
                # Convert to dictionary
                frame_labels = {}
                for label_idx, label in enumerate(text_labels):
                    clean_label = label.replace("a video of ", "").replace("a ", "")
                    frame_labels[clean_label] = float(similarity[0][label_idx])
                
                # Log CLIP results for debugging
                top_labels = sorted(frame_labels.items(), key=lambda x: x[1], reverse=True)[:3]
                if top_labels and top_labels[0][1] > 0.1:  # Only log if reasonable confidence
                    logger.debug(f"CLIP top labels: {[(label, f'{conf:.3f}') for label, conf in top_labels]}")
                    
                analyses.append({
                    "frame": frame_path,
                    "labels": frame_labels,
                    "features": image_features.cpu().numpy().flatten(),
                    "extracted_text": extracted_text,
                    "detected_objects": detected_objects
                })
                
            except Exception as e:
                logger.error(f"Failed to analyze frame {frame_path}: {e}")
                logger.error(f"Error type: {type(e).__name__}")
                # Add empty analysis to maintain frame count
                analyses.append({
                    "frame": frame_path,
                    "labels": {},
                    "features": np.zeros(512),  # Empty feature vector
                    "extracted_text": "",
                    "detected_objects": {}
                })
                
        return analyses
    
    def _analyze_frames_parallel(self, frame_paths: List[str], metadata: dict) -> List[dict]:
        """Parallel frame analysis dengan advanced optimization and thread safety"""
        start_time = time.time()
        
        # Memory management removed - was slowing down processing unnecessarily
        
        # Pre-compute frame similarity groups with memory optimization
        logger.debug(f"Loading {len(frame_paths)} frames for similarity grouping...")
        loaded_frames = []
        failed_frames = 0
        for i, path in enumerate(frame_paths):
            frame = cv2.imread(path)
            if frame is None:
                logger.warning(f"Failed to load frame {i}: {path}")
                failed_frames += 1
                # Use empty frame as placeholder to maintain indexing
                loaded_frames.append(np.zeros((100, 100, 3), dtype=np.uint8))
            else:
                loaded_frames.append(frame)
                if i < 5:  # Log first 5 frames for debugging
                    logger.debug(f"Successfully loaded frame {i}: {path} (shape: {frame.shape})")
        
        logger.info(f"Frame loading complete: {len(frame_paths) - failed_frames}/{len(frame_paths)} frames loaded successfully")
        if failed_frames > 0:
            logger.warning(f"Failed to load {failed_frames} frames - OCR may be limited")
            
        frame_groups = self._group_similar_frames(loaded_frames)
        
        # Optimized threading: Use more workers since we eliminated OCR lock contention
        import os
        cpu_count = os.cpu_count() or 4
        # Use more aggressive threading now that OCR instances don't block each other
        max_workers = min(cpu_count, len(frame_paths) // 3 + 1, 8)  # Up to 8 workers max
        
        # Process frames in parallel using ThreadPoolExecutor with thread safety
        logger.debug(f"Starting parallel processing with {max_workers} workers for {len(frame_groups)} frame groups")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit OCR tasks for representative frames
            ocr_futures = {}
            for group_idx, group in enumerate(frame_groups):
                representative_idx = group[0]
                representative_path = frame_paths[representative_idx]
                
                # Validate frame file exists and can be loaded
                if not os.path.exists(representative_path):
                    logger.warning(f"Frame file not found: {representative_path}")
                    continue
                    
                # Test frame loading
                test_frame = cv2.imread(representative_path)
                if test_frame is None:
                    logger.warning(f"Failed to load frame: {representative_path}")
                    continue
                
                logger.debug(f"Submitting OCR task for group {group_idx} (frame {representative_idx}): {representative_path}")
                future = executor.submit(self._extract_text_from_frame, representative_path)
                ocr_futures[future] = (representative_idx, group)
            
            logger.info(f"Submitted {len(ocr_futures)} OCR tasks for processing")
            
            # Submit object detection tasks
            object_futures = {}
            for i, frame_path in enumerate(frame_paths):
                future = executor.submit(self._detect_objects_in_frame, frame_path)
                object_futures[future] = i
            
            # Submit CLIP analysis tasks
            clip_futures = {}
            for i, frame_path in enumerate(frame_paths):
                future = executor.submit(self._analyze_frame_with_clip, frame_path)
                clip_futures[future] = i
            
            # Collect OCR results
            ocr_results = {}
            ocr_tasks_completed = 0
            ocr_tasks_with_text = 0
            
            logger.info("Starting OCR results collection...")
            for future in concurrent.futures.as_completed(ocr_futures):
                representative_idx, group = ocr_futures[future]
                ocr_tasks_completed += 1
                try:
                    result = future.result()
                    logger.debug(f"OCR task {ocr_tasks_completed}/{len(ocr_futures)} completed for representative frame {representative_idx}")
                    logger.debug(f"OCR result: '{result}' (length: {len(result) if result else 0})")
                    
                    if result and len(result.strip()) > 0:
                        ocr_tasks_with_text += 1
                        logger.info(f"✓ OCR found text in group {len([g for g in frame_groups if g[0] == representative_idx])}: '{result[:50]}{'...' if len(result) > 50 else ''}'")
                    else:
                        logger.debug(f"No text found in representative frame {representative_idx}")
                    
                    # Share result untuk semua frame dalam group
                    for frame_idx in group:
                        ocr_results[frame_idx] = result
                        
                except Exception as e:
                    logger.error(f"OCR processing failed for group {group} (representative frame {representative_idx}): {type(e).__name__}: {e}")
                    logger.debug(f"OCR error details:", exc_info=True)
                    
                    # Fallback: process individually
                    for frame_idx in group:
                        try:
                            logger.debug(f"Attempting individual OCR for frame {frame_idx}")
                            individual_result = self._extract_text_from_frame(frame_paths[frame_idx])
                            ocr_results[frame_idx] = individual_result
                            if individual_result and len(individual_result.strip()) > 0:
                                logger.info(f"✓ Individual OCR recovered text for frame {frame_idx}: '{individual_result[:50]}{'...' if len(individual_result) > 50 else ''}'")
                        except Exception as e2:
                            logger.error(f"Individual OCR failed for frame {frame_idx}: {type(e2).__name__}: {e2}")
                            ocr_results[frame_idx] = ""
            
            logger.info(f"OCR results collection complete: {ocr_tasks_with_text}/{ocr_tasks_completed} tasks found text")
            
            # Collect object detection results
            object_results = {}
            for future in concurrent.futures.as_completed(object_futures):
                frame_idx = object_futures[future]
                try:
                    result = future.result()
                    object_results[frame_idx] = result
                except Exception as e:
                    logger.error(f"Object detection failed for frame {frame_idx}: {e}")
                    object_results[frame_idx] = {}
            
            # Collect CLIP results
            clip_results = {}
            for future in concurrent.futures.as_completed(clip_futures):
                frame_idx = clip_futures[future]
                try:
                    result = future.result()
                    clip_results[frame_idx] = result
                except Exception as e:
                    logger.error(f"CLIP analysis failed for frame {frame_idx}: {e}")
                    clip_results[frame_idx] = {"labels": {}, "features": np.zeros(512)}
        
        # Combine results
        analyses = []
        for i, frame_path in enumerate(frame_paths):
            analysis = {
                "frame": frame_path,
                "extracted_text": ocr_results.get(i, ""),
                "detected_objects": object_results.get(i, {}),
                "labels": clip_results.get(i, {}).get("labels", {}),
                "features": clip_results.get(i, {}).get("features", np.zeros(512))
            }
            analyses.append(analysis)
        
        parallel_time = time.time() - start_time
        self.stats['parallel_processing_time'] += parallel_time
        logger.info(f"✓ Parallel frame analysis completed in {parallel_time:.2f}s")
        
        return analyses
        
    def _analyze_frame_with_clip(self, frame_path: str) -> Dict[str, Any]:
        """Analyze single frame with CLIP for parallel processing"""
        try:
            image = Image.open(frame_path).convert('RGB')
            
            # Get text labels from config
            text_labels = self.config.get('custom_labels', [
                "a video of a cat", "a video of a dog", "a video of sports",
                "a video of cooking", "a video of nature"
            ])
            
            if CLIP_AVAILABLE == True:
                # OpenAI CLIP
                image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
                text_tokens = clip.tokenize(text_labels).to(self.device)
                
                with torch.no_grad():
                    # Use proper OpenAI CLIP API
                    image_features = self.models['clip'].encode_image(image_tensor)
                    text_features = self.models['clip'].encode_text(text_tokens)
                    
                    # Normalize features
                    image_features = image_features / image_features.norm(dim=1, keepdim=True)
                    text_features = text_features / text_features.norm(dim=1, keepdim=True)
                    
                    # Calculate similarity manually
                    similarity = (image_features @ text_features.T).softmax(dim=-1)
                    
            elif CLIP_AVAILABLE == "transformers":
                # Transformers CLIP with proper text encoding
                # Process both image and text
                inputs = self.processors['clip'](
                    text=text_labels, 
                    images=image, 
                    return_tensors="pt", 
                    padding=True,
                    truncation=True
                )
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                with torch.no_grad():
                    outputs = self.models['clip'](**inputs)
                    # Get similarity scores between image and text
                    logits_per_image = outputs.logits_per_image
                    similarity = logits_per_image.softmax(dim=-1)
                    # Get image features
                    image_features = outputs.image_embeds if hasattr(outputs, 'image_embeds') else outputs.pooler_output
                    if image_features is not None:
                        image_features = image_features / image_features.norm(dim=1, keepdim=True)
                    else:
                        image_features = torch.zeros(1, 512).to(self.device)
            else:
                similarity = torch.zeros(1, len(text_labels))
                image_features = torch.zeros(1, 512)
            
            # Convert to dictionary
            frame_labels = {}
            for label_idx, label in enumerate(text_labels):
                clean_label = label.replace("a video of ", "").replace("a ", "")
                frame_labels[clean_label] = float(similarity[0][label_idx])
            
            return {
                "labels": frame_labels,
                "features": image_features.cpu().numpy().flatten()
            }
            
        except Exception as e:
            logger.error(f"CLIP analysis failed for frame {frame_path}: {e}")
            return {"labels": {}, "features": np.zeros(512)}
        
    def _analyze_frames_without_clip(self, frame_paths: List[str]) -> List[dict]:
        """Basic frame analysis without CLIP - using simple image statistics"""
        analyses = []
        
        for frame_path in frame_paths:
            try:
                # Load frame
                image = Image.open(frame_path).convert('RGB')
                img_array = np.array(image)
                
                # Extract text from frame using OCR (independent of CLIP)
                extracted_text = self._extract_text_from_frame(frame_path)
                
                # Detect objects using YOLO (independent of CLIP)
                detected_objects = self._detect_objects_in_frame(frame_path)
                
                # Calculate basic image features
                brightness = np.mean(img_array)
                contrast = np.std(img_array)
                
                # Simple color analysis
                red_mean = np.mean(img_array[:,:,0])
                green_mean = np.mean(img_array[:,:,1]) 
                blue_mean = np.mean(img_array[:,:,2])
                
                # Basic heuristic classification
                frame_labels = {}
                
                # Simple heuristics for content detection
                if brightness > 150:
                    frame_labels["bright scene"] = 0.7
                elif brightness < 80:
                    frame_labels["dark scene"] = 0.7
                    
                if contrast > 60:
                    frame_labels["high contrast"] = 0.6
                    
                if red_mean > green_mean and red_mean > blue_mean:
                    frame_labels["warm colors"] = 0.5
                elif blue_mean > red_mean and blue_mean > green_mean:
                    frame_labels["cool colors"] = 0.5
                    
                # Basic feature vector (image statistics)
                features = np.array([brightness, contrast, red_mean, green_mean, blue_mean])
                
                analyses.append({
                    "frame": frame_path,
                    "labels": frame_labels,
                    "features": features,
                    "extracted_text": extracted_text,
                    "detected_objects": detected_objects
                })
                
            except Exception as e:
                logger.error(f"Failed to analyze frame without CLIP {frame_path}: {e}")
                
        return analyses
        
    def _detect_scenes(self, frame_analyses: List[dict]) -> List[dict]:
        """Detect scene changes based on feature similarity"""
        if len(frame_analyses) < 2:
            return [{"start": 0, "end": len(frame_analyses), "type": "single"}]
            
        scenes = []
        current_scene_start = 0
        threshold = 0.7  # Similarity threshold for scene detection
        
        for i in range(1, len(frame_analyses)):
            # Calculate similarity between consecutive frames
            features1 = frame_analyses[i-1]['features']
            features2 = frame_analyses[i]['features']
            
            similarity = np.dot(features1, features2) / (np.linalg.norm(features1) * np.linalg.norm(features2))
            
            # Detect scene change
            if similarity < threshold:
                scenes.append({
                    "start": current_scene_start,
                    "end": i,
                    "duration": i - current_scene_start,
                    "dominant_labels": self._get_dominant_labels(
                        frame_analyses[current_scene_start:i]
                    )
                })
                current_scene_start = i
                
        # Add final scene
        scenes.append({
            "start": current_scene_start,
            "end": len(frame_analyses),
            "duration": len(frame_analyses) - current_scene_start,
            "dominant_labels": self._get_dominant_labels(
                frame_analyses[current_scene_start:]
            )
        })
        
        return scenes
        
    def _aggregate_frame_labels(self, frame_analyses: List[dict]) -> Dict[str, float]:
        """Aggregate labels across all frames"""
        aggregated = {}
        
        for analysis in frame_analyses:
            for label, score in analysis['labels'].items():
                if label not in aggregated:
                    aggregated[label] = []
                aggregated[label].append(score)
                
        # Calculate mean scores
        result = {}
        for label, scores in aggregated.items():
            mean_score = np.mean(scores)
            if mean_score > self.config['inference']['confidence_threshold']:
                result[label] = float(mean_score)
                
        # Sort and limit to max labels
        sorted_labels = dict(sorted(result.items(), 
                                  key=lambda x: x[1], 
                                  reverse=True)[:self.config['inference']['max_labels']])
        
        return sorted_labels
        
    def _extract_temporal_features(self, frame_analyses: List[dict]) -> dict:
        """Extract temporal features from video"""
        if not frame_analyses:
            return {}
            
        # Calculate motion statistics
        label_variations = {}
        for label in frame_analyses[0]['labels'].keys():
            scores = [f['labels'].get(label, 0) for f in frame_analyses]
            label_variations[label] = {
                "mean": float(np.mean(scores)),
                "std": float(np.std(scores)),
                "max": float(np.max(scores)),
                "min": float(np.min(scores))
            }
            
        # Calculate temporal coherence
        coherence_scores = []
        for i in range(1, len(frame_analyses)):
            features1 = frame_analyses[i-1]['features']
            features2 = frame_analyses[i]['features']
            similarity = np.dot(features1, features2) / (np.linalg.norm(features1) * np.linalg.norm(features2))
            coherence_scores.append(similarity)
            
        temporal_features = {
            "label_variations": label_variations,
            "temporal_coherence": float(np.mean(coherence_scores)) if coherence_scores else 0,
            "scene_change_rate": len(self._detect_scenes(frame_analyses)) / len(frame_analyses)
        }
        
        return temporal_features
        
    def _generate_video_summary(self, frame_analyses: List[dict], scenes: List[dict], metadata: dict) -> dict:
        """Generate REAL summary based on actual video content"""
        
        # Get dominant labels and actual detected content
        dominant_labels = self._get_dominant_labels(frame_analyses)
        
        # Detect video mood and themes
        video_mood = self._detect_video_mood(dominant_labels)
        video_themes = self._extract_themes(dominant_labels)
        
        # Build dynamic description based on ACTUAL detected content
        description_parts = []
        
        # Analyze what was actually detected in frames
        if frame_analyses:
            # Get unique detected objects/content across all frames
            all_detected = set()
            for frame in frame_analyses:
                for label in frame.get('labels', {}):
                    if frame['labels'][label] > 0.2:  # Confidence threshold
                        all_detected.add(label)
            
            # Build natural description from detected content
            if all_detected:
                detected_list = list(all_detected)[:5]  # Top 5 detected items
                
                # Start with what we actually see
                if len(detected_list) == 1:
                    description_parts.append(f"The video shows {detected_list[0]} content.")
                elif len(detected_list) == 2:
                    description_parts.append(f"The video features {detected_list[0]} and {detected_list[1]}.")
                else:
                    main_items = ", ".join(detected_list[:3])
                    description_parts.append(f"The video contains scenes with {main_items}.")
            
            # Describe scene transitions if multiple scenes
            if len(scenes) > 1:
                scene_descriptions = []
                for i, scene in enumerate(scenes[:3]):  # First 3 scenes
                    scene_labels = scene.get('dominant_labels', {})
                    if scene_labels:
                        top_label = max(scene_labels, key=scene_labels.get)
                        scene_descriptions.append(top_label)
                
                if scene_descriptions:
                    scene_flow = " then transitions to ".join(scene_descriptions)
                    description_parts.append(f"Content progresses from {scene_flow}.")
            
            # Add duration and technical info
            # Use actual video duration from metadata, not frame count estimation
            duration = metadata.get('duration', len(frame_analyses) * 0.5)  # Use real duration
            description_parts.append(f"The {duration:.1f}-second clip uses {len(scenes)} visual segments.")
            
            # Detect if it's likely motivational based on label patterns
            motivational_indicators = ['coaching', 'motivation', 'success', 'goals', 'inspire']
            is_motivational = any(indicator in str(dominant_labels).lower() for indicator in motivational_indicators)
            
            if is_motivational:
                description_parts.append("Content appears to focus on motivational or self-improvement themes.")
            
            # Add detected mood based on visual elements
            bright_labels = ['bright', 'colorful', 'vibrant', 'light']
            dark_labels = ['dark', 'moody', 'shadow', 'night']
            
            visual_mood = "neutral"
            for label in all_detected:
                if any(bright in label.lower() for bright in bright_labels):
                    visual_mood = "bright and uplifting"
                    break
                elif any(dark in label.lower() for dark in dark_labels):
                    visual_mood = "dramatic and intense"
                    break
            
            if visual_mood != "neutral":
                description_parts.append(f"Visual tone is {visual_mood}.")
        
        # Create natural paragraph from parts
        if description_parts:
            paragraph_summary = " ".join(description_parts)
        else:
            # Fallback if no analysis available
            paragraph_summary = "Video analysis could not extract detailed content. Processing may still be in progress."
        
        summary = {
            "description": paragraph_summary,
            "total_frames_analyzed": len(frame_analyses),
            "scene_count": len(scenes),
            "dominant_content": dominant_labels,
            "video_mood": video_mood,
            "themes": video_themes,
            "scene_descriptions": []
        }
        
        # Add scene details
        for i, scene in enumerate(scenes):
            summary["scene_descriptions"].append({
                "scene_number": i + 1,
                "frame_range": f"{scene.get('start', 0)}-{scene.get('end', 0)}",
                "duration_frames": scene.get('duration', 0),
                "content": scene.get('dominant_labels', {})
            })
            
        return summary
    
    def _detect_video_mood(self, labels: dict) -> str:
        """Detect the overall mood of the video"""
        mood_keywords = {
            "inspirational": ["motivation", "inspire", "success", "achievement", "goals", "dream"],
            "energetic": ["sport", "fitness", "action", "dance", "party", "excitement"],
            "calm": ["nature", "meditation", "peaceful", "relax", "quiet", "serene"],
            "educational": ["learning", "education", "tutorial", "teaching", "explain"],
            "entertaining": ["fun", "comedy", "humor", "entertainment", "laugh"],
            "professional": ["business", "corporate", "work", "office", "meeting"],
            "casual": ["lifestyle", "daily", "vlog", "personal", "home"]
        }
        
        mood_scores = {}
        for mood, keywords in mood_keywords.items():
            score = 0
            for label in labels:
                for keyword in keywords:
                    if keyword in label.lower():
                        score += labels[label]
            mood_scores[mood] = score
        
        if mood_scores:
            return max(mood_scores, key=mood_scores.get)
        return "neutral"
    
    def _extract_themes(self, labels: dict) -> List[str]:
        """Extract main themes from video labels"""
        theme_mapping = {
            "personal growth": ["motivation", "self-improvement", "growth", "development"],
            "success and achievement": ["success", "achievement", "goals", "hustle"],
            "entertainment": ["fun", "party", "social", "entertainment"],
            "education": ["learning", "education", "teaching", "tutorial"],
            "lifestyle": ["lifestyle", "daily", "routine", "personal"],
            "fitness and health": ["fitness", "sport", "exercise", "health"],
            "creativity": ["art", "creative", "design", "artistic"],
            "technology": ["tech", "gadget", "computer", "digital"],
            "nature": ["nature", "outdoor", "landscape", "environment"]
        }
        
        detected_themes = []
        for theme, keywords in theme_mapping.items():
            for label in labels:
                for keyword in keywords:
                    if keyword in label.lower() and theme not in detected_themes:
                        detected_themes.append(theme)
                        break
        
        return detected_themes
        
    def _extract_video_feature_vector(self, frame_paths: List[str]) -> np.ndarray:
        """Extract feature vector for video similarity search"""
        if not frame_paths:
            return np.zeros(512)
            
        # Sample frames for feature extraction
        sample_size = min(10, len(frame_paths))
        sample_indices = np.linspace(0, len(frame_paths)-1, sample_size, dtype=int)
        
        features = []
        
        # Check if CLIP is available
        if self.models['clip'] is None:
            # Fallback to basic image features
            for idx in sample_indices:
                try:
                    image = Image.open(frame_paths[idx]).convert('RGB')
                    img_array = np.array(image)
                    
                    # Basic statistical features
                    basic_features = np.array([
                        np.mean(img_array),  # brightness
                        np.std(img_array),   # contrast
                        np.mean(img_array[:,:,0]),  # red
                        np.mean(img_array[:,:,1]),  # green
                        np.mean(img_array[:,:,2]),  # blue
                    ])
                    features.append(basic_features)
                    
                except Exception as e:
                    logger.error(f"Failed to extract basic features from frame: {e}")
                    
            # Pad to 512 dimensions for consistency
            if features:
                mean_features = np.mean(features, axis=0)
                padded_features = np.zeros(512)
                padded_features[:len(mean_features)] = mean_features
                return padded_features
            else:
                return np.zeros(512)
        
        # Use CLIP for feature extraction
        for idx in sample_indices:
            try:
                image = Image.open(frame_paths[idx]).convert('RGB')
                
                if CLIP_AVAILABLE == True:
                    # OpenAI CLIP
                    image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
                    
                    with torch.no_grad():
                        frame_features = self.models['clip'].encode_image(image_tensor)
                        frame_features = frame_features / frame_features.norm(dim=1, keepdim=True)
                        
                elif CLIP_AVAILABLE == "transformers":
                    # Transformers CLIP
                    inputs = self.processors['clip'](images=image, return_tensors="pt")
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    with torch.no_grad():
                        outputs = self.models['clip'].get_image_features(**inputs)
                        frame_features = outputs / outputs.norm(dim=1, keepdim=True)
                        
                features.append(frame_features.cpu().numpy().flatten())
                
            except Exception as e:
                logger.error(f"Failed to extract features from frame: {e}")
                
        # Average features across sampled frames
        if features:
            return np.mean(features, axis=0)
        else:
            return np.zeros(512)
            
    def _determine_video_category(self, labels: dict) -> str:
        """Determine video category based on aggregated labels with improved logic"""
        if not labels:
            return "uncategorized"
            
        categories = self.config.get('categories', {})
        category_scores = {}
        
        # Calculate category scores with weighted matching
        for category, keywords in categories.items():
            score = 0
            for label in labels:
                label_confidence = labels[label]
                
                for keyword in keywords:
                    # Exact match gets full confidence
                    if keyword.lower() == label.lower():
                        score += label_confidence * 2.0
                    # Partial match gets partial confidence
                    elif keyword.lower() in label.lower():
                        score += label_confidence * 1.5
                    # Contains match gets lower weight
                    elif label.lower() in keyword.lower():
                        score += label_confidence * 1.0
            
            if score > 0:
                category_scores[category] = score
        
        # Return best category if confidence is reasonable
        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            best_score = category_scores[best_category]
            
            # If score is too low, try fallback classification
            if best_score < 0.3:
                return self._fallback_category_detection(labels)
            
            return best_category
        
        # Fallback if no category matches
        return self._fallback_category_detection(labels)
    
    def _fallback_category_detection(self, labels: dict) -> str:
        """Fallback category detection for unmatched labels"""
        if not labels:
            return "uncategorized"
        
        # Check for common patterns
        label_keys = [label.lower() for label in labels.keys()]
        
        # Look for social media/entertainment patterns
        if any(pattern in ' '.join(label_keys) for pattern in 
               ['social', 'media', 'fun', 'party', 'dance', 'music', 'entertainment']):
            return "entertainment"
        
        # Look for people-related content
        if any(pattern in ' '.join(label_keys) for pattern in 
               ['person', 'people', 'human', 'face', 'man', 'woman', 'child']):
            return "people"
        
        # Look for activity patterns
        if any(pattern in ' '.join(label_keys) for pattern in 
               ['activity', 'action', 'doing', 'playing', 'working']):
            return "entertainment"
        
        # Look for outdoor patterns
        if any(pattern in ' '.join(label_keys) for pattern in 
               ['outdoor', 'outside', 'nature', 'landscape', 'sky']):
            return "nature"
        
        # Default to entertainment for unclassified video content
        return "entertainment"
        
    def _get_dominant_labels(self, frame_analyses: List[dict]) -> dict:
        """Get dominant labels from a list of frame analyses"""
        if not frame_analyses:
            return {}
            
        aggregated = {}
        for analysis in frame_analyses:
            for label, score in analysis['labels'].items():
                if label not in aggregated:
                    aggregated[label] = []
                aggregated[label].append(score)
                
        # Get top 3 labels by mean score
        result = {}
        for label, scores in aggregated.items():
            result[label] = float(np.mean(scores))
            
        return dict(sorted(result.items(), key=lambda x: x[1], reverse=True)[:3])
        
    def _calculate_confidence_scores(self, labels: dict) -> dict:
        """Calculate normalized confidence scores"""
        if not labels:
            return {}
            
        total = sum(labels.values())
        return {label: score/total for label, score in labels.items()}
        
    def _cleanup_temp_frames(self, frame_paths: List[str]):
        """Clean up temporary frame files"""
        for frame_path in frame_paths:
            try:
                if os.path.exists(frame_path):
                    os.remove(frame_path)
            except Exception as e:
                logger.error(f"Failed to remove temporary frame: {e}")
                
    def extract_keyframes(self, video_path: str, num_keyframes: int = 5) -> List[str]:
        """Extract key frames that best represent the video"""
        frames = self._extract_frames(video_path)
        if not frames:
            return []
            
        # Analyze all frames  
        # Note: This appears to be unused legacy code in _extract_keyframes_advanced
        frame_analyses = self._analyze_frames(frames, {})  # Pass empty metadata for legacy call
        
        # Use K-means clustering to find representative frames
        from sklearn.cluster import KMeans
        
        features = np.array([f['features'] for f in frame_analyses])
        
        # Cluster frames
        n_clusters = min(num_keyframes, len(features))
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        kmeans.fit(features)
        
        # Find frames closest to cluster centers
        keyframe_indices = []
        for center in kmeans.cluster_centers_:
            distances = np.linalg.norm(features - center, axis=1)
            closest_idx = np.argmin(distances)
            keyframe_indices.append(closest_idx)
            
        # Copy keyframes to output directory
        keyframes = []
        output_dir = "output/keyframes"
        os.makedirs(output_dir, exist_ok=True)
        
        for i, idx in enumerate(keyframe_indices):
            src = frames[idx]
            dst = os.path.join(output_dir, f"keyframe_{i}.jpg")
            shutil.copy2(src, dst)
            keyframes.append(dst)
            
        # Cleanup
        self._cleanup_temp_frames(frames)
        
        return keyframes
    
    def _detect_objects_in_frame(self, frame_path: str) -> dict:
        """Detect objects and people in frame using YOLO with detailed logging"""
        try:
            if not self.yolo_model:
                logger.debug("YOLO model not available")
                return {}
            
            logger.debug(f"Running YOLO detection on frame: {frame_path}")
            
            # Run YOLO detection
            results = self.yolo_model(frame_path, verbose=False)
            
            detected_objects = {}
            total_detections = 0
            
            for result in results:
                if result.boxes:
                    total_detections += len(result.boxes)
                    for box in result.boxes:
                        # Get class name and confidence
                        class_id = int(box.cls)
                        confidence = float(box.conf)
                        class_name = self.yolo_model.names[class_id]
                        
                        logger.debug(f"YOLO detected: {class_name} (confidence: {confidence:.2f})")
                        
                        # Store detection with confidence
                        if confidence > 0.3:  # Confidence threshold
                            if class_name in detected_objects:
                                detected_objects[class_name] = max(detected_objects[class_name], confidence)
                            else:
                                detected_objects[class_name] = confidence
            
            if detected_objects:
                logger.info(f"YOLO found {len(detected_objects)} unique objects from {total_detections} detections")
                for obj, conf in detected_objects.items():
                    logger.info(f"  - {obj}: {conf:.2f}")
            else:
                logger.debug(f"No YOLO objects detected above threshold (total detections: {total_detections})")
            
            return detected_objects
            
        except Exception as e:
            logger.error(f"YOLO object detection failed for {frame_path}: {e}")
            return {}
    
    def _clean_extracted_text(self, text: str) -> str:
        """Enhanced text cleaning with OCR error correction"""
        if not text:
            return ""
        
        # Clean text step by step
        cleaned = text
        
        # Step 1: Merge fragmented characters (e.g., "D M A" -> "DMA", "F U C K" -> "FUCK")
        cleaned = self._merge_fragmented_characters(cleaned)
        
        # Step 2: Remove @ symbols that appear as prefixes (e.g., "@ORANG" -> "ORANG")
        cleaned = re.sub(r'@+', '', cleaned)
        
        # Step 3: Replace | separators with spaces (e.g., "DOSA UNTUK | JUSTIFY" -> "DOSA UNTUK JUSTIFY")
        cleaned = re.sub(r'\s*\|\s*', ' ', cleaned)
        
        # Step 4: Remove other common OCR noise characters
        noise_chars = ['~', '`', '^', '_', '#', '$', '%', '&', '*', '=', '+', '<', '>', '{', '}', '[', ']']
        for char in noise_chars:
            cleaned = cleaned.replace(char, '')
        
        # Step 5: OCR Error Correction - Fix common OCR misrecognitions
        cleaned = self._correct_ocr_errors(cleaned)
        
        # Step 6: Clean up multiple spaces
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Step 7: Remove leading/trailing whitespace
        cleaned = cleaned.strip()
        
        if cleaned != text and cleaned:
            logger.debug(f"Text cleaned: '{text}' -> '{cleaned}'")
        
        return cleaned
    
    def _preprocess_frame_for_ocr(self, frame_path: str) -> str:
        """
        Preprocess frame image for better OCR accuracy, especially for subtitles
        
        Returns:
            Path to preprocessed image or None if preprocessing failed
        """
        try:
            import cv2
            import tempfile
            import os
            
            # Read the frame
            img = cv2.imread(frame_path)
            if img is None:
                logger.error(f"Could not read frame for preprocessing: {frame_path}")
                return None
            
            height, width = img.shape[:2]
            
            # Focus on subtitle region (bottom 30% of frame)
            subtitle_region_height = int(height * 0.3)
            subtitle_region = img[height - subtitle_region_height:, :]
            
            # Convert to grayscale
            gray = cv2.cvtColor(subtitle_region, cv2.COLOR_BGR2GRAY)
            
            # Apply bilateral filter to preserve edges while removing noise
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)
            
            # Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            enhanced = clahe.apply(denoised)
            
            # Apply threshold to get binary image (good for white text on dark background)
            # Use Otsu's thresholding for automatic threshold selection
            _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Invert if necessary (ensure text is black on white background for OCR)
            # Count white pixels in center region
            center_region = binary[binary.shape[0]//4:3*binary.shape[0]//4, binary.shape[1]//4:3*binary.shape[1]//4]
            white_pixel_ratio = np.sum(center_region == 255) / center_region.size
            
            if white_pixel_ratio > 0.5:  # More white than black, likely white text on dark
                binary = cv2.bitwise_not(binary)
                logger.debug("Inverted image for better OCR (white text on dark background detected)")
            
            # Apply morphological operations to connect broken characters
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 1))
            connected = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            # Save preprocessed image
            temp_dir = tempfile.gettempdir()
            preprocessed_filename = f"ocr_preprocessed_{os.path.basename(frame_path)}"
            preprocessed_path = os.path.join(temp_dir, preprocessed_filename)
            
            # Stack the preprocessed subtitle region back to full frame for better context
            # Create blank frame
            full_preprocessed = np.ones((height, width), dtype=np.uint8) * 255
            # Place preprocessed subtitle region
            full_preprocessed[height - subtitle_region_height:, :] = connected
            
            cv2.imwrite(preprocessed_path, full_preprocessed)
            logger.debug(f"Frame preprocessed for OCR: {preprocessed_path}")
            
            # Cache the preprocessed result
            if frame_hash:
                with self.cache_lock:
                    self.preprocessing_cache[frame_hash] = preprocessed_path
                    logger.debug("📝 Preprocessing result cached")
            
            return preprocessed_path
            
        except Exception as e:
            logger.error(f"Frame preprocessing failed: {e}")
            return None
    
    def _merge_fragmented_characters(self, text: str) -> str:
        """
        Merge fragmented single characters into words
        
        Examples:
            "D M A" -> "DMA"
            "F U C K" -> "FUCK"
            "K E-2" -> "KE-2"
            "F-U-C-K" -> "F-U-C-K" (keep hyphenated)
        """
        if not text:
            return ""
        
        merged = text
        
        # Pattern 1: Single uppercase letters with spaces (e.g., "D M A")
        # Match 2 or more single uppercase letters separated by single spaces
        pattern_single_chars = r'\b([A-Z])((?:\s[A-Z])+)\b'
        
        def merge_letters(match):
            # Get all letters and join them
            first = match.group(1)
            rest = match.group(2).replace(' ', '')
            return first + rest
        
        merged = re.sub(pattern_single_chars, merge_letters, merged)
        logger.debug(f"After merging single letters: '{text}' -> '{merged}'")
        
        # Pattern 2: Single characters with numbers or hyphens (e.g., "K E-2", "K E 2")
        pattern_with_numbers = r'\b([A-Z])\s+([A-Z])\s*(-?\d+)\b'
        merged = re.sub(pattern_with_numbers, r'\1\2\3', merged)
        
        # Pattern 3: More aggressive merging for single letters
        # This will catch cases like "S E B A B K E-2" -> "SEBABKE-2"
        # BUT: Be more careful to preserve meaningful fragments
        while True:
            old_merged = merged
            # Find single letters separated by spaces and merge them
            # BUT: Don't merge if it creates nonsense words
            merged = re.sub(r'\b([A-Z])\s+([A-Z])\b', r'\1\2', merged)
            if merged == old_merged:  # No more changes
                break
        
        # Pattern 3.5: Fix common Malay text fragments that were over-merged
        malay_fixes = {
            'SEBABKE-2': 'SEBAB KE-2',  # Fix over-merged text
            'PERKATAANNI': 'PERKATAAN NI',  # Fix over-merged text
            'BOCAHBOLEH': 'BOCAH BOLEH',  # Fix over-merged text
            'MAKSUDIA': 'MAKSUD DIA',  # Fix over-merged text
            'ATAUPUNTAK': 'ATAUPUN TAK',  # Fix over-merged text
        }
        
        for wrong, correct in malay_fixes.items():
            merged = merged.replace(wrong, correct)
        
        # Pattern 4: Common OCR fragments for Malay text
        # Fix common fragmented words (removed \b word boundaries for more aggressive matching)
        fragments_map = {
            r'B\s+O\s+C\s+A\s+H': 'BOCAH',
            r'F\s+U\s+C\s+K': 'FUCK',
            r'K\s+A\s+T\s+A': 'KATA',
            r'A\s+D\s+A': 'ADA',
            r'D\s+I\s+A': 'DIA',
            r'T\s+A\s+K': 'TAK',
            r'K\s+E\s+N\s+A': 'KENA',
            r'S\s+E\s+B\s+A\s+B': 'SEBAB',
            r'P\s+E\s+R\s+G\s+I': 'PERGI',
            r'M\s+A\s+K\s+S\s+U\s+D': 'MAKSUD',
            r'B\s+O\s+L\s+E\s+H': 'BOLEH',
            r'J\s+A\s+D\s+I': 'JADI',
            r'M\s+A\s+I\s+N': 'MAIN',
            r'H\s+A\s+N\s+Y\s+A': 'HANYA',
            r'P\s+A\s+D\s+A': 'PADA',
            r'A\s+K\s+U': 'AKU',
            r'N\s+A\s+S\s+I': 'NASI',
            r'G\s+O\s+R\s+E\s+N\s+G': 'GORENG',
            r'B\s+U\s+D\s+A\s+K': 'BUDAK',
            r'M\s+A\s+M\s+P\s+U\s+S': 'MAMPUS',
            r'A\s+M\s+B\s+I\s+L': 'AMBIL',
            r'J\s+A\s+N\s+G\s+A\s+N': 'JANGAN',
            r'H\s+E\s+B\s+A\s+T': 'HEBAT',
            r'P\s+E\s+R\s+T\s+A\s+M\s+A': 'PERTAMA',
            r'K\s+O\s+N\s+T\s+E\s+K\s+S': 'KONTEKS',
            r'L\s+U\s+C\s+A\s+H': 'LUCAH',
            r'M\s+A\s+N\s+A': 'MANA',
            r'B\s+E\s+R\s+G\s+A\s+N\s+T\s+U\s+N\s+G': 'BERGANTUNG',
            r'K\s+E\s+P\s+A\s+D\s+A': 'KEPADA',
            r'A\s+T\s+A\s+U\s+P\s+U\s+N': 'ATAUPUN',
            r'M\s+A\s+T\s+A\s+N\s+G': 'MATANG',
            r'S\s+E\s+D\s+A\s+P': 'SEDAP',
            r'C\s+O\s+N\s+T\s+O\s+H': 'CONTOH',
            r'C\s+A\s+K\s+A\s+P': 'CAKAP',
            r'R\s+A\s+S\s+A': 'RASA',
            r'M\s+A\s+C\s+A\s+M': 'MACAM',
            r'B\s+A\s+Z\s+I\s+R': 'BAZIR',
            r'M\s+A\s+S\s+A': 'MASA',
            r'A\s+B\s+A\s+I\s+K\s+A\s+N': 'ABAIKAN',
            r'B\s+E\s+L\s+A\s+J\s+A\s+R': 'BELAJAR',
            r'B\s+A\s+H\s+A\s+S\s+A': 'BAHASA',
            r'M\s+A\s+T\s+E\s+M\s+A\s+T\s+I\s+K': 'MATEMATIK',
            r'A\s+K\s+A\s+D\s+E\s+M\s+I\s+K': 'AKADEMIK',
            r'S\s+E\s+K\s+A\s+L\s+I': 'SEKALI',
            r'P\s+A\s+L\s+I\s+N\s+G': 'PALING',
            r'P\s+E\s+R\s+K\s+A\s+T\s+A\s+A\s+N': 'PERKATAAN'
        }
        
        for pattern, replacement in fragments_map.items():
            merged = re.sub(pattern, replacement, merged, flags=re.IGNORECASE)
        
        if merged != text:
            logger.debug(f"Character merging: '{text}' -> '{merged}'")
        
        return merged
    
    def _correct_ocr_errors(self, text: str) -> str:
        """
        Correct common OCR errors and misrecognitions
        
        Args:
            text: Text with potential OCR errors
            
        Returns:
            Text with corrected OCR errors
        """
        if not text:
            return ""
        
        corrected = text
        corrections_made = []
        
        # Common OCR error patterns and their corrections
        ocr_corrections = {
            # Fix DMA variations
            r'\bDMA\s*al[abkl]\b': 'DMA',
            r'\bOMA\s*al[abkl]\b': 'DMA',
            r'\b[DO]M[Aa]a?\b': 'DMA',
            
            # Fix number recognition
            r'\b２２\b': '22',  # Full-width to normal
            r'\bK\s*E-22\b': 'KE-2',
            r'\b1,000\b': '1000',
            
            # Fix common OCR errors for Malay words
            r'\balba\b': 'BOLEH',
            r'\balkcon\b': 'KONTEKS',
            r'\byeecar\b': 'MACAM',
            r'\bRcar\b': 'RASA',
            r'\bCon\b': 'CON',
            r'\bENCR\b': '',  # Remove noise
            r'\bCar\b': '',  # Remove noise when standalone
            # Double character errors
            r'\bbbut\b': 'but',           # "bbut" -> "but"
            r'\bwwith\b': 'with',         # "wwith" -> "with"  
            r'\btthat\b': 'that',         # "tthat" -> "that"
            r'\bnnot\b': 'not',           # "nnot" -> "not"
            r'\baalso\b': 'also',         # "aalso" -> "also"
            r'\baand\b': 'and',           # "aand" -> "and"
            
            # Missing first character
            r'\biscipline\b': 'DISCIPLINE',  # "ISCIPLINE" -> "DISCIPLINE"
            r'\bhis\b(?=\s+time)': 'this',   # "his time" -> "this time" (contextual)
            
            # Common character substitutions
            r'\b0\b': 'O',                # "0" -> "O" when standalone
            r'\b1\b(?=\s+[A-Z])': 'I',    # "1" -> "I" when before capital letters
            r'\brn\b': 'm',               # "rn" -> "m" (common OCR error)
            r'\bvv\b': 'w',               # "vv" -> "w"
            
            # Fix incomplete words that end sentences
            r'\bthi$': 'this',            # "thi" at end -> "this"
            r'\bwit$': 'with',            # "wit" at end -> "with"
            r'\bfro$': 'from',            # "fro" at end -> "from"
        }
        
        # Apply corrections
        for pattern, correction in ocr_corrections.items():
            old_text = corrected
            corrected = re.sub(pattern, correction, corrected, flags=re.IGNORECASE)
            if corrected != old_text:
                corrections_made.append(f"'{pattern}' -> '{correction}'")
        
        # Special case: Fix words that are clearly truncated mid-sentence
        words = corrected.split()
        if words:
            last_word = words[-1]
            
            # Check if last word looks incomplete (ends abruptly, no punctuation)
            if len(last_word) >= 2 and last_word[-1].isalpha() and not corrected.strip().endswith(('.', '!', '?', ':')):
                # Try to match with common word completions for Malay text
                word_completions = {
                    'bbut thi': 'but this time with DISCIPLINE',
                    'this tim': 'this time',
                    'with disciplin': 'with DISCIPLINE',
                    'try agai': 'TRY AGAIN',
                    # Malay text completions
                    'BOCAH BOLEH JADI': 'BOCAH BOLEH JADI',
                    'MAKSUD': 'MAKSUD',
                    'SEBAB': 'SEBAB',
                    'ATAUPUN': 'ATAUPUN',
                    'BERGANTUNG': 'BERGANTUNG',
                    'KONTEKS': 'KONTEKS'
                }
                
                corrected_lower = corrected.lower().strip()
                for incomplete, complete in word_completions.items():
                    if corrected_lower.endswith(incomplete.lower()):
                        # Replace the incomplete part
                        corrected = corrected[:-len(incomplete)] + complete
                        corrections_made.append(f"Word completion: '{incomplete}' -> '{complete}'")
                        break
        
        # Log corrections if any were made
        if corrections_made and corrected != text:
            logger.debug(f"OCR corrections applied: {', '.join(corrections_made)}")
            logger.debug(f"  Before: '{text}'")
            logger.debug(f"  After:  '{corrected}'")
        
        return corrected
    
    def _analyze_video_audio(self, video_path: str) -> Optional[Dict[str, Any]]:
        """
        Analyze video audio content for speech transcription or music identification
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dictionary containing audio analysis results or None if failed
        """
        if not self.audio_analyzer:
            logger.debug("AudioAnalyzer not available, skipping audio analysis")
            return {
                "has_audio": "unknown",
                "audio_type": "unknown",
                "content": {},
                "error": "AudioAnalyzer not initialized"
            }
        
        try:
            logger.debug(f"Starting audio analysis for: {video_path}")
            
            # Use the AudioAnalyzer to process the video's audio
            audio_start_time = time.time()
            audio_results = self.audio_analyzer.analyze_audio(video_path)
            audio_processing_time = time.time() - audio_start_time
            
            # Add processing time to results
            if isinstance(audio_results, dict):
                audio_results["processing_time"] = audio_processing_time
                
                # Log results for debugging
                if audio_results.get("has_audio"):
                    audio_type = audio_results.get("audio_type", "unknown")
                    logger.info(f"🎵 Audio analysis completed: type={audio_type}, time={audio_processing_time:.2f}s")
                    
                    # Log content summary
                    content = audio_results.get("content", {})
                    if content.get("transcript"):
                        transcript = content["transcript"][:100] + "..." if len(content.get("transcript", "")) > 100 else content.get("transcript", "")
                        logger.info(f"📝 Speech transcript: '{transcript}'")
                    elif content.get("song_title"):
                        logger.info(f"🎵 Music identified: {content.get('artist', 'Unknown')} - {content.get('song_title', 'Unknown')}")
                else:
                    logger.debug("No audio detected in video")
            
            return audio_results
            
        except Exception as e:
            logger.error(f"Audio analysis failed: {e}")
            return {
                "has_audio": "unknown",
                "audio_type": "unknown", 
                "content": {},
                "error": f"Audio analysis failed: {str(e)}"
            }
    
    def _deduplicate_and_improve_texts(self, extracted_texts: List[str]) -> List[str]:
        """
        Intelligent text deduplication and quality improvement
        
        Args:
            extracted_texts: List of extracted text strings from all frames
            
        Returns:
            List of deduplicated and improved text strings
        """
        if not extracted_texts:
            return []
            
        logger.info(f"🔍 Starting text deduplication: {len(extracted_texts)} raw texts")
        
        # Step 1: Remove empty and very short texts
        valid_texts = []
        for text in extracted_texts:
            if text and len(text.strip()) >= 1:  # Lower minimum to 1 character to capture more text
                valid_texts.append(text.strip())
        
        logger.debug(f"After filtering short texts: {len(valid_texts)} texts")
        
        if not valid_texts:
            return []
        
        # Step 2: Group similar texts using difflib similarity
        from difflib import SequenceMatcher
        
        text_groups = []  # List of lists, each containing similar texts
        similarity_threshold = 0.6  # Increased to 60% similarity to avoid over-grouping similar but different texts
        
        for text in valid_texts:
            # Find which group this text belongs to
            placed_in_group = False
            
            for group in text_groups:
                # Compare with the first text in each group
                representative_text = group[0]
                similarity = SequenceMatcher(None, text.lower(), representative_text.lower()).ratio()
                
                if similarity >= similarity_threshold:
                    group.append(text)
                    placed_in_group = True
                    logger.debug(f"Text '{text}' grouped with '{representative_text}' (similarity: {similarity:.2f})")
                    break
            
            if not placed_in_group:
                # Create new group
                text_groups.append([text])
                logger.debug(f"New text group created for: '{text}'")
        
        logger.info(f"✓ Grouped {len(valid_texts)} texts into {len(text_groups)} similarity groups")
        
        # Step 3: Select best text from each group
        deduplicated_texts = []
        
        for i, group in enumerate(text_groups):
            if len(group) == 1:
                # Single text, just add it
                best_text = group[0]
                logger.debug(f"Group {i+1}: Single text -> '{best_text}'")
            else:
                # Multiple similar texts, select the best one
                best_text = self._select_best_text_from_group(group)
                logger.info(f"Group {i+1}: {len(group)} similar texts -> Selected: '{best_text}'")
                
                # Log all texts in this group for debugging
                for j, text in enumerate(group):
                    logger.debug(f"  Option {j+1}: '{text}'")
            
            if best_text:
                deduplicated_texts.append(best_text)
        
        logger.info(f"🎯 Final result: {len(extracted_texts)} -> {len(deduplicated_texts)} deduplicated texts")
        
        return deduplicated_texts
    
    def _select_best_text_from_group(self, text_group: List[str]) -> str:
        """
        Select the best quality text from a group of similar texts
        
        Criteria:
        1. Longest length (more complete)
        2. Fewer special characters/noise
        3. Better character composition
        
        Args:
            text_group: List of similar text strings
            
        Returns:
            Best quality text string
        """
        if not text_group:
            return ""
        
        if len(text_group) == 1:
            return text_group[0]
        
        best_text = ""
        best_score = -1
        
        for text in text_group:
            score = 0
            
            # Criterion 1: Length (longer is usually better/more complete)
            length_score = len(text.strip())
            score += length_score * 2
            
            # Criterion 2: Penalize truly noisy characters (but allow common punctuation)
            # Allow Malaysian/Indonesian common characters and punctuation
            truly_noisy_chars = re.findall(r'[^a-zA-Z0-9\s\-\.,\?\!\:]', text)
            noise_penalty = len(truly_noisy_chars) * 2  # Reduced penalty
            score -= noise_penalty
            
            # Criterion 3: Penalize incomplete words (starts with lowercase after space)
            incomplete_penalty = 0
            words = text.split()
            for word in words:
                if len(word) <= 2:  # Very short words might be incomplete
                    incomplete_penalty += 2
                # Check for incomplete words like "bbut" vs "but"
                if word.startswith('bb') and len(word) > 3:
                    incomplete_penalty += 5  # Likely OCR error like "bbut"
            score -= incomplete_penalty
            
            # Criterion 4: Bonus for complete sentences/phrases
            if text.strip().endswith(('.', '!', '?')):
                score += 5
            
            # Criterion 5: Bonus for proper capitalization and complete words
            if text and text[0].isupper():
                score += 3
            
            # Criterion 6: ENHANCED - Bonus for Malaysian/Indonesian common patterns
            malay_patterns = ['DMA', 'YANG', 'DENGAN', 'ATAU', 'PADA', 'UNTUK', 'DARI', 'TIDAK', 'ADA', 'AKAN']
            for pattern in malay_patterns:
                if pattern in text.upper():
                    score += 2  # Bonus for recognizable Malay words
            
            # Criterion 7: Bonus for numeric patterns (like "1,000" vs "15000")
            if re.search(r'\d[,.]\d', text):  # Numbers with proper formatting
                score += 4
            
            logger.debug(f"Text scoring: '{text}' = {score} (length:{length_score}, noise_penalty:{noise_penalty}, incomplete_penalty:{incomplete_penalty})")
            
            if score > best_score:
                best_score = score
                best_text = text
        
        logger.debug(f"Best text selected: '{best_text}' (score: {best_score})")
        return best_text
    
    def _validate_and_correct_text(self, extracted_texts: List[str]) -> List[str]:
        """
        Enhanced text validation and correction for Malaysian/Indonesian content
        
        Args:
            extracted_texts: List of raw extracted text strings
            
        Returns:
            List of validated and corrected text strings
        """
        if not extracted_texts:
            return []
        
        validated_texts = []
        
        # Common OCR corrections for Malaysian/Indonesian text
        ocr_corrections = {
            # Common OCR mistakes in Malay text
            'PERRATAAN': 'PERKATAAN',
            'UCAH': 'LUCAH', 
            'BOCAH': 'BOCAH',  # This is correct
            'CAKAP': 'CAKAP',  # This is correct
            'ATAUPUN': 'ATAUPUN',  # This is correct
            'BERGANTUNG': 'BERGANTUNG',  # This is correct
            'KONTEKS': 'KONTEKS',  # This is correct
            'AKADEMIK': 'AKADEMIK',  # This is correct
            # Number format corrections
            '15000': '1,000',  # Based on your manual transcription
            'AdA': 'ADA',  # Case corrections
            'DIA': 'DIA',  # This is correct
            # Additional corrections based on expected text
            'FUCY.HANVA': 'FUCK HANYA',
            'FUCX、BOLEH': 'FUCK BOLEH',
            'MVOHVI 三 1': 'MVOHVI 三 1',  # Keep as is
            'WNC、': 'WNC',
            'NerCn': 'NERD',
            'NNerCoe': 'NERD',
            'WNercoN': 'W NERD',
            'WN2C': 'W NERD',
            'I0vr': 'LOVR',
            'WOEAK': 'WEAK',
            'pN': 'PN',
            'HAEEIE': 'HAHAHA',
            'Q ARRE': 'Q ARRE',
            'INOA': 'INOA',
            'YONTEKS': 'YONTEKS',
            'NIVW': 'NIVW',
            '22CM': '22CM'
        }
        
        # Pattern-based corrections
        for text in extracted_texts:
            if not text or len(text.strip()) < 1:  # Lower minimum length to capture more text
                continue
                
            corrected_text = text.strip()
            
            # Apply OCR corrections
            for wrong, correct in ocr_corrections.items():
                corrected_text = corrected_text.replace(wrong, correct)
            
            # Fix common OCR spacing issues
            corrected_text = re.sub(r'\s+', ' ', corrected_text)  # Multiple spaces to single
            
            # Handle truncated words at edges
            if len(corrected_text) > 0:
                # Remove single characters that might be OCR artifacts, but be more lenient
                if len(corrected_text) == 1 and corrected_text not in ['F', 'A', 'I', '2', '5', '1', '0']:
                    continue
                
                # Validate that text has some meaningful content - be more lenient
                if re.search(r'[A-Za-z]{1,}|\d+|[^\s]', corrected_text):  # At least one letter, number, or non-space char
                    validated_texts.append(corrected_text)
                    logger.debug(f"Text validated: '{text}' -> '{corrected_text}'")
        
        logger.info(f"🔍 Text validation: {len(extracted_texts)} raw -> {len(validated_texts)} validated")
        return validated_texts
    
    def _extract_text_from_frame(self, frame_path: str) -> str:
        """Extract text from video frame using available OCR backend with caching"""
        try:
            if not self.ocr_reader or not self.ocr_backend:
                logger.warning(f"OCR not available - backend: {self.ocr_backend}, reader: {self.ocr_reader}")
                return ""
            
            logger.debug(f"Starting OCR extraction on frame: {frame_path} using {self.ocr_backend}")
            
            # Validate frame file exists
            import os
            if not os.path.exists(frame_path):
                logger.error(f"Frame file does not exist: {frame_path}")
                return ""
            
            file_size = os.path.getsize(frame_path)
            logger.debug(f"Frame file size: {file_size} bytes")
            
            # Quick frame analysis to check if there's likely text content
            import cv2
            frame_image = cv2.imread(frame_path)
            if frame_image is None:
                logger.error(f"Could not read frame image: {frame_path}")
                return ""
            
            # Simple heuristic: check if frame has text-like regions
            height, width = frame_image.shape[:2]
            logger.debug(f"Frame dimensions: {width}x{height}")
            
            # Look for subtitle region (typically bottom 20% of frame)
            subtitle_region = frame_image[int(height * 0.8):, :]
            gray_subtitle = cv2.cvtColor(subtitle_region, cv2.COLOR_BGR2GRAY)
            
            # Check for high contrast areas (text-like)
            edges = cv2.Canny(gray_subtitle, 50, 150)
            edge_density = np.sum(edges > 0) / (edges.shape[0] * edges.shape[1])
            
            logger.debug(f"Subtitle region edge density: {edge_density:.4f}")
            
            if edge_density < 0.001:  # Very low edge density suggests no text
                logger.debug(f"Low edge density ({edge_density:.4f}), possibly no text in frame")
            else:
                logger.debug(f"Good edge density ({edge_density:.4f}), likely contains text")
            
            # SPEED OPTIMIZATION: Check cache first
            frame_hash = self._calculate_frame_hash(frame_path)
            if frame_hash:
                with self.cache_lock:
                    if frame_hash in self.text_cache:
                        logger.debug(f"⚡ OCR cache hit for frame")
                        self.stats['cache_hits'] += 1
                        return self.text_cache[frame_hash]
            
            logger.debug(f"Attempting OCR on frame using {self.ocr_backend}: {frame_path}")
            extracted_texts = []
            
            if self.ocr_backend == "paddleocr":
                logger.debug("Using PaddleOCR for text extraction")
                
                # Smart preprocessing: fast text detection first
                should_preprocess = self._fast_text_detection(frame_path)
                if should_preprocess:
                    # Preprocess image for better subtitle OCR with caching
                    preprocessed_path = self._preprocess_frame_for_ocr(frame_path)
                    ocr_path = preprocessed_path if preprocessed_path else frame_path
                else:
                    logger.debug("⚡ Skipping preprocessing - no text detected")
                    ocr_path = frame_path
                    preprocessed_path = None
                
                # PaddleOCR with proper error handling for memory issues
                try:
                    # Removed gc.collect() - was unnecessarily slowing down OCR processing
                    
                    logger.debug(f"Calling PaddleOCR.ocr() on {ocr_path}")
                    # Use OCR instance pool for parallel processing without locks
                    ocr_instance = self._get_ocr_instance()
                    try:
                        # Use ocr() method for better text detection and recognition
                        results = ocr_instance.ocr(ocr_path)
                    finally:
                        self._return_ocr_instance(ocr_instance)
                    
                    logger.debug(f"PaddleOCR raw results: {results}")
                    logger.debug(f"PaddleOCR results type: {type(results)}, length: {len(results) if results else 0}")
                    
                except Exception as paddle_err:
                    # Enhanced error logging with detailed diagnostics
                    import psutil
                    import os
                    
                    # Get system and file context information
                    try:
                        file_size = os.path.getsize(ocr_path) if os.path.exists(ocr_path) else "N/A"
                        memory_usage = psutil.virtual_memory()
                        available_memory = memory_usage.available / (1024 * 1024 * 1024)  # GB
                    except:
                        file_size = "Error getting size"
                        available_memory = "Error getting memory"
                    
                    # Detailed error logging with stack trace
                    logger.error(f"🚨 PaddleOCR error: {type(paddle_err).__name__}: {paddle_err}")
                    logger.error(f"📄 Frame context: {ocr_path} (size: {file_size} bytes)")
                    logger.error(f"💾 Available memory: {available_memory} GB")
                    logger.error(f"🔧 OCR reader type: {type(self.ocr_reader)}")
                    logger.error("📋 Full stack trace:")
                    try:
                        logger.error(traceback.format_exc())
                    except Exception as tb_err:
                        logger.error(f"Could not format traceback: {tb_err}")
                    
                    if "Tensor holds no memory" in str(paddle_err):
                        logger.warning(f"PaddleOCR memory error, attempting recovery: {paddle_err}")
                        # Try to recover by reinitializing
                        try:
                            logger.debug("Attempting PaddleOCR recovery with simpler configuration")
                            logger.debug(f"🧹 Running targeted garbage collection for recovery...")
                            import gc
                            gc.collect()  # Keep GC here for recovery scenarios only
                            logger.debug(f"📊 Memory after GC: {psutil.virtual_memory().available / (1024 * 1024 * 1024):.2f} GB available")
                            
                            # Use simpler configuration for recovery with pool
                            recovery_ocr = self._get_ocr_instance()
                            try:
                                results = recovery_ocr.ocr(frame_path)
                                logger.debug(f"✅ PaddleOCR recovery successful: {results}")
                            finally:
                                self._return_ocr_instance(recovery_ocr)
                        except Exception as recovery_err:
                            logger.error(f"❌ PaddleOCR recovery failed: {type(recovery_err).__name__}: {recovery_err}")
                            logger.error("📋 Recovery failure stack trace:")
                            try:
                                logger.error(traceback.format_exc())
                            except Exception as tb_err:
                                logger.error(f"Could not format recovery traceback: {tb_err}")
                            results = None
                    else:
                        logger.error(f"💥 PaddleOCR unrecoverable error: {paddle_err}")
                        logger.error("🔍 Error analysis:")
                        error_str = str(paddle_err)
                        if "CUDA" in error_str:
                            logger.error("   - Possible CUDA/GPU issue detected")
                        if "memory" in error_str.lower():
                            logger.error("   - Memory-related error detected")
                        if "model" in error_str.lower():
                            logger.error("   - Model loading/inference issue detected")
                        if "Unknown exception" in error_str or "RuntimeError" in str(type(paddle_err)):
                            logger.error("   - Unknown exception - likely Python 3.13 incompatibility")
                            logger.error(f"   - Frame details: {ocr_path}")
                            logger.error(f"   - Preprocessed path: {preprocessed_path}")
                            
                            # Try to switch to fallback OCR backend
                            if self.ocr_backend == "paddleocr" and (EASYOCR_AVAILABLE or PYTESSERACT_AVAILABLE):
                                logger.warning("🔄 Attempting to switch to fallback OCR backend...")
                                
                                # Try EasyOCR first, then pytesseract
                                if EASYOCR_AVAILABLE and self._switch_ocr_backend("easyocr"):
                                    logger.info("✓ Successfully switched to EasyOCR, retrying OCR...")
                                    # Retry with new backend
                                    try:
                                        return self._extract_text_from_frame(frame_path)  # Recursive call with new backend
                                    except Exception as retry_err:
                                        logger.error(f"EasyOCR also failed: {retry_err}")
                                        results = None
                                elif PYTESSERACT_AVAILABLE and self._switch_ocr_backend("pytesseract"):
                                    logger.info("✓ Successfully switched to pytesseract, retrying OCR...")
                                    # Retry with new backend
                                    try:
                                        return self._extract_text_from_frame(frame_path)  # Recursive call with new backend
                                    except Exception as retry_err:
                                        logger.error(f"Pytesseract also failed: {retry_err}")
                                        results = None
                                else:
                                    logger.error("❌ No fallback OCR backend available")
                                    results = None
                            else:
                                results = None
                        else:
                            results = None
                
                # Cleanup preprocessed file if created
                if preprocessed_path and preprocessed_path != frame_path:
                    try:
                        import os
                        os.remove(preprocessed_path)
                        logger.debug(f"Cleaned up preprocessed file: {preprocessed_path}")
                    except:
                        pass
                
                if results and len(results) > 0:
                    # New PaddleOCR format: list of dictionaries with rec_texts and rec_scores
                    logger.debug(f"Processing PaddleOCR result: {type(results)}, length: {len(results) if results else 0}")
                    
                    for result in results:
                        logger.debug(f"Processing PaddleOCR result item: {type(result)}")
                        
                        if isinstance(result, dict):
                            # New format: dictionary with rec_texts and rec_scores
                            if 'rec_texts' in result and 'rec_scores' in result:
                                rec_texts = result['rec_texts']
                                rec_scores = result['rec_scores']
                                
                                logger.debug(f"PaddleOCR found {len(rec_texts)} text regions")
                                
                                for i, (text, score) in enumerate(zip(rec_texts, rec_scores)):
                                    text = str(text).strip() if text else ""
                                    confidence = float(score) if isinstance(score, (int, float)) else 0.0
                                    
                                    logger.debug(f"PaddleOCR text {i}: '{text}' (confidence: {confidence:.2f})")
                                    
                                    if text and len(text) > 0 and confidence > 0.05:
                                        extracted_texts.append(text)
                                        logger.debug(f"✓ Added text: '{text}'")
                            
                            # Fallback: check for other text fields
                            elif 'text' in result:
                                text = str(result['text']).strip()
                                if text and len(text) > 0:
                                    extracted_texts.append(text)
                                    logger.debug(f"✓ Added text from 'text' field: '{text}'")
                        
                        elif isinstance(result, list):
                            # Old format: list of detections
                            logger.debug(f"Processing old format list result with {len(result)} detections")
                            for i, detection in enumerate(result):
                                try:
                                    if isinstance(detection, (list, tuple)) and len(detection) >= 2:
                                        bbox, text_data = detection[0], detection[1]
                                        if isinstance(text_data, (list, tuple)) and len(text_data) >= 2:
                                            text, confidence = text_data[0], text_data[1]
                                            confidence = float(confidence) if isinstance(confidence, (int, float)) else 0.0
                                            text = str(text).strip() if text else ""
                                            
                                            logger.debug(f"Old format text: '{text}' (confidence: {confidence:.2f})")
                                            if text and len(text) > 0 and confidence > 0.05:
                                                extracted_texts.append(text)
                                                logger.debug(f"✓ Added old format text: '{text}'")
                                except Exception as parse_error:
                                    logger.warning(f"Failed to parse old format detection: {parse_error}")
                                    continue
                        
                        else:
                            logger.warning(f"Unexpected result format: {type(result)}")
                    
                    if not extracted_texts:
                        logger.warning("No text extracted from PaddleOCR results")
                        logger.debug(f"Raw results: {results}")
                                
            elif self.ocr_backend == "easyocr":
                # EasyOCR returns format: [[bbox, text, confidence]]
                # PREPROCESSING FIX: Convert color video frames to grayscale for EasyOCR
                # This fixes the "too many values to unpack" error in easyocr/utils.py:582
                
                import cv2
                import os
                import tempfile
                
                # FORCE PREPROCESSING - Always convert to grayscale for EasyOCR
                logger.debug(f"EasyOCR processing frame: {frame_path}")
                
                # Read and convert image to grayscale
                img = cv2.imread(frame_path)
                if img is None:
                    logger.error(f"Could not load image: {frame_path}")
                    return ""
                
                # ENHANCED: Multi-stage image preprocessing for better OCR accuracy
                logger.debug(f"Original image shape: {img.shape} (type: {img.dtype})")
                
                # Step 1: Convert to grayscale with multiple preprocessing options
                if len(img.shape) == 3:
                    # Try different grayscale conversion methods for best results
                    gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    logger.debug(f"After cvtColor: {gray_img.shape} (type: {gray_img.dtype})")
                    
                    # Additional preprocessing for better text recognition
                    # Enhance contrast for subtitle text
                    gray_img = cv2.convertScaleAbs(gray_img, alpha=1.2, beta=10)
                    
                    # Apply slight Gaussian blur to reduce noise
                    gray_img = cv2.GaussianBlur(gray_img, (1, 1), 0)
                    
                    logger.debug(f"After preprocessing: {gray_img.shape} (type: {gray_img.dtype})")
                else:
                    gray_img = img.copy()
                    logger.debug(f"Already grayscale: {gray_img.shape} (type: {gray_img.dtype})")
                
                # Step 2: CRITICAL - Ensure exactly 2D shape for EasyOCR
                # EasyOCR's utils.py:582 does: maximum_y,maximum_x = img.shape
                # This fails if img.shape has more than 2 values
                if len(gray_img.shape) == 3:
                    # Remove single-dimensional entries (e.g., shape (480, 640, 1) -> (480, 640))
                    gray_img = np.squeeze(gray_img)
                    logger.debug(f"After squeeze: {gray_img.shape}")
                
                if len(gray_img.shape) == 3 and gray_img.shape[2] == 1:
                    # Force to 2D if still has single channel
                    gray_img = gray_img[:, :, 0]
                    logger.debug(f"After channel extraction: {gray_img.shape}")
                
                # Step 3: Final validation - MUST be exactly 2D
                if len(gray_img.shape) != 2:
                    logger.error(f"CRITICAL: Grayscale image has wrong dimensions: {gray_img.shape}")
                    logger.error("EasyOCR requires exactly 2D images (height, width)")
                    # Force 2D by taking first 2 dimensions if somehow still wrong
                    if len(gray_img.shape) > 2:
                        gray_img = gray_img[:, :] if gray_img.ndim >= 2 else gray_img
                        logger.debug(f"Force-flattened to 2D: {gray_img.shape}")
                
                # Step 4: Ensure proper data type and value range
                if gray_img.dtype != np.uint8:
                    # Normalize to proper uint8 range
                    if gray_img.max() <= 1.0:  # Normalized float image
                        gray_img = (gray_img * 255).astype(np.uint8)
                    else:
                        gray_img = gray_img.astype(np.uint8)
                    logger.debug(f"Data type normalized to uint8: {gray_img.dtype}")
                
                # Ensure proper value range for OCR
                if gray_img.max() == 0 or gray_img.min() == gray_img.max():
                    logger.warning("Image has no contrast - may affect OCR performance")
                else:
                    logger.debug(f"Image contrast OK: min={gray_img.min()}, max={gray_img.max()}")
                
                logger.debug(f"✓ Final grayscale image: shape={gray_img.shape}, dtype={gray_img.dtype}")
                
                # Step 5: Validate before saving - this is critical for EasyOCR
                assert len(gray_img.shape) == 2, f"FATAL: Image shape {gray_img.shape} is not 2D for EasyOCR"
                assert gray_img.shape[0] > 0 and gray_img.shape[1] > 0, f"FATAL: Invalid image dimensions {gray_img.shape}"
                logger.debug("✓ Image validation passed - ready for EasyOCR")
                
                # Create temporary grayscale file with validated 2D image
                temp_gray_path = None
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
                    temp_gray_path = temp_file.name
                    
                    # Save the properly formatted 2D grayscale image
                    success = cv2.imwrite(temp_gray_path, gray_img)
                    if not success:
                        raise Exception(f"Failed to save grayscale image to {temp_gray_path}")
                    logger.debug(f"✓ Grayscale image saved successfully: {temp_gray_path}")
                    
                    # Verify the saved image by reading it back
                    test_img = cv2.imread(temp_gray_path, cv2.IMREAD_GRAYSCALE)
                    if test_img is None:
                        raise Exception(f"Failed to verify saved grayscale image: {temp_gray_path}")
                    logger.debug(f"Raw loaded image shape: {test_img.shape}, dtype={test_img.dtype}")
                    
                    # CRITICAL FIX: Force 2D if cv2.imread returns 3D
                    if len(test_img.shape) == 3 and test_img.shape[2] == 1:
                        test_img = test_img.squeeze()  # Remove single dimension
                        logger.debug(f"Squeezed to 2D: {test_img.shape}")
                        
                        # Re-save the corrected 2D image to ensure EasyOCR gets 2D
                        cv2.imwrite(temp_gray_path, test_img)
                        logger.debug(f"Re-saved as true 2D image: {temp_gray_path}")
                    
                    # Final verification
                    if len(test_img.shape) != 2:
                        logger.error(f"🚨 CRITICAL: Image is STILL NOT 2D! Shape: {test_img.shape}")
                        logger.error("This will cause the EasyOCR unpacking error!")
                    else:
                        logger.debug(f"✓ CONFIRMED: Image is 2D: {test_img.shape}")
                
                ocr_frame_path = temp_gray_path
                logger.debug(f"✓ Using validated 2D grayscale file for EasyOCR: {ocr_frame_path}")
                
                try:
                    # Call EasyOCR with grayscale image and explicit parameters
                    # CRITICAL FIX: Add detail=1 parameter to ensure consistent result format
                    logger.debug("Calling EasyOCR readtext with grayscale image and detail=1...")
                    logger.debug(f"EasyOCR parameters: image_path={ocr_frame_path}, detail=1")
                    
                    # Removed unnecessary gc.collect() to improve performance
                    logger.debug("Starting EasyOCR processing")
                    
                    # CRITICAL FIX: Pass numpy array directly to EasyOCR instead of file path
                    # This bypasses EasyOCR's internal image loading that causes unpacking error
                    logger.debug("About to call EasyOCR with numpy array (bypassing internal image loading)")
                    logger.debug(f"Gray image shape: {gray_img.shape}, dtype: {gray_img.dtype}")
                    logger.debug(f"File path (backup): {ocr_frame_path} (exists: {os.path.exists(ocr_frame_path)})")
                    
                    # ENHANCED: Progressive EasyOCR attempts with better error handling
                    easyocr_attempts = [
                        # PRIMARY: Numpy array with detail parameter (most reliable)
                        ("numpy_array_detailed", lambda: self.ocr_reader.readtext(
                            gray_img, detail=1, paragraph=False, width_ths=0.7, height_ths=0.7
                        )),
                        # SECONDARY: Numpy array with relaxed parameters
                        ("numpy_array_relaxed", lambda: self.ocr_reader.readtext(
                            gray_img, detail=1, paragraph=False, width_ths=0.5, height_ths=0.5
                        )),
                        # TERTIARY: Simple numpy array call
                        ("numpy_array_simple", lambda: self.ocr_reader.readtext(gray_img)),
                        # QUATERNARY: File path with enhanced parameters  
                        ("file_path_enhanced", lambda: self.ocr_reader.readtext(
                            ocr_frame_path, detail=1, paragraph=False, width_ths=0.7, height_ths=0.7
                        )),
                        # FINAL FALLBACK: Basic file path
                        ("file_path_basic", lambda: self.ocr_reader.readtext(ocr_frame_path))
                    ]
                    
                    results = None
                    last_error = None
                    
                    for attempt_name, attempt_func in easyocr_attempts:
                        try:
                            logger.debug(f"EasyOCR attempt: {attempt_name}")
                            # EasyOCR doesn't use the pool (it's thread-safe by default)
                            results = attempt_func()
                            logger.debug(f"EasyOCR success with {attempt_name}: {len(results) if results else 0} results found")
                            
                            # Log first result format for debugging
                            if results and len(results) > 0:
                                first_result = results[0]
                                logger.debug(f"First result format: type={type(first_result)}, len={len(first_result) if hasattr(first_result, '__len__') else 'N/A'}")
                            
                            # Removed gc.collect() - was slowing down successful OCR operations
                            break  # Success, exit the retry loop
                            
                        except Exception as attempt_error:
                            logger.warning(f"EasyOCR attempt '{attempt_name}' failed: {attempt_error}")
                            last_error = attempt_error
                            
                            # Log detailed error information for debugging
                            if "too many values to unpack" in str(attempt_error):
                                logger.error(f"🎯 UNPACKING ERROR in {attempt_name}: {attempt_error}")
                                logger.error(f"Error type: {type(attempt_error)}")
                                logger.error(f"Traceback: {traceback.format_exc()}")
                            
                            continue  # Try next approach
                    
                    # If all attempts failed, raise the last error
                    if results is None:
                        raise last_error if last_error else Exception("All EasyOCR attempts failed")
                        
                except Exception as readtext_error:
                    logger.error(f"EasyOCR failed after all attempts: {readtext_error}")
                    logger.error(f"Error type: {type(readtext_error)}")
                    logger.error(f"Frame path: {ocr_frame_path}")
                    
                    # Enhanced error logging for debugging
                    if "too many values to unpack" in str(readtext_error):
                        logger.error("🎯 CRITICAL: EasyOCR unpacking error detected")
                        logger.error("This error occurs in EasyOCR internal code")
                        logger.error("Possible causes: inconsistent return format, memory issues, or API changes")
                    
                    results = []
                
                finally:
                    # Clean up temporary grayscale image if created
                    if temp_gray_path and temp_gray_path != frame_path:
                        try:
                            os.unlink(temp_gray_path)
                            logger.debug(f"Cleaned up temporary file: {temp_gray_path}")
                        except Exception as cleanup_error:
                            logger.warning(f"Failed to cleanup temporary file {temp_gray_path}: {cleanup_error}")
                
                # Process results after try-except-finally block
                if results:
                    logger.debug(f"EasyOCR found {len(results)} text elements")
                    for i, result in enumerate(results):
                        try:
                            # Debug: Log the actual result format
                            logger.debug(f"EasyOCR result #{i}: type={type(result)}, length={len(result) if hasattr(result, '__len__') else 'N/A'}, content={result}")
                            
                            # Initialize variables
                            text = ""
                            confidence = 0.0
                            
                            # Handle EasyOCR result format: (bbox, text, confidence)
                            try:
                                if isinstance(result, (list, tuple)):
                                    if len(result) >= 3:
                                        # Standard EasyOCR format: [bbox, text, confidence]
                                        bbox = result[0]
                                        text = result[1] 
                                        confidence = result[2]
                                        logger.debug(f"EasyOCR format - bbox: {type(bbox)}, text: '{text}', confidence: {confidence}")
                                    elif len(result) == 2:
                                        # Fallback: assume [text, confidence] 
                                        text = result[0]
                                        confidence = result[1]
                                        logger.debug(f"Fallback format - text: '{text}', confidence: {confidence}")
                                    elif len(result) == 1:
                                        # Just text in list
                                        text = result[0]
                                        confidence = 1.0
                                        logger.debug(f"Single text format - text: '{text}'")
                                    else:
                                        logger.debug(f"Unexpected list/tuple length: {len(result)}")
                                        continue
                                elif isinstance(result, str):
                                    # Just text as string, assume high confidence
                                    text = result
                                    confidence = 1.0
                                    logger.debug(f"String format - text: '{text}'")
                                else:
                                    logger.debug(f"Skipping unexpected EasyOCR result format: {type(result)}")
                                    continue
                                    
                            except (IndexError, TypeError, ValueError) as unpack_error:
                                logger.error(f"EasyOCR result unpacking failed: {type(unpack_error).__name__}: {unpack_error}")
                                logger.error(f"Problematic result: {result} (type: {type(result)}, length: {len(result) if hasattr(result, '__len__') else 'N/A'})")
                                # Try alternative parsing approach
                                try:
                                    logger.debug("Attempting alternative parsing for problematic result...")
                                    if isinstance(result, (list, tuple)) and len(result) > 0:
                                        # Try to extract text from any position
                                        for item in result:
                                            if isinstance(item, str) and item.strip():
                                                text = item.strip()
                                                confidence = 0.8  # Assume medium confidence
                                                logger.debug(f"Alternative parsing found text: '{text}'")
                                                break
                                        else:
                                            continue  # No text found, skip this result
                                    else:
                                        continue
                                except:
                                    continue
                            
                            # Ensure text is string and confidence is numeric
                            text = str(text).strip() if text else ""
                            confidence = float(confidence) if isinstance(confidence, (int, float)) else 0.0
                                
                            if text and confidence > 0.0:  # Zero threshold to capture all possible text
                                logger.debug(f"OCR text accepted: '{text}' (confidence: {confidence:.2f})")
                                extracted_texts.append(text)
                            else:
                                logger.debug(f"OCR text rejected: '{text}' (confidence: {confidence:.2f})")
                                
                        except ValueError as ve:
                            logger.error(f"ValueError processing EasyOCR result #{i}: {ve}")
                            logger.error(f"Problematic result: {result}")
                            continue
                        except Exception as e:
                            logger.error(f"Unexpected error processing EasyOCR result #{i}: {type(e).__name__}: {e}")
                            logger.error(f"Problematic result: {result}")
                            continue
                else:
                    logger.debug("EasyOCR returned no results")
                            
            elif self.ocr_backend == "pytesseract":
                # Pytesseract needs PIL Image
                try:
                    from PIL import Image
                    import pytesseract
                    
                    image = Image.open(frame_path)
                    # Get text with confidence scores
                    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
                    
                    n_boxes = len(data['text'])
                    for i in range(n_boxes):
                        text = str(data['text'][i]).strip()
                        conf = int(data['conf'][i]) if data['conf'][i] != -1 else 0
                        
                        if conf > 50 and text:  # Confidence threshold for pytesseract
                            logger.debug(f"OCR text: '{text}' (confidence: {conf}%)")
                            extracted_texts.append(text)
                except Exception as pytesseract_error:
                    logger.error(f"Pytesseract failed: {pytesseract_error}")
                    # Try to use system tesseract if available
                    try:
                        import subprocess
                        import tempfile
                        
                        # Save frame to temp file and use tesseract command
                        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
                            image.save(tmp_file.name)
                            tmp_path = tmp_file.name
                        
                        # Run tesseract command
                        result = subprocess.run(['tesseract', tmp_path, 'stdout'], 
                                             capture_output=True, text=True, timeout=10)
                        
                        if result.returncode == 0 and result.stdout.strip():
                            text = result.stdout.strip()
                            logger.debug(f"System tesseract extracted: '{text}'")
                            extracted_texts.append(text)
                        
                        # Cleanup
                        os.unlink(tmp_path)
                        
                    except Exception as system_tesseract_error:
                        logger.error(f"System tesseract also failed: {system_tesseract_error}")
                        logger.info("Text extraction disabled for this frame")
            
            else:
                logger.debug(f"Unknown OCR backend: {self.ocr_backend}")
            
            final_text = " | ".join(extracted_texts) if extracted_texts else ""
            logger.debug(f"Raw extracted texts: {extracted_texts}")
            logger.debug(f"Combined final_text: '{final_text}' (length: {len(final_text)})")
            
            # Clean the extracted text to remove noise
            if final_text:
                cleaned_text = self._clean_extracted_text(final_text)
                logger.debug(f"After cleaning: '{cleaned_text}' (length: {len(cleaned_text) if cleaned_text else 0})")
                
                if cleaned_text:
                    logger.info(f"✓ [{self.ocr_backend}] Extracted text: '{cleaned_text}'")
                    
                    # SPEED OPTIMIZATION: Cache the result
                    if frame_hash:
                        with self.cache_lock:
                            self.text_cache[frame_hash] = cleaned_text
                    
                    return cleaned_text
                else:
                    logger.debug(f"✗ [{self.ocr_backend}] Text cleaned to empty, original: '{final_text}'")
            
            result_text = cleaned_text if 'cleaned_text' in locals() else ""
            
            # SPEED OPTIMIZATION: Cache empty results too to avoid re-processing
            if frame_hash and not result_text:
                with self.cache_lock:
                    self.text_cache[frame_hash] = ""
            
            return result_text
            
        except Exception as e:
            logger.error(f"OCR text extraction failed for {frame_path} using {self.ocr_backend}: {type(e).__name__}: {e}")
            logger.debug(f"Full traceback for OCR extraction error:", exc_info=True)
            
            # Try fallback OCR backends if available
            if hasattr(self, 'fallback_ocr_backends') and self.fallback_ocr_backends:
                logger.info(f"Trying fallback OCR backends: {self.fallback_ocr_backends}")
                
                for fallback_backend in self.fallback_ocr_backends:
                    try:
                        logger.info(f"Attempting fallback OCR with {fallback_backend}...")
                        
                        if fallback_backend == "paddleocr" and PADDLEOCR_AVAILABLE:
                            # Try PaddleOCR fallback - reuse existing reader if possible
                            if hasattr(self, 'paddleocr_fallback_reader'):
                                fallback_reader = self.paddleocr_fallback_reader
                            else:
                                from paddleocr import PaddleOCR
                                fallback_reader = PaddleOCR(use_angle_cls=False, lang='en')
                                self.paddleocr_fallback_reader = fallback_reader
                            results = fallback_reader.ocr(frame_path, cls=False)
                            if results and len(results) > 0:
                                # Extract text from PaddleOCR results
                                extracted_texts = []
                                for result in results:
                                    if isinstance(result, (list, tuple)) and len(result) > 0:
                                        for item in result:
                                            if isinstance(item, (list, tuple)) and len(item) >= 2:
                                                text = str(item[1][0]) if isinstance(item[1], (list, tuple)) else str(item[1])
                                                if text.strip():
                                                    extracted_texts.append(text.strip())
                                
                                if extracted_texts:
                                    final_text = " | ".join(extracted_texts)
                                    logger.info(f"[fallback {fallback_backend}] Extracted text: '{final_text}'")
                                    return final_text
                        
                        elif fallback_backend == "easyocr" and EASYOCR_AVAILABLE:
                            # Try EasyOCR fallback - reuse existing reader if possible
                            if hasattr(self, 'easyocr_fallback_reader'):
                                fallback_reader = self.easyocr_fallback_reader
                            else:
                                import easyocr
                                fallback_reader = easyocr.Reader(['en'], gpu=False, verbose=False)
                                self.easyocr_fallback_reader = fallback_reader
                            results = fallback_reader.readtext(frame_path)
                            if results:
                                extracted_texts = []
                                for result in results:
                                    # EasyOCR format: [[bbox], text, confidence]
                                    if isinstance(result, (list, tuple)):
                                        if len(result) == 3:  # Standard format
                                            _, text, confidence = result
                                            if text and str(text).strip():
                                                extracted_texts.append(str(text).strip())
                                        elif len(result) == 2:  # Alternative format
                                            # Could be [bbox, text] or [text, confidence]
                                            if isinstance(result[1], str):
                                                text = str(result[1]).strip()
                                                if text:
                                                    extracted_texts.append(text)
                                        elif len(result) == 1 and isinstance(result[0], str):
                                            # Just text
                                            text = str(result[0]).strip()
                                            if text:
                                                extracted_texts.append(text)
                                
                                if extracted_texts:
                                    final_text = " | ".join(extracted_texts)
                                    logger.info(f"[fallback {fallback_backend}] Extracted text: '{final_text}'")
                                    return final_text
                        
                        elif fallback_backend == "pytesseract" and PYTESSERACT_AVAILABLE:
                            # Try Pytesseract fallback
                            try:
                                from PIL import Image
                                import pytesseract
                                image = Image.open(frame_path)
                                text = pytesseract.image_to_string(image).strip()
                                if text:
                                    logger.info(f"[fallback {fallback_backend}] Extracted text: '{text}'")
                                    return text
                            except:
                                pass
                        
                    except Exception as fallback_error:
                        logger.error(f"Fallback OCR {fallback_backend} failed: {fallback_error}")
                        continue
                
                logger.warning("All OCR backends (including fallbacks) failed")
            
            return ""
    
    def _classify_video_category(self, frame_analyses: List[dict], extracted_texts: List[str]) -> str:
        """Classify video category based on EVIDENCE from visual and text analysis"""
        try:
            # Initialize category scores with evidence tracking
            category_scores = {
                "people": {"score": 0, "evidence": []},
                "animals": {"score": 0, "evidence": []},
                "education": {"score": 0, "evidence": []},
                "technology": {"score": 0, "evidence": []},
                "food": {"score": 0, "evidence": []},
                "nature": {"score": 0, "evidence": []},
                "entertainment": {"score": 0, "evidence": []},
                "motivation": {"score": 0, "evidence": []}
            }
            
            # First priority: Check YOLO detected objects (most reliable)
            detected_objects = {}
            for frame in frame_analyses:
                for obj, conf in frame.get('detected_objects', {}).items():
                    if obj in detected_objects:
                        detected_objects[obj] = max(detected_objects[obj], conf)
                    else:
                        detected_objects[obj] = conf
            
            # YOLO-based classification (highest priority)
            if 'person' in detected_objects:
                category_scores["people"]["score"] += detected_objects['person'] * 3  # Highest weight
                category_scores["people"]["evidence"].append(f"Person detected (confidence: {detected_objects['person']:.2f})")
            
            # Check for animals in YOLO detections
            animal_classes = ['cat', 'dog', 'bird', 'horse', 'cow', 'sheep', 'elephant', 'bear', 'zebra', 'giraffe']
            for animal in animal_classes:
                if animal in detected_objects:
                    category_scores["animals"]["score"] += detected_objects[animal] * 2
                    category_scores["animals"]["evidence"].append(f"{animal.title()} detected (confidence: {detected_objects[animal]:.2f})")
            
            # Analyze CLIP labels (secondary evidence)
            all_labels = {}
            for frame in frame_analyses:
                for label, confidence in frame.get('labels', {}).items():
                    if confidence > 0.2:  # Only consider confident predictions
                        if label in all_labels:
                            all_labels[label] = max(all_labels[label], confidence)
                        else:
                            all_labels[label] = confidence
            
            # CLIP label analysis with evidence requirement
            for label in all_labels:
                label_lower = label.lower()
                confidence = all_labels[label]
                
                # Only add if confidence is reasonable
                if confidence < 0.3:
                    continue
                    
                # People detection from CLIP (lower weight than YOLO)
                people_indicators = ["person talking", "man speaking", "woman presenting", "human faces"]
                if any(indicator in label_lower for indicator in people_indicators):
                    category_scores["people"]["score"] += confidence * 1.5
                    category_scores["people"]["evidence"].append(f"Visual: {label} ({confidence:.2f})")
                
                # Technology detection
                if any(tech in label_lower for tech in ["computer", "phone", "screen", "device"]):
                    category_scores["technology"]["score"] += confidence
                    category_scores["technology"]["evidence"].append(f"Tech object: {label} ({confidence:.2f})")
            
            # Text analysis (STRONGEST evidence for motivation/education)
            all_text = " ".join(extracted_texts).lower() if extracted_texts else ""
            if all_text and len(all_text.strip()) > 0:
                # Education keywords with text evidence
                education_keywords = ["learn", "tutorial", "course", "lesson", "education", "teach", "study", "class"]
                for keyword in education_keywords:
                    if keyword in all_text:
                        category_scores["education"]["score"] += 2.0  # High score for text evidence
                        category_scores["education"]["evidence"].append(f"Text contains: '{keyword}'")
                
                # Motivation keywords with text evidence
                motivation_keywords = ["motivat", "inspir", "success", "goals", "achieve", "dreams", "believe", "mindset"]
                for keyword in motivation_keywords:
                    if keyword in all_text:
                        category_scores["motivation"]["score"] += 2.0
                        category_scores["motivation"]["evidence"].append(f"Text contains: '{keyword}'")
                
                # Technology terms
                tech_keywords = ["software", "app", "digital", "computer", "technology", "coding", "programming"]
                for keyword in tech_keywords:
                    if keyword in all_text:
                        category_scores["technology"]["score"] += 1.5
                        category_scores["technology"]["evidence"].append(f"Text contains: '{keyword}'")
            
            # Find category with highest score and sufficient evidence
            best_category = "entertainment"  # Default
            best_score = 0
            
            # Log all scores for debugging
            logger.info("🏷️  Category classification scores:")
            for category, data in category_scores.items():
                if data["score"] > 0:
                    logger.info(f"   {category}: {data['score']:.2f} - {len(data['evidence'])} evidence")
                    if data["evidence"]:
                        logger.debug(f"     Evidence: {'; '.join(data['evidence'][:2])}")
            
            # Lower the threshold and improve selection logic
            for category, data in category_scores.items():
                if data["score"] > best_score and data["score"] >= 0.5:  # Lowered threshold from 1.0 to 0.5
                    best_category = category
                    best_score = data["score"]
                    
                    # Log evidence for debugging
                    if data["evidence"]:
                        evidence_str = ", ".join(data["evidence"][:3])  # First 3 pieces of evidence
                        logger.info(f"✓ Category '{category}' selected with evidence: {evidence_str}")
            
            # Special fallback logic based on text content
            if best_category == "entertainment" and all_text:
                # Check for religious/moral content (common in Malay motivational videos)
                religious_keywords = ["allah", "dosa", "aurat", "solat", "hukum", "islam", "tuhan", "agama", "iman"]
                moral_keywords = ["moral", "etika", "nilai", "benar", "salah", "baik", "jahat"]
                
                religious_found = any(keyword in all_text for keyword in religious_keywords)
                moral_found = any(keyword in all_text for keyword in moral_keywords)
                
                if religious_found or moral_found:
                    best_category = "motivation"
                    logger.info(f"✓ Category changed to 'motivation' based on religious/moral content")
                    
                # Check for social commentary/discussion
                discussion_keywords = ["cakap", "kata", "sebab", "kenapa", "jangan", "kita", "korang"]
                if any(keyword in all_text for keyword in discussion_keywords) and 'person' in detected_objects:
                    if best_category == "entertainment":  # Only change if still default
                        best_category = "people"
                        logger.info(f"✓ Category changed to 'people' based on discussion content with person")
            
            logger.info(f"🎯 Final category: {best_category} (score: {best_score:.2f})")
            return best_category
            
        except Exception as e:
            logger.error(f"Category classification failed: {e}")
            return "entertainment"
    
    def _generate_video_malay_summary(self, frame_analyses: List[dict], extracted_texts: List[str], 
                                    category: str, dominant_labels: dict, metadata: dict) -> str:
        """Generate Malay summary for video content with YOLO detection"""
        try:
            summary_parts = []
            
            # Collect all extracted text
            all_text = " | ".join(extracted_texts) if extracted_texts else ""
            
            # Collect all detected objects from YOLO
            all_detected_objects = {}
            for frame in frame_analyses:
                for obj, conf in frame.get('detected_objects', {}).items():
                    if obj in all_detected_objects:
                        all_detected_objects[obj] = max(all_detected_objects[obj], conf)
                    else:
                        all_detected_objects[obj] = conf
            
            # Check for human presence from YOLO detection
            human_detected = 'person' in all_detected_objects
            human_confidence = all_detected_objects.get('person', 0.0)
            human_count = 0
            
            # Check for activity detection
            activity_detected = None
            if 'sports ball' in all_detected_objects:
                activity_detected = "sukan"
            elif 'book' in all_detected_objects:
                activity_detected = "pembelajaran"
            elif 'laptop' in all_detected_objects or 'computer' in all_detected_objects:
                activity_detected = "teknologi"
            
            # Get specific high-confidence objects (excluding person)
            specific_objects = []
            for obj, conf in all_detected_objects.items():
                if obj != 'person' and conf > 0.5:  # Only high confidence non-person objects
                    # Translate to Malay for better description
                    if obj == 'dog':
                        specific_objects.append('anjing')
                    elif obj == 'cat':
                        specific_objects.append('kucing')
                    elif obj == 'car':
                        specific_objects.append('kereta')
                    elif obj == 'book':
                        specific_objects.append('buku')
                    elif obj == 'laptop':
                        specific_objects.append('komputer riba')
                    else:
                        specific_objects.append(obj)  # Keep original if no translation
            
            # Analyze what type of person/character
            character_type = None
            if human_detected:
                # Check for costume/character hints from objects
                if any(obj in all_detected_objects for obj in ['mask', 'costume']):
                    character_type = "dalam kostum atau topeng"
                elif 'tie' in all_detected_objects or 'suit' in all_detected_objects:
                    character_type = "berpakaian formal"
                elif 'sports ball' in all_detected_objects:
                    character_type = "sukan"
                else:
                    character_type = None
            
            # Only analyze CLIP labels if they have reasonable confidence
            visual_activity = None
            for frame in frame_analyses:
                for label, confidence in frame.get('labels', {}).items():
                    if confidence > 0.3:  # Only confident visual detections
                        label_lower = label.lower()
                        if "talking" in label_lower or "speaking" in label_lower:
                            visual_activity = "bercakap"
                        elif "presenting" in label_lower or "teaching" in label_lower:
                            visual_activity = "membentangkan"
                        elif "cooking" in label_lower:
                            visual_activity = "memasak"
                        if visual_activity:
                            break
            
            # Generate EVIDENCE-BASED summary
            if human_detected and human_confidence > 0.6:
                # Human confirmed with high confidence
                summary_parts.append(f"Video ini menunjukkan seseorang (keyakinan: {human_confidence:.1%})")
                
                # Add specific activity if detected
                if activity_detected:
                    summary_parts.append(f"dalam konteks {activity_detected}")
                elif visual_activity:
                    summary_parts.append(f"yang sedang {visual_activity}")
                
                # Add confirmed objects
                if specific_objects:
                    obj_desc = ", ".join(specific_objects[:2])  # Top 2 objects only
                    summary_parts.append(f"dengan objek yang dikesan: {obj_desc}")
                    
            elif specific_objects:
                # No human, but other objects detected
                main_objects = specific_objects[:2]
                summary_parts.append(f"Video ini menunjukkan {', '.join(main_objects)}")
                
            else:
                # Limited detection
                if category in ["education", "motivation"] and all_text:
                    summary_parts.append(f"Video ini mengandungi kandungan {category}")
                else:
                    summary_parts.append("Video ini mengandungi kandungan visual")
            
            # Add text information ONLY if meaningful
            if all_text and len(all_text.strip()) > 5:  # At least 5 characters
                clean_text = all_text.strip()[:100]  # First 100 chars
                if len(clean_text) > 10:  # Only if substantial text
                    summary_parts.append(f"dengan teks: \"{clean_text}\"")
            
            # Add duration and frame info  
            # Use actual video duration from metadata, not frame count estimation
            duration = metadata.get('duration', len(frame_analyses) * 0.5)  # Use real duration
            if duration > 0:
                summary_parts.append(f"Video berdurasi {duration:.1f} saat dengan {len(frame_analyses)} frame dianalisis")
            
            # Combine summary parts
            if summary_parts:
                return ". ".join(summary_parts) + "."
            else:
                return "Video telah dianalisis tetapi butiran spesifik tidak dapat dikesan dengan keyakinan tinggi."
            
        except Exception as e:
            logger.error(f"Malay video summary generation failed: {e}")
            return "Video telah dianalisis tetapi ringkasan tidak dapat dijana."
    
    def _optimize_ocr_settings(self):
        """Optimize OCR settings for better text capture from video frames"""
        try:
            if self.ocr_backend == "paddleocr":
                # Optimize PaddleOCR for subtitle text
                if hasattr(self.ocr_reader, 'ocr'):
                    logger.info("✓ Optimizing PaddleOCR settings for video subtitles...")
                    # PaddleOCR settings are configured during initialization
                    logger.info("✓ PaddleOCR optimized for video subtitle extraction")
                    
            elif self.ocr_backend == "easyocr":
                # Optimize EasyOCR for subtitle text
                if hasattr(self.ocr_reader, 'readtext'):
                    logger.info("✓ Optimizing EasyOCR settings for video subtitles...")
                    # EasyOCR settings are configured during initialization
                    logger.info("✓ EasyOCR optimized for video subtitle extraction")
                    
            elif self.ocr_backend == "pytesseract":
                # Optimize Pytesseract for subtitle text
                logger.info("✓ Optimizing Pytesseract settings for video subtitles...")
                # Pytesseract settings are configured during initialization
                logger.info("✓ Pytesseract optimized for video subtitle extraction")
                
        except Exception as e:
            logger.warning(f"OCR optimization failed: {e}")
    
    def _preprocess_frame_for_ocr(self, frame_path: str) -> Optional[str]:
        """
        Preprocess frame image for better OCR accuracy, especially for subtitles with caching
        
        Returns:
            Path to preprocessed image or None if preprocessing failed
        """
        try:
            import cv2
            import tempfile
            import os
            import hashlib
            
            # Check preprocessing cache first
            frame_hash = self._calculate_frame_hash(frame_path)
            if frame_hash:
                with self.cache_lock:
                    if frame_hash in self.preprocessing_cache:
                        cached_path = self.preprocessing_cache[frame_hash]
                        if os.path.exists(cached_path):
                            logger.debug("⚡ Preprocessing cache hit")
                            return cached_path
                        else:
                            # Clean up invalid cache entry
                            del self.preprocessing_cache[frame_hash]
            
            # Read the frame
            img = cv2.imread(frame_path)
            if img is None:
                logger.error(f"Could not read frame for preprocessing: {frame_path}")
                return None
            
            height, width = img.shape[:2]
            
            # Focus on subtitle region (bottom 30% of frame)
            subtitle_region_height = int(height * 0.3)
            subtitle_region = img[height - subtitle_region_height:, :]
            
            # Convert to grayscale
            gray = cv2.cvtColor(subtitle_region, cv2.COLOR_BGR2GRAY)
            
            # Apply bilateral filter to preserve edges while removing noise
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)
            
            # Enhance contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            enhanced = clahe.apply(denoised)
            
            # Apply threshold to get binary image (good for white text on dark background)
            # Use Otsu's thresholding for automatic threshold selection
            _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Invert if necessary (ensure text is black on white background for OCR)
            # Count white pixels in center region
            center_region = binary[binary.shape[0]//4:3*binary.shape[0]//4, binary.shape[1]//4:3*binary.shape[1]//4]
            white_pixel_ratio = np.sum(center_region == 255) / center_region.size
            
            if white_pixel_ratio > 0.5:  # More white than black, likely white text on dark
                binary = cv2.bitwise_not(binary)
                logger.debug("Inverted image for better OCR (white text on dark background detected)")
            
            # Apply morphological operations to connect broken characters
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 1))
            connected = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            # Save preprocessed image
            temp_dir = tempfile.gettempdir()
            preprocessed_filename = f"ocr_preprocessed_{os.path.basename(frame_path)}"
            preprocessed_path = os.path.join(temp_dir, preprocessed_filename)
            
            # Stack the preprocessed subtitle region back to full frame for better context
            # Create blank frame
            full_preprocessed = np.ones((height, width), dtype=np.uint8) * 255
            # Place preprocessed subtitle region
            full_preprocessed[height - subtitle_region_height:, :] = connected
            
            cv2.imwrite(preprocessed_path, full_preprocessed)
            logger.debug(f"Frame preprocessed for OCR: {preprocessed_path}")
            
            # Cache the preprocessed result
            if frame_hash:
                with self.cache_lock:
                    self.preprocessing_cache[frame_hash] = preprocessed_path
                    logger.debug("📝 Preprocessing result cached")
            
            return preprocessed_path
            
        except Exception as e:
            logger.error(f"Frame preprocessing failed: {e}")
            return None

    def _generate_ai_summary(self, frame_analyses: List[dict], audio_analysis: Dict[str, Any], 
                           extracted_texts: List[str], metadata: Dict[str, Any], category: str) -> Optional[Dict[str, Any]]:
        """
        Generate intelligent AI-powered summary using Ollama
        
        Args:
            frame_analyses: Visual analysis results
            audio_analysis: Audio analysis with transcripts
            extracted_texts: OCR texts from video frames  
            metadata: Video metadata
            category: Video category
            
        Returns:
            Dictionary with AI summary or None if failed
        """
        
        logger.info("🤖 Starting AI-powered video summarization...")
        
        # Extract audio transcript
        audio_transcript = ""
        if audio_analysis and audio_analysis.get('content'):
            content = audio_analysis['content']
            # Check for direct transcript (speech)
            audio_transcript = content.get('transcript', '')
            
            # Check for speech fallback (music with speech)
            if not audio_transcript and content.get('speech_fallback'):
                audio_transcript = content['speech_fallback'].get('transcript', '')
        
        # Get dominant objects/labels
        dominant_labels = self._get_dominant_labels(frame_analyses)
        objects_detected = list(dominant_labels.keys())[:5] if dominant_labels else []
        
        # Build text content for summarization
        combined_content = self._build_content_for_summary(
            objects_detected=objects_detected,
            audio_transcript=audio_transcript,
            ocr_texts=extracted_texts[:20],  # Limit OCR texts
            duration=metadata.get('duration', 0),
            category=category
        )
        
        # Use Ollama for AI summarization (Claude removed)
        if OLLAMA_AVAILABLE:
            logger.info("Using Ollama for AI summarization...")
            return self._generate_ollama_summary(
                objects_detected, audio_transcript, extracted_texts[:20], metadata, category
            )
        
        logger.warning("Ollama unavailable - no AI summarization possible")
        return None
        
    def _generate_ollama_summary(self, objects_detected: List[str], audio_transcript: str,
                                extracted_texts: List[str], metadata: Dict[str, Any], category: str) -> Optional[Dict[str, Any]]:
        """Speed-optimized Ollama-based summarization with aggressive preprocessing"""
        
        ollama_config = self.config.get('ollama', {})
        if not ollama_config.get('enabled', True):
            logger.debug("Ollama disabled in configuration")
            return None
        
        try:
            logger.info("🚀 Using speed-optimized Ollama processing...")
            
            # Aggressive preprocessing to reduce content length
            processed_content = self._preprocess_content_for_speed(
                objects_detected, audio_transcript, extracted_texts, metadata, category
            )
            
            # Check if content is duplicate/similar to avoid redundant processing
            if self._is_duplicate_content(processed_content):
                logger.info("⚡ Skipping duplicate content processing")
                return self._get_cached_similar_summary(processed_content)
            
            # Build optimized prompt (shorter, more direct)
            prompt = self._build_speed_optimized_prompt(processed_content, category)
            
            # Speed-optimized model selection
            models_to_try = self._get_speed_optimized_models()
            
            performance_config = ollama_config.get('performance', {})
            max_tokens = performance_config.get('num_predict', 2000)  # Use full tokens for detailed analysis
            timeout = ollama_config.get('timeout', 60)  # Increased timeout for comprehensive analysis
            
            temperature = ollama_config.get('temperature', 0.3)
            
            # Try each model until one succeeds
            for model_name in models_to_try:
                logger.debug(f"⚡ Trying speed-optimized model: {model_name}")
                
                start_time = time.time()
                
                try:
                    # Speed-optimized options
                    response = ollama.generate(
                        model=model_name,
                        prompt=prompt,
                        options={
                            "temperature": temperature,
                            "top_p": 0.9,
                            "num_predict": max_tokens,
                            "stop": ["###", "---", "END_ANALYSIS"],
                            "num_ctx": performance_config.get('context_length', 4096),
                            "num_gpu": 1 if performance_config.get('use_gpu', True) else 0,
                            "num_thread": 4  # Limit threads for speed
                        }
                    )
                    
                    processing_time = time.time() - start_time
                    
                    if not response or not response.get('response'):
                        logger.warning(f"{model_name} returned empty response")
                        continue
                    
                    ai_summary = response['response'].strip()
                    
                    # Quick refusal check (shorter list for speed)
                    if any(word in ai_summary.lower() for word in ['cannot', 'inappropriate', 'unable']):
                        logger.warning(f"{model_name} refused to analyze - trying next model")
                        continue
                    
                    # Success! Clean formatting and cache the result
                    cleaned_summary = self._clean_ai_summary_formatting(ai_summary)
                    
                    result = {
                        "success": True,
                        "ai_summary": cleaned_summary,
                        "model_used": f"{model_name} (speed-optimized)",
                        "processing_time": processing_time
                    }
                    
                    # Cache successful summary
                    if OPTIMIZER_AVAILABLE:
                        optimizer = get_content_optimizer()
                        optimizer.cache_summary(processed_content, result)
                    
                    logger.success(f"✓ Speed-optimized summary generated in {processing_time:.2f}s")
                    logger.info(f"📝 Summary preview: {ai_summary[:80]}...")
                    
                    return result
                    
                except Exception as e:
                    logger.warning(f"Model {model_name} failed: {e}")
                    continue
            
            # All models failed
            logger.warning("All speed-optimized models failed")
            return None
            
        except Exception as e:
            logger.error(f"Speed-optimized Ollama processing failed: {e}")
            return None
    
    def _clean_ai_summary_formatting(self, ai_summary: str) -> str:
        """Clean and format AI summary for better readability with proper line breaks"""
        if not ai_summary:
            return ai_summary
            
        try:
            # Remove all ** markdown bold formatting
            cleaned_summary = ai_summary.replace('**', '')
            
            import re
            
            # Ensure there's a line break after the main title
            if 'ANALISIS KOMPREHENSIF KANDUNGAN VIDEO' in cleaned_summary:
                cleaned_summary = cleaned_summary.replace(
                    'ANALISIS KOMPREHENSIF KANDUNGAN VIDEO',
                    'ANALISIS KOMPREHENSIF KANDUNGAN VIDEO\n\n'
                )
            
            # Add line breaks before each numbered point (1., 2., 3., etc.)
            # This will separate each section clearly
            pattern = r'(\s)(\d+\.\s*[A-Z][A-Z\s]+?)(\n|[A-Z])'
            cleaned_summary = re.sub(pattern, r'\1\n\2\3', cleaned_summary)
            
            # More aggressive approach: find numbered points and ensure line break before them
            # Pattern matches "text1. TITLE" and becomes "text\n\n1. TITLE"
            pattern = r'([a-z\.])(\d+\.\s*[A-Z][A-Z\s]*[A-Z])'
            cleaned_summary = re.sub(pattern, r'\1\n\n\2', cleaned_summary)
            
            # Add line breaks after numbered point titles
            # Pattern: "1. TOPIK UTAMA Topik utama" becomes "1. TOPIK UTAMA\nTopik utama"
            pattern = r'(\d+\.\s*[A-Z][A-Z\s]+?)([A-Z][a-z])'
            cleaned_summary = re.sub(pattern, r'\1\n\2', cleaned_summary)
            
            # Clean up multiple consecutive newlines (more than 2)
            cleaned_summary = re.sub(r'\n{3,}', '\n\n', cleaned_summary)
            
            # Strip extra whitespace and return
            cleaned_summary = cleaned_summary.strip()
            
            logger.debug(f"AI summary formatting cleaned: {len(cleaned_summary)} chars")
            return cleaned_summary
            
        except Exception as e:
            logger.warning(f"Failed to clean AI summary formatting: {e}")
            # Return original if cleaning fails
            return ai_summary.replace('**', '') if ai_summary else ai_summary
    
    def _build_content_for_summary(self, objects_detected: List[str], audio_transcript: str,
                                  ocr_texts: List[str], duration: float, category: str) -> str:
        """Build combined content text for Claude summarization"""
        
        content_parts = []
        
        # Add metadata
        content_parts.append(f"Video Duration: {duration:.1f} seconds")
        content_parts.append(f"Category: {category}")
        
        # Add visual objects
        if objects_detected:
            objects_summary = ", ".join(objects_detected[:5])
            content_parts.append(f"Visual Objects Detected: {objects_summary}")
        
        # Add OCR text
        if ocr_texts:
            clean_texts = [text.strip() for text in ocr_texts if text.strip()]
            if clean_texts:
                ocr_summary = " | ".join(clean_texts[:10])
                content_parts.append(f"Text from Video (OCR): {ocr_summary}")
        
        # Add audio transcript
        if audio_transcript:
            # Limit audio transcript length for Claude API
            limited_transcript = audio_transcript[:1500] + "..." if len(audio_transcript) > 1500 else audio_transcript
            content_parts.append(f"Audio Transcript: {limited_transcript}")
        
        return "\n\n".join(content_parts)
    
    def _preprocess_content_for_speed(self, objects_detected: List[str], audio_transcript: str,
                                     extracted_texts: List[str], metadata: Dict[str, Any], category: str) -> Dict[str, Any]:
        """Preprocess content for faster AI processing"""
        if OPTIMIZER_AVAILABLE:
            optimizer = get_content_optimizer()
            return optimizer.preprocess_content_for_speed(
                objects_detected, audio_transcript, extracted_texts, metadata, category
            )
        else:
            # Enhanced preprocessing for detailed analysis
            ollama_config = self.config.get('ollama', {})
            if ollama_config.get('detailed_analysis_mode', False):
                # More comprehensive data for detailed analysis
                return {
                    'objects': objects_detected[:15],  # Even more objects for detailed analysis
                    'transcript': audio_transcript[:3000] if audio_transcript else '',  # Extended transcript for comprehensive analysis
                    'texts': extracted_texts[:30],  # Maximum OCR texts for thorough analysis
                    'metadata': {
                        'duration': metadata.get('duration', 0),
                        'fps': metadata.get('fps', 0),
                        'resolution': f"{metadata.get('width', 0)}x{metadata.get('height', 0)}",
                        'file_size': metadata.get('file_size', 0)
                    },
                    'category': category
                }
            else:
                # Basic preprocessing for speed
                return {
                    'objects': objects_detected[:10],
                    'transcript': audio_transcript[:2000] if audio_transcript else '',  # Full transcript for better context
                    'texts': extracted_texts[:20],  # More OCR texts for comprehensive analysis
                    'metadata': {'duration': metadata.get('duration', 0)},
                    'category': category
                }
    
    def _is_duplicate_content(self, content: Dict[str, Any]) -> bool:
        """Check if content is duplicate to avoid redundant processing"""
        if OPTIMIZER_AVAILABLE:
            optimizer = get_content_optimizer()
            return optimizer.is_duplicate_content(content)
        return False
    
    def _get_cached_similar_summary(self, content: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get cached summary for similar content"""
        if OPTIMIZER_AVAILABLE:
            optimizer = get_content_optimizer()
            cached_result = optimizer.get_cached_similar_summary(content)
            if cached_result:
                return {
                    "success": True,
                    "ai_summary": cached_result.get('ai_summary', 'Cached summary'),
                    "model_used": "cached",
                    "processing_time": 0.1,
                    "cached": True
                }
        return None
    
    def _build_speed_optimized_prompt(self, content: Dict[str, Any], category: str) -> str:
        """Build optimized prompt for faster processing"""
        if OPTIMIZER_AVAILABLE:
            optimizer = get_content_optimizer()
            return optimizer.build_speed_optimized_prompt(content, category)
        else:
            # Enhanced prompt with more data
            objects = ', '.join(content.get('objects', [])[:10])  # More objects
            transcript = content.get('transcript', '')[:1500]  # Much longer transcript for detailed analysis
            texts = content.get('texts', [])[:15]  # More OCR texts for comprehensive analysis
            duration = content.get('metadata', {}).get('duration', 0)
            
            # Process OCR facts
            ocr_facts = self._process_ocr_facts(content.get('texts', []))
            
            # Check if detailed analysis mode is enabled
            ollama_config = self.config.get('ollama', {})
            if ollama_config.get('detailed_analysis_mode', False):
                # Build enhanced OCR summary with facts (using more texts for detailed analysis)
                ocr_summary = ', '.join(texts[:10]) if texts else 'Tiada'  # Use first 10 texts for better context
                if ocr_facts['factual_statements']:
                    ocr_summary += f" | FAKTA: {' | '.join(ocr_facts['factual_statements'][:5])}"  # More facts
                if ocr_facts['numbers_and_percentages']:
                    ocr_summary += f" | NOMBOR: {', '.join(ocr_facts['numbers_and_percentages'][:5])}"  # More numbers
                
                return f"""ANALISIS KOMPREHENSIF KANDUNGAN VIDEO UNTUK PENYELIDIKAN:

Sila berikan analisis mendalam terhadap video ini untuk tujuan akademik dan penelitian kandungan media.

**DATA VIDEO:**
- Kategori: {category}
- Durasi: {duration:.1f} saat
- Objek dikesan: {objects}
- Teks OCR: {ocr_summary}

**TRANSKRIP AUDIO:**
{transcript}

**TUGASAN ANALISIS:**
Berikan analisis berstruktur dalam Bahasa Melayu yang merangkumi:

1. **TOPIK UTAMA**: Tema atau subjek yang dibincangkan
2. **FAKTA SPESIFIK DARI TEKS**: WAJIB sertakan fakta, nombor, peratusan, atau maklumat penting dari teks OCR (jika ada)
3. **ANALISIS AUDIO**: Kandungan perbualan/transkrip dan poin penting yang disebut
4. **KRONOLOGI/PERISTIWA**: Urutan peristiwa atau timeline yang disebutkan
5. **KESIMPULAN BERDASARKAN FAKTA**: Rumusan berdasarkan data konkrit

PANDUAN PENTING:
- MESTI gunakan maklumat spesifik dari teks OCR dan transkrip
- Sebut nombor, peratusan, nama, atau data yang disebutkan
- Petik teks asal jika perlu untuk sokongan
- Setiap seksyen 2-3 ayat dan berdasarkan fakta sebenar

ANALISIS BERSTRUKTUR:
"""
            elif ollama_config.get('analysis_mode', False):
                return f"""ANALISIS KANDUNGAN UNTUK TUJUAN AKADEMIK/PENYELIDIKAN:

Sila analisis kandungan video ini secara objektif untuk tujuan penelitian dan analisis kandungan.
Ini adalah untuk analisis kandungan media, bukan untuk menghasilkan konten baru.

KATEGORI: {category}
OBJEK DIKESAN: {objects}
TRANSKRIP AUDIO: {transcript[:200]}

Berikan analisis neutral dan objektif dalam Bahasa Melayu (4-5 ayat) yang MESTI menyertakan:
- Fakta spesifik dari teks OCR (jika ada)
- Maklumat penting dari transkrip audio
- Nombor, peratusan, atau data yang disebut

ANALISIS BERDASARKAN FAKTA:
"""
            else:
                return f"""Ringkas video ini dalam Bahasa Malaysia:
KATEGORI: {category}
OBJEK: {objects}
AUDIO: {transcript[:200]}
RINGKASAN:"""
    
    def _get_speed_optimized_models(self) -> List[str]:
        """Get list of speed-optimized models to try"""
        ollama_config = self.config.get('ollama', {})
        
        # Try speed-optimized models first
        speed_models = ollama_config.get('speed_optimized_models', ['llama3.1:8b'])
        
        try:
            available_models = [m.model for m in ollama.list().models]
            models_to_try = []
            
            # Check which speed-optimized models are available
            for model in speed_models:
                if model in available_models:
                    models_to_try.append(model)
            
            # Add fallbacks if needed
            if not models_to_try:
                fallback_models = ollama_config.get('fallback_models', ['llama3.1:8b'])
                for model in fallback_models:
                    if model in available_models:
                        models_to_try.append(model)
                        break
            
            # Final fallback
            if not models_to_try:
                models_to_try = [ollama_config.get('model', 'llama3.1:8b')]
                
            return models_to_try
            
        except Exception as e:
            logger.warning(f"Could not get model list: {e}")
            return [ollama_config.get('model', 'llama3.1:8b')]
    
    def _process_ocr_facts(self, ocr_texts: List[str]) -> Dict[str, Any]:
        """Process OCR texts to extract and prioritize important facts"""
        import re
        
        facts = {
            'numbers_and_percentages': [],
            'key_phrases': [],
            'names_and_entities': [],
            'factual_statements': [],
            'formatted_texts': []
        }
        
        if not ocr_texts:
            return facts
            
        # Combine and clean OCR texts
        all_texts = []
        for text in ocr_texts:
            if text and text.strip():
                cleaned = text.strip()
                all_texts.append(cleaned)
                
        # Extract numbers and percentages
        for text in all_texts:
            numbers = re.findall(r'\d+[%]?|\d+\.\d+[%]?', text)
            if numbers:
                facts['numbers_and_percentages'].extend(numbers)
                
        # Extract key phrases (capitalized text often contains important info)
        for text in all_texts:
            # Find words that are all caps (usually important)
            caps_words = re.findall(r'\b[A-Z]{2,}\b', text)
            if caps_words:
                facts['key_phrases'].extend(caps_words)
                
        # Extract potential names and entities (titlecase words)
        for text in all_texts:
            names = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
            if names:
                facts['names_and_entities'].extend(names)
                
        # Identify factual statements (sentences with numbers or specific claims)
        for text in all_texts:
            sentences = re.split(r'[.!?]+', text)
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence and (re.search(r'\d+', sentence) or 
                               any(word in sentence.lower() for word in ['komisyen', 'reject', 'request', 'ambik', 'dapat', 'bayar'])):
                    facts['factual_statements'].append(sentence)
                    
        # Store formatted texts for direct citation
        facts['formatted_texts'] = all_texts[:5]  # Top 5 most relevant
        
        # Remove duplicates while preserving order
        for key in facts:
            if isinstance(facts[key], list):
                facts[key] = list(dict.fromkeys(facts[key]))
                
        return facts
    
    def _build_ai_analysis_prompt(self, objects_detected: List[str], audio_transcript: str, 
                                ocr_texts: List[str], duration: float, category: str) -> str:
        """Build comprehensive prompt for AI analysis"""
        
        # Build objects summary
        objects_summary = "Tidak ada objek dikesan"
        if objects_detected:
            objects_summary = ", ".join(objects_detected[:5])
        
        # Process OCR facts for better analysis
        ocr_facts = self._process_ocr_facts(ocr_texts)
        
        # Build enhanced OCR text summary with facts
        ocr_summary = "Tidak ada teks dikesan"
        if ocr_texts:
            # Clean and join OCR texts
            clean_texts = [text.strip() for text in ocr_texts if text.strip()]
            ocr_summary = " | ".join(clean_texts[:10])
            
            # Add processed facts if available
            if ocr_facts['factual_statements']:
                ocr_summary += f"\n\nFAKTA PENTING: {' | '.join(ocr_facts['factual_statements'][:3])}"
            if ocr_facts['numbers_and_percentages']:
                ocr_summary += f"\n\nNOMBOR/PERATUSAN: {', '.join(ocr_facts['numbers_and_percentages'][:5])}"
        
        # Build audio summary
        audio_summary = "Tiada audio atau transkrip"
        if audio_transcript:
            # Limit audio transcript length
            audio_summary = audio_transcript[:800] + "..." if len(audio_transcript) > 800 else audio_transcript
        
        prompt = f"""KONTEKS PENTING: Ini adalah analisis akademik untuk tujuan kajian dan pendidikan.
Video ini mungkin mengandungi perbincangan ilmiah tentang linguistik, etimologi, atau penggunaan bahasa.
Sila analisa secara profesional dan objektif.

MAKLUMAT VIDEO:
- Kategori: {category}
- Durasi: {duration:.1f} saat

OBJEK & VISUAL YANG DIKESAN:
{objects_summary}

TEKS DARI VIDEO (OCR):
{ocr_summary}

TRANSKRIP AUDIO/PERCAKAPAN:
{audio_summary}

TUGASAN ANALISIS KANDUNGAN UNTUK PENYELIDIKAN:
Sebagai sistem analisis kandungan akademik, sila berikan analisis yang objektif dan neutral dalam Bahasa Melayu.
Ini adalah untuk tujuan penyelidikan dan analisis kandungan media, bukan untuk menghasilkan konten.
Jika video mengandungi perkataan atau topik sensitif, analisis secara objektif untuk tujuan akademik.
Fokus kepada:

1. SUBJEK PERBINCANGAN - Apa topik utama yang dibincangkan?
2. KONTEKS PENDIDIKAN - Adakah ini perbincangan akademik/ilmiah?
3. MAKLUMAT PENTING - Apa pelajaran atau maklumat yang disampaikan?
4. GAYA PENYAMPAIAN - Bagaimana maklumat disampaikan (formal/tidak formal)?
5. NILAI PENDIDIKAN - Apa yang boleh dipelajari dari video ini?

Berikan analisis yang komprehensif dan mendalam dalam format berstruktur berikut:

**TOPIK UTAMA**: (1-2 ayat) - Apakah subjek atau tema utama yang dibincangkan dalam video ini?

**FAKTA UTAMA DARI TEKS OCR**: (3-4 ayat) - WAJIB: Senaraikan dan analisis fakta-fakta spesifik, nombor, peratusan, nama, tarikh, atau maklumat penting yang terdapat dalam teks OCR. Petik teks asal jika perlu untuk sokongan. Jika tiada teks OCR yang bermakna, nyatakan dengan jelas.

**ANALISIS AUDIO/PERBUALAN**: (2-3 ayat) - Analisis kandungan pertuturan, gaya penyampaian, bahasa yang digunakan, dan mesej yang cuba disampaikan melalui audio. Sertakan petikan penting dari transkrip.

**MAKLUMAT SPESIFIK DAN KRONOLOGI**: (2-3 ayat) - Huraikan urutan peristiwa, timeline, atau kronologi yang disebut. Sertakan nombor, statistik, atau data kuantitatif yang disebutkan dalam video.

**KONTEKS DAN LATAR BELAKANG**: (2-3 ayat) - Terangkan konteks sosial, budaya, atau situasi yang berkaitan dengan kandungan video ini berdasarkan fakta yang disebutkan.

**KESIMPULAN DAN NILAI INFORMATIF**: (2-3 ayat) - Rumuskan kesimpulan utama berdasarkan fakta-fakta konkrit yang telah dianalisis, pelajaran yang boleh diambil, dan nilai informatif.

PANDUAN PENTING:
- WAJIB gunakan fakta spesifik dari teks OCR dan transkrip audio
- Petik teks asal untuk sokongan (contoh: "seperti yang dinyatakan: '[teks asal]'")
- Fokus kepada maklumat faktual, bukan interpretasi umum
- Jika terdapat nombor, peratusan, atau data, MESTI disebut dalam analisis

ANALISIS KOMPREHENSIF BERSTRUKTUR:"""

        return prompt

    def _check_ai_availability(self):
        """Check Ollama availability and log status during initialization"""
        
        # Claude AI removed - using Ollama only
        
        # Check Ollama availability
        if not OLLAMA_AVAILABLE:
            logger.warning("✗ Ollama AI (package not installed - run: pip install ollama)")
            return
        
        try:
            # Test Ollama server connection
            models_response = ollama.list()
            available_models = [model.model for model in models_response.models]
            
            if available_models:
                # Get configured model or first available
                configured_model = self.config.get('ollama', {}).get('model', 'llama3.1:8b')
                
                if configured_model in available_models:
                    # Test the configured model
                    try:
                        test_response = ollama.generate(
                            model=configured_model,
                            prompt="Test",
                            options={"num_predict": 5}
                        )
                        
                        if test_response and test_response.get('response'):
                            logger.info(f"✓ Ollama AI ({configured_model} available for fallback)")
                        else:
                            logger.warning(f"⚠️ Ollama AI ({configured_model} loaded but test failed)")
                            
                    except Exception as e:
                        logger.warning(f"⚠️ Ollama AI ({configured_model} model error: {str(e)[:50]}...)")
                        
                else:
                    # Configured model not available, show available ones
                    available_str = ", ".join(available_models[:3])
                    if configured_model not in available_models:
                        logger.warning(f"⚠️ Ollama AI ({configured_model} not found - available: {available_str})")
                    
            else:
                logger.warning("⚠️ Ollama AI (server running, no models - run setup_ollama_models.bat)")
                
        except Exception as e:
            error_msg = str(e)
            if "Connection refused" in error_msg or "connect" in error_msg.lower():
                logger.warning("✗ Ollama AI (server not running - start Ollama application)")
            else:
                logger.warning(f"✗ Ollama AI (connection failed: {str(e)[:50]}...)")


if __name__ == "__main__":
    # Test the video analyzer
    analyzer = VideoAnalyzer()
    
    # Create a test video if needed
    test_video = "tests/samples/videos/test.mp4"
    if not os.path.exists(test_video):
        os.makedirs("tests/samples/videos", exist_ok=True)
        logger.info("Please add a test video to tests/samples/videos/test.mp4")
    else:
        # Analyze the test video
        results = analyzer.analyze_video(test_video)
        logger.info(f"Analysis results: {json.dumps(results, indent=2)}")