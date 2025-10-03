#!/usr/bin/env python3
"""
Multi-Dimensional Content Classification Pipeline
=================================================

Advanced zero-shot classification system untuk TikTok-level recommendation accuracy.
Supports comprehensive content labeling dengan percentage scoring across multiple dimensions.

Features:
- Zero-shot classification dengan Hugging Face transformers
- Multi-modal analysis (text, audio transcript, visual content)  
- Percentage-based confidence scoring
- Advanced emotional profiling
- Purpose dan intent detection
- Audience targeting predictions
- Viral potential scoring

Author: Content Analysis System V3
Date: September 2025
"""

import sys
import json
import warnings
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import numpy as np
from collections import defaultdict
import re

# Suppress warnings untuk cleaner output
warnings.filterwarnings("ignore")
logging.getLogger("transformers").setLevel(logging.WARNING)
logging.getLogger("torch").setLevel(logging.WARNING)

try:
    from transformers import pipeline, AutoTokenizer, AutoModel
    import torch
    from sentence_transformers import SentenceTransformer
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    print("⚠️ Transformers not available. Install: pip install transformers torch sentence-transformers", file=sys.stderr)
    TRANSFORMERS_AVAILABLE = False

# ============================================================================
# DATA STRUCTURES untuk Multi-Dimensional Classification
# ============================================================================

@dataclass
class EmotionalProfile:
    """Emotional profiling dengan percentage scoring"""
    happy: float = 0.0
    funny: float = 0.0
    inspiring: float = 0.0
    relaxing: float = 0.0
    exciting: float = 0.0
    sad: float = 0.0
    angry: float = 0.0
    surprising: float = 0.0
    dominant_emotion: Optional[str] = None
    emotion_intensity: float = 0.0

@dataclass
class PurposeAnalysis:
    """Purpose dan intent analysis"""
    entertainment: float = 0.0
    educational: float = 0.0
    promotional: float = 0.0
    inspirational: float = 0.0
    news: float = 0.0
    tutorial: float = 0.0
    lifestyle: float = 0.0
    dominant_purpose: Optional[str] = None

@dataclass
class EngagementPredictions:
    """Engagement prediction scores"""
    viral_potential: float = 0.0
    watch_time_predictor: float = 0.0
    shareability_score: float = 0.0
    comment_worthiness: float = 0.0
    like_probability: float = 0.0
    save_probability: float = 0.0

@dataclass
class AgeTargeting:
    """Age group targeting scores"""
    gen_z: float = 0.0        # 16-24
    millennial: float = 0.0   # 25-40
    gen_x: float = 0.0        # 41-55
    boomer: float = 0.0       # 55+
    primary_age_group: Optional[str] = None

@dataclass
class GenderAppeal:
    """Gender appeal analysis"""
    male: float = 0.0
    female: float = 0.0
    non_binary: float = 0.0
    gender_neutrality: float = 0.0

@dataclass
class InterestProfile:
    """Interest dan lifestyle clusters"""
    technology: float = 0.0
    lifestyle: float = 0.0
    sports: float = 0.0
    arts: float = 0.0
    business: float = 0.0
    health: float = 0.0
    food: float = 0.0
    travel: float = 0.0
    gaming: float = 0.0
    fashion: float = 0.0
    dominant_interest: Optional[str] = None

@dataclass
class FormatAnalysis:
    """Content format dimensions"""
    tutorial: float = 0.0
    showcase: float = 0.0
    story_telling: float = 0.0
    reaction: float = 0.0
    comparison: float = 0.0
    behind_scenes: float = 0.0
    q_and_a: float = 0.0
    dominant_format: Optional[str] = None

@dataclass
class TemporalClassification:
    """Temporal relevance classification"""
    trending_now: float = 0.0
    seasonal: float = 0.0
    evergreen: float = 0.0
    news_related: float = 0.0
    event_driven: float = 0.0
    dominant_temporal_type: Optional[str] = None

@dataclass
class SocialContext:
    """Social context dan viral potential"""
    collaboration_potential: float = 0.0
    meme_potential: float = 0.0
    challenge_potential: float = 0.0
    remix_potential: float = 0.0
    discussion_potential: float = 0.0

