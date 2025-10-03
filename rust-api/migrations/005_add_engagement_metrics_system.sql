-- Migration: Add TikTok-style engagement metrics system
-- Date: 2025-09-04
-- Purpose: Add real-time engagement tracking, trending detection, and user interaction analytics

-- ================================================
-- 1. CONTENT ENGAGEMENT METRICS TABLE
-- ================================================
-- Real-time engagement metrics (updated every 5-15 minutes)
CREATE TABLE IF NOT EXISTS content_engagement_metrics (
    id BIGSERIAL PRIMARY KEY,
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
    last_engagement_update TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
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
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Foreign key constraint to content_analysis
    CONSTRAINT fk_engagement_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE,
    
    -- Ensure one record per content
    CONSTRAINT unique_content_engagement UNIQUE (content_id),
    
    -- Business logic constraints
    CONSTRAINT check_engagement_rates CHECK (
        engagement_rate >= 0 AND engagement_rate <= 1 AND
        like_rate >= 0 AND like_rate <= 1 AND
        comment_rate >= 0 AND comment_rate <= 1 AND
        share_rate >= 0 AND share_rate <= 1 AND
        completion_rate >= 0 AND completion_rate <= 1 AND
        bounce_rate >= 0 AND bounce_rate <= 1
    ),
    
    CONSTRAINT check_trend_scores CHECK (
        trend_score >= 0 AND trend_score <= 1 AND
        viral_velocity >= 0 AND
        performance_percentile >= 0 AND performance_percentile <= 100 AND
        spam_score >= 0 AND spam_score <= 1 AND
        authentic_engagement_rate >= 0 AND authentic_engagement_rate <= 1
    ),
    
    CONSTRAINT check_content_stage_values CHECK (
        content_stage IN ('new', 'rising', 'peak', 'declining', 'evergreen', 'dormant')
    )
);

-- ================================================
-- 2. ENGAGEMENT HISTORY SNAPSHOTS TABLE  
-- ================================================
-- Historical snapshots for trend analysis and viral velocity calculation
CREATE TABLE IF NOT EXISTS engagement_history_snapshots (
    id BIGSERIAL PRIMARY KEY,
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
    
    snapshot_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Foreign key
    CONSTRAINT fk_snapshot_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE,
    
    -- Constraints
    CONSTRAINT check_snapshot_interval CHECK (
        snapshot_interval IN ('hourly', 'daily', 'weekly', 'monthly')
    )
);

-- ================================================
-- 3. USER INTERACTION EVENTS TABLE
-- ================================================
-- Individual user interaction events for real-time streaming and detailed analysis
CREATE TABLE IF NOT EXISTS user_interaction_events (
    id BIGSERIAL PRIMARY KEY,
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
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Foreign key constraints
    CONSTRAINT fk_interaction_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE,
    
    -- Business logic constraints
    CONSTRAINT check_event_type CHECK (
        event_type IN ('view', 'like', 'comment', 'share', 'save', 'unlike', 'unsave', 'report', 'hide')
    ),
    
    CONSTRAINT check_watch_metrics CHECK (
        watch_percentage >= 0 AND watch_percentage <= 1 AND
        watch_duration >= 0 AND
        interaction_authenticity_score >= 0 AND interaction_authenticity_score <= 1
    ),
    
    CONSTRAINT check_temporal_context CHECK (
        time_of_day >= 0 AND time_of_day <= 23 AND
        day_of_week >= 1 AND day_of_week <= 7
    ),
    
    CONSTRAINT check_device_platform CHECK (
        device_type IN ('mobile', 'desktop', 'tablet', 'smart_tv', 'unknown') AND
        platform IN ('web', 'ios', 'android', 'desktop_app', 'unknown')
    )
);

