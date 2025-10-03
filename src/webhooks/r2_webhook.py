"""
R2 Webhook Handler for Content Analysis Pipeline
Handles automatic content download and analysis from Cloudflare R2
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import aiohttp
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)

# Configuration
REDIS_URL = "redis://localhost:6379"
R2_BUCKET = "nasi-content-r2"
CONTENT_ANALYSIS_API = "http://localhost:8080/api/v1"
QUEUE_NAME = "content:analysis:queue"

# Pydantic models
class R2UploadEvent(BaseModel):
    """R2 upload notification payload"""
    content_id: str
    user_id: str
    r2_url: str
    file_type: str  # image/video
    file_size: int
    upload_timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None

class AnalysisTask(BaseModel):
    """Task for content analysis queue"""
    task_id: str
    content_id: str
    user_id: str
    r2_url: str
    file_type: str
    priority: int = 5  # 1-10, higher = more priority
    retry_count: int = 0
    max_retries: int = 3
    created_at: datetime
    metadata: Optional[Dict[str, Any]] = None

class WebhookResponse(BaseModel):
    """Response for webhook requests"""
    success: bool
    task_id: str
    message: str
    queue_position: Optional[int] = None

# Redis connection pool
redis_pool = None

async def get_redis_client():
    """Get Redis client from pool"""
    global redis_pool
    if not redis_pool:
        redis_pool = redis.ConnectionPool.from_url(REDIS_URL)
    return redis.Redis(connection_pool=redis_pool)

async def calculate_priority(event: R2UploadEvent) -> int:
    """
    Calculate task priority based on various factors
    Similar to TikTok's content prioritization
    """
    priority = 5  # Default priority
    
    # Video gets higher priority than images
    if event.file_type == "video":
        priority += 2
    
    # Smaller files process faster, give slight priority
    if event.file_size < 10 * 1024 * 1024:  # < 10MB
        priority += 1
    
    # Check if user is premium/verified (would need user service)
    # if await is_premium_user(event.user_id):
    #     priority += 2
    
    return min(priority, 10)  # Cap at 10

async def queue_for_analysis(event: R2UploadEvent) -> str:
    """
    Queue content for analysis with priority
    """
    client = await get_redis_client()
    
    # Create analysis task
    task = AnalysisTask(
        task_id=f"task_{event.content_id}_{datetime.now().timestamp()}",
        content_id=event.content_id,
        user_id=event.user_id,
        r2_url=event.r2_url,
        file_type=event.file_type,
        priority=await calculate_priority(event),
        created_at=datetime.now(),
        metadata=event.metadata
    )
    
    # Add to priority queue (sorted set)
    queue_key = f"{QUEUE_NAME}:priority"
    await client.zadd(
        queue_key,
        {task.json(): -task.priority}  # Negative for higher priority first
    )
    
    # Also add to processing set for tracking
    await client.sadd(f"{QUEUE_NAME}:processing", task.task_id)
    
    # Store task details
    await client.hset(
        f"{QUEUE_NAME}:tasks",
        task.task_id,
        task.json()
    )
    
    # Get queue position
    position = await client.zrank(queue_key, task.json())
    
    logger.info(f"Queued task {task.task_id} at position {position}")
    
    return task.task_id

async def trigger_immediate_analysis(event: R2UploadEvent):
    """
    For high-priority content, trigger immediate analysis
    """
    async with aiohttp.ClientSession() as session:
        payload = {
            "content_id": event.content_id,
            "r2_url": event.r2_url,
            "file_type": event.file_type,
            "user_id": event.user_id
        }
        
        try:
            async with session.post(
                f"{CONTENT_ANALYSIS_API}/analyze/immediate",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=5)
            ) as resp:
                if resp.status == 202:
                    logger.info(f"Triggered immediate analysis for {event.content_id}")
                else:
                    logger.warning(f"Failed to trigger immediate analysis: {resp.status}")
        except Exception as e:
            logger.error(f"Error triggering immediate analysis: {e}")

async def notify_user(user_id: str, content_id: str, status: str):
    """
    Send notification to user about analysis status
    """
    client = await get_redis_client()
    
    notification = {
        "user_id": user_id,
        "type": "content_analysis",
        "content_id": content_id,
        "status": status,
        "timestamp": datetime.now().isoformat()
    }
    
    # Publish to user's notification channel
    await client.publish(
        f"user:{user_id}:notifications",
        json.dumps(notification)
    )

# FastAPI app
app = FastAPI(title="R2 Content Analysis Webhook")

@app.on_event("startup")
async def startup_event():
    """Initialize connections on startup"""
    logger.info("R2 Webhook handler starting up...")
    # Test Redis connection
    try:
        client = await get_redis_client()
        await client.ping()
        logger.info("Redis connection established")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global redis_pool
    if redis_pool:
        await redis_pool.disconnect()
    logger.info("R2 Webhook handler shutting down...")

@app.post("/webhook/r2/upload", response_model=WebhookResponse)
async def handle_r2_upload(
    event: R2UploadEvent,
    background_tasks: BackgroundTasks
):
    """
    Handle R2 upload webhook
    This is called when content is uploaded to R2
    """
    try:
        logger.info(f"Received R2 upload event for content_id: {event.content_id}")
        
        # Queue for analysis
        task_id = await queue_for_analysis(event)
        
        # For videos or premium users, trigger immediate processing
        if event.file_type == "video":
            background_tasks.add_task(trigger_immediate_analysis, event)
        
        # Notify user that analysis has started
        background_tasks.add_task(
            notify_user,
            event.user_id,
            event.content_id,
            "analysis_started"
        )
        
        # Get queue position
        client = await get_redis_client()
        queue_size = await client.zcard(f"{QUEUE_NAME}:priority")
        
        return WebhookResponse(
            success=True,
            task_id=task_id,
            message="Content queued for analysis",
            queue_position=queue_size
        )
        
    except Exception as e:
        logger.error(f"Error handling R2 upload webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/webhook/status/{task_id}")
async def get_task_status(task_id: str):
    """Get analysis task status"""
    client = await get_redis_client()
    
    # Get task details
    task_data = await client.hget(f"{QUEUE_NAME}:tasks", task_id)
    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = json.loads(task_data)
    
    # Check if still in queue
    in_queue = await client.sismember(f"{QUEUE_NAME}:processing", task_id)
    
    # Check if completed
    result = await client.hget(f"{QUEUE_NAME}:results", task_id)
    
    status = "completed" if result else ("processing" if not in_queue else "queued")
    
    return {
        "task_id": task_id,
        "status": status,
        "task": task,
        "result": json.loads(result) if result else None
    }

@app.post("/webhook/r2/delete")
async def handle_r2_delete(content_id: str):
    """Handle content deletion from R2"""
    try:
        client = await get_redis_client()
        
        # Remove from any queues
        await client.srem(f"{QUEUE_NAME}:processing", f"task_{content_id}*")
        
        # Mark as deleted in database
        # This would call your main backend API
        
        return {"success": True, "message": "Content deletion processed"}
        
    except Exception as e:
        logger.error(f"Error handling R2 delete webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8082)