@dataclass
class MultidimensionalClassification:
    """Comprehensive multi-dimensional classification hasil"""
    # Core categories
    primary_category: str = ""
    primary_confidence: float = 0.0
    secondary_category: Optional[str] = None
    secondary_confidence: Optional[float] = None
    tertiary_category: Optional[str] = None
    tertiary_confidence: Optional[float] = None
    
    # Analysis dimensions
    emotional_profile: EmotionalProfile = None
    purpose_analysis: PurposeAnalysis = None
    engagement_predictions: EngagementPredictions = None
    age_targeting: AgeTargeting = None
    gender_appeal: GenderAppeal = None
    interest_profile: InterestProfile = None
    format_analysis: FormatAnalysis = None
    temporal_classification: TemporalClassification = None
    social_context: SocialContext = None
    
    # Meta information
    confidence_aggregate: float = 0.0
    model_version: str = "v3.0"
    classification_method: str = "zero_shot_ensemble"
    
    def __post_init__(self):
        """Initialize nested dataclasses if None"""
        if self.emotional_profile is None:
            self.emotional_profile = EmotionalProfile()
        if self.purpose_analysis is None:
            self.purpose_analysis = PurposeAnalysis()
        if self.engagement_predictions is None:
            self.engagement_predictions = EngagementPredictions()
        if self.age_targeting is None:
            self.age_targeting = AgeTargeting()
        if self.gender_appeal is None:
            self.gender_appeal = GenderAppeal()
        if self.interest_profile is None:
            self.interest_profile = InterestProfile()
        if self.format_analysis is None:
            self.format_analysis = FormatAnalysis()
        if self.temporal_classification is None:
            self.temporal_classification = TemporalClassification()
        if self.social_context is None:
            self.social_context = SocialContext()

# ============================================================================
# MULTI-DIMENSIONAL CLASSIFIER CLASS
# ============================================================================

