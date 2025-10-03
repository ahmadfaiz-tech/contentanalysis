-- ========================================
-- ENGAGEMENT TRACKING SCHEMA FOR RECOMMENDATIONS
-- ========================================
-- This schema tracks user engagement metrics for content recommendation
-- Similar to TikTok/YouTube/Instagram algorithms

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector"; -- For similarity search
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- For text similarity

-- ========================================
-- USER ENGAGEMENT TRACKING
-- ========================================

-- Track all user interactions with content
CREATE TABLE IF NOT EXISTS user_content_interactions (
    interaction_id BIGINT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    content_id BIGINT NOT NULL,
    interaction_type VARCHAR(50) NOT NULL, -- 'view', 'like', 'comment', 'share', 'save', 'skip'
    interaction_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Watch time metrics (for videos)
    watch_duration FLOAT, -- seconds watched
    total_duration FLOAT, -- total video duration
    completion_rate FLOAT GENERATED ALWAYS AS (
        CASE 
            WHEN total_duration > 0 THEN watch_duration / total_duration 
            ELSE NULL 
        END
    ) STORED,
    
    -- Interaction metadata
    is_rewatch BOOLEAN DEFAULT FALSE,
    rewatch_count INT DEFAULT 0,
    source VARCHAR(100), -- 'fyp', 'following', 'search', 'profile', 'hashtag'
    device_type VARCHAR(50), -- 'mobile', 'web', 'tablet'
    
    -- Comment specific data
    comment_text TEXT,
    comment_sentiment FLOAT, -- -1 to 1 sentiment score
    comment_length INT GENERATED ALWAYS AS (LENGTH(comment_text)) STORED,
    
    -- Share specific data
    share_platform VARCHAR(50), -- 'whatsapp', 'instagram', 'twitter', etc
    
    -- Indexes for fast queries
    CONSTRAINT uk_user_content_interaction UNIQUE(user_id, content_id, interaction_type, interaction_timestamp),
    INDEX idx_user_interactions (user_id, interaction_timestamp DESC),
    INDEX idx_content_interactions (content_id, interaction_type),
    INDEX idx_interaction_time (interaction_timestamp DESC),
    INDEX idx_source (source)
);

-- Aggregated engagement metrics per content (updated in real-time)
CREATE TABLE IF NOT EXISTS content_engagement_metrics (
    content_id BIGINT PRIMARY KEY,
    
    -- Basic counts
    total_views BIGINT DEFAULT 0,
    total_likes BIGINT DEFAULT 0,
    total_comments BIGINT DEFAULT 0,
    total_shares BIGINT DEFAULT 0,
    total_saves BIGINT DEFAULT 0,
    total_skips BIGINT DEFAULT 0,
    
    -- Advanced metrics
    avg_watch_time FLOAT DEFAULT 0,
    avg_completion_rate FLOAT DEFAULT 0,
    total_watch_time FLOAT DEFAULT 0,
    rewatch_rate FLOAT DEFAULT 0,
    
    -- Engagement scores
    engagement_rate FLOAT GENERATED ALWAYS AS (
        CASE 
            WHEN total_views > 0 THEN 
                (total_likes + total_comments * 2 + total_shares * 3 + total_saves * 1.5) / total_views::FLOAT
            ELSE 0 
        END
    ) STORED,
    
    virality_score FLOAT DEFAULT 0, -- Calculated based on share rate and growth
    quality_score FLOAT DEFAULT 0, -- Based on completion rate and positive comments
    
    -- Time-based metrics
    views_last_hour BIGINT DEFAULT 0,
    views_last_24h BIGINT DEFAULT 0,
    views_last_7d BIGINT DEFAULT 0,
    
    engagement_velocity FLOAT DEFAULT 0, -- Rate of engagement growth
    trending_score FLOAT DEFAULT 0, -- For trending content
    
    -- Comment analysis
    avg_comment_sentiment FLOAT DEFAULT 0,
    positive_comment_ratio FLOAT DEFAULT 0,
    discussion_depth FLOAT DEFAULT 0, -- Based on comment threads
    
    -- Update tracking
    last_calculated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    calculation_version INT DEFAULT 1,
    
    -- Indexes
    INDEX idx_engagement_rate (engagement_rate DESC),
    INDEX idx_virality (virality_score DESC),
    INDEX idx_trending (trending_score DESC, views_last_24h DESC),
    INDEX idx_quality (quality_score DESC)
);

