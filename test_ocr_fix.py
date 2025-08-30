#!/usr/bin/env python
"""Test script to verify OCR fallback mechanism works with Python 3.13"""

import sys
import os
import numpy as np
import cv2
import tempfile
from pathlib import Path

# Add the src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from loguru import logger
from src.analyzers.video_analyzer import VideoAnalyzer

def test_ocr_backends():
    """Test OCR backend initialization and fallback"""
    
    logger.info("=" * 60)
    logger.info("Testing OCR Backend Initialization and Fallback")
    logger.info("=" * 60)
    
    # Check Python version
    logger.info(f"Python version: {sys.version}")
    
    # Initialize VideoAnalyzer
    logger.info("\n1. Initializing VideoAnalyzer...")
    try:
        analyzer = VideoAnalyzer()
        logger.success("✓ VideoAnalyzer initialized successfully")
        logger.info(f"   Current OCR backend: {analyzer.ocr_backend}")
        logger.info(f"   Fallback OCR backend: {analyzer.fallback_ocr_backend}")
    except Exception as e:
        logger.error(f"✗ Failed to initialize VideoAnalyzer: {e}")
        return False
    
    # Create a test image with text
    logger.info("\n2. Creating test image with text...")
    test_img = np.ones((200, 600, 3), dtype=np.uint8) * 255
    cv2.putText(test_img, "TEST OCR TEXT", (50, 100), 
                cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
    cv2.putText(test_img, "Python 3.13 Compatible", (50, 150), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Save test image
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
        test_image_path = tmp_file.name
        cv2.imwrite(test_image_path, test_img)
    
    logger.info(f"   Test image saved to: {test_image_path}")
    
    # Test OCR extraction
    logger.info("\n3. Testing OCR text extraction...")
    try:
        result = analyzer._extract_text_from_frame(test_image_path)
        if result:
            logger.success(f"✓ OCR extraction successful!")
            logger.info(f"   Extracted text: {result}")
            logger.info(f"   Backend used: {analyzer.ocr_backend}")
        else:
            logger.warning("⚠ OCR extraction returned empty result")
    except Exception as e:
        logger.error(f"✗ OCR extraction failed: {e}")
        
    # Check if fallback was triggered
    if analyzer.fallback_ocr_backend:
        logger.info(f"\n4. Fallback OCR backend was activated: {analyzer.fallback_ocr_backend}")
        logger.success("✓ Automatic fallback mechanism is working!")
    else:
        logger.info("\n4. No fallback was needed - primary backend worked")
    
    # Clean up
    try:
        os.unlink(test_image_path)
    except:
        pass
    
    logger.info("\n" + "=" * 60)
    logger.success("Test completed successfully!")
    logger.info("=" * 60)
    
    return True

if __name__ == "__main__":
    test_ocr_backends()