class MultiDimensionalClassifier:
    """
    Advanced multi-dimensional content classifier menggunakan zero-shot learning
    untuk comprehensive content analysis setaraf dengan TikTok/YouTube/Instagram.
    """
    
    def __init__(self):
        """Initialize classifier dengan pre-defined label categories"""
        self.classifier = None
        self.sentence_model = None
        self.initialize_models()
        self.initialize_label_categories()
    
    def initialize_models(self):
        """Initialize Hugging Face models untuk zero-shot classification"""
        if not TRANSFORMERS_AVAILABLE:
            print("⚠️ Transformers not available, using fallback classification", file=sys.stderr)
            return
        
        try:
            print("🤖 Loading zero-shot classification model...", file=sys.stderr)
            
            # Use multilingual model untuk better Malay support
            model_name = "facebook/bart-large-mnli"
            self.classifier = pipeline(
                "zero-shot-classification",
                model=model_name,
                device=0 if torch.cuda.is_available() else -1  # GPU if available
            )
            
            # Load sentence transformer untuk text embeddings
            print("🔤 Loading sentence transformer model...", file=sys.stderr)
            self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
            
            print("✅ Models loaded successfully", file=sys.stderr)
            
        except Exception as e:
            print(f"⚠️ Model loading failed: {e}", file=sys.stderr)
            print("Using fallback classification", file=sys.stderr)
    
    def initialize_label_categories(self):
        """Initialize comprehensive label categories untuk semua dimensions"""
        
        # Primary content categories - ORDER MATTERS for zero-shot classification priority
        self.primary_categories = [
            # High priority specific categories first
            "gaming", "computers", "technology", "programming", "software",
            "animals", "pets", "dogs", "cats", "golden_retriever",
            "food", "cooking", "recipes",
            "music", "dance", "entertainment", "comedy",
            "sports", "fitness", "health", "beauty", "fashion",
            "travel", "automotive", "business", "news", "politics",
            "art", "crafts", "photography", "home", "family", "relationships",
            
            # Generic categories last (will be selected only if specific ones don't match)
            "education", "lifestyle", "nature"
        ]
        
        # Emotional categories
        self.emotional_categories = [
            "happy", "funny", "inspiring", "relaxing", "exciting", 
            "sad", "angry", "surprising", "nostalgic", "romantic"
        ]
        
        # Purpose categories
        self.purpose_categories = [
            "entertainment", "educational", "promotional", "inspirational",
            "news", "tutorial", "lifestyle", "review", "showcase", "documentary"
        ]
        
        # Age targeting categories
        self.age_categories = [
            "appeals to teenagers", "appeals to young adults", 
            "appeals to middle aged adults", "appeals to elderly"
        ]
        
        # Gender appeal categories  
        self.gender_categories = [
            "appeals to men", "appeals to women", "gender neutral content"
        ]
        
        # Interest categories
        self.interest_categories = [
            "technology focused", "lifestyle focused", "sports focused", 
            "arts focused", "business focused", "health focused",
            "food focused", "travel focused", "gaming focused", "fashion focused"
        ]
        
        # Format categories
        self.format_categories = [
            "tutorial", "showcase", "story telling", "reaction", 
            "comparison", "behind the scenes", "question and answer"
        ]
        
        # Temporal categories
        self.temporal_categories = [
            "trending now", "seasonal content", "evergreen content",
            "news related", "event driven"
        ]
        
        # Social context categories
        self.social_categories = [
            "collaboration potential", "meme potential", "challenge potential",
            "remix potential", "discussion potential"
        ]
        
        # Engagement prediction categories
        self.engagement_categories = [
            "high viral potential", "high watch time potential", "high shareability",
            "comment worthy", "likely to be liked", "likely to be saved"
        ]
    
    def classify_with_fallback(self, text: str, categories: List[str], fallback_method: str = "keyword") -> Dict[str, float]:
        """
        Classify text dengan fallback method jika transformers tidak available
        """
        if self.classifier is not None:
            try:
                result = self.classifier(text, categories)
                scores = {}
                for label, score in zip(result['labels'], result['scores']):
                    scores[label] = float(score)
                return scores
            except Exception as e:
                print(f"⚠️ Classification failed: {e}, using fallback", file=sys.stderr)
        
        # Fallback: keyword-based classification
        return self._keyword_based_classification(text, categories)
    
    def _keyword_based_classification(self, text: str, categories: List[str]) -> Dict[str, float]:
        """
        Fallback classification menggunakan keyword matching
        """
        text_lower = text.lower()
        scores = {}
        
        # Define keyword mappings untuk major categories
        keyword_mappings = {
            # Primary categories
            "animals": ["animal", "dog", "cat", "pet", "bird", "anjing", "kucing", "haiwan"],
            "food": ["food", "eat", "cooking", "recipe", "makanan", "masak", "sedap"],
            "music": ["music", "sing", "song", "muzik", "lagu", "nyanyi"],
            "comedy": ["funny", "joke", "laugh", "kelakar", "lawak", "gelak"],
            "education": ["learn", "teach", "education", "belajar", "ajar", "pendidikan"],
            
            # Emotions
            "happy": ["happy", "joy", "gembira", "suka", "senang"],
            "funny": ["funny", "hilarious", "kelakar", "lawak", "gelak"],
            "inspiring": ["inspire", "motivate", "inspiring", "motivasi", "inspirasi"],
            
            # Purposes
            "entertainment": ["fun", "entertaining", "hiburan", "seronok"],
            "educational": ["learn", "teach", "education", "tutorial", "belajar"],
            "promotional": ["buy", "product", "brand", "jual", "promosi"],
            
            # Age targeting
            "appeals to teenagers": ["teen", "young", "remaja", "muda"],
            "appeals to young adults": ["adult", "professional", "dewasa"],
            
            # Gender appeal
            "appeals to men": ["men", "male", "lelaki", "pria"],
            "appeals to women": ["women", "female", "wanita", "perempuan"],
        }
        
        for category in categories:
            score = 0.0
            if category in keyword_mappings:
                keywords = keyword_mappings[category]
                matches = sum(1 for keyword in keywords if keyword in text_lower)
                score = min(matches / len(keywords), 1.0)  # Normalize to 0-1
            else:
                # Generic keyword matching
                category_words = category.lower().split()
                matches = sum(1 for word in category_words if word in text_lower)
                score = min(matches / len(category_words), 1.0) if category_words else 0.0
            
            scores[category] = score
        
        # Normalize scores so they sum to 1
        total_score = sum(scores.values())
        if total_score > 0:
            scores = {k: v / total_score for k, v in scores.items()}
        
        return scores
    
    def analyze_comprehensive(self, content: Dict[str, Any]) -> MultidimensionalClassification:
        """
        Analyze content secara comprehensive across semua dimensions
        
        Args:
            content: Dictionary containing:
                - extracted_texts: List[str] - OCR text results
                - audio_transcript: str - Audio transcription  
                - file_name: str - Original file name
                - metadata: Dict - Additional metadata
        
        Returns:
            MultidimensionalClassification object dengan all analysis results
        """
        print("🔍 Starting comprehensive multi-dimensional analysis...", file=sys.stderr)
        
        # Combine all text content untuk analysis
        combined_text = self._prepare_text_for_analysis(content)
        
        # Check if we have visual category hint even if no text
        visual_category_hint = content.get('visual_category_hint', '')
        
        if not combined_text.strip() and not visual_category_hint:
            print("⚠️ No text content or visual hints available for classification", file=sys.stderr)
            return MultidimensionalClassification(
                primary_category="unknown",
                primary_confidence=0.0,
                classification_method="no_content"
            )
        
        # If we only have visual category hint, use it as base content
        if not combined_text.strip() and visual_category_hint:
            print(f"📸 Using visual category hint as primary content: {visual_category_hint}", file=sys.stderr)
            # Map visual categories to enriched text for better classification
            visual_to_text = {
                'dog': 'This is an image of a dog, which is a pet animal companion',
                'cat': 'This is an image of a cat, which is a pet animal companion',
                'animals': 'This is an image of animals in nature wildlife',
                'pet': 'This is an image of a pet animal companion',
                'food': 'This is an image of food cooking culinary content',
                'car': 'This is an image of a car vehicle automotive transportation',
                'people': 'This is an image of people social human portrait',
                'nature': 'This is an image of nature outdoors landscape scenery',
            }
            combined_text = visual_to_text.get(visual_category_hint, 
                                               f"This is an image with content related to {visual_category_hint}")
        
        print(f"📝 Analyzing text content: {len(combined_text)} characters", file=sys.stderr)
        
        # Initialize result structure
        result = MultidimensionalClassification()
        
        # 1. Primary Category Classification
        print("→ Classifying primary categories...", file=sys.stderr)
        primary_scores = self.classify_with_fallback(combined_text, self.primary_categories)
        result.primary_category, result.primary_confidence = self._get_top_prediction(primary_scores)
        
        # Get secondary and tertiary categories
        sorted_primary = sorted(primary_scores.items(), key=lambda x: x[1], reverse=True)
        if len(sorted_primary) > 1:
            result.secondary_category, result.secondary_confidence = sorted_primary[1]
        if len(sorted_primary) > 2:
            result.tertiary_category, result.tertiary_confidence = sorted_primary[2]
        
        # 2. Emotional Profile Analysis
        print("→ Analyzing emotional profile...", file=sys.stderr)
        emotional_scores = self.classify_with_fallback(combined_text, self.emotional_categories)
        result.emotional_profile = self._build_emotional_profile(emotional_scores, combined_text)
        
        # 3. Purpose Analysis
        print("→ Analyzing content purpose...", file=sys.stderr)
        purpose_scores = self.classify_with_fallback(combined_text, self.purpose_categories)
        result.purpose_analysis = self._build_purpose_analysis(purpose_scores)
        
        # 4. Age Targeting Analysis
        print("→ Analyzing age targeting...", file=sys.stderr)
        age_scores = self.classify_with_fallback(combined_text, self.age_categories)
        result.age_targeting = self._build_age_targeting(age_scores)
        
        # 5. Gender Appeal Analysis
        print("→ Analyzing gender appeal...", file=sys.stderr)
        gender_scores = self.classify_with_fallback(combined_text, self.gender_categories)
        result.gender_appeal = self._build_gender_appeal(gender_scores)
        
        # 6. Interest Profile Analysis  
        print("→ Analyzing interest profile...", file=sys.stderr)
        interest_scores = self.classify_with_fallback(combined_text, self.interest_categories)
        result.interest_profile = self._build_interest_profile(interest_scores)
        
        # 7. Format Analysis
        print("→ Analyzing content format...", file=sys.stderr)
        format_scores = self.classify_with_fallback(combined_text, self.format_categories)
        result.format_analysis = self._build_format_analysis(format_scores)
        
        # 8. Temporal Classification
        print("→ Analyzing temporal relevance...", file=sys.stderr)
        temporal_scores = self.classify_with_fallback(combined_text, self.temporal_categories)
        result.temporal_classification = self._build_temporal_classification(temporal_scores)
        
        # 9. Social Context Analysis
        print("→ Analyzing social context...", file=sys.stderr)
        social_scores = self.classify_with_fallback(combined_text, self.social_categories)
        result.social_context = self._build_social_context(social_scores)
        
        # 10. Engagement Predictions
        print("→ Predicting engagement potential...", file=sys.stderr)
        engagement_scores = self.classify_with_fallback(combined_text, self.engagement_categories)
        result.engagement_predictions = self._build_engagement_predictions(engagement_scores, content)
        
        # Calculate aggregate confidence
        result.confidence_aggregate = self._calculate_aggregate_confidence(result)
        
        print("✅ Multi-dimensional analysis completed!", file=sys.stderr)
        return result
    
    def _prepare_text_for_analysis(self, content: Dict[str, Any]) -> str:
        """Prepare dan combine text content untuk analysis"""
        text_parts = []
        
        # Add extracted texts (OCR)
        extracted_texts = content.get('extracted_texts', [])
        if extracted_texts:
            # Filter out visual context markers that were added by Rust
            filtered_texts = []
            for text in extracted_texts:
                if not text.startswith("Visual content:") and not text.startswith("Image caption:"):
                    filtered_texts.append(text)
                else:
                    # Still add the content but without the prefix
                    if text.startswith("Visual content:"):
                        filtered_texts.append(text.replace("Visual content:", "").strip())
                    elif text.startswith("Image caption:"):
                        filtered_texts.append(text.replace("Image caption:", "").strip())
            if filtered_texts:
                text_parts.append(" ".join(filtered_texts))
        
        # PRIORITY: Add vision response if available (most important for emotions)
        if 'vision_response' in content:
            vision_text = content['vision_response']
            if vision_text and vision_text.strip():
                text_parts.insert(0, f"Vision analysis: {vision_text}")  # Insert at beginning for priority
        
        # Add visual category hint if available
        visual_category_hint = content.get('visual_category_hint')
        if visual_category_hint and visual_category_hint != 'unknown':
            # Map CLIP categories to proper categories
            category_mapping = {
                'dog': 'animals pets dogs',
                'cat': 'animals pets cats',
                'animals': 'animals wildlife nature',
                'pet': 'animals pets companion',
                'food': 'food cooking culinary',
                'car': 'automotive vehicles transportation',
                'people': 'people social human',
                'nature': 'nature outdoors landscape',
                'technology': 'technology digital computers',
            }
            mapped_category = category_mapping.get(visual_category_hint, visual_category_hint)
            text_parts.append(f"Visual category: {mapped_category}")
        
        # Add audio transcript
        audio_content = content.get('audio_analysis', {})
        if isinstance(audio_content, dict) and 'content' in audio_content:
            audio_data = audio_content['content']
            if isinstance(audio_data, dict) and 'transcript' in audio_data:
                text_parts.append("Audio: " + audio_data['transcript'])
        
        # Add filename context (useful untuk classification)
        file_name = content.get('file_name', '')
        if file_name:
            # Clean filename dan add as context
            clean_name = re.sub(r'[^a-zA-Z\s]', ' ', file_name.lower())
            text_parts.append("Context: " + clean_name)
        
        return " ".join(text_parts).strip()
    
    def _get_top_prediction(self, scores: Dict[str, float]) -> Tuple[str, float]:
        """Get highest scoring prediction"""
        if not scores:
            return "unknown", 0.0
        
        top_category = max(scores, key=scores.get)
        return top_category, scores[top_category]
    
    def _build_emotional_profile(self, scores: Dict[str, float], combined_text: str = "") -> EmotionalProfile:
        """Build emotional profile dari classification scores dengan VADER sentiment analysis"""
        profile = EmotionalProfile()
        
        # First, try VADER sentiment analysis if we have text
        vader_emotions = self._analyze_sentiment_with_vader(combined_text)
        
        # Map scores ke emotional dimensions
        emotional_mapping = {
            'happy': 'happy',
            'funny': 'funny', 
            'inspiring': 'inspiring',
            'relaxing': 'relaxing',
            'exciting': 'exciting',
            'sad': 'sad',
            'angry': 'angry',
            'surprising': 'surprising'
        }
        
        # Use VADER analysis if available, otherwise use zero-shot scores
        if vader_emotions:
            print(f"🎭 Using VADER sentiment analysis for emotions: {vader_emotions}", file=sys.stderr)
            for emotion_key, profile_attr in emotional_mapping.items():
                if emotion_key in vader_emotions:
                    setattr(profile, profile_attr, vader_emotions[emotion_key])
                elif emotion_key in scores:
                    setattr(profile, profile_attr, scores[emotion_key])
        else:
            for emotion_key, profile_attr in emotional_mapping.items():
                if emotion_key in scores:
                    setattr(profile, profile_attr, scores[emotion_key])
        
        # Find dominant emotion
        emotion_scores = {k: getattr(profile, k) for k in emotional_mapping.values()}
        if emotion_scores:
            profile.dominant_emotion = max(emotion_scores, key=emotion_scores.get)
            profile.emotion_intensity = max(emotion_scores.values())
        
        return profile
    
    def _analyze_sentiment_with_vader(self, text: str) -> Dict[str, float]:
        """Analyze sentiment using VADER and map to emotions"""
        if not text.strip():
            return {}
        
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            
            analyzer = SentimentIntensityAnalyzer()
            scores = analyzer.polarity_scores(text)
            
            emotions = {}
            
            # Map VADER scores to emotions based on content analysis
            text_lower = text.lower()
            
            # Sadness detection (crying, tears, etc.)
            sadness_keywords = ['crying', 'tears', 'weeping', 'sobbing', 'sad', 'grief', 
                               'sorrow', 'upset', 'distressed', 'wiping tears',
                               'menangis', 'sedih', 'kecewa', 'dukacita']
            has_sadness = any(keyword in text_lower for keyword in sadness_keywords)
            
            # Happiness detection
            happiness_keywords = ['smiling', 'happy', 'joy', 'cheerful', 'laughing', 
                                 'grinning', 'delighted', 'pleased', 'content',
                                 'senyum', 'gembira', 'ceria', 'bahagia']
            has_happiness = any(keyword in text_lower for keyword in happiness_keywords)
            
            # Anger detection (including intensity/focus as determination)
            anger_keywords = ['angry', 'furious', 'rage', 'mad', 'irritated', 'annoyed',
                             'enraged', 'outraged', 'frustrated', 'marah', 'geram', 'berang']
            has_anger = any(keyword in text_lower for keyword in anger_keywords)
            
            # Intensity/Focus detection (maps to anger/determination)
            intensity_keywords = ['intense', 'focused', 'concentration', 'determined', 'serious', 
                                 'engaged', 'concentrating', 'intense expression', 'focused expression',
                                 'serious expression', 'determined look', 'deep concentration',
                                 'fokus', 'serius', 'konsentrasi', 'tekun']
            has_intensity = any(keyword in text_lower for keyword in intensity_keywords)
            
            # Use keyword detection + VADER sentiment
            if has_sadness:
                emotions['sad'] = min(0.8 + abs(scores['neg']) * 0.2, 0.95)
                emotions['happy'] = max(0.05, 0.3 - abs(scores['neg']) * 0.2)
                print(f"😢 Detected sadness in text, scores: sad={emotions['sad']:.2f}, happy={emotions['happy']:.2f}", file=sys.stderr)
            elif has_happiness:
                emotions['happy'] = min(0.8 + scores['pos'] * 0.2, 0.95)
                emotions['sad'] = max(0.05, 0.2 - scores['pos'] * 0.1)
                print(f"😊 Detected happiness in text, scores: happy={emotions['happy']:.2f}, sad={emotions['sad']:.2f}", file=sys.stderr)
            elif has_anger:
                emotions['angry'] = min(0.8 + abs(scores['neg']) * 0.2, 0.9)
                emotions['happy'] = max(0.05, 0.2 - abs(scores['neg']) * 0.1)
                print(f"😠 Detected anger in text, scores: angry={emotions['angry']:.2f}", file=sys.stderr)
            elif has_intensity:
                # Map intensity/focus to anger (determination) and inspiring
                emotions['angry'] = min(0.7 + abs(scores.get('compound', 0)) * 0.2, 0.85)
                emotions['inspiring'] = min(0.8 + abs(scores.get('compound', 0)) * 0.1, 0.9)
                emotions['happy'] = max(0.1, 0.4 - emotions['angry'] * 0.2)
                print(f"🎯 Detected intensity/focus in text, scores: angry={emotions['angry']:.2f}, inspiring={emotions['inspiring']:.2f}", file=sys.stderr)
            else:
                # Use general VADER sentiment mapping
                if scores['pos'] > 0.3:
                    emotions['happy'] = min(scores['pos'] + 0.3, 0.9)
                    emotions['inspiring'] = min(scores['pos'] + 0.1, 0.7)
                elif scores['neg'] > 0.3:
                    emotions['sad'] = min(scores['neg'] + 0.2, 0.8)
                    emotions['happy'] = max(0.1, 0.4 - scores['neg'])
            
            # Set other emotions based on context
            emotions.setdefault('funny', 0.2)
            emotions.setdefault('relaxing', 0.3)
            emotions.setdefault('exciting', 0.3)
            emotions.setdefault('inspiring', 0.3)
            emotions.setdefault('surprising', 0.2)
            
            return emotions
            
        except ImportError:
            print("⚠️ VADER Sentiment not available, skipping sentiment analysis", file=sys.stderr)
            return {}
        except Exception as e:
            print(f"⚠️ VADER Sentiment analysis failed: {e}", file=sys.stderr)
            return {}
    
    def _build_purpose_analysis(self, scores: Dict[str, float]) -> PurposeAnalysis:
        """Build purpose analysis dari classification scores"""
        analysis = PurposeAnalysis()
        
        purpose_mapping = {
            'entertainment': 'entertainment',
            'educational': 'educational',
            'promotional': 'promotional', 
            'inspirational': 'inspirational',
            'news': 'news',
            'tutorial': 'tutorial',
            'lifestyle': 'lifestyle'
        }
        
        for purpose_key, analysis_attr in purpose_mapping.items():
            if purpose_key in scores:
                setattr(analysis, analysis_attr, scores[purpose_key])
        
        # Find dominant purpose
        purpose_scores = {k: getattr(analysis, k) for k in purpose_mapping.values()}
        if purpose_scores:
            analysis.dominant_purpose = max(purpose_scores, key=purpose_scores.get)
        
        return analysis
    
    def _build_age_targeting(self, scores: Dict[str, float]) -> AgeTargeting:
        """Build age targeting dari classification scores"""
        targeting = AgeTargeting()
        
        age_mapping = {
            'appeals to teenagers': 'gen_z',
            'appeals to young adults': 'millennial',
            'appeals to middle aged adults': 'gen_x',
            'appeals to elderly': 'boomer'
        }
        
        for age_key, targeting_attr in age_mapping.items():
            if age_key in scores:
                setattr(targeting, targeting_attr, scores[age_key])
        
        # Find primary age group
        age_scores = {k: getattr(targeting, k) for k in age_mapping.values()}
        if age_scores:
            targeting.primary_age_group = max(age_scores, key=age_scores.get)
        
        return targeting
    
    def _build_gender_appeal(self, scores: Dict[str, float]) -> GenderAppeal:
        """Build gender appeal dari classification scores"""
        appeal = GenderAppeal()
        
        gender_mapping = {
            'appeals to men': 'male',
            'appeals to women': 'female',
            'gender neutral content': 'gender_neutrality'
        }
        
        for gender_key, appeal_attr in gender_mapping.items():
            if gender_key in scores:
                setattr(appeal, appeal_attr, scores[gender_key])
        
        # Calculate non_binary as average of male/female if not neutral
        if appeal.gender_neutrality < 0.5:
            appeal.non_binary = (appeal.male + appeal.female) / 2 * 0.3  # Lower weight
        
        return appeal
    
    def _build_interest_profile(self, scores: Dict[str, float]) -> InterestProfile:
        """Build interest profile dari classification scores"""
        profile = InterestProfile()
        
        interest_mapping = {
            'technology focused': 'technology',
            'lifestyle focused': 'lifestyle',
            'sports focused': 'sports',
            'arts focused': 'arts',
            'business focused': 'business',
            'health focused': 'health',
            'food focused': 'food',
            'travel focused': 'travel',
            'gaming focused': 'gaming',
            'fashion focused': 'fashion'
        }
        
        for interest_key, profile_attr in interest_mapping.items():
            if interest_key in scores:
                setattr(profile, profile_attr, scores[interest_key])
        
        # Find dominant interest
        interest_scores = {k: getattr(profile, k) for k in interest_mapping.values()}
        if interest_scores:
            profile.dominant_interest = max(interest_scores, key=interest_scores.get)
        
        return profile
    
    def _build_format_analysis(self, scores: Dict[str, float]) -> FormatAnalysis:
        """Build format analysis dari classification scores"""
        analysis = FormatAnalysis()
        
        format_mapping = {
            'tutorial': 'tutorial',
            'showcase': 'showcase',
            'story telling': 'story_telling',
            'reaction': 'reaction',
            'comparison': 'comparison',
            'behind the scenes': 'behind_scenes',
            'question and answer': 'q_and_a'
        }
        
        for format_key, analysis_attr in format_mapping.items():
            if format_key in scores:
                setattr(analysis, analysis_attr, scores[format_key])
        
        # Find dominant format
        format_scores = {k: getattr(analysis, k) for k in format_mapping.values()}
        if format_scores:
            analysis.dominant_format = max(format_scores, key=format_scores.get)
        
        return analysis
    
    def _build_temporal_classification(self, scores: Dict[str, float]) -> TemporalClassification:
        """Build temporal classification dari scores"""
        classification = TemporalClassification()
        
        temporal_mapping = {
            'trending now': 'trending_now',
            'seasonal content': 'seasonal',
            'evergreen content': 'evergreen',
            'news related': 'news_related',
            'event driven': 'event_driven'
        }
        
        for temporal_key, class_attr in temporal_mapping.items():
            if temporal_key in scores:
                setattr(classification, class_attr, scores[temporal_key])
        
        # Find dominant temporal type
        temporal_scores = {k: getattr(classification, k) for k in temporal_mapping.values()}
        if temporal_scores:
            classification.dominant_temporal_type = max(temporal_scores, key=temporal_scores.get)
        
        return classification
    
    def _build_social_context(self, scores: Dict[str, float]) -> SocialContext:
        """Build social context dari classification scores"""
        context = SocialContext()
        
        social_mapping = {
            'collaboration potential': 'collaboration_potential',
            'meme potential': 'meme_potential', 
            'challenge potential': 'challenge_potential',
            'remix potential': 'remix_potential',
            'discussion potential': 'discussion_potential'
        }
        
        for social_key, context_attr in social_mapping.items():
            if social_key in scores:
                setattr(context, context_attr, scores[social_key])
        
        return context
    
    def _build_engagement_predictions(self, scores: Dict[str, float], content: Dict[str, Any]) -> EngagementPredictions:
        """Build engagement predictions dengan content context"""
        predictions = EngagementPredictions()
        
        engagement_mapping = {
            'high viral potential': 'viral_potential',
            'high watch time potential': 'watch_time_predictor',
            'high shareability': 'shareability_score',
            'comment worthy': 'comment_worthiness',
            'likely to be liked': 'like_probability',
            'likely to be saved': 'save_probability'
        }
        
        for engage_key, pred_attr in engagement_mapping.items():
            if engage_key in scores:
                setattr(predictions, pred_attr, scores[engage_key])
        
        # Apply content-based adjustments
        self._apply_engagement_adjustments(predictions, content)
        
        # Apply visual content adjustments for images
        visual_category = content.get('visual_category_hint', '')
        if visual_category:
            self._apply_visual_engagement_adjustments(predictions, visual_category)
        
        return predictions
    
    def _apply_engagement_adjustments(self, predictions: EngagementPredictions, content: Dict[str, Any]):
        """Apply content-based adjustments ke engagement predictions"""
        
        # Extract text length (affects watch time)
        text_content = self._prepare_text_for_analysis(content)
        text_length = len(text_content.split())
        
        # Longer content → higher watch time potential
        if text_length > 50:
            predictions.watch_time_predictor = min(predictions.watch_time_predictor + 0.2, 1.0)
        
        # Check for Malaysian content (higher local shareability)
        if any(malay_word in text_content.lower() for malay_word in ['malaysia', 'melayu', 'rm', 'ringgit', 'kerajaan']):
            predictions.shareability_score = min(predictions.shareability_score + 0.15, 1.0)
        
        # Check for question/interactive content (higher comment potential)
        if any(indicator in text_content.lower() for indicator in ['?', 'apa', 'kenapa', 'bagaimana', 'siapa', 'bila']):
            predictions.comment_worthiness = min(predictions.comment_worthiness + 0.25, 1.0)
    
    def _apply_visual_engagement_adjustments(self, predictions: EngagementPredictions, visual_category: str):
        """Apply visual content-specific engagement adjustments"""
        
        # Pet content has high engagement potential
        if visual_category in ['dog', 'cat', 'pet', 'animals']:
            predictions.viral_potential = max(predictions.viral_potential, 0.75)
            predictions.shareability_score = max(predictions.shareability_score, 0.8)
            predictions.like_probability = max(predictions.like_probability, 0.85)
            predictions.save_probability = max(predictions.save_probability, 0.7)
            predictions.comment_worthiness = max(predictions.comment_worthiness, 0.65)
        
        # Food content is highly shareable
        elif visual_category in ['food', 'cooking']:
            predictions.shareability_score = max(predictions.shareability_score, 0.75)
            predictions.save_probability = max(predictions.save_probability, 0.8)
            predictions.like_probability = max(predictions.like_probability, 0.7)
        
        # People/portrait content
        elif visual_category in ['people', 'portrait']:
            predictions.like_probability = max(predictions.like_probability, 0.65)
            predictions.comment_worthiness = max(predictions.comment_worthiness, 0.7)
        
        # Nature/landscape content
        elif visual_category in ['nature', 'landscape']:
            predictions.save_probability = max(predictions.save_probability, 0.75)
            predictions.shareability_score = max(predictions.shareability_score, 0.65)
        
        # Technology content
        elif visual_category in ['technology', 'gadgets']:
            predictions.save_probability = max(predictions.save_probability, 0.7)
            predictions.shareability_score = max(predictions.shareability_score, 0.6)
    
    def _calculate_aggregate_confidence(self, result: MultidimensionalClassification) -> float:
        """Calculate overall confidence score untuk classification"""
        confidences = [
            result.primary_confidence,
            result.secondary_confidence or 0.0,
            result.emotional_profile.emotion_intensity,
            max([getattr(result.purpose_analysis, attr) for attr in ['entertainment', 'educational', 'promotional']]),
            max([getattr(result.engagement_predictions, attr) for attr in ['viral_potential', 'shareability_score']])
        ]
        
        # Weighted average dengan emphasis on primary classification
        weights = [0.4, 0.2, 0.2, 0.1, 0.1]
        weighted_confidence = sum(conf * weight for conf, weight in zip(confidences, weights))
        
        return min(weighted_confidence, 1.0)

