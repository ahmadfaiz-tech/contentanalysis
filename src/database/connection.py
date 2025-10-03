import os
import json
import configparser
from contextlib import contextmanager
from typing import Optional, Dict, Any
from datetime import datetime

import psycopg2
from psycopg2.extras import RealDictCursor, Json
from psycopg2.pool import SimpleConnectionPool
from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base
from loguru import logger
from dotenv import load_dotenv

# Import Snowflake ID generator for unique IDs
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))
from src.utils.snowflake import SnowflakeIDGenerator

load_dotenv()

Base = declarative_base()


class DatabaseConnection:
    """Database connection manager for PostgreSQL"""
    
    def __init__(self, config_file: str = "config/database.ini"):
        self.config_file = config_file
        self.connection_pool: Optional[SimpleConnectionPool] = None
        self.engine = None
        self.SessionLocal = None
        self._load_config()
        self._initialize_pool()
        self._initialize_sqlalchemy()
        
        # Initialize Snowflake ID generator for unique content IDs
        # Machine ID can be from environment or config
        machine_id = int(os.getenv("MACHINE_ID", 1))
        datacenter_id = int(os.getenv("DATACENTER_ID", 1))
        self.id_generator = SnowflakeIDGenerator(
            machine_id=machine_id, 
            datacenter_id=datacenter_id
        )
        logger.info(f"Snowflake ID generator initialized (Machine: {machine_id}, DC: {datacenter_id})")
        
    def _load_config(self):
        """Load database configuration from INI file"""
        config = configparser.ConfigParser()
        config.read(self.config_file)
        
        self.db_config = {
            'host': config.get('postgresql', 'host'),
            'port': config.getint('postgresql', 'port'),
            'database': config.get('postgresql', 'database'),
            'user': config.get('postgresql', 'user'),
            'password': config.get('postgresql', 'password')
        }
        
        self.pool_config = {
            'minconn': config.getint('pool', 'min_size'),
            'maxconn': config.getint('pool', 'max_size')
        }
        
        logger.info(f"Database configuration loaded from {self.config_file}")
        
    def _initialize_pool(self):
        """Initialize connection pool"""
        try:
            self.connection_pool = SimpleConnectionPool(
                **self.pool_config,
                **self.db_config
            )
            logger.info("Database connection pool initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize connection pool: {e}")
            raise
            
    def _initialize_sqlalchemy(self):
        """Initialize SQLAlchemy engine and session"""
        try:
            db_url = f"postgresql://{self.db_config['user']}:{self.db_config['password']}@" \
                     f"{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
            
            self.engine = create_engine(
                db_url,
                pool_size=self.pool_config['maxconn'],
                max_overflow=10,
                pool_pre_ping=True,
                echo=False
            )
            
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info("SQLAlchemy engine initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize SQLAlchemy: {e}")
            raise
            
    @contextmanager
    def get_connection(self):
        """Get a connection from the pool"""
        connection = None
        try:
            connection = self.connection_pool.getconn()
            yield connection
        finally:
            if connection:
                self.connection_pool.putconn(connection)
                
    @contextmanager
    def get_cursor(self, cursor_factory=RealDictCursor):
        """Get a cursor with automatic connection management"""
        with self.get_connection() as connection:
            cursor = connection.cursor(cursor_factory=cursor_factory)
            try:
                yield cursor
                connection.commit()
            except Exception as e:
                connection.rollback()
                logger.error(f"Database operation failed: {e}")
                raise
            finally:
                cursor.close()
                
    def execute_query(self, query: str, params: tuple = None) -> list:
        """Execute a SELECT query and return results"""
        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
            
    def execute_insert(self, query: str, params: tuple = None) -> int:
        """Execute an INSERT query and return the inserted ID"""
        with self.get_cursor() as cursor:
            cursor.execute(query + " RETURNING id", params)
            result = cursor.fetchone()
            return result['id'] if result else None
            
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Execute an UPDATE query and return affected rows"""
        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            return cursor.rowcount
            
    def insert_analysis_result(self, 
                              file_name: str,
                              file_type: str,
                              file_path: str,
                              file_hash: str,
                              labels: Dict[str, float],
                              confidence_scores: Dict[str, float],
                              feature_vector: list,
                              metadata: Dict[str, Any],
                              processing_time: float) -> int:
        """
        Insert content analysis result with Snowflake ID
        Allows infinite re-analysis of same files
        """
        
        # Generate unique Snowflake ID
        content_id = self.id_generator.generate()
        
        # Add snowflake info to metadata
        metadata = metadata or {}
        metadata['snowflake_id_components'] = self.id_generator.parse_id(content_id)
        
        # Use CTE to get version and insert in single query (avoids nested cursor issue)
        query = """
            WITH version_calc AS (
                SELECT COALESCE(MAX(analysis_version), 0) + 1 as next_version
                FROM content_analysis 
                WHERE file_hash = %s
            )
            INSERT INTO content_analysis 
            (id, file_name, file_type, file_path, file_hash, analysis_version,
             analysis_date, processing_time, labels, confidence_scores, 
             feature_vector, metadata, model_version)
            SELECT %s, %s, %s, %s, %s, next_version, %s, %s, %s, %s, %s, %s, %s
            FROM version_calc
            RETURNING id, analysis_version
        """
        
        # Get model version from environment or default
        model_version = os.getenv("MODEL_VERSION", "v1.0")
        
        params = (
            file_hash,  # For the CTE WHERE clause
            content_id,
            file_name,
            file_type,
            file_path,
            file_hash,
            datetime.now(),
            processing_time,
            Json(labels),
            Json(confidence_scores),
            feature_vector,
            Json(metadata),
            model_version
        )
        
        # Execute insert and return Snowflake ID
        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            result = cursor.fetchone()
            
            if result:
                inserted_id = result['id']
                analysis_version = result['analysis_version']
                
                # Log the re-analysis
                if analysis_version > 1:
                    logger.info(f"Re-analysis #{analysis_version} for file {file_name} (hash: {file_hash[:8]}...) with ID: {inserted_id}")
                else:
                    logger.info(f"First analysis for file {file_name} with ID: {inserted_id}")
                
                return inserted_id
            else:
                logger.error(f"Failed to insert analysis result for {file_name}")
                raise Exception("Database insert failed - no ID returned")
        
    def get_analysis_by_id(self, content_id: int) -> Optional[dict]:
        """Get analysis result by ID"""
        query = "SELECT * FROM content_analysis WHERE id = %s"
        results = self.execute_query(query, (content_id,))
        return results[0] if results else None
        
    def get_similar_content(self, feature_vector: list, limit: int = 10) -> list:
        """Find similar content based on feature vector using cosine similarity"""
        # Handle case when only 1 or no content exists
        count_query = "SELECT COUNT(*) FROM content_analysis WHERE feature_vector IS NOT NULL"
        with self.get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(count_query)
            count = cursor.fetchone()[0]
            
            if count <= 1:
                logger.info("Insufficient content for similarity search")
                return []
        
        # Use array operations for similarity (compatible with standard PostgreSQL)
        query = """
            WITH similarity_calc AS (
                SELECT id, file_name, labels, confidence_scores, file_type, created_at,
                       -- Cosine similarity calculation using array operations
                       CASE 
                           WHEN array_length(feature_vector, 1) > 0 THEN
                               (SELECT SUM(a * b) FROM unnest(%s::float[]) WITH ORDINALITY AS t1(a, i)
                                JOIN unnest(feature_vector) WITH ORDINALITY AS t2(b, j) ON i = j) /
                               (sqrt(
                                   (SELECT SUM(a * a) FROM unnest(%s::float[]) AS t(a))
                               ) * sqrt(
                                   (SELECT SUM(b * b) FROM unnest(feature_vector) AS t(b))
                               ))
                           ELSE 0
                       END as similarity_score
                FROM content_analysis
                WHERE feature_vector IS NOT NULL 
                AND array_length(feature_vector, 1) > 0
            )
            SELECT id as content_id, file_name, labels, confidence_scores, file_type, 
                   created_at, similarity_score
            FROM similarity_calc
            WHERE similarity_score > 0.1  -- Filter low similarity
            ORDER BY similarity_score DESC
            LIMIT %s
        """
        
        try:
            result = self.execute_query(query, (feature_vector, feature_vector, limit))
            logger.info(f"Found {len(result)} similar content items")
            return result
        except Exception as e:
            logger.error(f"Similarity search failed: {e}")
            # Fallback: return recent content of same type
            fallback_query = """
                SELECT id as content_id, file_name, labels, confidence_scores, file_type, created_at,
                       0.5 as similarity_score
                FROM content_analysis
                WHERE feature_vector IS NOT NULL
                ORDER BY created_at DESC
                LIMIT %s
            """
            return self.execute_query(fallback_query, (limit,))
        
    def create_tables(self):
        """Create database tables if they don't exist - using multidimensional schema"""
        with open('src/database/schema_v3_multidimensional.sql', 'r') as f:
            schema = f.read()
            
        with self.get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(schema)
            connection.commit()
            cursor.close()
            
        logger.info("Multidimensional database tables created successfully")
        
    def close(self):
        """Close all connections in the pool"""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("Database connection pool closed")
            
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def get_db_session() -> Session:
    """Get SQLAlchemy session for dependency injection"""
    db = DatabaseConnection()
    session = db.SessionLocal()
    try:
        yield session
    finally:
        session.close()


if __name__ == "__main__":
    # Test database connection
    try:
        db = DatabaseConnection()
        db.create_tables()
        logger.success("Database connection test successful!")
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")