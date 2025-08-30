"""
Enhanced Content Analyzer with Comprehensive Categorization
Integrates multiple AI models for complete content analysis
"""

import os
import json
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from loguru import logger
import warnings
warnings.filterwarnings('ignore')

# Core imports with graceful fallbacks
AVAILABLE_MODELS = {}

# Zero-shot Classification - LAZY LOADING for better compatibility  
AVAILABLE_MODELS['zero_shot'] = False
_pipeline_function = None

def _get_pipeline():
    """Lazy load transformers pipeline to avoid startup issues"""
    global _pipeline_function, AVAILABLE_MODELS
    if _pipeline_function is None and not AVAILABLE_MODELS.get('transformers_attempted'):
        try:
            from transformers import pipeline
            _pipeline_function = pipeline
            AVAILABLE_MODELS['zero_shot'] = True
            logger.info("✓ Zero-shot classification loaded successfully")
        except ImportError as e:
            AVAILABLE_MODELS['zero_shot'] = False
            logger.warning(f"✗ Zero-shot classification not available: {e}")
        except Exception as e:
            AVAILABLE_MODELS['zero_shot'] = False  
            logger.warning(f"✗ Transformers failed to load: {e}")
        finally:
            AVAILABLE_MODELS['transformers_attempted'] = True
    return _pipeline_function

# Sentence Transformers for embeddings - LAZY LOADING to prevent TF import issues
AVAILABLE_MODELS['sentence_transformer'] = False
_sentence_transformer_module = None

def _get_sentence_transformer():
    """Lazy load SentenceTransformer only when needed to prevent TF import crashes"""
    global _sentence_transformer_module, AVAILABLE_MODELS
    if _sentence_transformer_module is None and not AVAILABLE_MODELS.get('sentence_transformer_attempted'):
        try:
            from sentence_transformers import SentenceTransformer
            _sentence_transformer_module = SentenceTransformer
            AVAILABLE_MODELS['sentence_transformer'] = True
            logger.info("✓ Sentence transformers loaded successfully")
        except ImportError as e:
            AVAILABLE_MODELS['sentence_transformer'] = False
            logger.warning(f"✗ Sentence transformers not available: {e}")
        except Exception as e:
            AVAILABLE_MODELS['sentence_transformer'] = False
            logger.warning(f"✗ Sentence transformers failed to load (TF compatibility issue): {e}")
        finally:
            AVAILABLE_MODELS['sentence_transformer_attempted'] = True
    return _sentence_transformer_module

# Language Detection
try:
    from langdetect import detect, detect_langs
    AVAILABLE_MODELS['language_detection'] = True
    logger.info("✓ Language detection available")
except ImportError:
    AVAILABLE_MODELS['language_detection'] = False
    logger.warning("✗ Language detection not available")

# DeepFace for person analysis - LAZY LOADING to prevent server crashes
AVAILABLE_MODELS['deepface'] = False
_deepface_module = None

def _get_deepface():
    """Lazy load DeepFace only when needed to prevent startup crashes"""
    global _deepface_module, AVAILABLE_MODELS
    if _deepface_module is None and not AVAILABLE_MODELS.get('deepface_attempted'):
        try:
            from deepface import DeepFace
            _deepface_module = DeepFace
            AVAILABLE_MODELS['deepface'] = True
            logger.info("✓ DeepFace (emotion/age/gender) loaded successfully")
        except ImportError as e:
            AVAILABLE_MODELS['deepface'] = False
            logger.warning(f"✗ DeepFace not available: {e}")
        except Exception as e:
            AVAILABLE_MODELS['deepface'] = False
            logger.warning(f"✗ DeepFace failed to load: {e}")
        finally:
            AVAILABLE_MODELS['deepface_attempted'] = True
    return _deepface_module

# Face/Pose Detection (MediaPipe or OpenCV)
try:
    import mediapipe as mp
    AVAILABLE_MODELS['mediapipe'] = True
    AVAILABLE_MODELS['face_detection'] = 'mediapipe'
    logger.info("✓ MediaPipe available")