-- User preference vectors for recommendation
CREATE TABLE IF NOT EXISTS user_preference_vectors (
    user_id BIGINT PRIMARY KEY,
    
    -- Content preference vectors (512 dimensions)
    content_vector vector(512), -- Main content preference
    category_vector vector(128), -- Category preferences
    style_vector vector(256), -- Visual/audio style preferences
    
    -- Engagement pattern vectors
    engagement_vector vector(64), -- How user engages (likes, comments, etc)
    time_vector vector(24), -- When user is active (24 hours)
    
    -- Preference scores by category
    category_preferences JSONB DEFAULT '{}', -- {"sports": 0.8, "music": 0.6, ...}
    creator_preferences JSONB DEFAULT '{}', -- Favorite creators
    hashtag_preferences JSONB DEFAULT '{}', -- Preferred hashtags
    
    -- Behavioral metrics
    avg_session_duration FLOAT DEFAULT 0,
    avg_videos_per_session FLOAT DEFAULT 0,
    preferred_content_length FLOAT DEFAULT 0, -- In seconds
    skip_rate FLOAT DEFAULT 0,
    interaction_rate FLOAT DEFAULT 0,
    
    -- Update tracking
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    update_count INT DEFAULT 0,
    
    -- Indexes for vector similarity search
    INDEX idx_content_vector (content_vector vector_cosine_ops),
    INDEX idx_category_vector (category_vector vector_cosine_ops)
);

-- Content feature vectors for similarity matching
CREATE TABLE IF NOT EXISTS content_feature_vectors (
    content_id BIGINT PRIMARY KEY,
    
    -- AI-extracted feature vectors
    visual_vector vector(512), -- Visual features from ML model
    audio_vector vector(256), -- Audio features (if video)
    text_vector vector(384), -- Text/caption features
    combined_vector vector(768), -- Combined features
    
    -- Content metadata vectors
    category_vector vector(128), -- Category encoding
    style_vector vector(256), -- Style attributes
    emotion_vector vector(64), -- Detected emotions
    
    -- Extracted features
    detected_objects JSONB DEFAULT '[]', -- ["cat", "outdoor", "sunset"]
    detected_scenes JSONB DEFAULT '[]', -- Scene classifications
    detected_activities JSONB DEFAULT '[]', -- Activities in content
    color_palette JSONB DEFAULT '{}', -- Dominant colors
    
    -- Quality metrics
    technical_quality FLOAT DEFAULT 0, -- Resolution, clarity, etc
    content_quality FLOAT DEFAULT 0, -- Based on AI analysis
    aesthetic_score FLOAT DEFAULT 0, -- Visual appeal
    
    -- Processing metadata
    extraction_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    model_version VARCHAR(50),
    processing_time FLOAT,
    
    -- Indexes for similarity search
    INDEX idx_visual_vector (visual_vector vector_cosine_ops),
    INDEX idx_combined_vector (combined_vector vector_cosine_ops),
    INDEX idx_category_vec (category_vector vector_cosine_ops)
);

-- Real-time trending topics and hashtags
CREATE TABLE IF NOT EXISTS trending_topics (
    topic_id SERIAL PRIMARY KEY,
    topic_name VARCHAR(255) NOT NULL,
    topic_type VARCHAR(50), -- 'hashtag', 'sound', 'effect', 'challenge'
    
    -- Metrics
    usage_count BIGINT DEFAULT 0,
    growth_rate FLOAT DEFAULT 0, -- % growth in last hour
    virality_score FLOAT DEFAULT 0,
    
    -- Time windows
    usage_last_hour BIGINT DEFAULT 0,
    usage_last_24h BIGINT DEFAULT 0,
    usage_last_7d BIGINT DEFAULT 0,
    
    -- Tracking
    first_seen TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_promoted BOOLEAN DEFAULT FALSE, -- Manually promoted
    
    -- Indexes
    CONSTRAINT uk_topic_name_type UNIQUE(topic_name, topic_type),
    INDEX idx_trending (virality_score DESC, usage_last_24h DESC),
    INDEX idx_topic_type (topic_type, usage_count DESC)
);

