-- ================================================
-- TikTok-Style Engagement Metrics Database Schema
-- ================================================
-- This schema adds real-time engagement tracking to complement 
-- the existing static content analysis system

-- 1. CONTENT ENGAGEMENT METRICS TABLE
-- Real-time engagement metrics (updated every 5-15 minutes)
CREATE TABLE IF NOT EXISTS content_engagement_metrics (
    id SERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL,
    
    -- Core engagement counts (updated from backend)
    view_count BIGINT DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    share_count INTEGER DEFAULT 0,
    save_count INTEGER DEFAULT 0,
    
    -- Advanced engagement metrics
    unique_viewers BIGINT DEFAULT 0,          -- Distinct users who viewed
    repeat_viewers INTEGER DEFAULT 0,         -- Users who viewed multiple times
    avg_watch_time INTEGER DEFAULT 0,         -- Average seconds watched
    total_watch_time BIGINT DEFAULT 0,        -- Cumulative watch time
    completion_rate FLOAT DEFAULT 0,          -- % of video watched on average
    bounce_rate FLOAT DEFAULT 0,              -- % who left within 3 seconds
    
    -- Calculated engagement rates (auto-computed)
    engagement_rate FLOAT GENERATED ALWAYS AS (
        CASE 
            WHEN view_count > 0 THEN 
                (like_count + comment_count + share_count + save_count)::FLOAT / view_count
            ELSE 0 
        END
    ) STORED,
    
    like_rate FLOAT GENERATED ALWAYS AS (
        CASE WHEN view_count > 0 THEN like_count::FLOAT / view_count ELSE 0 END
    ) STORED,
    
    comment_rate FLOAT GENERATED ALWAYS AS (
        CASE WHEN view_count > 0 THEN comment_count::FLOAT / view_count ELSE 0 END
    ) STORED,
    
    share_rate FLOAT GENERATED ALWAYS AS (
        CASE WHEN view_count > 0 THEN share_count::FLOAT / view_count ELSE 0 END
    ) STORED,
    
    -- Time-based context
    hours_since_upload INTEGER DEFAULT 0,
    last_engagement_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Performance and trending indicators
    is_trending BOOLEAN DEFAULT FALSE,
    trend_score FLOAT DEFAULT 0,              -- 0-1 trending intensity
    viral_velocity FLOAT DEFAULT 0,           -- Rate of engagement growth
    performance_percentile FLOAT DEFAULT 50,  -- Performance vs similar content
    category_rank INTEGER DEFAULT 0,          -- Rank within its category
    
    -- Lifecycle tracking
    content_stage VARCHAR(50) DEFAULT 'new',  -- 'new', 'rising', 'peak', 'declining', 'evergreen'
    days_since_peak INTEGER DEFAULT 0,
    peak_engagement_rate FLOAT DEFAULT 0,     -- Historical peak for comparison
    
    -- Platform-specific metrics
    mobile_engagement_rate FLOAT DEFAULT 0,
    desktop_engagement_rate FLOAT DEFAULT 0,
    social_sharing_rate FLOAT DEFAULT 0,
    
    -- Quality indicators
    spam_score FLOAT DEFAULT 0,               -- 0-1, higher = more likely spam engagement
    authentic_engagement_rate FLOAT DEFAULT 0, -- Engagement rate excluding suspected spam
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign key constraint
    CONSTRAINT fk_engagement_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE,
    
    -- Ensure one record per content
    CONSTRAINT unique_content_engagement UNIQUE (content_id)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_engagement_content_id ON content_engagement_metrics(content_id);
CREATE INDEX IF NOT EXISTS idx_engagement_trending ON content_engagement_metrics(is_trending, trend_score DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_viral_velocity ON content_engagement_metrics(viral_velocity DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_rate ON content_engagement_metrics(engagement_rate DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_updated ON content_engagement_metrics(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_stage ON content_engagement_metrics(content_stage, trend_score DESC);

-- 2. ENGAGEMENT HISTORY SNAPSHOTS TABLE
-- Historical snapshots for trend analysis and viral velocity calculation
CREATE TABLE IF NOT EXISTS engagement_history_snapshots (
    id SERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL,
    
    -- Snapshot of metrics at this time
    view_count BIGINT DEFAULT 0,
    like_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    share_count INTEGER DEFAULT 0,
    save_count INTEGER DEFAULT 0,
    
    -- Calculated rates at snapshot time
    engagement_rate FLOAT DEFAULT 0,
    completion_rate FLOAT DEFAULT 0,
    
    -- Growth metrics (compared to previous snapshot)
    view_growth INTEGER DEFAULT 0,
    like_growth INTEGER DEFAULT 0,
    comment_growth INTEGER DEFAULT 0,
    share_growth INTEGER DEFAULT 0,
    
    -- Velocity calculations
    hourly_view_rate FLOAT DEFAULT 0,        -- Views gained per hour
    hourly_engagement_rate FLOAT DEFAULT 0,   -- Engagement per hour
    viral_velocity FLOAT DEFAULT 0,           -- Overall growth velocity
    
    -- Context
    hours_since_upload INTEGER DEFAULT 0,
    snapshot_interval VARCHAR(20) DEFAULT 'hourly', -- 'hourly', 'daily', 'weekly'
    
    snapshot_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign key
    CONSTRAINT fk_snapshot_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE
);

-- Indexes for historical analysis
CREATE INDEX IF NOT EXISTS idx_snapshot_content_id ON engagement_history_snapshots(content_id);
CREATE INDEX IF NOT EXISTS idx_snapshot_time ON engagement_history_snapshots(snapshot_time DESC);
CREATE INDEX IF NOT EXISTS idx_snapshot_content_time ON engagement_history_snapshots(content_id, snapshot_time DESC);
CREATE INDEX IF NOT EXISTS idx_snapshot_viral_velocity ON engagement_history_snapshots(viral_velocity DESC);

-- 3. USER INTERACTION EVENTS TABLE
-- Individual user interaction events for real-time streaming and detailed analysis
CREATE TABLE IF NOT EXISTS user_interaction_events (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    content_id BIGINT NOT NULL,
    session_id VARCHAR(255),
    
    -- Interaction details
    event_type VARCHAR(50) NOT NULL,          -- 'view', 'like', 'comment', 'share', 'save', 'unlike', 'unsave'
    event_value INTEGER DEFAULT 1,            -- For weighted interactions
    
    -- View-specific metrics
    watch_duration INTEGER,                   -- Seconds watched (for 'view' events)
    watch_percentage FLOAT,                   -- % of content watched
    is_completion BOOLEAN DEFAULT FALSE,      -- Watched to end
    is_replay BOOLEAN DEFAULT FALSE,          -- Watched again
    scroll_speed FLOAT,                       -- How fast they scrolled past
    
    -- Context information
    device_type VARCHAR(50),                  -- 'mobile', 'desktop', 'tablet'
    platform VARCHAR(50),                     -- 'web', 'ios', 'android'
    browser_type VARCHAR(100),
    screen_resolution VARCHAR(20),
    connection_type VARCHAR(50),              -- 'wifi', '4g', '5g', 'ethernet'
    
    -- Temporal context
    time_of_day INTEGER,                      -- 0-23 hours
    day_of_week INTEGER,                      -- 1-7 (Monday=1)
    is_weekend BOOLEAN DEFAULT FALSE,
    timezone_offset INTEGER,                  -- User's timezone offset
    
    -- Location context (if available)
    country_code VARCHAR(10),
    region VARCHAR(100),
    city VARCHAR(100),
    
    -- User behavior context
    is_authenticated BOOLEAN DEFAULT FALSE,
    user_age_group VARCHAR(20),              -- 'gen_z', 'millennial', etc.
    user_interests TEXT[],                   -- Array of user interests
    previous_interactions INTEGER DEFAULT 0, -- How many times user interacted with this content before
    
    -- Quality indicators
    is_bot_suspected BOOLEAN DEFAULT FALSE,
    interaction_authenticity_score FLOAT DEFAULT 1.0, -- 0-1, lower = more suspicious
    
    -- Referral information
    referrer_type VARCHAR(50),               -- 'direct', 'social', 'search', 'recommended'
    referrer_url TEXT,
    campaign_id VARCHAR(255),                -- For tracking marketing campaigns
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign key constraints
    CONSTRAINT fk_interaction_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE
);

-- Indexes for real-time queries and analytics
CREATE INDEX IF NOT EXISTS idx_interaction_content_id ON user_interaction_events(content_id);
CREATE INDEX IF NOT EXISTS idx_interaction_user_id ON user_interaction_events(user_id);
CREATE INDEX IF NOT EXISTS idx_interaction_event_type ON user_interaction_events(event_type);
CREATE INDEX IF NOT EXISTS idx_interaction_created_at ON user_interaction_events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interaction_content_created ON user_interaction_events(content_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interaction_user_content ON user_interaction_events(user_id, content_id);
CREATE INDEX IF NOT EXISTS idx_interaction_device_type ON user_interaction_events(device_type);
CREATE INDEX IF NOT EXISTS idx_interaction_time_context ON user_interaction_events(time_of_day, day_of_week);

-- 4. CONTENT TRENDING HISTORY TABLE
-- Track trending periods and patterns
CREATE TABLE IF NOT EXISTS content_trending_history (
    id SERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL,
    
    -- Trending period
    trending_start TIMESTAMP,
    trending_end TIMESTAMP,
    trending_duration INTEGER,               -- Minutes the content was trending
    peak_trend_score FLOAT,
    peak_viral_velocity FLOAT,
    
    -- Performance during trending
    views_during_trend BIGINT DEFAULT 0,
    engagement_during_trend INTEGER DEFAULT 0,
    
    -- Trending category
    trend_category VARCHAR(50),              -- 'local', 'regional', 'global'
    trend_reason VARCHAR(100),               -- 'viral_velocity', 'engagement_spike', 'share_storm'
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_trending_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_trending_content_id ON content_trending_history(content_id);
CREATE INDEX IF NOT EXISTS idx_trending_start ON content_trending_history(trending_start DESC);
CREATE INDEX IF NOT EXISTS idx_trending_category ON content_trending_history(trend_category, peak_trend_score DESC);

-- 5. USER PREFERENCE PROFILES TABLE
-- Track user preferences for improved recommendations
CREATE TABLE IF NOT EXISTS user_preference_profiles (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    
    -- Content preferences (learned from interactions)
    preferred_categories TEXT[],
    preferred_emotions TEXT[],
    preferred_formats TEXT[],
    preferred_duration_range VARCHAR(50),    -- 'short', 'medium', 'long'
    
    -- Engagement patterns
    avg_watch_percentage FLOAT DEFAULT 0,
    preferred_time_of_day INTEGER[],         -- Hours when user is most active
    preferred_days INTEGER[],                -- Days when user is most active
    
    -- Device preferences
    primary_device_type VARCHAR(50),
    preferred_platform VARCHAR(50),
    
    -- Demographic info
    age_group VARCHAR(20),
    interests TEXT[],
    location_preferences TEXT[],
    
    -- Behavior metrics
    daily_avg_views INTEGER DEFAULT 0,
    daily_avg_engagement INTEGER DEFAULT 0,
    session_duration_avg INTEGER DEFAULT 0,  -- Average session length in minutes
    
    -- Last activity
    last_interaction TIMESTAMP,
    total_interactions INTEGER DEFAULT 0,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT unique_user_profile UNIQUE (user_id)
);

CREATE INDEX IF NOT EXISTS idx_user_profile_user_id ON user_preference_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_profile_last_interaction ON user_preference_profiles(last_interaction DESC);

-- ================================================
-- TRIGGERS FOR AUTOMATED UPDATES
-- ================================================

-- Update engagement metrics timestamp on change
CREATE OR REPLACE FUNCTION update_engagement_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trigger_update_engagement_timestamp
    BEFORE UPDATE ON content_engagement_metrics
    FOR EACH ROW EXECUTE FUNCTION update_engagement_timestamp();

-- Update user preference profiles timestamp
CREATE TRIGGER trigger_update_user_profile_timestamp
    BEFORE UPDATE ON user_preference_profiles
    FOR EACH ROW EXECUTE FUNCTION update_engagement_timestamp();

-- ================================================
-- VIEWS FOR COMMON QUERIES
-- ================================================

-- Trending content view
CREATE OR REPLACE VIEW trending_content AS
SELECT 
    ca.id,
    ca.file_name,
    ca.file_type,
    em.view_count,
    em.engagement_rate,
    em.viral_velocity,
    em.trend_score,
    em.content_stage,
    em.hours_since_upload,
    cc.primary_category,
    cc.dominant_emotion
FROM content_analysis ca
JOIN content_engagement_metrics em ON ca.id = em.content_id
JOIN content_classifications cc ON ca.id = cc.content_id
WHERE em.is_trending = TRUE
ORDER BY em.trend_score DESC, em.viral_velocity DESC;

-- Content performance view
CREATE OR REPLACE VIEW content_performance_summary AS
SELECT 
    ca.id,
    ca.file_name,
    ca.file_type,
    ca.analysis_date,
    
    -- Engagement metrics
    em.view_count,
    em.like_count,
    em.comment_count,
    em.share_count,
    em.engagement_rate,
    em.completion_rate,
    em.viral_velocity,
    em.is_trending,
    em.content_stage,
    
    -- Content features
    cc.primary_category,
    cc.viral_potential,
    cc.dominant_emotion,
    cd.primary_age_group,
    cd.dominant_interest,
    
    -- Combined recommendation score
    (
        cc.viral_potential * 0.3 +
        LEAST(em.engagement_rate * 100, 1.0) * 0.4 +
        LEAST(em.viral_velocity, 1.0) * 0.2 +
        CASE WHEN em.is_trending THEN 0.1 ELSE 0 END
    ) * 
    CASE 
        WHEN em.hours_since_upload < 24 THEN 1.2
        WHEN em.hours_since_upload < 168 THEN 1.0
        ELSE 0.8 
    END as recommendation_score
    
FROM content_analysis ca
JOIN content_engagement_metrics em ON ca.id = em.content_id
JOIN content_classifications cc ON ca.id = cc.content_id
JOIN content_demographics cd ON ca.id = cd.content_id
WHERE em.view_count > 0
ORDER BY recommendation_score DESC;

-- ================================================
-- COMMENTS
-- ================================================

COMMENT ON TABLE content_engagement_metrics IS 'Real-time engagement metrics updated every 5-15 minutes from user interactions';
COMMENT ON TABLE engagement_history_snapshots IS 'Historical snapshots for trend analysis and viral velocity calculation';  
COMMENT ON TABLE user_interaction_events IS 'Individual user interaction events for real-time streaming and detailed analysis';
COMMENT ON TABLE content_trending_history IS 'Historical record of trending periods and patterns';
COMMENT ON TABLE user_preference_profiles IS 'User preference profiles for personalized recommendations';

COMMENT ON COLUMN content_engagement_metrics.viral_velocity IS 'Rate of engagement growth - calculated from historical snapshots';
COMMENT ON COLUMN content_engagement_metrics.performance_percentile IS 'Performance compared to similar content (0-100)';
COMMENT ON COLUMN content_engagement_metrics.authentic_engagement_rate IS 'Engagement rate excluding suspected spam/bot interactions';