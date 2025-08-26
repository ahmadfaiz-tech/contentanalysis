import os
import json
import hashlib
import time
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path

import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
from loguru import logger
from torchvision import models, transforms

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
        logger.warning("CLIP not available, will use ResNet only")

# Optional: Advanced vision-language models
try:
    from transformers import BlipProcessor, BlipForConditionalGeneration
    BLIP_AVAILABLE = True
except ImportError:
    BLIP_AVAILABLE = False


class ImageAnalyzer:
    """Advanced image analysis using CLIP and ResNet models"""
    
    def __init__(self, config_path: str = "config/models.json"):
        self.config = self._load_config(config_path)
        self.device = self._get_device()
        self.models = {}
        self.processors = {}
        self._initialize_models()
        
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
        """Initialize all AI models"""
        try:
            # Initialize CLIP model
            logger.info("Loading CLIP model...")
            self.models['clip'], self.processors['clip'] = clip.load(
                self.config['clip']['model_name'], 
                device=self.device
            )
            
            # Initialize ResNet model
            logger.info("Loading ResNet model...")
            self.models['resnet'] = models.resnet50(pretrained=True)
            self.models['resnet'].eval()
            self.models['resnet'].to(self.device)
            
            # ResNet preprocessing
            self.processors['resnet'] = transforms.Compose([
                transforms.Resize(256),
                transforms.CenterCrop(224),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                   std=[0.229, 0.224, 0.225])
            ])
            
            # Load ImageNet class labels
            self._load_imagenet_labels()
            
            logger.success("All models loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            raise
            
    def _load_imagenet_labels(self):
        """Load ImageNet class labels for ResNet"""
        # Using a subset of common labels for demonstration
        self.imagenet_labels = {
            281: "tabby cat",
            285: "Egyptian cat",
            254: "pug",
            207: "golden retriever",
            928: "ice cream",
            963: "pizza",
            109: "brain coral",
            973: "coral reef",
            980: "volcano",
            0: "tench",
            1: "goldfish",
            2: "great white shark"
        }
        
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """
        Comprehensive image analysis
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing analysis results
        """
        start_time = time.time()
        
        # Load and validate image
        image = self._load_image(image_path)
        if image is None:
            return {"error": "Failed to load image"}
            
        # Calculate file hash
        file_hash = self._calculate_file_hash(image_path)
        
        # Get image metadata
        metadata = self._extract_metadata(image)
        
        # Run CLIP analysis
        clip_results = self._analyze_with_clip(image)
        
        # Run ResNet analysis
        resnet_results = self._analyze_with_resnet(image)
        
        # Extract features for similarity search
        feature_vector = self._extract_feature_vector(image)
        
        # Combine results
        labels = self._combine_labels(clip_results, resnet_results)
        confidence_scores = self._calculate_confidence_scores(labels)
        
        # Categorize content
        category = self._determine_category(labels)
        
        processing_time = time.time() - start_time
        
        return {
            "file_hash": file_hash,
            "labels": labels,
            "confidence_scores": confidence_scores,
            "feature_vector": feature_vector.tolist(),
            "metadata": metadata,
            "category": category,
            "processing_time": processing_time,
            "clip_results": clip_results,
            "resnet_results": resnet_results
        }
        
    def _load_image(self, image_path: str) -> Optional[Image.Image]:
        """Load and validate image file"""
        try:
            image = Image.open(image_path).convert('RGB')
            logger.info(f"Image loaded: {image_path}")
            return image
        except Exception as e:
            logger.error(f"Failed to load image {image_path}: {e}")
            return None
            
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
        
    def _extract_metadata(self, image: Image.Image) -> dict:
        """Extract image metadata"""
        metadata = {
            "width": image.width,
            "height": image.height,
            "mode": image.mode,
            "format": image.format,
            "size_bytes": image.width * image.height * len(image.getbands()),
            "aspect_ratio": round(image.width / image.height, 2)
        }
        
        # Extract EXIF data if available
        if hasattr(image, '_getexif') and image._getexif():
            exif = image._getexif()
            metadata["has_exif"] = True
        else:
            metadata["has_exif"] = False
            
        return metadata
        
    def _analyze_with_clip(self, image: Image.Image) -> Dict[str, float]:
        """Analyze image using CLIP model"""
        try:
            # Preprocess image
            image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
            
            # Get custom labels from config
            text_labels = self.config.get('custom_labels', [
                "a photo of a cat",
                "a photo of a dog",
                "a photo of food",
                "a photo of a person",
                "a photo of nature"
            ])
            
            # Tokenize text labels
            text_tokens = clip.tokenize(text_labels).to(self.device)
            
            # Calculate similarities
            with torch.no_grad():
                image_features = self.models['clip'].encode_image(image_tensor)
                text_features = self.models['clip'].encode_text(text_tokens)
                
                # Normalize features
                image_features = image_features / image_features.norm(dim=1, keepdim=True)
                text_features = text_features / text_features.norm(dim=1, keepdim=True)
                
                # Calculate cosine similarity
                similarity = (100.0 * image_features @ text_features.T).softmax(dim=-1)
                
            # Convert to dictionary
            results = {}
            for i, label in enumerate(text_labels):
                clean_label = label.replace("a photo of ", "").replace("a ", "")
                results[clean_label] = float(similarity[0][i])
                
            return results
            
        except Exception as e:
            logger.error(f"CLIP analysis failed: {e}")
            return {}
            
    def _analyze_with_resnet(self, image: Image.Image) -> Dict[str, float]:
        """Analyze image using ResNet model"""
        try:
            # Preprocess image
            image_tensor = self.processors['resnet'](image).unsqueeze(0).to(self.device)
            
            # Get predictions
            with torch.no_grad():
                outputs = self.models['resnet'](image_tensor)
                probabilities = F.softmax(outputs, dim=1)
                
            # Get top 5 predictions
            top5_prob, top5_idx = torch.topk(probabilities, 5)
            
            results = {}
            for i in range(5):
                idx = int(top5_idx[0][i])
                prob = float(top5_prob[0][i])
                
                # Get label if available
                label = self.imagenet_labels.get(idx, f"class_{idx}")
                if prob > self.config['inference']['confidence_threshold']:
                    results[label] = prob
                    
            return results
            
        except Exception as e:
            logger.error(f"ResNet analysis failed: {e}")
            return {}
            
    def _extract_feature_vector(self, image: Image.Image) -> np.ndarray:
        """Extract feature vector for similarity search"""
        try:
            # Use CLIP image features as the feature vector
            image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                features = self.models['clip'].encode_image(image_tensor)
                features = features / features.norm(dim=1, keepdim=True)
                
            return features.cpu().numpy().flatten()
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return np.zeros(512)  # Return zero vector on failure
            
    def _combine_labels(self, clip_results: dict, resnet_results: dict) -> Dict[str, float]:
        """Combine results from multiple models"""
        combined = {}
        
        # Add CLIP results with weight
        for label, score in clip_results.items():
            if score > self.config['inference']['confidence_threshold']:
                combined[label] = score * 0.7  # CLIP weight
                
        # Add ResNet results with weight
        for label, score in resnet_results.items():
            if label in combined:
                combined[label] = (combined[label] + score * 0.3) / 2
            else:
                combined[label] = score * 0.3  # ResNet weight
                
        # Sort by score and limit to max labels
        sorted_labels = dict(sorted(combined.items(), 
                                  key=lambda x: x[1], 
                                  reverse=True)[:self.config['inference']['max_labels']])
        
        return sorted_labels
        
    def _calculate_confidence_scores(self, labels: dict) -> dict:
        """Calculate confidence scores for detected labels"""
        if not labels:
            return {}
            
        # Normalize scores to sum to 1
        total = sum(labels.values())
        return {label: score/total for label, score in labels.items()}
        
    def _determine_category(self, labels: dict) -> str:
        """Determine primary category based on labels"""
        if not labels:
            return "uncategorized"
            
        categories = self.config.get('categories', {})
        category_scores = {}
        
        for category, keywords in categories.items():
            score = 0
            for label in labels:
                for keyword in keywords:
                    if keyword.lower() in label.lower():
                        score += labels[label]
            if score > 0:
                category_scores[category] = score
                
        if category_scores:
            return max(category_scores, key=category_scores.get)
        
        return "other"
        
    def batch_analyze(self, image_paths: List[str], batch_size: int = 32) -> List[dict]:
        """Analyze multiple images in batches"""
        results = []
        
        for i in range(0, len(image_paths), batch_size):
            batch = image_paths[i:i+batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}/{(len(image_paths)-1)//batch_size + 1}")
            
            for image_path in batch:
                result = self.analyze_image(image_path)
                result['file_path'] = image_path
                results.append(result)
                
        return results
        
    def analyze_similarity(self, image_path1: str, image_path2: str) -> float:
        """Calculate similarity between two images"""
        # Extract feature vectors
        image1 = self._load_image(image_path1)
        image2 = self._load_image(image_path2)
        
        if image1 is None or image2 is None:
            return 0.0
            
        features1 = self._extract_feature_vector(image1)
        features2 = self._extract_feature_vector(image2)
        
        # Calculate cosine similarity
        similarity = np.dot(features1, features2) / (np.linalg.norm(features1) * np.linalg.norm(features2))
        
        return float(similarity)


if __name__ == "__main__":
    # Test the image analyzer
    analyzer = ImageAnalyzer()
    
    # Create a test image if needed
    test_image = "tests/samples/images/test.jpg"
    if not os.path.exists(test_image):
        os.makedirs("tests/samples/images", exist_ok=True)
        # Create a simple test image
        img = Image.new('RGB', (224, 224), color='red')
        img.save(test_image)
        
    # Analyze the test image
    results = analyzer.analyze_image(test_image)
    logger.info(f"Analysis results: {json.dumps(results, indent=2)}")