except ImportError:
    try:
        import cv2
        # Check if OpenCV has face detection cascades
        cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        AVAILABLE_MODELS['opencv_face'] = True
        AVAILABLE_MODELS['face_detection'] = 'opencv'
        logger.info("✓ OpenCV face detection available")
    except:
        AVAILABLE_MODELS['mediapipe'] = False
        AVAILABLE_MODELS['opencv_face'] = False
        AVAILABLE_MODELS['face_detection'] = None
        logger.warning("✗ No face detection available")

# Object Detection (YOLOv5 or Ultralytics)
try:
    import yolov5
    AVAILABLE_MODELS['yolov5'] = True
    AVAILABLE_MODELS['object_detection'] = 'yolov5'
    logger.info("✓ YOLOv5 object detection available")
except ImportError:
    try:
        from ultralytics import YOLO
        AVAILABLE_MODELS['ultralytics'] = True
        AVAILABLE_MODELS['object_detection'] = 'ultralytics'
        logger.info("✓ Ultralytics (YOLOv8) object detection available")
    except ImportError:
        AVAILABLE_MODELS['yolov5'] = False
        AVAILABLE_MODELS['ultralytics'] = False
        AVAILABLE_MODELS['object_detection'] = None
        logger.warning("✗ No object detection available")

# Scene detection with timm
try:
    import timm
    import torch
    AVAILABLE_MODELS['scene_detection'] = True
    logger.info("✓ Scene detection available")
except ImportError:
    AVAILABLE_MODELS['scene_detection'] = False
    logger.warning("✗ Scene detection not available")

# NSFW detection
try:
    from nudenet import NudeDetector
    AVAILABLE_MODELS['nsfw_detection'] = True
    logger.info("✓ NSFW detection available")
except ImportError:
    AVAILABLE_MODELS['nsfw_detection'] = False
    logger.warning("✗ NSFW detection not available")

# Sentiment Analysis
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    AVAILABLE_MODELS['sentiment'] = True
    logger.info("✓ Sentiment analysis available")
except ImportError:
    AVAILABLE_MODELS['sentiment'] = False
    logger.warning("✗ Sentiment analysis not available")

# Translation
try:
    from deep_translator import GoogleTranslator
    AVAILABLE_MODELS['translation'] = True
    logger.info("✓ Translation available")
except ImportError:
    AVAILABLE_MODELS['translation'] = False
    logger.warning("✗ Translation not available")