# ============================================================================
# MAIN ANALYSIS FUNCTION
# ============================================================================

def analyze_content_multidimensional(content_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main function untuk comprehensive multi-dimensional content analysis
    
    Args:
        content_data: Content information including texts, audio, metadata
    
    Returns:
        Dictionary dengan comprehensive analysis results
    """
    try:
        print("🚀 Starting Multi-Dimensional Content Analysis", file=sys.stderr)
        
        # Initialize classifier
        classifier = MultiDimensionalClassifier()
        
        # Perform comprehensive analysis
        result = classifier.analyze_comprehensive(content_data)
        
        # Convert ke dictionary untuk JSON serialization
        result_dict = asdict(result)
        
        print("✅ Multi-dimensional analysis completed successfully", file=sys.stderr)
        return result_dict
        
    except Exception as e:
        print(f"❌ Multi-dimensional analysis failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        
        # Return basic fallback result
        return {
            "primary_category": "unknown",
            "primary_confidence": 0.0,
            "error": str(e),
            "classification_method": "failed"
        }

# ============================================================================
# COMMAND LINE INTERFACE
# ============================================================================

def main():
    """Command line interface untuk testing"""
    if len(sys.argv) < 2:
        print("Usage: python multidimensional_classifier.py <content_file.json>")
        sys.exit(1)
    
    content_file = sys.argv[1]
    
    try:
        with open(content_file, 'r', encoding='utf-8') as f:
            content_data = json.load(f)
        
        result = analyze_content_multidimensional(content_data)
        
        # Output result as JSON
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()