"""
Ollama Vision Analysis Integration
Provides Python wrapper functions for vision-capable AI models
"""

import ollama
import base64
import json
import logging
from typing import Dict, List, Optional, Union
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OllamaVisionAnalyzer:
    """Vision analysis using Ollama models"""
    
    def __init__(self):
        self.available_models = self._check_available_models()
        self.model = self._get_best_model() if self.available_models else None
        logger.info(f"Available vision models: {self.available_models}")
        if self.model:
            logger.info(f"Selected best model: {self.model}")
    
    def _check_available_models(self) -> List[str]:
        """Check which vision models are available"""
        try:
            models = ollama.list()
            vision_models = []
            
            # Handle different response formats from Ollama
            if hasattr(models, 'models'):
                # ListResponse object format
                model_list = models.models
            elif hasattr(models, 'get'):
                # Dictionary format
                model_list = models.get('models', [])
            else:
                logger.warning(f"Unexpected Ollama response format: {type(models)}")
                return []
            
            for model in model_list:
                # Handle different model object formats
                if hasattr(model, 'name'):
                    model_name = model.name
                elif isinstance(model, dict):
                    model_name = model.get('name', '')
                else:
                    model_name = str(model)
                
                # Check if model name starts with any of our vision model prefixes
                if any(model_name.lower().startswith(vm.lower()) for vm in ['llava', 'qwen2.5vl', 'minicpm-v']):
                    vision_models.append(model_name)
                    logger.info(f"Found vision model: {model_name}")
            
            return vision_models
        except Exception as e:
            logger.error(f"Failed to check available models: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []
    
    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64 for Ollama"""
        try:
            with open(image_path, 'rb') as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            logger.error(f"Failed to encode image {image_path}: {e}")
            raise
    
    def classify_document(self, image_path: str, model: str = None) -> Dict:
        """
        Classify document type and extract key information
        Specifically optimized for exam papers, textbooks, forms, etc.
        """
        if not self.available_models:
            raise RuntimeError("No vision models available. Please install vision models first.")
        
        # Use best available model if not specified
        if not model:
            model = self._get_best_model()
        
        try:
            image_b64 = self._encode_image(image_path)
            
            prompt = """Analyze this document image and provide a detailed classification:

1. DOCUMENT TYPE: Identify the specific type (exam_paper, textbook, worksheet, form, certificate, etc.)
2. SUBJECT/TOPIC: What subject or topic is this document about?
3. EDUCATIONAL_LEVEL: What education level (university, high_school, elementary, etc.)?
4. KEY_ELEMENTS: List important visual elements you see
5. TEXT_CONTENT: Summarize any visible text content
6. CONFIDENCE: Rate your confidence (0.0-1.0)

Focus on educational content classification. Be specific about exam papers, course codes, academic subjects.

Respond in this JSON format:
{
    "document_type": "exam_paper|textbook|worksheet|form|certificate|other",
    "subject": "subject name or topic",
    "educational_level": "university|high_school|elementary|other",
    "course_code": "course code if visible",
    "key_elements": ["element1", "element2"],
    "text_summary": "summary of visible text",
    "confidence": 0.85
}"""

            response = ollama.generate(
                model=model,
                prompt=prompt,
                images=[image_b64]
            )
            
            # Parse JSON response
            try:
                result = json.loads(response['response'])
                result['model_used'] = model
                result['analysis_type'] = 'document_classification'
                return result
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                return {
                    'document_type': 'unknown',
                    'subject': 'unknown',
                    'educational_level': 'unknown',
                    'course_code': '',
                    'key_elements': [],
                    'text_summary': response['response'],
                    'confidence': 0.5,
                    'model_used': model,
                    'analysis_type': 'document_classification'
                }
                
        except Exception as e:
            logger.error(f"Document classification failed: {e}")
            raise

    def analyze_image_content(self, image_path: str, model: str = None) -> Dict:
        """
        General image content analysis
        """
        if not self.available_models:
            raise RuntimeError("No vision models available")
        
        if not model:
            model = self._get_best_model()
        
        try:
            image_b64 = self._encode_image(image_path)
            
            prompt = """Analyze this image and describe what you see:

1. MAIN_OBJECTS: What are the primary objects or subjects?
2. SCENE_TYPE: What type of scene is this (indoor, outdoor, document, etc.)?
3. ACTIVITIES: Any activities or actions happening?
4. TEXT_PRESENT: Is there any text visible?
5. QUALITY: Image quality assessment

Provide detailed but concise analysis in JSON format:
{
    "main_objects": ["object1", "object2"],
    "scene_type": "indoor|outdoor|document|closeup|other",
    "activities": ["activity1", "activity2"],
    "text_present": true/false,
    "text_content": "any visible text",
    "quality": "high|medium|low",
    "description": "detailed description"
}"""

            response = ollama.generate(
                model=model,
                prompt=prompt,
                images=[image_b64]
            )
            
            try:
                result = json.loads(response['response'])
                result['model_used'] = model
                result['analysis_type'] = 'general_image_analysis'
                return result
            except json.JSONDecodeError:
                return {
                    'main_objects': [],
                    'scene_type': 'unknown',
                    'activities': [],
                    'text_present': False,
                    'text_content': '',
                    'quality': 'unknown',
                    'description': response['response'],
                    'model_used': model,
                    'analysis_type': 'general_image_analysis'
                }
                
        except Exception as e:
            logger.error(f"Image content analysis failed: {e}")
            raise

    def extract_text_from_image(self, image_path: str, model: str = None) -> Dict:
        """
        Extract and transcribe text from images (OCR alternative)
        """
        if not self.available_models:
            raise RuntimeError("No vision models available")
        
        if not model:
            model = self._get_best_model()
        
        try:
            image_b64 = self._encode_image(image_path)
            
            prompt = """Extract ALL visible text from this image. Transcribe exactly as you see it, maintaining structure and formatting.

Include:
- All readable text
- Numbers, codes, titles
- Headers and subheaders
- Questions and answers if present
- Preserve line breaks and structure

Respond in JSON format:
{
    "extracted_text": "all text transcribed exactly",
    "text_blocks": ["block1", "block2"],
    "has_structured_content": true/false,
    "language": "english|malay|mixed|other",
    "confidence": 0.9
}"""

            response = ollama.generate(
                model=model,
                prompt=prompt,
                images=[image_b64]
            )
            
            try:
                result = json.loads(response['response'])
                result['model_used'] = model
                result['analysis_type'] = 'text_extraction'
                return result
            except json.JSONDecodeError:
                return {
                    'extracted_text': response['response'],
                    'text_blocks': [response['response']],
                    'has_structured_content': False,
                    'language': 'unknown',
                    'confidence': 0.7,
                    'model_used': model,
                    'analysis_type': 'text_extraction'
                }
                
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            raise

    def analyze_video_frame(self, frame_path: str, model: str = None) -> Dict:
        """
        Analyze a single video frame
        """
        # For video frames, use the same image analysis but with video-specific prompts
        if not self.available_models:
            raise RuntimeError("No vision models available")
        
        if not model:
            model = self._get_best_model()
        
        try:
            image_b64 = self._encode_image(frame_path)
            
            prompt = """Analyze this video frame:

1. SCENE_CONTENT: What's happening in this frame?
2. PEOPLE: How many people and what are they doing?
3. OBJECTS: Key objects visible
4. SETTING: Indoor/outdoor, type of location
5. ACTION: Any movement or activity
6. TEXT_OVERLAY: Any text or graphics overlaid on video

Respond in JSON format:
{
    "scene_content": "description of scene",
    "people_count": 0,
    "people_activity": "what people are doing",
    "key_objects": ["object1", "object2"],
    "setting": "indoor|outdoor|studio|other",
    "actions": ["action1", "action2"],
    "text_overlay": "any overlay text",
    "frame_type": "presentation|talking_head|demonstration|other"
}"""

            response = ollama.generate(
                model=model,
                prompt=prompt,
                images=[image_b64]
            )
            
            try:
                result = json.loads(response['response'])
                result['model_used'] = model
                result['analysis_type'] = 'video_frame_analysis'
                return result
            except json.JSONDecodeError:
                return {
                    'scene_content': response['response'],
                    'people_count': 0,
                    'people_activity': 'unknown',
                    'key_objects': [],
                    'setting': 'unknown',
                    'actions': [],
                    'text_overlay': '',
                    'frame_type': 'unknown',
                    'model_used': model,
                    'analysis_type': 'video_frame_analysis'
                }
                
        except Exception as e:
            logger.error(f"Video frame analysis failed: {e}")
            raise

    def _get_best_model(self) -> str:
        """Select the best available vision model"""
        if not self.available_models:
            raise RuntimeError("No vision models available")
        
        # Priority order: llava (best quality) -> qwen2.5vl (2025 specialist) -> minicpm-v (compact)
        for preferred in ['llava:13b', 'qwen2.5vl', 'minicpm-v']:
            for model in self.available_models:
                # Check if model starts with the preferred base name (handles :latest tags)
                base_name = preferred.split(':')[0]  # Get base name without tag
                if model.lower().startswith(base_name.lower()):
                    return model
        
        # Return first available if none match preferences
        return self.available_models[0]
    
    def get_available_vision_models(self) -> List[str]:
        """Get list of available vision models"""
        return self.available_models.copy()

# Convenience functions for Rust integration
def classify_document(image_path: str, model: str = None) -> Dict:
    """Standalone function for document classification"""
    analyzer = OllamaVisionAnalyzer()
    return analyzer.classify_document(image_path, model)

def analyze_image_content(image_path: str, model: str = None) -> Dict:
    """Standalone function for general image analysis"""
    analyzer = OllamaVisionAnalyzer()
    return analyzer.analyze_image_content(image_path, model)

def extract_text_from_image(image_path: str, model: str = None) -> Dict:
    """Standalone function for text extraction"""
    analyzer = OllamaVisionAnalyzer()
    return analyzer.extract_text_from_image(image_path, model)

def analyze_video_frame(frame_path: str, model: str = None) -> Dict:
    """Standalone function for video frame analysis"""
    analyzer = OllamaVisionAnalyzer()
    return analyzer.analyze_video_frame(frame_path, model)

def check_vision_models_available() -> bool:
    """Check if any vision models are available"""
    analyzer = OllamaVisionAnalyzer()
    return len(analyzer.available_models) > 0

if __name__ == "__main__":
    # Test the vision analyzer
    analyzer = OllamaVisionAnalyzer()
    print(f"Available models: {analyzer.available_models}")