-- User session tracking for recommendation context
CREATE TABLE IF NOT EXISTS user_sessions (
    session_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id BIGINT NOT NULL,
    
    -- Session info
    session_start TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    session_end TIMESTAMP WITH TIME ZONE,
    session_duration INTERVAL GENERATED ALWAYS AS (
        COALESCE(session_end, NOW()) - session_start
    ) STORED,
    
    -- Content viewed in session
    content_viewed JSONB DEFAULT '[]', -- Array of content_ids
    content_liked JSONB DEFAULT '[]',
    content_shared JSONB DEFAULT '[]',
    
    -- Metrics
    total_watch_time FLOAT DEFAULT 0,
    skip_count INT DEFAULT 0,
    interaction_count INT DEFAULT 0,
    
    -- Device and context
    device_type VARCHAR(50),
    app_version VARCHAR(50),
    location_country VARCHAR(2),
    
    INDEX idx_user_sessions (user_id, session_start DESC),
    INDEX idx_session_time (session_start DESC)
);

-- A/B testing for recommendation algorithms
CREATE TABLE IF NOT EXISTS ab_test_assignments (
    user_id BIGINT NOT NULL,
    test_name VARCHAR(100) NOT NULL,
    variant VARCHAR(50) NOT NULL, -- 'control', 'treatment_a', 'treatment_b', etc
    
    -- Assignment info
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Metrics tracking
    impressions INT DEFAULT 0,
    clicks INT DEFAULT 0,
    engagement_rate FLOAT DEFAULT 0,
    
    PRIMARY KEY (user_id, test_name),
    INDEX idx_test_variant (test_name, variant),
    INDEX idx_active_tests (is_active, expires_at)
);

-- ========================================
-- FUNCTIONS AND TRIGGERS
-- ========================================

-- Function to update engagement metrics in real-time
CREATE OR REPLACE FUNCTION update_engagement_metrics()
RETURNS TRIGGER AS $$
BEGIN
    -- Update content engagement metrics
    INSERT INTO content_engagement_metrics (content_id)
    VALUES (NEW.content_id)
    ON CONFLICT (content_id) DO NOTHING;
    
    -- Update counts based on interaction type
    CASE NEW.interaction_type
        WHEN 'view' THEN
            UPDATE content_engagement_metrics
            SET total_views = total_views + 1,
                views_last_hour = views_last_hour + 1
            WHERE content_id = NEW.content_id;
            
        WHEN 'like' THEN
            UPDATE content_engagement_metrics
            SET total_likes = total_likes + 1
            WHERE content_id = NEW.content_id;
            
        WHEN 'comment' THEN
            UPDATE content_engagement_metrics
            SET total_comments = total_comments + 1,
                avg_comment_sentiment = (avg_comment_sentiment * total_comments + COALESCE(NEW.comment_sentiment, 0)) / (total_comments + 1)
            WHERE content_id = NEW.content_id;
            
        WHEN 'share' THEN
            UPDATE content_engagement_metrics
            SET total_shares = total_shares + 1
            WHERE content_id = NEW.content_id;
            
        WHEN 'save' THEN
            UPDATE content_engagement_metrics
            SET total_saves = total_saves + 1
            WHERE content_id = NEW.content_id;
            
        WHEN 'skip' THEN
            UPDATE content_engagement_metrics
            SET total_skips = total_skips + 1
            WHERE content_id = NEW.content_id;
    END CASE;
    
    -- Update watch time metrics for video views
    IF NEW.watch_duration IS NOT NULL THEN
        UPDATE content_engagement_metrics
        SET avg_watch_time = (avg_watch_time * total_views + NEW.watch_duration) / (total_views + 1),
            total_watch_time = total_watch_time + NEW.watch_duration,
            avg_completion_rate = (avg_completion_rate * total_views + COALESCE(NEW.completion_rate, 0)) / (total_views + 1)
        WHERE content_id = NEW.content_id;
    END IF;
    
    -- Calculate virality score (simplified)
    UPDATE content_engagement_metrics
    SET virality_score = (total_shares * 3 + total_comments * 2 + total_likes) / GREATEST(total_views, 1)::FLOAT,
        last_calculated = NOW()
    WHERE content_id = NEW.content_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for real-time updates
