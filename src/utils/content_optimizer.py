"""
Content optimization utilities for fast AI processing
Aggressive preprocessing to reduce content length and improve speed
"""

import hashlib
import re
import time
import json
from typing import Dict, List, Any, Optional, Set
from pathlib import Path
from loguru import logger


class ContentOptimizer:
    """Optimizes content for faster AI processing"""
    
    def __init__(self, cache_dir: str = "temp/content_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Content similarity cache
        self.similarity_cache = {}
        self.processed_hashes = set()
        
        # Performance tracking
        self.stats = {
            'cache_hits': 0,
            'duplicates_skipped': 0,
            'preprocessing_time': 0,
            'tokens_saved': 0
        }
    
    def preprocess_content_for_speed(self, objects_detected: List[str], audio_transcript: str,
                                   extracted_texts: List[str], metadata: Dict[str, Any], 
                                   category: str) -> Dict[str, Any]:
        """Aggressively preprocess content to reduce length while preserving meaning"""
        
        start_time = time.time()
        
        # 1. Deduplicate and prioritize objects
        unique_objects = self._deduplicate_objects(objects_detected)
        
        # 2. Compress audio transcript aggressively
        compressed_transcript = self._compress_transcript(audio_transcript)
        
        # 3. Filter and merge OCR texts
        filtered_texts = self._filter_ocr_texts(extracted_texts)
        
        # 4. Extract essential metadata only
        essential_metadata = self._extract_essential_metadata(metadata)
        
        processed_content = {
            'objects': unique_objects,
            'transcript': compressed_transcript,
            'texts': filtered_texts,
            'metadata': essential_metadata,
            'category': category,
            'processing_time': time.time() - start_time
        }
        
        # Track token savings
        original_length = len(str(objects_detected) + audio_transcript + str(extracted_texts))
        processed_length = len(str(processed_content))
        self.stats['tokens_saved'] += max(0, original_length - processed_length)
        self.stats['preprocessing_time'] += processed_content['processing_time']
        
        return processed_content
    
    def _deduplicate_objects(self, objects: List[str]) -> List[str]:
        """Remove duplicate objects and keep only most relevant ones"""
        if not objects:
            return []
        
        # Remove duplicates while preserving order
        seen = set()
        unique_objects = []
        
        for obj in objects:
            obj_clean = obj.lower().strip()
            if obj_clean and obj_clean not in seen:
                seen.add(obj_clean)
                unique_objects.append(obj)
        
        # Prioritize important objects
        priority_objects = ['person', 'face', 'text', 'people', 'man', 'woman']
        prioritized = []
        others = []
        
        for obj in unique_objects:
            if any(priority in obj.lower() for priority in priority_objects):
                prioritized.append(obj)
            else:
                others.append(obj)
        
        # Return top 5 objects maximum
        return (prioritized + others)[:5]
    
    def _compress_transcript(self, transcript: str) -> str:
        """Aggressively compress audio transcript while keeping key information"""
        if not transcript:
            return ""
        
        # Remove common filler words and phrases
        filler_patterns = [
            r'\b(um|uh|ah|er|hmm|well|you know|like|basically|actually)\b',
            r'\b(so|and|but|or|then|now|okay|alright|right)\b',
            r'(please|thank you|thanks)',
            r'(subscribe|like|follow|comment|share)',
            r'(video|channel|content)',
            r'\b(the|a|an|is|was|were|are|be|been)\b'
        ]
        
        compressed = transcript.lower()
        
        # Remove filler words
        for pattern in filler_patterns[:3]:  # Only most important ones for speed
            compressed = re.sub(pattern, ' ', compressed, flags=re.IGNORECASE)
        
        # Remove extra whitespace
        compressed = re.sub(r'\s+', ' ', compressed).strip()
        
        # Keep only first 200 characters for speed
        if len(compressed) > 200:
            # Try to cut at sentence boundary
            sentences = compressed[:200].split('.')
            if len(sentences) > 1:
                compressed = '.'.join(sentences[:-1]) + '.'
            else:
                compressed = compressed[:200] + '...'
        
        return compressed
    
    def _filter_ocr_texts(self, texts: List[str]) -> List[str]:
        """Filter OCR texts to keep only meaningful content"""
        if not texts:
            return []
        
        filtered = []
        seen_texts = set()
        
        for text in texts:
            if not text or len(text.strip()) < 3:
                continue
            
            # Clean text
            clean_text = re.sub(r'[^\w\s]', ' ', text.strip())
            clean_text = re.sub(r'\s+', ' ', clean_text).strip().lower()
            
            # Skip duplicates
            if clean_text in seen_texts:
                continue
            
            # Skip common UI elements
            ui_patterns = ['subscribe', 'like', 'follow', 'share', 'comment', 'watch', 'click']
            if any(pattern in clean_text for pattern in ui_patterns):
                continue
            
            # Keep meaningful text
            if len(clean_text) >= 3:
                seen_texts.add(clean_text)
                filtered.append(text.strip()[:50])  # Limit length
        
        return filtered[:3]  # Maximum 3 OCR texts for speed
    
    def _extract_essential_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract only essential metadata for processing"""
        essential = {}
        
        # Only keep most important fields
        important_fields = ['duration', 'resolution', 'fps']
        
        for field in important_fields:
            if field in metadata and metadata[field] is not None:
                essential[field] = metadata[field]
        
        # Simplify duration
        if 'duration' in essential:
            duration = essential['duration']
            if isinstance(duration, (int, float)):
                if duration < 30:
                    essential['duration_category'] = 'short'
                elif duration < 120:
                    essential['duration_category'] = 'medium'
                else:
                    essential['duration_category'] = 'long'
        
        return essential
    
    def generate_content_hash(self, content: Dict[str, Any]) -> str:
        """Generate hash for content deduplication"""
        # Create simplified representation for hashing
        hash_content = {
            'objects': sorted(content.get('objects', [])),
            'transcript_preview': content.get('transcript', '')[:100],
            'category': content.get('category', '')
        }
        
        content_str = json.dumps(hash_content, sort_keys=True)
        return hashlib.md5(content_str.encode()).hexdigest()
    
    def is_duplicate_content(self, content: Dict[str, Any], similarity_threshold: float = 0.8) -> bool:
        """Check if content is duplicate or very similar to processed content"""
        content_hash = self.generate_content_hash(content)
        
        # Exact match
        if content_hash in self.processed_hashes:
            self.stats['duplicates_skipped'] += 1
            return True
        
        # Similarity check (simplified for speed)
        objects = set(obj.lower() for obj in content.get('objects', []))
        transcript_words = set(content.get('transcript', '').lower().split()[:20])
        
        for existing_hash in list(self.processed_hashes)[-10:]:  # Check last 10 only for speed
            if existing_hash in self.similarity_cache:
                existing_content = self.similarity_cache[existing_hash]
                existing_objects = set(obj.lower() for obj in existing_content.get('objects', []))
                existing_words = set(existing_content.get('transcript', '').lower().split()[:20])
                
                # Simple similarity score
                if objects and existing_objects:
                    obj_similarity = len(objects & existing_objects) / len(objects | existing_objects)
                    if obj_similarity > similarity_threshold:
                        self.stats['duplicates_skipped'] += 1
                        return True
                
                if transcript_words and existing_words:
                    word_similarity = len(transcript_words & existing_words) / len(transcript_words | existing_words)
                    if word_similarity > similarity_threshold:
                        self.stats['duplicates_skipped'] += 1
                        return True
        
        # Store for future similarity checks
        self.processed_hashes.add(content_hash)
        self.similarity_cache[content_hash] = content
        
        # Keep cache size manageable
        if len(self.similarity_cache) > 50:
            # Remove oldest entries
            oldest_hashes = list(self.similarity_cache.keys())[:10]
            for old_hash in oldest_hashes:
                del self.similarity_cache[old_hash]
                self.processed_hashes.discard(old_hash)
        
        return False
    
    def get_cached_similar_summary(self, content: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get cached summary for similar content"""
        cache_file = self.cache_dir / f"summary_{self.generate_content_hash(content)}.json"
        
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached_data = json.load(f)
                
                # Check if cache is still valid (24 hours)
                if time.time() - cached_data.get('timestamp', 0) < 86400:
                    self.stats['cache_hits'] += 1
                    logger.info("⚡ Using cached similar summary")
                    return cached_data.get('summary')
                else:
                    cache_file.unlink()
            except Exception as e:
                logger.debug(f"Failed to read cached summary: {e}")
        
        return None
    
    def cache_summary(self, content: Dict[str, Any], summary: Dict[str, Any]):
        """Cache summary result for future use"""
        cache_file = self.cache_dir / f"summary_{self.generate_content_hash(content)}.json"
        
        try:
            cache_data = {
                'timestamp': time.time(),
                'content_hash': self.generate_content_hash(content),
                'summary': summary
            }
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.debug(f"Failed to cache summary: {e}")
    
    def build_speed_optimized_prompt(self, content: Dict[str, Any], category: str) -> str:
        """Build short, direct prompt for faster processing"""
        
        # Very concise prompt template
        objects = ', '.join(content.get('objects', [])[:3])
        transcript = content.get('transcript', '')[:100]
        texts = ' | '.join(content.get('texts', [])[:2])
        
        # Simplified prompt for speed
        prompt = f"""Buat ringkasan video dalam Bahasa Malaysia (3-4 ayat sahaja):

KATEGORI: {category}
OBJEK: {objects if objects else 'Tiada'}
AUDIO: {transcript if transcript else 'Tiada'}
TEKS: {texts if texts else 'Tiada'}

RINGKASAN:"""

        return prompt
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance optimization statistics"""
        return {
            **self.stats,
            'cached_items': len(self.similarity_cache),
            'processed_items': len(self.processed_hashes)
        }


# Global instance
content_optimizer = ContentOptimizer()


def get_content_optimizer() -> ContentOptimizer:
    """Get global content optimizer instance"""
    return content_optimizer