-- ================================================
-- 4. CONTENT TRENDING HISTORY TABLE
-- ================================================
-- Track trending periods and patterns
CREATE TABLE IF NOT EXISTS content_trending_history (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL,
    
    -- Trending period
    trending_start TIMESTAMP WITH TIME ZONE,
    trending_end TIMESTAMP WITH TIME ZONE,
    trending_duration INTEGER,               -- Minutes the content was trending
    peak_trend_score FLOAT,
    peak_viral_velocity FLOAT,
    
    -- Performance during trending
    views_during_trend BIGINT DEFAULT 0,
    engagement_during_trend INTEGER DEFAULT 0,
    
    -- Trending category
    trend_category VARCHAR(50),              -- 'local', 'regional', 'global'
    trend_reason VARCHAR(100),               -- 'viral_velocity', 'engagement_spike', 'share_storm'
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT fk_trending_content 
        FOREIGN KEY (content_id) REFERENCES content_analysis(id) 
        ON DELETE CASCADE,
    
    CONSTRAINT check_trending_category CHECK (
        trend_category IN ('local', 'regional', 'national', 'global')
    ),
    
    CONSTRAINT check_trending_reason CHECK (
        trend_reason IN ('viral_velocity', 'engagement_spike', 'share_storm', 'algorithm_boost', 'external_mention')
    )
);

-- ================================================
-- 5. USER PREFERENCE PROFILES TABLE
-- ================================================
-- Track user preferences for improved recommendations
CREATE TABLE IF NOT EXISTS user_preference_profiles (
    id BIGSERIAL PRIMARY KEY,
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
    last_interaction TIMESTAMP WITH TIME ZONE,
    total_interactions INTEGER DEFAULT 0,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT unique_user_profile UNIQUE (user_id),
    
    CONSTRAINT check_user_metrics CHECK (
        avg_watch_percentage >= 0 AND avg_watch_percentage <= 1 AND
        daily_avg_views >= 0 AND
        daily_avg_engagement >= 0 AND
        session_duration_avg >= 0 AND
        total_interactions >= 0
    )
);

-- ================================================
-- INDEXES FOR OPTIMAL PERFORMANCE
-- ================================================