CREATE TRIGGER trigger_update_engagement
AFTER INSERT ON user_content_interactions
FOR EACH ROW
EXECUTE FUNCTION update_engagement_metrics();

-- Function to calculate trending score
CREATE OR REPLACE FUNCTION calculate_trending_score(
    p_content_id BIGINT
) RETURNS FLOAT AS $$
DECLARE
    v_score FLOAT;
    v_recent_views BIGINT;
    v_engagement_rate FLOAT;
    v_velocity FLOAT;
BEGIN
    SELECT 
        views_last_24h,
        engagement_rate,
        (views_last_hour::FLOAT / GREATEST(views_last_24h / 24, 1))
    INTO v_recent_views, v_engagement_rate, v_velocity
    FROM content_engagement_metrics
    WHERE content_id = p_content_id;
    
    -- Trending score formula (can be adjusted)
    v_score := (v_recent_views * 0.3) + 
               (v_engagement_rate * 1000 * 0.4) + 
               (v_velocity * 100 * 0.3);
    
    RETURN COALESCE(v_score, 0);
END;
$$ LANGUAGE plpgsql;

-- Function to get similar content using vectors
CREATE OR REPLACE FUNCTION get_similar_content(
    p_content_id BIGINT,
    p_limit INT DEFAULT 20
) RETURNS TABLE(
    content_id BIGINT,
    similarity_score FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c2.content_id,
        1 - (c1.combined_vector <=> c2.combined_vector) AS similarity_score
    FROM content_feature_vectors c1
    CROSS JOIN content_feature_vectors c2
    WHERE c1.content_id = p_content_id
    AND c2.content_id != p_content_id
    ORDER BY c1.combined_vector <=> c2.combined_vector
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- ========================================
-- INDEXES FOR PERFORMANCE
-- ========================================

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_recent_engagement 
ON user_content_interactions(interaction_timestamp DESC, interaction_type);

CREATE INDEX IF NOT EXISTS idx_user_recent_views 
ON user_content_interactions(user_id, interaction_timestamp DESC) 
WHERE interaction_type = 'view';

CREATE INDEX IF NOT EXISTS idx_trending_content
ON content_engagement_metrics(trending_score DESC, views_last_24h DESC)
WHERE trending_score > 0;

-- Partial indexes for active content
CREATE INDEX IF NOT EXISTS idx_viral_content
ON content_engagement_metrics(virality_score DESC)
WHERE virality_score > 0.1;

CREATE INDEX IF NOT EXISTS idx_high_quality_content
ON content_engagement_metrics(quality_score DESC)
WHERE quality_score > 0.7;

-- ========================================
-- MATERIALIZED VIEWS FOR FAST QUERIES
-- ========================================

-- For You Page candidate pool
CREATE MATERIALIZED VIEW IF NOT EXISTS fyp_content_pool AS
SELECT 
    c.content_id,
    c.engagement_rate,
    c.virality_score,
    c.quality_score,
    c.trending_score,
    c.views_last_24h,
    f.combined_vector
FROM content_engagement_metrics c
JOIN content_feature_vectors f ON c.content_id = f.content_id
WHERE c.quality_score > 0.3
AND c.views_last_24h > 10
ORDER BY c.trending_score DESC
LIMIT 10000;

-- Create index on materialized view
CREATE INDEX idx_fyp_pool_trending ON fyp_content_pool(trending_score DESC);
CREATE INDEX idx_fyp_pool_vector ON fyp_content_pool USING ivfflat (combined_vector vector_cosine_ops);

-- Refresh materialized view periodically (every 15 minutes)
-- This would be scheduled via cron or similar
-- REFRESH MATERIALIZED VIEW CONCURRENTLY fyp_content_pool;