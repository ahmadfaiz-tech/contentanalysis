-- Content Analysis Database Schema
-- PostgreSQL 14+

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Main content analysis table
CREATE TABLE IF NOT EXISTS content_analysis (
    id SERIAL PRIMARY KEY,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_path TEXT NOT NULL,
    file_hash VARCHAR(64) UNIQUE NOT NULL,
    analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_time FLOAT,
    labels JSONB,
    confidence_scores JSONB,
    feature_vector FLOAT[],
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Recommendation features table
CREATE TABLE IF NOT EXISTS recommendation_features (
    id SERIAL PRIMARY KEY,
    content_id INTEGER REFERENCES content_analysis(id) ON DELETE CASCADE,
    category VARCHAR(100),
    subcategory VARCHAR(100),
    tags TEXT[],
    emotion_scores JSONB,
    color_palette JSONB,
    scene_complexity FLOAT,
    quality_score FLOAT,
    nsfw_score FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Processing queue table
CREATE TABLE IF NOT EXISTS processing_queue (
    id SERIAL PRIMARY KEY,
    file_path TEXT NOT NULL,
    file_type VARCHAR(50),
    status VARCHAR(50) DEFAULT 'pending',
    priority INTEGER DEFAULT 5,
    retry_count INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- API logs table
CREATE TABLE IF NOT EXISTS api_logs (
    id SERIAL PRIMARY KEY,
    endpoint VARCHAR(255),
    method VARCHAR(10),
    status_code INTEGER,
    response_time FLOAT,
    client_ip VARCHAR(45),
    user_agent TEXT,
    request_body JSONB,
    response_body JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Model performance tracking
CREATE TABLE IF NOT EXISTS model_performance (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    accuracy FLOAT,
    precision_score FLOAT,
    recall_score FLOAT,
    f1_score FLOAT,
    inference_time FLOAT,
    evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_content_analysis_file_hash ON content_analysis(file_hash);
CREATE INDEX IF NOT EXISTS idx_content_analysis_file_type ON content_analysis(file_type);
CREATE INDEX IF NOT EXISTS idx_content_analysis_analysis_date ON content_analysis(analysis_date);
CREATE INDEX IF NOT EXISTS idx_content_analysis_labels ON content_analysis USING GIN(labels);
CREATE INDEX IF NOT EXISTS idx_recommendation_features_content_id ON recommendation_features(content_id);
CREATE INDEX IF NOT EXISTS idx_recommendation_features_category ON recommendation_features(category);
CREATE INDEX IF NOT EXISTS idx_processing_queue_status ON processing_queue(status);
CREATE INDEX IF NOT EXISTS idx_processing_queue_created_at ON processing_queue(created_at);
CREATE INDEX IF NOT EXISTS idx_api_logs_endpoint ON api_logs(endpoint);
CREATE INDEX IF NOT EXISTS idx_api_logs_created_at ON api_logs(created_at);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for updated_at
CREATE TRIGGER update_content_analysis_updated_at 
    BEFORE UPDATE ON content_analysis 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Create view for content statistics
CREATE OR REPLACE VIEW content_statistics AS
SELECT 
    file_type,
    COUNT(*) as total_count,
    AVG(processing_time) as avg_processing_time,
    MIN(analysis_date) as first_analysis,
    MAX(analysis_date) as latest_analysis
FROM content_analysis
GROUP BY file_type;

-- Create view for daily processing stats
CREATE OR REPLACE VIEW daily_processing_stats AS
SELECT 
    DATE(created_at) as processing_date,
    COUNT(*) as total_processed,
    COUNT(CASE WHEN status = 'completed' THEN 1 END) as successful,
    COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed,
    AVG(EXTRACT(EPOCH FROM (completed_at - started_at))) as avg_duration_seconds
FROM processing_queue
WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(created_at)
ORDER BY processing_date DESC;