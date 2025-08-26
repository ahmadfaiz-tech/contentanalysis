-- Content Analysis Database Schema V2 with Snowflake IDs
-- PostgreSQL 14+
-- Supports infinite re-analysis of same files

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Drop old constraints if migrating
ALTER TABLE IF EXISTS content_analysis DROP CONSTRAINT IF EXISTS content_analysis_file_hash_key;

-- Main content analysis table with Snowflake ID support
CREATE TABLE IF NOT EXISTS content_analysis (
    id BIGINT PRIMARY KEY,  -- Snowflake ID (64-bit)
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_path TEXT NOT NULL,
    file_hash VARCHAR(64) NOT NULL,  -- No longer UNIQUE - allows re-analysis
    analysis_version INTEGER DEFAULT 1,  -- Track re-analysis version
    analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_time FLOAT,
    labels JSONB,
    confidence_scores JSONB,
    feature_vector FLOAT[],
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Additional tracking fields for development
    model_version VARCHAR(50),  -- Track which model version was used
    is_latest BOOLEAN DEFAULT TRUE  -- Mark latest analysis for each file
);

-- Analysis history tracking table
CREATE TABLE IF NOT EXISTS analysis_history (
    id SERIAL PRIMARY KEY,
    snowflake_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,
    file_hash VARCHAR(64) NOT NULL,
    analysis_version INTEGER,
    improvement_notes TEXT,  -- Notes about what improved in this version
    accuracy_delta FLOAT,  -- Change in accuracy from previous version
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Recommendation features table (unchanged)
CREATE TABLE IF NOT EXISTS recommendation_features (
    id SERIAL PRIMARY KEY,
    content_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,  -- Changed to BIGINT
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

-- Processing queue table (unchanged)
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

-- API logs table (unchanged)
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

-- Model performance tracking (enhanced)
CREATE TABLE IF NOT EXISTS model_performance (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    model_version VARCHAR(50),  -- Track version improvements
    accuracy FLOAT,
    precision_score FLOAT,
    recall_score FLOAT,
    f1_score FLOAT,
    inference_time FLOAT,
    test_file_count INTEGER,  -- How many files tested
    evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_content_analysis_file_hash ON content_analysis(file_hash);
CREATE INDEX IF NOT EXISTS idx_content_analysis_file_type ON content_analysis(file_type);
CREATE INDEX IF NOT EXISTS idx_content_analysis_analysis_date ON content_analysis(analysis_date DESC);
CREATE INDEX IF NOT EXISTS idx_content_analysis_labels ON content_analysis USING GIN(labels);
CREATE INDEX IF NOT EXISTS idx_content_analysis_is_latest ON content_analysis(is_latest) WHERE is_latest = TRUE;
CREATE INDEX IF NOT EXISTS idx_content_analysis_hash_version ON content_analysis(file_hash, analysis_version DESC);
CREATE INDEX IF NOT EXISTS idx_recommendation_features_content_id ON recommendation_features(content_id);
CREATE INDEX IF NOT EXISTS idx_recommendation_features_category ON recommendation_features(category);
CREATE INDEX IF NOT EXISTS idx_processing_queue_status ON processing_queue(status);
CREATE INDEX IF NOT EXISTS idx_api_logs_endpoint ON api_logs(endpoint);
CREATE INDEX IF NOT EXISTS idx_analysis_history_file_hash ON analysis_history(file_hash);

-- Function to get next version number for a file
CREATE OR REPLACE FUNCTION get_next_analysis_version(p_file_hash VARCHAR)
RETURNS INTEGER AS $$
DECLARE
    next_version INTEGER;
BEGIN
    SELECT COALESCE(MAX(analysis_version), 0) + 1
    INTO next_version
    FROM content_analysis
    WHERE file_hash = p_file_hash;
    
    RETURN next_version;
END;
$$ LANGUAGE plpgsql;

-- Function to mark latest analysis
CREATE OR REPLACE FUNCTION mark_latest_analysis()
RETURNS TRIGGER AS $$
BEGIN
    -- Set all previous analyses of same file to not latest
    UPDATE content_analysis
    SET is_latest = FALSE
    WHERE file_hash = NEW.file_hash
    AND id != NEW.id;
    
    -- Ensure new record is marked as latest
    NEW.is_latest = TRUE;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to automatically mark latest analysis
DROP TRIGGER IF EXISTS mark_latest_analysis_trigger ON content_analysis;
CREATE TRIGGER mark_latest_analysis_trigger
    BEFORE INSERT ON content_analysis
    FOR EACH ROW
    EXECUTE FUNCTION mark_latest_analysis();

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for updated_at
DROP TRIGGER IF EXISTS update_content_analysis_updated_at ON content_analysis;
CREATE TRIGGER update_content_analysis_updated_at 
    BEFORE UPDATE ON content_analysis 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- View for content statistics (enhanced)
CREATE OR REPLACE VIEW content_statistics AS
SELECT 
    file_type,
    COUNT(DISTINCT file_hash) as unique_files,
    COUNT(*) as total_analyses,
    AVG(processing_time) as avg_processing_time,
    MAX(analysis_version) as max_reanalysis_count,
    MIN(analysis_date) as first_analysis,
    MAX(analysis_date) as latest_analysis
FROM content_analysis
GROUP BY file_type;

-- View for re-analysis tracking
CREATE OR REPLACE VIEW reanalysis_stats AS
SELECT 
    file_hash,
    file_name,
    COUNT(*) as analysis_count,
    MAX(analysis_version) as latest_version,
    MIN(analysis_date) as first_analyzed,
    MAX(analysis_date) as last_analyzed,
    AVG(processing_time) as avg_processing_time
FROM content_analysis
GROUP BY file_hash, file_name
HAVING COUNT(*) > 1
ORDER BY analysis_count DESC;

-- View for latest analysis only
CREATE OR REPLACE VIEW latest_content_analysis AS
SELECT *
FROM content_analysis
WHERE is_latest = TRUE;

-- Migration helper: Convert existing IDs to Snowflake format
-- Only run this once during migration
DO $$
BEGIN
    -- Check if we need migration (id column is still SERIAL)
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'content_analysis' 
        AND column_name = 'id' 
        AND data_type = 'integer'
    ) THEN
        -- Alter column type to BIGINT
        ALTER TABLE content_analysis ALTER COLUMN id TYPE BIGINT;
        
        -- Update recommendation_features foreign key
        ALTER TABLE recommendation_features ALTER COLUMN content_id TYPE BIGINT;
        
        RAISE NOTICE 'Migration to BIGINT completed';
    END IF;
END $$;

-- Sample queries for development testing
COMMENT ON TABLE content_analysis IS 'Stores all content analyses with Snowflake IDs - supports infinite re-analysis';
COMMENT ON COLUMN content_analysis.id IS 'Unique Snowflake ID (64-bit) - allows same file multiple analyses';
COMMENT ON COLUMN content_analysis.file_hash IS 'SHA256 hash of file content - no longer unique constraint';
COMMENT ON COLUMN content_analysis.analysis_version IS 'Version number for this file analysis (1, 2, 3...)';
COMMENT ON COLUMN content_analysis.is_latest IS 'TRUE for most recent analysis of each file';

-- Test queries
-- Get all analyses for a specific file:
-- SELECT * FROM content_analysis WHERE file_hash = 'abc123' ORDER BY analysis_version DESC;

-- Get only latest analyses:
-- SELECT * FROM latest_content_analysis;

-- See re-analysis statistics:
-- SELECT * FROM reanalysis_stats;