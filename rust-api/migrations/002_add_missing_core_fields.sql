-- Migration: Add missing core fields to content_analysis table
-- Date: 2025-09-03  
-- Purpose: Add content_id, file_size, and other basic fields that Rust analyzer expects

-- Add content identification fields
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS content_id VARCHAR(50),
ADD COLUMN IF NOT EXISTS file_name TEXT,
ADD COLUMN IF NOT EXISTS file_type VARCHAR(20),
ADD COLUMN IF NOT EXISTS file_size BIGINT DEFAULT 0,
ADD COLUMN IF NOT EXISTS file_path TEXT NOT NULL DEFAULT '/tmp/unknown',
ADD COLUMN IF NOT EXISTS file_hash VARCHAR(64);

-- Add R2 storage URL
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS r2_url TEXT;

-- Add basic analysis metadata
ALTER TABLE content_analysis  
ADD COLUMN IF NOT EXISTS analysis_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS is_latest BOOLEAN DEFAULT true;

-- Add basic content info
ALTER TABLE content_analysis
ADD COLUMN IF NOT EXISTS text_content TEXT,
ADD COLUMN IF NOT EXISTS content_safety VARCHAR(20) DEFAULT 'safe',
ADD COLUMN IF NOT EXISTS age_rating VARCHAR(20) DEFAULT 'general';

-- Add basic indexes for core fields
CREATE INDEX IF NOT EXISTS idx_content_analysis_content_id ON content_analysis(content_id);
CREATE INDEX IF NOT EXISTS idx_content_analysis_file_type ON content_analysis(file_type);
CREATE INDEX IF NOT EXISTS idx_content_analysis_analysis_date ON content_analysis(analysis_date DESC);
CREATE INDEX IF NOT EXISTS idx_content_analysis_is_latest ON content_analysis(is_latest) WHERE is_latest = true;

-- Add unique constraint for content_id (each content should have one latest analysis)
-- Use IF NOT EXISTS equivalent for constraints
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'unique_content_analysis_content_id'
    ) THEN
        ALTER TABLE content_analysis 
        ADD CONSTRAINT unique_content_analysis_content_id 
        UNIQUE (content_id);
    END IF;
END $$;