#!/usr/bin/env python
"""Debug AI summary generation to identify why facts aren't included"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from loguru import logger
import json

def test_ocr_fact_processing():
    """Test OCR fact extraction method"""
    logger.info("=" * 70)
    logger.info("Testing OCR Fact Processing")
    logger.info("=" * 70)
    
    # Import the video analyzer
    from src.analyzers.video_analyzer import VideoAnalyzer
    
    # Create instance
    analyzer = VideoAnalyzer()
    
    # Test data from "tak halal 1 sen.mp4"
    ocr_texts = [
        "Menyesal link account dengan tiktok agencypartner, Komisyenkita 40 dia ambik; dahlah tak demembantu langsung: Janji manisje awal awal Sekarang kalau contact da palau yes Dah 3 kali diarejectbilakita request untukunlink Aku takhalalkan I sen pun duit komisyen yangkauamik dari akaunaku Ozavid",
        "Menyesal link account dengan tiktok agency partner, Komisyenkita 40 dia ambik, dah lah tak demembantu langsung: Janji manisjeawal awal: Sekarang kalau contact dia palauye: Dah 3 kalidia reject bila kitarequest untukunlink Aku takhalalkan I sen pun duit komisyen yangkau amik dariakaunaku",
        "Menyesal link account dengan tiktok agencypartner, Komisyenkita 40 dia ambik, dahlah tak demembantulangsungb Janjimanisje awal awal Sekarangkalau contact da palau yes Dah3 kali diarejectbilakita request untuk unlinka: Aku takhalalkan I senpun duit komisyen yangkauamik dariakaunaku"
    ]
    
    # Test OCR fact processing
    logger.info("🧪 Testing _process_ocr_facts method...")
    facts = analyzer._process_ocr_facts(ocr_texts)
    
    logger.info("📊 Extracted Facts:")
    for category, items in facts.items():
        logger.info(f"   {category}: {items}")
    
    # Test building prompt
    logger.info("\n🧪 Testing _build_ai_analysis_prompt method...")
    prompt = analyzer._build_ai_analysis_prompt(
        objects_detected=['woman presenting', 'video with captions'],
        audio_transcript='Terlukis lalikat insani Dari cinta laut dan ciewa',
        ocr_texts=ocr_texts,
        duration=16.1,
        category='people'
    )
    
    logger.info("📄 Generated Prompt:")
    logger.info("-" * 50)
    print(prompt)
    logger.info("-" * 50)
    
    return facts, prompt

def test_speed_optimized_prompt():
    """Test speed-optimized prompt generation"""
    logger.info("\n" + "=" * 70)
    logger.info("Testing Speed-Optimized Prompt")
    logger.info("=" * 70)
    
    from src.analyzers.video_analyzer import VideoAnalyzer
    
    analyzer = VideoAnalyzer()
    
    # Test data
    content = {
        'objects': ['woman presenting', 'video with captions'],
        'transcript': 'Terlukis lalikat insani Dari cinta laut dan ciewa',
        'texts': [
            "Menyesal link account dengan tiktok agency partner, Komisyen kita 40% dia ambik",
            "Dah 3 kali dia reject bila kita request untuk unlink", 
            "Aku tak halal kan 1 sen pun duit komisyen yang kau ambik"
        ],
        'metadata': {'duration': 16.1},
        'category': 'people'
    }
    
    logger.info("🧪 Testing _build_speed_optimized_prompt method...")
    prompt = analyzer._build_speed_optimized_prompt(content, 'people')
    
    logger.info("📄 Speed-Optimized Prompt:")
    logger.info("-" * 50)
    print(prompt)
    logger.info("-" * 50)
    
    return prompt

def test_current_ai_flow():
    """Test the current AI generation flow"""
    logger.info("\n" + "=" * 70)
    logger.info("Testing Current AI Generation Flow")
    logger.info("=" * 70)
    
    from src.analyzers.video_analyzer import VideoAnalyzer
    
    analyzer = VideoAnalyzer()
    
    # Mock data as it would appear in real flow
    frame_analyses = [
        {'labels': {'woman presenting': 0.9, 'video with captions': 0.8}},
        {'labels': {'woman presenting': 0.85, 'official statement video': 0.7}}
    ]
    
    audio_analysis = {
        'content': {
            'speech_fallback': {
                'transcript': 'Terlukis lalikat insani Dari cinta laut dan ciewa'
            }
        }
    }
    
    extracted_texts = [
        "Menyesal link account dengan tiktok agency partner, Komisyen kita 40% dia ambik",
        "Dah 3 kali dia reject bila kita request untuk unlink",
        "Aku tak halal kan 1 sen pun duit komisyen yang kau ambik dari akun aku"
    ]
    
    metadata = {'duration': 16.1, 'fps': 24, 'width': 576, 'height': 1024}
    
    logger.info("🧪 Testing _generate_ai_summary flow...")
    
    # Test the full flow
    try:
        result = analyzer._generate_ai_summary(
            frame_analyses=frame_analyses,
            audio_analysis=audio_analysis,
            extracted_texts=extracted_texts,
            metadata=metadata,
            category='people'
        )
        
        if result:
            logger.success("✅ AI Summary Generated!")
            logger.info(f"Model used: {result.get('model_used')}")
            logger.info(f"Processing time: {result.get('processing_time')}s")
            logger.info("📄 AI Summary Content:")
            logger.info("-" * 50)
            print(result.get('ai_summary', 'No summary'))
            logger.info("-" * 50)
            
            # Check if facts are included
            summary = result.get('ai_summary', '').lower()
            facts_found = []
            if '40' in summary:
                facts_found.append('40% komisyen')
            if '3 kali' in summary or 'tiga kali' in summary:
                facts_found.append('3 kali reject')
            if 'halal' in summary:
                facts_found.append('tak halal')
                
            if facts_found:
                logger.success(f"✅ Facts found in summary: {', '.join(facts_found)}")
            else:
                logger.error("❌ No specific facts found in summary!")
                
        else:
            logger.error("❌ AI Summary generation failed")
            
    except Exception as e:
        logger.error(f"❌ Error during AI summary generation: {e}")
    
    return result

if __name__ == "__main__":
    logger.info("🔍 Starting AI Summary Debug Analysis")
    
    # Test each component
    facts, prompt = test_ocr_fact_processing()
    speed_prompt = test_speed_optimized_prompt()
    result = test_current_ai_flow()
    
    logger.info("\n" + "=" * 70)
    logger.info("Debug Analysis Complete!")
    logger.info("=" * 70)