import os
import json
import hashlib
import time
import tempfile
import shutil
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path

import cv2
import torch
import numpy as np
from PIL import Image
from loguru import logger
import imageio

# Optional moviepy import
try:
    from moviepy.editor import VideoFileClip
    from moviepy.video.fx import resize
    MOVIEPY_AVAILABLE = True
    logger.info("MoviePy loaded successfully")
except ImportError:
    MOVIEPY_AVAILABLE = False
    logger.warning("MoviePy not available, using OpenCV only for video processing")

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

# Try to import EasyOCR
try:
    import easyocr
    EASYOCR_AVAILABLE = True
    logger.info("EasyOCR loaded successfully for text extraction")
except ImportError:
    EASYOCR_AVAILABLE = False
    logger.warning("EasyOCR not available, text extraction will be disabled")


class VideoAnalyzer:
    """Advanced video analysis with frame extraction and temporal analysis"""
    
    def __init__(self, config_path: str = "config/models.json"):
        self.config = self._load_config(config_path)
        self.device = self._get_device()
        self.models = {}
        self.processors = {}
        self._initialize_models()
        self.temp_dir = tempfile.mkdtemp(prefix="video_analysis_")
        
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
        
    def _initialize_models(self):
        """Initialize CLIP model for video analysis"""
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
            
            # Initialize OCR reader if available
            if EASYOCR_AVAILABLE:
                logger.info("Initializing EasyOCR reader for text extraction...")
                self.ocr_reader = easyocr.Reader(['en', 'ms'])  # English and Malay
                logger.success("EasyOCR reader initialized successfully")
            else:
                self.ocr_reader = None
            
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            # Don't raise error, continue without CLIP
            self.models['clip'] = None
            self.processors['clip'] = None
            logger.warning("Continuing without CLIP model")
            
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """
        Comprehensive video analysis
        
        Args:
            video_path: Path to the video file
            
        Returns:
            Dictionary containing analysis results
        """
        start_time = time.time()
        
        # Validate video file
        if not os.path.exists(video_path):
            return {"error": f"Video file not found: {video_path}"}
            
        # Calculate file hash
        file_hash = self._calculate_file_hash(video_path)
        
        # Extract video metadata
        metadata = self._extract_video_metadata(video_path)
        
        # Extract frames
        frames = self._extract_frames(video_path)
        if not frames:
            return {"error": "Failed to extract frames from video"}
            
        logger.info(f"Extracted {len(frames)} frames from video")
        
        # Analyze frames
        frame_analyses = self._analyze_frames(frames)
        
        # Extract all text from frames
        extracted_texts = [frame.get('extracted_text', '') for frame in frame_analyses if frame.get('extracted_text')]
        
        # Classify video category using enhanced logic
        category = self._classify_video_category(frame_analyses, extracted_texts)
        
        # Detect scenes
        scenes = self._detect_scenes(frame_analyses)
        
        # Aggregate results
        aggregated_labels = self._aggregate_frame_labels(frame_analyses)
        
        # Extract temporal features
        temporal_features = self._extract_temporal_features(frame_analyses)
        
        # Generate video summary
        summary = self._generate_video_summary(frame_analyses, scenes)
        
        # Generate Malay summary
        dominant_labels = self._get_dominant_labels(frame_analyses)
        malay_summary = self._generate_video_malay_summary(frame_analyses, extracted_texts, category, dominant_labels)
        
        # Calculate feature vector for similarity
        feature_vector = self._extract_video_feature_vector(frames)
        
        # Determine primary category
        category = self._determine_video_category(aggregated_labels)
        
        # Clean up temporary frames
        self._cleanup_temp_frames(frames)
        
        processing_time = time.time() - start_time
        
        return {
            "file_hash": file_hash,
            "metadata": metadata,
            "labels": aggregated_labels,
            "confidence_scores": self._calculate_confidence_scores(aggregated_labels),
            "scenes": scenes,
            "temporal_features": temporal_features,
            "summary": summary,
            "malay_summary": malay_summary,
            "extracted_texts": extracted_texts,
            "feature_vector": feature_vector.tolist(),
            "category": category,
            "frame_count": len(frames),
            "processing_time": processing_time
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
            
            metadata = {
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps": cap.get(cv2.CAP_PROP_FPS),
                "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                "duration": cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS),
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
        
    def _analyze_frames(self, frame_paths: List[str]) -> List[dict]:
        """Analyze individual frames using CLIP or alternative methods"""
        analyses = []
        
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
        
        # Prepare text tokens based on CLIP implementation
        if CLIP_AVAILABLE == True:
            text_tokens = clip.tokenize(text_labels).to(self.device)
        elif CLIP_AVAILABLE == "transformers":
            # Transformers CLIP handles tokenization differently
            pass
        
        for frame_path in frame_paths:
            try:
                # Load and preprocess frame
                image = Image.open(frame_path).convert('RGB')
                
                # Extract text from frame using OCR
                extracted_text = self._extract_text_from_frame(frame_path)
                
                if CLIP_AVAILABLE == True:
                    # OpenAI CLIP
                    image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
                    
                    with torch.no_grad():
                        image_features = self.models['clip'].encode_image(image_tensor)
                        text_features = self.models['clip'].encode_text(text_tokens)
                        
                        # Normalize features
                        image_features = image_features / image_features.norm(dim=1, keepdim=True)
                        text_features = text_features / text_features.norm(dim=1, keepdim=True)
                        
                        # Calculate similarity
                        similarity = (100.0 * image_features @ text_features.T).softmax(dim=-1)
                        
                elif CLIP_AVAILABLE == "transformers":
                    # Transformers CLIP
                    inputs = self.processors['clip'](text=text_labels, images=image, 
                                                  return_tensors="pt", padding=True)
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    with torch.no_grad():
                        outputs = self.models['clip'](**inputs)
                        similarity = outputs.logits_per_image.softmax(dim=-1)
                        
                        # Get image features for similarity later
                        image_features = outputs.image_embeds
                        image_features = image_features / image_features.norm(dim=1, keepdim=True)
                
                # Convert to dictionary
                frame_labels = {}
                for i, label in enumerate(text_labels):
                    clean_label = label.replace("a video of ", "").replace("a ", "")
                    frame_labels[clean_label] = float(similarity[0][i])
                    
                analyses.append({
                    "frame": frame_path,
                    "labels": frame_labels,
                    "features": image_features.cpu().numpy().flatten(),
                    "extracted_text": extracted_text
                })
                
            except Exception as e:
                logger.error(f"Failed to analyze frame {frame_path}: {e}")
                
        return analyses
        
    def _analyze_frames_without_clip(self, frame_paths: List[str]) -> List[dict]:
        """Basic frame analysis without CLIP - using simple image statistics"""
        analyses = []
        
        for frame_path in frame_paths:
            try:
                # Load frame
                image = Image.open(frame_path).convert('RGB')
                img_array = np.array(image)
                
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
                    "features": features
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
        
    def _generate_video_summary(self, frame_analyses: List[dict], scenes: List[dict]) -> dict:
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
            duration = len(frame_analyses) * 0.5  # Approximate based on frame extraction rate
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
                "frame_range": f"{scene['start']}-{scene['end']}",
                "duration_frames": scene['duration'],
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
        frame_analyses = self._analyze_frames(frames)
        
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
    
    def _extract_text_from_frame(self, frame_path: str) -> str:
        """Extract text from video frame using OCR"""
        try:
            if not self.ocr_reader:
                return ""
            
            # Read text from image
            results = self.ocr_reader.readtext(frame_path)
            
            # Extract text content
            extracted_texts = []
            for (bbox, text, confidence) in results:
                if confidence > 0.5:  # Only high confidence text
                    extracted_texts.append(text.strip())
            
            return " | ".join(extracted_texts) if extracted_texts else ""
            
        except Exception as e:
            logger.error(f"OCR text extraction failed for {frame_path}: {e}")
            return ""
    
    def _classify_video_category(self, frame_analyses: List[dict], extracted_texts: List[str]) -> str:
        """Classify video category based on visual and text analysis"""
        try:
            # Initialize category scores
            category_scores = {
                "people": 0,
                "animals": 0,
                "education": 0,
                "technology": 0,
                "food": 0,
                "nature": 0,
                "entertainment": 0,
                "motivation": 0
            }
            
            # Analyze labels from all frames
            all_labels = {}
            for frame in frame_analyses:
                for label, confidence in frame.get('labels', {}).items():
                    if label in all_labels:
                        all_labels[label] = max(all_labels[label], confidence)
                    else:
                        all_labels[label] = confidence
            
            # Check for people indicators
            people_indicators = [
                "person talking", "man speaking", "woman presenting", "people discussing",
                "human faces", "someone explaining", "person holding", "people interacting",
                "teacher teaching", "presenter", "person in front", "talking head",
                "human subjects", "person-centered"
            ]
            
            for label in all_labels:
                label_lower = label.lower()
                
                # People detection
                if any(indicator in label_lower for indicator in people_indicators):
                    category_scores["people"] += all_labels[label] * 2  # High weight for people
                
                # Animal detection
                if any(animal in label_lower for animal in ["cat", "dog", "bird", "animal"]):
                    category_scores["animals"] += all_labels[label]
                
                # Education detection  
                if any(edu in label_lower for edu in ["education", "learning", "teaching", "tutorial"]):
                    category_scores["education"] += all_labels[label]
                
                # Technology detection
                if any(tech in label_lower for tech in ["technology", "gadget", "computer", "phone"]):
                    category_scores["technology"] += all_labels[label]
                
                # Motivational content
                if any(motiv in label_lower for motiv in ["motivational", "inspirational", "life coaching"]):
                    category_scores["motivation"] += all_labels[label]
            
            # Analyze extracted text for category hints
            all_text = " ".join(extracted_texts).lower()
            if all_text:
                if any(word in all_text for word in ["learn", "tutorial", "course", "lesson", "education"]):
                    category_scores["education"] += 0.5
                if any(word in all_text for word in ["motivate", "inspire", "success", "goals", "achieve"]):
                    category_scores["motivation"] += 0.5
                if any(word in all_text for word in ["person", "people", "speaker", "presenter", "talk"]):
                    category_scores["people"] += 0.3
            
            # Return category with highest score
            if max(category_scores.values()) > 0:
                return max(category_scores, key=category_scores.get)
            
            return "entertainment"  # Default fallback
            
        except Exception as e:
            logger.error(f"Category classification failed: {e}")
            return "entertainment"
    
    def _generate_video_malay_summary(self, frame_analyses: List[dict], extracted_texts: List[str], 
                                    category: str, dominant_labels: dict) -> str:
        """Generate Malay summary for video content"""
        try:
            summary_parts = []
            
            # Collect all extracted text
            all_text = " | ".join(extracted_texts) if extracted_texts else ""
            
            # Check for human presence
            human_detected = False
            human_activity = None
            
            for frame in frame_analyses:
                for label in frame.get('labels', {}):
                    label_lower = label.lower()
                    if any(human_indicator in label_lower for human_indicator in 
                           ["person", "man", "woman", "people", "human", "talking", "speaking", "presenting"]):
                        human_detected = True
                        if "talking" in label_lower or "speaking" in label_lower:
                            human_activity = "bercakap"
                        elif "presenting" in label_lower:
                            human_activity = "membentangkan"
                        elif "explaining" in label_lower:
                            human_activity = "menerangkan"
                        break
                if human_detected:
                    break
            
            # Generate summary based on content
            if human_detected:
                if human_activity:
                    summary_parts.append(f"Video ini menunjukkan seseorang yang sedang {human_activity}")
                else:
                    summary_parts.append("Video ini menunjukkan seseorang dalam kandungan visual")
                
                # Add category context
                if category == "education":
                    summary_parts.append("dalam konteks pembelajaran atau pendidikan")
                elif category == "motivation":
                    summary_parts.append("dengan kandungan motivasi dan inspirasi")
                elif category == "people":
                    summary_parts.append("dengan fokus kepada interaksi manusia")
                    
            else:
                # No human detected
                if category == "animals":
                    summary_parts.append("Video ini menunjukkan kandungan berkaitan haiwan")
                elif category == "nature":
                    summary_parts.append("Video ini menunjukkan pemandangan alam semula jadi")
                elif category == "technology":
                    summary_parts.append("Video ini menunjukkan kandungan teknologi atau gadget")
                else:
                    summary_parts.append("Video ini menunjukkan kandungan visual yang menarik")
            
            # Add text information if available
            if all_text and len(all_text.strip()) > 0:
                summary_parts.append(f"dengan teks yang dikesan: \"{all_text[:100]}...\"" if len(all_text) > 100 else f"dengan teks: \"{all_text}\"")
            
            # Add duration context
            duration = len(frame_analyses) * 0.5  # Approximate
            if duration > 0:
                summary_parts.append(f"Video berdurasi kira-kira {duration:.1f} saat")
            
            return ". ".join(summary_parts) + "."
            
        except Exception as e:
            logger.error(f"Malay video summary generation failed: {e}")
            return "Video telah dianalisis tetapi ringkasan tidak dapat dijana."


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