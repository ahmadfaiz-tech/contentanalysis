-- Migration: Add performance indexes and advanced constraints
-- Date: 2025-09-03
-- Purpose: Optimize database performance for recommendation queries and add business logic constraints

-- Create composite indexes for recommendation engine queries
CREATE INDEX IF NOT EXISTS idx_content_analysis_recommendation_basic 
ON content_analysis(content_safety, viral_potential, engagement_score) 
WHERE is_latest = true;

CREATE INDEX IF NOT EXISTS idx_content_analysis_category_engagement 
ON content_analysis(primary_category, engagement_score DESC) 
WHERE is_latest = true;

CREATE INDEX IF NOT EXISTS idx_content_analysis_emotion_viral 
ON content_analysis(dominant_emotion, viral_potential DESC) 
WHERE is_latest = true;

CREATE INDEX IF NOT EXISTS idx_content_analysis_temporal_quality 
ON content_analysis(temporal_relevance, quality_score DESC) 
WHERE is_latest = true;

-- Create partial indexes for content safety filtering
CREATE INDEX IF NOT EXISTS idx_content_analysis_safe_content 
ON content_analysis(engagement_score DESC, viral_potential DESC) 
WHERE content_safety = 'safe' AND is_latest = true;

CREATE INDEX IF NOT EXISTS idx_content_analysis_flagged_content 
ON content_analysis(analysis_date DESC) 
WHERE content_safety IN ('questionable', 'unsafe') AND is_latest = true;

-- Create hash indexes for exact match lookups
CREATE INDEX IF NOT EXISTS idx_content_analysis_file_hash_hash ON content_analysis USING HASH (file_hash);

-- Add business logic constraints
DO $$
BEGIN
    -- Content safety values constraint
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_content_safety_values'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_content_safety_values 
        CHECK (content_safety IN ('safe', 'questionable', 'unsafe', 'unknown'));
    END IF;
    
    -- Age rating values constraint
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_age_rating_values'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_age_rating_values 
        CHECK (age_rating IN ('general', 'teen', 'mature', 'adult', 'unknown'));
    END IF;
    
    -- File size positive constraint
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_file_size_positive'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_file_size_positive 
        CHECK (file_size >= 0);
    END IF;
    
    -- Content ID format constraint (should not be empty if provided)
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_content_id_format'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_content_id_format 
        CHECK (content_id IS NULL OR LENGTH(content_id) >= 5);
    END IF;
END $$;

-- Create view for quick content analysis statistics
CREATE OR REPLACE VIEW vw_content_analysis_stats AS
SELECT 
    COUNT(*) as total_analyses,
    COUNT(*) FILTER (WHERE content_safety = 'safe') as safe_content,
    COUNT(*) FILTER (WHERE content_safety = 'questionable') as questionable_content,
    COUNT(*) FILTER (WHERE content_safety = 'unsafe') as unsafe_content,
    AVG(viral_potential) as avg_viral_potential,
    AVG(engagement_score) as avg_engagement_score,
    AVG(quality_score) as avg_quality_score,
    COUNT(DISTINCT primary_category) as unique_categories,
    COUNT(DISTINCT dominant_emotion) as unique_emotions,
    MAX(analysis_date) as latest_analysis,
    COUNT(*) FILTER (WHERE analysis_date > NOW() - INTERVAL '24 hours') as analyses_last_24h
FROM content_analysis 
WHERE is_latest = true;

-- Create view for trending content analysis
CREATE OR REPLACE VIEW vw_trending_content_analysis AS
SELECT 
    content_id,
    primary_category,
    dominant_emotion,
    viral_potential,
    engagement_score,
    quality_score,
    analysis_date,
    CASE 
        WHEN viral_potential > 0.8 AND engagement_score > 0.7 THEN 'high'
        WHEN viral_potential > 0.6 AND engagement_score > 0.5 THEN 'medium' 
        ELSE 'low'
    END as trending_level
FROM content_analysis 
WHERE is_latest = true 
AND content_safety = 'safe'
AND viral_potential IS NOT NULL 
AND engagement_score IS NOT NULL
ORDER BY viral_potential DESC, engagement_score DESC;

-- Grant permissions for views
GRANT SELECT ON vw_content_analysis_stats TO PUBLIC;
GRANT SELECT ON vw_trending_content_analysis TO PUBLIC;

-- Add comments for documentation
COMMENT ON TABLE content_analysis IS 'Stores comprehensive AI analysis results for video/image content';
COMMENT ON COLUMN content_analysis.content_id IS 'Unique identifier linking to video/image in main system';
COMMENT ON COLUMN content_analysis.analysis_result IS 'Full JSON analysis results from ML models';
COMMENT ON COLUMN content_analysis.viral_potential IS 'AI-predicted viral potential score (0.0-1.0)';
COMMENT ON COLUMN content_analysis.engagement_score IS 'AI-predicted engagement score (0.0-1.0)';
COMMENT ON COLUMN content_analysis.is_latest IS 'Flag indicating if this is the most recent analysis for the content';