import os
import sys
import json
from pathlib import Path
from typing import Optional, List
from loguru import logger


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """Setup logging configuration"""
    # Remove default logger
    logger.remove()
    
    # Add console handler
    logger.add(
        sys.stderr,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
               "<level>{message}</level>"
    )
    
    # Add file handler if specified
    if log_file:
        logger.add(
            log_file,
            level=log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            rotation="10 MB",
            retention="30 days",
            compression="gz"
        )
        
    logger.info("Logging setup completed")


def validate_file(file_path: str, allowed_extensions: List[str]) -> bool:
    """Validate file exists and has allowed extension"""
    if not os.path.exists(file_path):
        return False
        
    extension = Path(file_path).suffix.lower()
    return extension in allowed_extensions


def create_directories(directories: List[str]):
    """Create directories if they don't exist"""
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        logger.debug(f"Directory created/verified: {directory}")


def load_json_config(config_path: str) -> dict:
    """Load JSON configuration file"""
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load config {config_path}: {e}")
        return {}


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0B"
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"


def calculate_processing_time(start_time: float, end_time: float) -> dict:
    """Calculate processing time statistics"""
    duration = end_time - start_time
    return {
        "duration_seconds": round(duration, 3),
        "duration_minutes": round(duration / 60, 2),
        "start_time": start_time,
        "end_time": end_time
    }