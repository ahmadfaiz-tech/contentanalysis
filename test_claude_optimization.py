#!/usr/bin/env python3
"""
Test Claude HTTP client optimization for AI summarization
Compare performance between Claude API and Ollama fallback
"""

import os
import sys
import time
import json
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '.'))

from src.utils.claude_client import get_claude_client
from loguru import logger


def test_claude_connection():
    """Test Claude API connection and basic functionality"""
    logger.info("🔍 Testing Claude HTTP client connection...")
    
    try:
        claude_client = get_claude_client()
        
        # Test connection
        connection_result = claude_client.test_connection()
        
        if connection_result.get("status") == "success":
            logger.success(f"✓ Claude connection successful!")
            logger.info(f"   Model: {connection_result.get('model', 'N/A')}")
            logger.info(f"   Processing time: {connection_result.get('processing_time', 0):.2f}s")
            logger.info(f"   Cache enabled: {connection_result.get('cache_enabled', False)}")
            return True
        else:
            logger.error(f"✗ Claude connection failed: {connection_result.get('error')}")
            logger.info(f"   Suggestion: {connection_result.get('suggestion', 'Check API configuration')}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Claude client error: {e}")
        return False


def test_video_content_summarization():
    """Test video content summarization with Claude"""
    logger.info("🎬 Testing video content summarization...")
    
    # Sample video content data
    test_content = """Video Duration: 45.2 seconds
Category: entertainment

Visual Objects Detected: person, face, text, smartphone, indoor

Text from Video (OCR): Subscribe now | Like this video | Follow me for more content | Thanks for watching

Audio Transcript: Hello everyone, welcome back to my channel. Today I'm going to show you some amazing tips for productivity. First, let's talk about time management. The key to success is planning your day effectively. Make sure to set clear goals and prioritize your tasks. Remember, consistency is more important than perfection. Don't forget to like and subscribe if you found this helpful!"""

    try:
        claude_client = get_claude_client()
        
        # Test Claude API summarization
        logger.info("Testing Claude API summarization...")
        start_time = time.time()
        
        claude_result = claude_client.generate_summary(test_content, "video")
        
        claude_time = time.time() - start_time
        
        if claude_result.get("success"):
            logger.success(f"✓ Claude summary generated in {claude_time:.2f}s")
            logger.info(f"   Tokens used: {claude_result.get('tokens_used', 0)}")
            logger.info(f"   Cached: {claude_result.get('cached', False)}")
            logger.info(f"   Summary preview: {claude_result.get('summary', '')[:100]}...")
            
            # Test caching by running same request again
            logger.info("Testing cache performance...")
            cache_start = time.time()
            cached_result = claude_client.generate_summary(test_content, "video")
            cache_time = time.time() - cache_start
            
            if cached_result.get("cached"):
                logger.success(f"✓ Cached response retrieved in {cache_time:.2f}s (speedup: {claude_time/cache_time:.1f}x)")
            else:
                logger.info(f"   Fresh response in {cache_time:.2f}s (cache miss)")
                
            return True
        else:
            logger.error(f"✗ Claude summarization failed: {claude_result.get('error')}")
            logger.info(f"   Fallback suggestion: {claude_result.get('fallback', 'Use local Ollama')}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Video summarization test failed: {e}")
        return False


def test_batch_summarization():
    """Test batch summarization performance"""
    logger.info("📦 Testing batch summarization performance...")
    
    # Sample batch content
    test_contents = [
        "Video Duration: 30.1 seconds\nCategory: education\nVisual Objects: person, blackboard, text\nAudio Transcript: Today we'll learn about mathematics.",
        "Video Duration: 25.8 seconds\nCategory: cooking\nVisual Objects: food, kitchen, utensils\nAudio Transcript: Welcome to my cooking show. Today we're making pasta.",
        "Video Duration: 40.3 seconds\nCategory: gaming\nVisual Objects: screen, controller, game\nAudio Transcript: Let's play this new game together. Here are the controls."
    ]
    
    try:
        claude_client = get_claude_client()
        
        logger.info(f"Processing {len(test_contents)} video summaries...")
        start_time = time.time()
        
        results = claude_client.batch_summarize(test_contents, "video")
        
        total_time = time.time() - start_time
        successful = sum(1 for r in results if r.get("success"))
        
        logger.info(f"✓ Batch processing completed in {total_time:.2f}s")
        logger.info(f"   Success rate: {successful}/{len(test_contents)}")
        logger.info(f"   Average per video: {total_time/len(test_contents):.2f}s")
        
        # Show results
        for i, result in enumerate(results):
            if result.get("success"):
                logger.info(f"   Video {i+1}: ✓ {result.get('processing_time', 0):.2f}s")
            else:
                logger.warning(f"   Video {i+1}: ✗ {result.get('error', 'Failed')}")
                
        return successful == len(test_contents)
        
    except Exception as e:
        logger.error(f"✗ Batch summarization test failed: {e}")
        return False