class EnhancedAnalyzer:
    """Enhanced analyzer with comprehensive categorization capabilities"""
    
    def __init__(self, config_path: str = "config/master_categories.json"):
        """Initialize enhanced analyzer with all available models"""
        self.config = self._load_config(config_path)
        self.models = {}
        self.device = "cuda" if torch.cuda.is_available() else "cpu" if 'torch' in globals() else "cpu"
        self._initialize_models()
        
    def _load_config(self, config_path: str) -> dict:
        """Load configuration, create default if not exists"""
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            # Create default configuration
            return self._create_default_config()
    
    def _create_default_config(self) -> dict:
        """Create comprehensive default configuration"""
        return {
            "categories": {
                # News & Media
                "news": ["news", "breaking", "headline", "report", "journalism", "press", "media", "announcement"],
                "politics": ["politics", "politician", "government", "parliament", "minister", "election", "policy"],
                
                # Education
                "education": ["education", "learning", "teaching", "classroom", "student", "teacher", "academic", "tutorial"],
                "science": ["science", "research", "experiment", "laboratory", "scientific", "discovery", "study"],
                
                # Entertainment
                "entertainment": ["entertainment", "fun", "show", "performance", "celebrity", "hollywood"],
                "movies": ["movie", "film", "cinema", "actor", "actress", "director", "trailer"],
                "music": ["music", "song", "singer", "band", "concert", "album", "musician"],
                "gaming": ["gaming", "game", "gamer", "esports", "playstation", "xbox", "nintendo"],
                
                # Sports
                "sports": ["sports", "athlete", "match", "tournament", "championship", "olympic"],
                "football": ["football", "soccer", "goal", "striker", "goalkeeper"],
                "basketball": ["basketball", "nba", "dunk", "three-pointer"],
                
                # Lifestyle
                "fashion": ["fashion", "style", "clothing", "outfit", "designer", "model", "runway"],
                "beauty": ["beauty", "makeup", "cosmetics", "skincare", "hairstyle"],
                "food": ["food", "cooking", "recipe", "restaurant", "chef", "cuisine", "meal"],
                "travel": ["travel", "tourism", "vacation", "destination", "hotel", "flight"],
                
                # Technology
                "technology": ["technology", "tech", "gadget", "device", "innovation", "digital"],
                "programming": ["programming", "coding", "developer", "software", "algorithm"],
                
                # Business
                "business": ["business", "company", "corporate", "entrepreneur", "startup", "market"],
                "finance": ["finance", "money", "investment", "stock", "trading", "economy"],
                "crypto": ["cryptocurrency", "bitcoin", "blockchain", "ethereum", "nft"],
                
                # Health
                "health": ["health", "medical", "doctor", "hospital", "treatment", "medicine"],
                "fitness": ["fitness", "exercise", "gym", "workout", "training", "muscle"],
                
                # Social
                "social_media": ["social media", "instagram", "tiktok", "facebook", "twitter", "youtube"],
                "relationships": ["relationship", "love", "dating", "marriage", "family"],
                
                # Creative
                "art": ["art", "artist", "painting", "drawing", "sculpture", "gallery"],
                "photography": ["photography", "photo", "camera", "photographer", "portrait"],
                "design": ["design", "designer", "graphic", "creative", "visual"],
                
                # Others
                "nature": ["nature", "wildlife", "animal", "forest", "ocean", "mountain"],
                "religion": ["religion", "religious", "faith", "prayer", "church", "mosque", "temple"],
                "motivation": ["motivation", "inspiration", "success", "mindset", "goals"],
                "comedy": ["comedy", "funny", "humor", "joke", "laugh", "meme"],
                "diy": ["diy", "tutorial", "how-to", "craft", "handmade"],
                "automotive": ["car", "vehicle", "automotive", "driving", "racing"],
                "real_estate": ["real estate", "property", "house", "apartment", "rental"],
                "legal": ["legal", "law", "lawyer", "court", "justice"],
                "military": ["military", "army", "navy", "airforce", "defense"],
                "space": ["space", "nasa", "astronaut", "cosmos", "planet"],
                "weather": ["weather", "forecast", "climate", "storm", "temperature"],
                "agriculture": ["agriculture", "farming", "crop", "harvest", "farmer"],
                "pets": ["pet", "dog", "cat", "puppy", "kitten", "animal care"],
                "parenting": ["parenting", "baby", "child", "mother", "father", "pregnancy"],
                "elderly": ["elderly", "senior", "retirement", "aging", "elder care"],
                "disability": ["disability", "accessibility", "special needs", "inclusive"],
                "environment": ["environment", "ecology", "sustainability", "recycling", "green"],
                "history": ["history", "historical", "ancient", "heritage", "museum"],
                "literature": ["literature", "book", "author", "novel", "poetry", "reading"],
                "dance": ["dance", "dancing", "dancer", "ballet", "choreography"],
                "theater": ["theater", "theatre", "play", "drama", "stage", "actor"],
                "podcast": ["podcast", "podcasting", "audio show", "interview"],
                "documentary": ["documentary", "docuseries", "non-fiction", "investigation"],
                "animation": ["animation", "animated", "cartoon", "anime", "3d animation"],
                "vlog": ["vlog", "vlogger", "daily vlog", "lifestyle vlog"],
                "unboxing": ["unboxing", "review", "first look", "product review"],
                "asmr": ["asmr", "relaxation", "tingles", "whisper"],
                "mukbang": ["mukbang", "eating show", "food challenge"],
                "reaction": ["reaction", "reacts to", "reaction video"],
                "conspiracy": ["conspiracy", "theory", "mystery", "unexplained"],
                "paranormal": ["paranormal", "ghost", "haunted", "supernatural"],
                "crime": ["crime", "criminal", "police", "investigation", "detective"],
                "disaster": ["disaster", "emergency", "crisis", "catastrophe"],
                "charity": ["charity", "donation", "fundraising", "nonprofit", "volunteer"],
                "auction": ["auction", "bidding", "collectible", "antique"],
                "gambling": ["gambling", "betting", "casino", "poker", "lottery"],
                "adult": ["adult", "mature", "explicit", "nsfw"],
                "violence": ["violence", "violent", "fight", "combat", "aggressive"]
            },
            "confidence_threshold": 0.3,
            "max_categories": 5,
            "enable_translation": True,
            "enable_nsfw_detection": True,
            "enable_emotion_detection": True,
            "enable_object_detection": True,
            "enable_scene_detection": True
        }
    
    def _initialize_models(self):
        """Initialize all available models"""
        
        # Zero-shot classifier with lazy loading
        pipeline_func = _get_pipeline()
        if pipeline_func:
            try:
                self.models['zero_shot'] = pipeline_func(
                    "zero-shot-classification",
                    model="facebook/bart-large-mnli",
                    device=0 if self.device == "cuda" else -1
                )
                logger.success("Zero-shot classifier initialized")
            except Exception as e:
                logger.error(f"Failed to load zero-shot classifier: {e}")
                AVAILABLE_MODELS['zero_shot'] = False
                
        # Sentence transformer for embeddings - LAZY LOADING
        sentence_transformer_class = _get_sentence_transformer()
        if sentence_transformer_class is not None:
            try:
                self.models['sentence_transformer'] = sentence_transformer_class('all-MiniLM-L6-v2')
                logger.success("Sentence transformer initialized")
                AVAILABLE_MODELS['sentence_transformer'] = True
            except Exception as e:
                logger.error(f"Failed to load sentence transformer model: {e}")
                AVAILABLE_MODELS['sentence_transformer'] = False
                
        # Sentiment analyzer
        if AVAILABLE_MODELS.get('sentiment'):
            try:
                self.models['sentiment'] = SentimentIntensityAnalyzer()
                logger.success("Sentiment analyzer initialized")
            except Exception as e:
                logger.error(f"Failed to load sentiment analyzer: {e}")
                
        # Object Detection (YOLOv5 or Ultralytics)
        if AVAILABLE_MODELS.get('object_detection') == 'yolov5':
            try:
                self.models['yolov5'] = yolov5.load('yolov5s')
                logger.success("YOLOv5 object detector initialized")
            except Exception as e:
                logger.error(f"Failed to load YOLOv5: {e}")
        elif AVAILABLE_MODELS.get('object_detection') == 'ultralytics':
            try:
                from ultralytics import YOLO
                self.models['yolov8'] = YOLO('yolov8n.pt')
                logger.success("YOLOv8 object detector initialized")
            except Exception as e:
                logger.error(f"Failed to load YOLOv8: {e}")
                
        # NSFW detector
        if AVAILABLE_MODELS.get('nsfw_detection'):
            try:
                self.models['nsfw_detector'] = NudeDetector()
                logger.success("NSFW detector initialized")
            except Exception as e:
                logger.error(f"Failed to load NSFW detector: {e}")
                
        # Face Detection (MediaPipe or OpenCV)
        if AVAILABLE_MODELS.get('face_detection') == 'mediapipe':
            try:
                self.models['face_detection'] = mp.solutions.face_detection.FaceDetection()
                self.models['pose_detection'] = mp.solutions.pose.Pose()
                logger.success("MediaPipe initialized")
            except Exception as e:
                logger.error(f"Failed to load MediaPipe: {e}")
        elif AVAILABLE_MODELS.get('face_detection') == 'opencv':
            try:
                import cv2
                self.models['face_cascade'] = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                self.models['eye_cascade'] = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
                logger.success("OpenCV face detection initialized")
            except Exception as e:
                logger.error(f"Failed to load OpenCV cascades: {e}")
    
    def categorize_with_zero_shot(self, text: str, custom_categories: List[str] = None) -> Dict[str, float]:
        """Categorize text using zero-shot classification"""
        if not self.models.get('zero_shot') or not text:
            return {}
            
        try:
            # Use custom categories or default from config
            if custom_categories is None:
                categories = list(self.config['categories'].keys())
            else:
                categories = custom_categories
                
            # Perform zero-shot classification
            result = self.models['zero_shot'](
                text,
                candidate_labels=categories,
                multi_label=True
            )
            
            # Convert to dict with scores
            categorization = {}
            for label, score in zip(result['labels'], result['scores']):
                if score > self.config.get('confidence_threshold', 0.3):
                    categorization[label] = float(score)
                    
            return categorization
            
        except Exception as e:
            logger.error(f"Zero-shot categorization failed: {e}")
            return {}
    
    def detect_language(self, text: str) -> Dict[str, Any]:
        """Detect language of text"""
        if not AVAILABLE_MODELS.get('language_detection') or not text:
            return {"language": "unknown", "confidence": 0.0}
            
        try:
            # Detect primary language
            primary_lang = detect(text)
            
            # Get language probabilities
            langs = detect_langs(text)
            
            return {
                "primary_language": primary_lang,
                "all_languages": [{"lang": l.lang, "prob": l.prob} for l in langs]
            }
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            return {"language": "unknown", "confidence": 0.0}
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """Analyze sentiment of text"""
        if not self.models.get('sentiment') or not text:
            return {}
            
        try:
            scores = self.models['sentiment'].polarity_scores(text)
            return {
                "positive": scores['pos'],
                "negative": scores['neg'],
                "neutral": scores['neu'],
                "compound": scores['compound']
            }
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return {}
    
    def detect_faces(self, image_path: str) -> List[Dict[str, Any]]:
        """Detect faces using MediaPipe or OpenCV"""
        faces = []
        
        # Try MediaPipe first
        if AVAILABLE_MODELS.get('face_detection') == 'mediapipe' and self.models.get('face_detection'):
            try:
                import cv2
                image = cv2.imread(image_path)
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                results = self.models['face_detection'].process(image_rgb)
                
                if results.detections:
                    h, w, _ = image.shape
                    for detection in results.detections:
                        bbox = detection.location_data.relative_bounding_box
                        faces.append({
                            "bbox": [
                                int(bbox.xmin * w),
                                int(bbox.ymin * h), 
                                int(bbox.width * w),
                                int(bbox.height * h)
                            ],
                            "confidence": detection.score[0],
                            "method": "mediapipe"
                        })
                        
                return faces
                
            except Exception as e:
                logger.debug(f"MediaPipe face detection failed: {e}")
        
        # Try OpenCV as fallback
        if AVAILABLE_MODELS.get('face_detection') == 'opencv' and self.models.get('face_cascade'):
            try:
                import cv2
                image = cv2.imread(image_path)
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                
                faces_opencv = self.models['face_cascade'].detectMultiScale(gray, 1.1, 4)
                
                for (x, y, w, h) in faces_opencv:
                    faces.append({
                        "bbox": [x, y, w, h],
                        "confidence": 0.8,  # OpenCV doesn't provide confidence
                        "method": "opencv"
                    })
                    
                return faces
                
            except Exception as e:
                logger.debug(f"OpenCV face detection failed: {e}")
                
        return faces
    
    def detect_person_attributes(self, image_path: str) -> Dict[str, Any]:
        """Detect person attributes (age, gender, emotion) from image"""
        # Try to get DeepFace with lazy loading
        deepface = _get_deepface()
        if not deepface:
            return {}
            
        try:
            # Analyze with DeepFace (lazy loaded)
            result = deepface.analyze(
                img_path=image_path,
                actions=['age', 'gender', 'emotion', 'race'],
                enforce_detection=False
            )
            
            if isinstance(result, list):
                result = result[0]
                
            return {
                "age": result.get('age'),
                "gender": result.get('gender'),
                "emotion": result.get('dominant_emotion'),
                "all_emotions": result.get('emotion'),
                "race": result.get('dominant_race'),
                "all_races": result.get('race')
            }
        except Exception as e:
            logger.debug(f"Person attribute detection failed: {e}")
            return {}
    
    def detect_objects(self, image_path: str) -> List[Dict[str, Any]]:
        """Detect objects in image using YOLOv5 or YOLOv8"""
        
        # Try YOLOv5 first
        if self.models.get('yolov5'):
            try:
                results = self.models['yolov5'](image_path)
                objects = []
                predictions = results.pred[0]
                
                for *box, conf, cls in predictions:
                    objects.append({
                        "object": results.names[int(cls)],
                        "confidence": float(conf),
                        "bbox": [float(b) for b in box],
                        "model": "yolov5"
                    })
                    
                return objects
                
            except Exception as e:
                logger.error(f"YOLOv5 object detection failed: {e}")
        
        # Try YOLOv8 as fallback
        if self.models.get('yolov8'):
            try:
                results = self.models['yolov8'](image_path)
                objects = []
                
                for result in results:
                    boxes = result.boxes
                    if boxes is not None:
                        for box in boxes:
                            objects.append({
                                "object": result.names[int(box.cls)],
                                "confidence": float(box.conf),
                                "bbox": box.xyxy[0].tolist(),
                                "model": "yolov8"
                            })
                            
                return objects
                
            except Exception as e:
                logger.error(f"YOLOv8 object detection failed: {e}")
                
        return []
    
    def detect_nsfw_content(self, image_path: str) -> Dict[str, Any]:
        """Detect NSFW content in image"""
        if not self.models.get('nsfw_detector'):
            return {"is_nsfw": False, "confidence": 0.0}
            
        try:
            # Detect NSFW content
            results = self.models['nsfw_detector'].detect(image_path)
            
            # Check if any NSFW content detected
            is_nsfw = False
            max_confidence = 0.0
            nsfw_parts = []
            
            for detection in results:
                if detection['class'] in ['EXPOSED_BREAST_F', 'EXPOSED_GENITALIA_F', 
                                         'EXPOSED_GENITALIA_M', 'EXPOSED_BUTTOCKS']:
                    is_nsfw = True
                    if detection['score'] > max_confidence:
                        max_confidence = detection['score']
                    nsfw_parts.append(detection['class'])
                    
            return {
                "is_nsfw": is_nsfw,
                "confidence": float(max_confidence),
                "detected_parts": nsfw_parts
            }
            
        except Exception as e:
            logger.debug(f"NSFW detection failed: {e}")
            return {"is_nsfw": False, "confidence": 0.0}
    
    def translate_text(self, text: str, target_lang: str = "en") -> str:
        """Translate text to target language"""
        if not AVAILABLE_MODELS.get('translation') or not text:
            return text
            
        try:
            translator = GoogleTranslator(source='auto', target=target_lang)
            return translator.translate(text)
        except Exception as e:
            logger.debug(f"Translation failed: {e}")
            return text
    
    def get_text_embeddings(self, text: str) -> np.ndarray:
        """Get text embeddings for similarity comparison"""
        if not self.models.get('sentence_transformer') or not text:
            return np.array([])
            
        try:
            embeddings = self.models['sentence_transformer'].encode(text)
            return embeddings
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return np.array([])
    
    def comprehensive_analysis(self, 
                             text: str = None, 
                             image_path: str = None,
                             extracted_texts: List[str] = None) -> Dict[str, Any]:
        """Perform comprehensive analysis combining all available methods"""
        
        results = {
            "categorization": {},
            "language": {},
            "sentiment": {},
            "faces": [],
            "person_attributes": {},
            "objects": [],
            "nsfw": {},
            "enhanced_categories": []
        }
        
        # Combine all text sources
        all_text = ""
        if text:
            all_text += text + " "
        if extracted_texts:
            all_text += " ".join(extracted_texts)
            
        # Text-based analysis
        if all_text:
            # Zero-shot categorization
            results["categorization"] = self.categorize_with_zero_shot(all_text)
            
            # Language detection
            results["language"] = self.detect_language(all_text)
            
            # Sentiment analysis
            results["sentiment"] = self.analyze_sentiment(all_text)
            
            # Translate if not English
            if results["language"].get("primary_language") not in ["en", "unknown"]:
                translated = self.translate_text(all_text, "en")
                # Re-categorize with translated text for better accuracy
                results["categorization_translated"] = self.categorize_with_zero_shot(translated)
                
        # Image-based analysis
        if image_path and os.path.exists(image_path):
            # Face detection
            results["faces"] = self.detect_faces(image_path)
            
            # Person attributes
            results["person_attributes"] = self.detect_person_attributes(image_path)
            
            # Object detection
            results["objects"] = self.detect_objects(image_path)
            
            # NSFW detection
            if self.config.get("enable_nsfw_detection", True):
                results["nsfw"] = self.detect_nsfw_content(image_path)
                
        # Generate enhanced categories based on all signals
        results["enhanced_categories"] = self._generate_enhanced_categories(results)
        
        return results
    
    def _generate_enhanced_categories(self, analysis_results: Dict) -> List[str]:
        """Generate final categories based on all analysis results"""
        categories = []
        
        # Add categories from zero-shot
        if analysis_results.get("categorization"):
            categories.extend(list(analysis_results["categorization"].keys()))
            
        # Add categories based on detected objects
        for obj in analysis_results.get("objects", []):
            obj_name = obj.get("object", "").lower()
            # Map objects to categories
            if obj_name in ["person", "man", "woman", "child"]:
                categories.append("people")
            elif obj_name in ["car", "truck", "bus", "motorcycle"]:
                categories.append("automotive")
            elif obj_name in ["dog", "cat", "bird", "horse"]:
                categories.append("pets")
            elif obj_name in ["laptop", "cell phone", "tv"]:
                categories.append("technology")
                
        # Add based on person attributes
        if analysis_results.get("person_attributes"):
            if analysis_results["person_attributes"].get("emotion"):
                emotion = analysis_results["person_attributes"]["emotion"]
                if emotion in ["happy", "surprise"]:
                    categories.append("positive_content")
                elif emotion in ["sad", "fear", "angry"]:
                    categories.append("emotional_content")
                    
        # Add NSFW if detected
        if analysis_results.get("nsfw", {}).get("is_nsfw"):
            categories.append("adult")
            
        # Remove duplicates and limit
        categories = list(set(categories))[:self.config.get("max_categories", 5)]
        
        return categories
    
    def get_available_features(self) -> Dict[str, bool]:
        """Return which features are available"""
        return AVAILABLE_MODELS


# Singleton instance
_enhanced_analyzer_instance = None

def get_enhanced_analyzer(config_path: str = "config/master_categories.json") -> EnhancedAnalyzer:
    """Get or create singleton instance of enhanced analyzer"""
    global _enhanced_analyzer_instance
    if _enhanced_analyzer_instance is None:
        _enhanced_analyzer_instance = EnhancedAnalyzer(config_path)
    return _enhanced_analyzer_instance


if __name__ == "__main__":
    # Test the enhanced analyzer
    analyzer = get_enhanced_analyzer()
    
    print("Enhanced Analyzer Initialized!")
    print("Available features:", analyzer.get_available_features())
    
    # Test text categorization
    test_text = "The prime minister announced new policies in parliament today regarding healthcare reform"
    results = analyzer.categorize_with_zero_shot(test_text)
    print(f"\nCategorization results for test text: {results}")