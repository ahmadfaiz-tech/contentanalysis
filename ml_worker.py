"""
ML Worker Service - Handles all ML model processing
Pre-loads models once and processes jobs from Redis queue
"""

import asyncio
import json
import logging
import os
import signal
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

import redis.asyncio as redis
from loguru import logger

# Import existing analyzers
from src.analyzers.image_analyzer import ImageAnalyzer
from src.analyzers.video_analyzer import VideoAnalyzer
from src.analyzers.audio_analyzer import AudioAnalyzer


class MLWorkerService:
    """
    Main worker service that:
    1. Pre-loads all ML models at startup
    2. Listens to Redis queue for jobs
    3. Processes jobs and publishes results
    """
    
    def __init__(self, worker_id: int = 0, redis_url: str = "redis://localhost:6379"):
        self.worker_id = worker_id
        self.redis_url = redis_url
        self.redis_client = None
        self.pubsub = None
        self.running = True
        
        # Pre-load analyzers (this is the slow part, done ONCE)
        logger.info(f"Worker {worker_id}: Loading ML models...")
        self.start_time = datetime.now()
        
        try:
            logger.info("Loading Image Analyzer...")
            self.image_analyzer = ImageAnalyzer()
            logger.success("✓ Image Analyzer loaded")
            
            logger.info("Loading Video Analyzer...")
            self.video_analyzer = VideoAnalyzer()
            logger.success("✓ Video Analyzer loaded")
            
            logger.info("Loading Audio Analyzer...")
            self.audio_analyzer = AudioAnalyzer()
            logger.success("✓ Audio Analyzer loaded")
            
            load_time = (datetime.now() - self.start_time).total_seconds()
            logger.success(f"✅ All models loaded in {load_time:.2f} seconds")
            
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            traceback.print_exc()
            sys.exit(1)
            
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"Worker {self.worker_id}: Received signal {signum}, shutting down...")
        self.running = False
    
    async def connect_redis(self):
        """Connect to Redis"""
        try:
            self.redis_client = await redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            self.pubsub = self.redis_client.pubsub()
            await self.pubsub.subscribe("analysis_queue")
            logger.success(f"Worker {self.worker_id}: Connected to Redis")
            
            # Register worker
            await self.redis_client.setex(
                f"worker:{self.worker_id}:status",
                60,  # TTL 60 seconds
                json.dumps({
                    "worker_id": self.worker_id,
                    "status": "ready",
                    "started_at": self.start_time.isoformat(),
                    "models_loaded": ["image", "video", "audio"]
                })
            )
            
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    async def process_job(self, job_data: Dict[str, Any]):
        """Process a single analysis job"""
        job_id = job_data.get("id")
        file_path = job_data.get("file_path")
        job_type = job_data.get("job_type")
        
        logger.info(f"Worker {self.worker_id}: Processing job {job_id} ({job_type})")
        
        try:
            # Update job status
            await self.redis_client.setex(
                f"job:{job_id}",
                300,  # 5 minutes TTL
                json.dumps({
                    "status": "processing",
                    "worker_id": self.worker_id,
                    "started_at": datetime.now().isoformat()
                })
            )
            
            # Process based on type
            start_time = datetime.now()
            
            if job_type == "image":
                result = await self._process_image(file_path, job_id)
            elif job_type == "video":
                result = await self._process_video(file_path, job_id)
            elif job_type == "audio":
                result = await self._process_audio(file_path, job_id)
            else:
                raise ValueError(f"Unknown job type: {job_type}")
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Prepare final result
            final_result = {
                "job_id": job_id,
                "status": "completed",
                "content_id": result.get("content_id"),
                "analysis": result,
                "processing_time": processing_time,
                "completed_at": datetime.now().isoformat(),
                "worker_id": self.worker_id
            }
            
            # Store result in Redis
            await self.redis_client.setex(
                f"result:{job_id}",
                3600,  # 1 hour TTL
                json.dumps(final_result)
            )
            
            # Notify completion
            await self.redis_client.publish(
                f"job_complete:{job_id}",
                json.dumps({"status": "completed", "job_id": job_id})
            )
            
            # Remove job from processing
            await self.redis_client.delete(f"job:{job_id}")
            
            logger.success(f"Worker {self.worker_id}: Job {job_id} completed in {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Worker {self.worker_id}: Job {job_id} failed: {e}")
            traceback.print_exc()
            
            # Store error
            await self.redis_client.setex(
                f"result:{job_id}",
                3600,
                json.dumps({
                    "job_id": job_id,
                    "status": "failed",
                    "error": str(e),
                    "failed_at": datetime.now().isoformat(),
                    "worker_id": self.worker_id
                })
            )
            
            # Notify failure
            await self.redis_client.publish(
                f"job_complete:{job_id}",
                json.dumps({"status": "failed", "job_id": job_id, "error": str(e)})
            )
    
    async def _process_image(self, file_path: str, job_id: str) -> Dict:
        """Process image with progress updates"""
        await self._update_progress(job_id, 10, "Loading image...")
        
        # Run analyzer (synchronous) in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self.image_analyzer.analyze,
            file_path
        )
        
        await self._update_progress(job_id, 100, "Image analysis complete")
        return result
    
    async def _process_video(self, file_path: str, job_id: str) -> Dict:
        """Process video with progress updates"""
        await self._update_progress(job_id, 5, "Loading video...")
        
        # Video processing with progress callbacks
        def progress_callback(percent: int, message: str):
            asyncio.create_task(self._update_progress(job_id, percent, message))
        
        # Run analyzer in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self.video_analyzer.analyze,
            file_path
        )
        
        await self._update_progress(job_id, 100, "Video analysis complete")
        return result
    
    async def _process_audio(self, file_path: str, job_id: str) -> Dict:
        """Process audio with progress updates"""
        await self._update_progress(job_id, 10, "Loading audio...")
        
        # Run analyzer in thread pool
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self.audio_analyzer.analyze,
            file_path
        )
        
        await self._update_progress(job_id, 100, "Audio analysis complete")
        return result
    
    async def _update_progress(self, job_id: str, percent: int, message: str):
        """Update job progress in Redis"""
        try:
            await self.redis_client.setex(
                f"progress:{job_id}",
                60,  # 1 minute TTL
                json.dumps({
                    "job_id": job_id,
                    "progress": percent,
                    "message": message,
                    "updated_at": datetime.now().isoformat()
                })
            )
        except Exception as e:
            logger.error(f"Failed to update progress: {e}")
    
    async def heartbeat_loop(self):
        """Send periodic heartbeat to show worker is alive"""
        while self.running:
            try:
                await self.redis_client.setex(
                    f"worker:{self.worker_id}:heartbeat",
                    10,  # 10 seconds TTL
                    datetime.now().isoformat()
                )
                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"Heartbeat failed: {e}")
                await asyncio.sleep(5)
    
    async def listen_for_jobs(self):
        """Main loop - listen for jobs from Redis queue"""
        logger.info(f"Worker {self.worker_id}: Listening for jobs...")
        
        while self.running:
            try:
                # Get message with timeout
                message = await self.pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0
                )
                
                if message and message['type'] == 'message':
                    try:
                        job_data = json.loads(message['data'])
                        await self.process_job(job_data)
                    except json.JSONDecodeError as e:
                        logger.error(f"Invalid job data: {e}")
                        
            except Exception as e:
                logger.error(f"Error in job listener: {e}")
                await asyncio.sleep(1)
    
    async def run(self):
        """Run the worker service"""
        await self.connect_redis()
        
        # Start heartbeat
        heartbeat_task = asyncio.create_task(self.heartbeat_loop())
        
        # Start listening for jobs
        await self.listen_for_jobs()
        
        # Cleanup
        heartbeat_task.cancel()
        await self.redis_client.close()
        logger.info(f"Worker {self.worker_id}: Shutdown complete")


async def main():
    """Main entry point"""
    # Get configuration from environment
    worker_id = int(os.getenv("WORKER_ID", "0"))
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Setup logging
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>Worker-{extra[worker_id]}</cyan> | <level>{message}</level>",
        level="INFO"
    )
    logger.configure(extra={"worker_id": worker_id})
    
    # Create and run worker
    worker = MLWorkerService(worker_id, redis_url)
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())