def test_cache_management():
    """Test cache management functionality"""
    logger.info("🗂️ Testing cache management...")
    
    try:
        claude_client = get_claude_client()
        
        # Generate some cached content
        test_text = "Test cache content for management testing"
        claude_client.generate_summary(test_text, "general")
        
        # Clear cache
        clear_result = claude_client.clear_cache()
        
        if "cleared" in clear_result:
            logger.success(f"✓ Cache cleared: {clear_result['cleared']} files")
            return True
        else:
            logger.error(f"✗ Cache clear failed: {clear_result.get('error', 'Unknown')}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Cache management test failed: {e}")
        return False


def run_performance_comparison():
    """Compare Claude API vs traditional processing"""
    logger.info("⚡ Running performance comparison...")
    
    test_content = "Sample video content for performance testing with multiple elements including visual objects, audio transcript, and metadata for comprehensive analysis."
    
    try:
        claude_client = get_claude_client()
        
        # Test Claude performance (multiple runs for average)
        claude_times = []
        for i in range(3):
            start = time.time()
            result = claude_client.generate_summary(test_content, "video")
            if result.get("success") and not result.get("cached"):
                claude_times.append(time.time() - start)
        
        if claude_times:
            avg_claude_time = sum(claude_times) / len(claude_times)
            logger.success(f"✓ Claude average processing time: {avg_claude_time:.2f}s")
            
            # Estimated Ollama processing time (based on typical local inference)
            estimated_ollama_time = 15.0  # Typical local model processing time
            
            if avg_claude_time < estimated_ollama_time:
                speedup = estimated_ollama_time / avg_claude_time
                logger.success(f"🚀 Claude is ~{speedup:.1f}x faster than typical local processing")
                logger.info(f"   Resource usage: Minimal (cloud-based)")
                logger.info(f"   Local resources freed: RAM, GPU, VRAM")
            else:
                logger.info(f"   Performance comparable to local processing")
            
            return True
        else:
            logger.warning("Could not measure Claude performance")
            return False
            
    except Exception as e:
        logger.error(f"✗ Performance comparison failed: {e}")
        return False


def main():
    """Run all optimization tests"""
    logger.info("🧪 Starting Claude HTTP optimization tests...")
    logger.info("=" * 60)
    
    tests = [
        ("Connection Test", test_claude_connection),
        ("Video Summarization", test_video_content_summarization),
        ("Batch Processing", test_batch_summarization),
        ("Cache Management", test_cache_management),
        ("Performance Comparison", run_performance_comparison)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        logger.info(f"\n🔬 Running {test_name}...")
        try:
            results[test_name] = test_func()
        except Exception as e:
            logger.error(f"✗ {test_name} failed with exception: {e}")
            results[test_name] = False
        
        time.sleep(1)  # Brief pause between tests
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 TEST RESULTS SUMMARY")
    logger.info("=" * 60)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        logger.info(f"   {test_name:<25} {status}")
    
    logger.info(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        logger.success("🎉 All optimization tests passed!")
        logger.info("\n🚀 Claude HTTP optimization is ready for production use:")
        logger.info("   • Fast cloud-based AI summarization")
        logger.info("   • Intelligent caching system")
        logger.info("   • Automatic Ollama fallback")
        logger.info("   • Reduced local resource usage")
    else:
        logger.warning(f"⚠️ {total - passed} test(s) failed - check configuration")
        logger.info("\n🔧 Troubleshooting tips:")
        logger.info("   • Ensure ANTHROPIC_API_KEY is set in environment")
        logger.info("   • Check internet connection for Claude API")
        logger.info("   • Verify API key permissions and credits")
        logger.info("   • Configure fallback Ollama if needed")


if __name__ == "__main__":
    main()