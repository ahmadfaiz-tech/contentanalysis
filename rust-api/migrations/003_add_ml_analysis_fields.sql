-- Migration: Add ML analysis and AI prediction fields
-- Date: 2025-09-03
-- Purpose: Add all machine learning analysis fields that Rust analyzer uses

-- Add JSONB fields for storing complex analysis data
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS analysis_result JSONB DEFAULT '{}'::jsonb,
ADD COLUMN IF NOT EXISTS categories JSONB DEFAULT '[]'::jsonb,
ADD COLUMN IF NOT EXISTS emotions JSONB DEFAULT '{}'::jsonb;

-- Add AI prediction scores
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS viral_potential REAL,
ADD COLUMN IF NOT EXISTS engagement_score REAL,
ADD COLUMN IF NOT EXISTS quality_score REAL DEFAULT 0.5;

-- Add content classification fields  
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS primary_category VARCHAR(100),
ADD COLUMN IF NOT EXISTS secondary_category VARCHAR(100),
ADD COLUMN IF NOT EXISTS dominant_emotion VARCHAR(50);

-- Add temporal and social context fields
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS temporal_relevance VARCHAR(20),
ADD COLUMN IF NOT EXISTS social_context VARCHAR(50),
ADD COLUMN IF NOT EXISTS content_format VARCHAR(30);

-- Add demographic targeting fields
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS age_targeting VARCHAR(20),
ADD COLUMN IF NOT EXISTS gender_appeal VARCHAR(20),
ADD COLUMN IF NOT EXISTS interest_profile JSONB DEFAULT '[]'::jsonb;

-- Create GIN indexes for JSONB fields (for fast JSON queries)
CREATE INDEX IF NOT EXISTS idx_content_analysis_analysis_result_gin ON content_analysis USING GIN (analysis_result);
CREATE INDEX IF NOT EXISTS idx_content_analysis_categories_gin ON content_analysis USING GIN (categories);  
CREATE INDEX IF NOT EXISTS idx_content_analysis_emotions_gin ON content_analysis USING GIN (emotions);
CREATE INDEX IF NOT EXISTS idx_content_analysis_interest_profile_gin ON content_analysis USING GIN (interest_profile);

-- Create indexes for ML prediction fields
CREATE INDEX IF NOT EXISTS idx_content_analysis_viral_potential ON content_analysis(viral_potential DESC);
CREATE INDEX IF NOT EXISTS idx_content_analysis_engagement_score ON content_analysis(engagement_score DESC);
CREATE INDEX IF NOT EXISTS idx_content_analysis_quality_score ON content_analysis(quality_score DESC);

-- Create indexes for classification fields
CREATE INDEX IF NOT EXISTS idx_content_analysis_primary_category ON content_analysis(primary_category);
CREATE INDEX IF NOT EXISTS idx_content_analysis_dominant_emotion ON content_analysis(dominant_emotion);
CREATE INDEX IF NOT EXISTS idx_content_analysis_temporal_relevance ON content_analysis(temporal_relevance);

-- Add check constraints for score ranges (0.0 to 1.0)
DO $$
BEGIN
    -- Viral potential constraint
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_viral_potential_range'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_viral_potential_range 
        CHECK (viral_potential IS NULL OR (viral_potential >= 0 AND viral_potential <= 1));
    END IF;
    
    -- Engagement score constraint
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_engagement_score_range'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_engagement_score_range 
        CHECK (engagement_score IS NULL OR (engagement_score >= 0 AND engagement_score <= 1));
    END IF;
    
    -- Quality score constraint
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'check_quality_score_range'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT check_quality_score_range 
        CHECK (quality_score IS NULL OR (quality_score >= 0 AND quality_score <= 1));
    END IF;
END $$;