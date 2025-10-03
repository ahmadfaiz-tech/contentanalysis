-- Migration: Create content_analysis table with basic structure
-- Date: 2025-09-03
-- Purpose: Initial schema for content analysis system

-- Create content_analysis table if it doesn't exist
CREATE TABLE IF NOT EXISTS content_analysis (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create basic indexes
CREATE INDEX IF NOT EXISTS idx_content_analysis_created_at ON content_analysis(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_content_analysis_updated_at ON content_analysis(updated_at DESC);

-- Add update trigger for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger if it doesn't exist
DROP TRIGGER IF EXISTS update_content_analysis_updated_at ON content_analysis;
CREATE TRIGGER update_content_analysis_updated_at
    BEFORE UPDATE ON content_analysis
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();