-- Engagement metrics indexes
CREATE INDEX IF NOT EXISTS idx_engagement_content_id ON content_engagement_metrics(content_id);
CREATE INDEX IF NOT EXISTS idx_engagement_trending ON content_engagement_metrics(is_trending, trend_score DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_viral_velocity ON content_engagement_metrics(viral_velocity DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_rate ON content_engagement_metrics(engagement_rate DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_updated ON content_engagement_metrics(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_stage ON content_engagement_metrics(content_stage, trend_score DESC);
CREATE INDEX IF NOT EXISTS idx_engagement_category_rank ON content_engagement_metrics(category_rank, content_stage);

-- Historical snapshots indexes
CREATE INDEX IF NOT EXISTS idx_snapshot_content_id ON engagement_history_snapshots(content_id);
CREATE INDEX IF NOT EXISTS idx_snapshot_time ON engagement_history_snapshots(snapshot_time DESC);
CREATE INDEX IF NOT EXISTS idx_snapshot_content_time ON engagement_history_snapshots(content_id, snapshot_time DESC);
CREATE INDEX IF NOT EXISTS idx_snapshot_viral_velocity ON engagement_history_snapshots(viral_velocity DESC);
CREATE INDEX IF NOT EXISTS idx_snapshot_interval ON engagement_history_snapshots(snapshot_interval, snapshot_time DESC);

-- User interaction events indexes
CREATE INDEX IF NOT EXISTS idx_interaction_content_id ON user_interaction_events(content_id);
CREATE INDEX IF NOT EXISTS idx_interaction_user_id ON user_interaction_events(user_id);
CREATE INDEX IF NOT EXISTS idx_interaction_event_type ON user_interaction_events(event_type);
CREATE INDEX IF NOT EXISTS idx_interaction_created_at ON user_interaction_events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interaction_content_created ON user_interaction_events(content_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interaction_user_content ON user_interaction_events(user_id, content_id);
CREATE INDEX IF NOT EXISTS idx_interaction_device_type ON user_interaction_events(device_type);
CREATE INDEX IF NOT EXISTS idx_interaction_time_context ON user_interaction_events(time_of_day, day_of_week);
CREATE INDEX IF NOT EXISTS idx_interaction_authenticated ON user_interaction_events(is_authenticated, event_type);

-- Trending history indexes
CREATE INDEX IF NOT EXISTS idx_trending_content_id ON content_trending_history(content_id);
CREATE INDEX IF NOT EXISTS idx_trending_start ON content_trending_history(trending_start DESC);
CREATE INDEX IF NOT EXISTS idx_trending_category ON content_trending_history(trend_category, peak_trend_score DESC);
CREATE INDEX IF NOT EXISTS idx_trending_duration ON content_trending_history(trending_duration DESC);

-- User preference profiles indexes
CREATE INDEX IF NOT EXISTS idx_user_profile_user_id ON user_preference_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_user_profile_last_interaction ON user_preference_profiles(last_interaction DESC);
CREATE INDEX IF NOT EXISTS idx_user_profile_age_group ON user_preference_profiles(age_group);

-- ================================================
-- TRIGGERS FOR AUTOMATED UPDATES
-- ================================================

-- Update engagement metrics timestamp on change
CREATE OR REPLACE FUNCTION update_engagement_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to engagement metrics
DROP TRIGGER IF EXISTS trigger_update_engagement_timestamp ON content_engagement_metrics;
CREATE TRIGGER trigger_update_engagement_timestamp
    BEFORE UPDATE ON content_engagement_metrics
    FOR EACH ROW EXECUTE FUNCTION update_engagement_timestamp();

-- Apply trigger to user preference profiles
DROP TRIGGER IF EXISTS trigger_update_user_profile_timestamp ON user_preference_profiles;
CREATE TRIGGER trigger_update_user_profile_timestamp
    BEFORE UPDATE ON user_preference_profiles
    FOR EACH ROW EXECUTE FUNCTION update_engagement_timestamp();

-- ================================================
-- VIEWS FOR COMMON QUERIES
-- ================================================

-- Enhanced trending content view
CREATE OR REPLACE VIEW vw_trending_content_enhanced AS
SELECT 
    ca.id,
    ca.content_id,
    ca.file_name,
    ca.file_type,
    ca.analysis_date,
    
    -- Engagement metrics
    em.view_count,
    em.like_count,
    em.comment_count,
    em.share_count,
    em.engagement_rate,
    em.viral_velocity,
    em.trend_score,
    em.content_stage,
    em.hours_since_upload,
    em.is_trending,
    
    -- Content analysis features (if multidimensional tables exist)
    ca.primary_category,
    ca.viral_potential,
    ca.engagement_score,
    
    -- Combined recommendation score
    COALESCE(
        (
            COALESCE(ca.viral_potential, 0) * 0.3 +
            LEAST(em.engagement_rate * 100, 1.0) * 0.4 +
            LEAST(em.viral_velocity, 1.0) * 0.2 +
            CASE WHEN em.is_trending THEN 0.1 ELSE 0 END
        ) * 
        CASE 
            WHEN em.hours_since_upload < 24 THEN 1.2
            WHEN em.hours_since_upload < 168 THEN 1.0
            ELSE 0.8 
        END,
        0
    ) as recommendation_score
    
FROM content_analysis ca
JOIN content_engagement_metrics em ON ca.id = em.content_id
WHERE em.view_count > 0
ORDER BY recommendation_score DESC, em.trend_score DESC;

-- Content performance summary view
CREATE OR REPLACE VIEW vw_content_performance_analytics AS
SELECT 
    ca.id,
    ca.content_id,
    ca.file_name,
    ca.file_type,
    ca.analysis_date,
    
    -- Current engagement
    em.view_count,
    em.engagement_rate,
    em.viral_velocity,
    em.content_stage,
    em.is_trending,
    
    -- Performance metrics
    em.performance_percentile,
    em.category_rank,
    em.authentic_engagement_rate,
    
    -- Recent activity (last 24 hours)
    COALESCE(recent_activity.recent_views, 0) as views_last_24h,
    COALESCE(recent_activity.recent_engagements, 0) as engagements_last_24h,
    
    -- Trending status
    CASE 
        WHEN em.is_trending THEN 'Currently Trending'
        WHEN em.content_stage = 'rising' THEN 'Rising'
        WHEN em.content_stage = 'peak' THEN 'At Peak'
        WHEN em.content_stage = 'declining' THEN 'Declining'
        WHEN em.content_stage = 'evergreen' THEN 'Evergreen'
        ELSE 'New/Dormant'
    END as status_description
    
FROM content_analysis ca
JOIN content_engagement_metrics em ON ca.id = em.content_id
LEFT JOIN (
    SELECT 
        content_id,
        COUNT(*) FILTER (WHERE event_type = 'view') as recent_views,
        COUNT(*) FILTER (WHERE event_type IN ('like', 'comment', 'share', 'save')) as recent_engagements
    FROM user_interaction_events 
    WHERE created_at > NOW() - INTERVAL '24 hours'
    GROUP BY content_id
) recent_activity ON ca.id = recent_activity.content_id;

-- User engagement analytics view
CREATE OR REPLACE VIEW vw_user_engagement_analytics AS
SELECT 
    user_id,
    COUNT(*) as total_interactions,
    COUNT(DISTINCT content_id) as unique_content_viewed,
    COUNT(*) FILTER (WHERE event_type = 'view') as total_views,
    COUNT(*) FILTER (WHERE event_type = 'like') as total_likes,
    COUNT(*) FILTER (WHERE event_type = 'comment') as total_comments,
    COUNT(*) FILTER (WHERE event_type = 'share') as total_shares,
    AVG(watch_percentage) FILTER (WHERE event_type = 'view' AND watch_percentage > 0) as avg_watch_percentage,
    AVG(watch_duration) FILTER (WHERE event_type = 'view' AND watch_duration > 0) as avg_watch_duration,
    COUNT(*) FILTER (WHERE created_at > NOW() - INTERVAL '7 days') as interactions_last_week,
    COUNT(*) FILTER (WHERE created_at > NOW() - INTERVAL '24 hours') as interactions_last_24h,
    MAX(created_at) as last_interaction
FROM user_interaction_events
WHERE is_bot_suspected = FALSE
GROUP BY user_id;

-- ================================================
-- GRANT PERMISSIONS
-- ================================================

-- Grant permissions for views to relevant roles
GRANT SELECT ON vw_trending_content_enhanced TO PUBLIC;
GRANT SELECT ON vw_content_performance_analytics TO PUBLIC;  
GRANT SELECT ON vw_user_engagement_analytics TO PUBLIC;

-- ================================================
-- ADD DOCUMENTATION
-- ================================================

COMMENT ON TABLE content_engagement_metrics IS 'Real-time engagement metrics updated every 5-15 minutes from user interactions - TikTok-style analytics';
COMMENT ON TABLE engagement_history_snapshots IS 'Historical snapshots for trend analysis and viral velocity calculation - enables trending detection';
COMMENT ON TABLE user_interaction_events IS 'Individual user interaction events for real-time streaming and detailed behavioral analysis';
COMMENT ON TABLE content_trending_history IS 'Historical record of trending periods and patterns for content lifecycle analysis';
COMMENT ON TABLE user_preference_profiles IS 'User preference profiles for personalized recommendations based on interaction history';

COMMENT ON COLUMN content_engagement_metrics.viral_velocity IS 'Rate of engagement growth - calculated from historical snapshots using velocity algorithms';
COMMENT ON COLUMN content_engagement_metrics.performance_percentile IS 'Performance compared to similar content in same category and time period (0-100)';
COMMENT ON COLUMN content_engagement_metrics.authentic_engagement_rate IS 'Engagement rate excluding suspected spam/bot interactions for quality scoring';
COMMENT ON COLUMN content_engagement_metrics.content_stage IS 'Lifecycle stage: new->rising->peak->declining->evergreen based on engagement patterns';

-- ================================================
-- MIGRATION COMPLETE
-- ================================================