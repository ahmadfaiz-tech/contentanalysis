-- Content Analysis Database Schema V3 - Multi-Dimensional Labeling System
-- Advanced recommendation system dengan percentage scoring untuk TikTok-level accuracy
-- PostgreSQL 14+

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================================
-- ENHANCED CONTENT CLASSIFICATIONS TABLE
-- Core multi-dimensional classification dengan percentage scoring
-- ============================================================================
CREATE TABLE IF NOT EXISTS content_classifications (
    id SERIAL PRIMARY KEY,
    content_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,
    
    -- ===== CORE DIMENSIONS (Primary Categories) =====
    primary_category VARCHAR(100) NOT NULL,         -- eg: "animals", "food", "education"
    primary_confidence FLOAT CHECK (primary_confidence >= 0 AND primary_confidence <= 1),
    secondary_category VARCHAR(100),                -- eg: "pets", "cooking", "tutorial"  
    secondary_confidence FLOAT CHECK (secondary_confidence >= 0 AND secondary_confidence <= 1),
    tertiary_category VARCHAR(100),                 -- additional granularity
    tertiary_confidence FLOAT CHECK (tertiary_confidence >= 0 AND tertiary_confidence <= 1),
    
    -- ===== EMOTIONAL DIMENSIONS (0-1 scoring) =====
    emotion_happy FLOAT DEFAULT 0 CHECK (emotion_happy >= 0 AND emotion_happy <= 1),
    emotion_funny FLOAT DEFAULT 0 CHECK (emotion_funny >= 0 AND emotion_funny <= 1),
    emotion_inspiring FLOAT DEFAULT 0 CHECK (emotion_inspiring >= 0 AND emotion_inspiring <= 1),
    emotion_relaxing FLOAT DEFAULT 0 CHECK (emotion_relaxing >= 0 AND emotion_relaxing <= 1),
    emotion_exciting FLOAT DEFAULT 0 CHECK (emotion_exciting >= 0 AND emotion_exciting <= 1),
    emotion_sad FLOAT DEFAULT 0 CHECK (emotion_sad >= 0 AND emotion_sad <= 1),
    emotion_angry FLOAT DEFAULT 0 CHECK (emotion_angry >= 0 AND emotion_angry <= 1),
    emotion_surprising FLOAT DEFAULT 0 CHECK (emotion_surprising >= 0 AND emotion_surprising <= 1),
    dominant_emotion VARCHAR(50),                   -- highest scoring emotion
    emotion_intensity FLOAT DEFAULT 0,             -- overall emotional intensity
    
    -- ===== PURPOSE & INTENT DIMENSIONS =====
    purpose_entertainment FLOAT DEFAULT 0 CHECK (purpose_entertainment >= 0 AND purpose_entertainment <= 1),
    purpose_educational FLOAT DEFAULT 0 CHECK (purpose_educational >= 0 AND purpose_educational <= 1),
    purpose_promotional FLOAT DEFAULT 0 CHECK (purpose_promotional >= 0 AND purpose_promotional <= 1),
    purpose_inspirational FLOAT DEFAULT 0 CHECK (purpose_inspirational >= 0 AND purpose_inspirational <= 1),
    purpose_news FLOAT DEFAULT 0 CHECK (purpose_news >= 0 AND purpose_news <= 1),
    purpose_tutorial FLOAT DEFAULT 0 CHECK (purpose_tutorial >= 0 AND purpose_tutorial <= 1),
    purpose_lifestyle FLOAT DEFAULT 0 CHECK (purpose_lifestyle >= 0 AND purpose_lifestyle <= 1),
    dominant_purpose VARCHAR(50),                   -- highest scoring purpose
    
    -- ===== ENGAGEMENT PREDICTION DIMENSIONS =====
    viral_potential FLOAT DEFAULT 0 CHECK (viral_potential >= 0 AND viral_potential <= 1),
    watch_time_predictor FLOAT DEFAULT 0 CHECK (watch_time_predictor >= 0 AND watch_time_predictor <= 1),
    shareability_score FLOAT DEFAULT 0 CHECK (shareability_score >= 0 AND shareability_score <= 1),
    comment_worthiness FLOAT DEFAULT 0 CHECK (comment_worthiness >= 0 AND comment_worthiness <= 1),
    like_probability FLOAT DEFAULT 0 CHECK (like_probability >= 0 AND like_probability <= 1),
    save_probability FLOAT DEFAULT 0 CHECK (save_probability >= 0 AND save_probability <= 1),
    
    -- ===== META INFORMATION =====
    confidence_aggregate FLOAT,                    -- overall classification confidence
    model_version VARCHAR(50) DEFAULT 'v3.0',     -- tracking model improvements
    classification_method VARCHAR(100),           -- zero-shot, fine-tuned, etc.
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- CONTENT STYLE & FORMAT ANALYSIS TABLE  
-- Visual dan audio characteristics untuk detailed recommendation
-- ============================================================================
CREATE TABLE IF NOT EXISTS content_style_analysis (
    id SERIAL PRIMARY KEY,
    content_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,
    
    -- ===== VISUAL STYLE DIMENSIONS =====
    production_quality FLOAT DEFAULT 0 CHECK (production_quality >= 0 AND production_quality <= 1),
    visual_aesthetics FLOAT DEFAULT 0 CHECK (visual_aesthetics >= 0 AND visual_aesthetics <= 1),
    color_vibrancy VARCHAR(50),                    -- "bright", "muted", "dark", "colorful"
    color_palette JSONB,                           -- dominant colors and percentages
    scene_complexity FLOAT DEFAULT 0 CHECK (scene_complexity >= 0 AND scene_complexity <= 1),
    lighting_quality FLOAT DEFAULT 0 CHECK (lighting_quality >= 0 AND lighting_quality <= 1),
    camera_stability FLOAT DEFAULT 0 CHECK (camera_stability >= 0 AND camera_stability <= 1),
    
    -- ===== CONTENT FORMAT DIMENSIONS =====
    format_tutorial FLOAT DEFAULT 0 CHECK (format_tutorial >= 0 AND format_tutorial <= 1),
    format_showcase FLOAT DEFAULT 0 CHECK (format_showcase >= 0 AND format_showcase <= 1),
    format_story_telling FLOAT DEFAULT 0 CHECK (format_story_telling >= 0 AND format_story_telling <= 1),
    format_reaction FLOAT DEFAULT 0 CHECK (format_reaction >= 0 AND format_reaction <= 1),
    format_comparison FLOAT DEFAULT 0 CHECK (format_comparison >= 0 AND format_comparison <= 1),
    format_behind_scenes FLOAT DEFAULT 0 CHECK (format_behind_scenes >= 0 AND format_behind_scenes <= 1),
    format_q_and_a FLOAT DEFAULT 0 CHECK (format_q_and_a >= 0 AND format_q_and_a <= 1),
    dominant_format VARCHAR(50),                   -- highest scoring format
    
    -- ===== AUDIO CHARACTERISTICS =====
    audio_quality FLOAT DEFAULT 0 CHECK (audio_quality >= 0 AND audio_quality <= 1),
    has_background_music BOOLEAN DEFAULT FALSE,
    music_genre VARCHAR(100),                      -- detected music genre
    voice_energy_level FLOAT DEFAULT 0 CHECK (voice_energy_level >= 0 AND voice_energy_level <= 1),
    audio_clarity FLOAT DEFAULT 0 CHECK (audio_clarity >= 0 AND audio_clarity <= 1),
    has_narration BOOLEAN DEFAULT FALSE,
    speech_pace VARCHAR(50),                       -- "slow", "normal", "fast"
    
    -- ===== TEMPORAL CHARACTERISTICS =====
    pacing_fast FLOAT DEFAULT 0 CHECK (pacing_fast >= 0 AND pacing_fast <= 1),
    pacing_slow FLOAT DEFAULT 0 CHECK (pacing_slow >= 0 AND pacing_slow <= 1),
    content_density FLOAT DEFAULT 0,              -- information per second
    optimal_duration_seconds INTEGER,             -- predicted best length
    attention_retention_curve JSONB,              -- predicted attention over time
    
    -- ===== TECHNICAL QUALITY =====
    resolution_quality FLOAT DEFAULT 0 CHECK (resolution_quality >= 0 AND resolution_quality <= 1),
    compression_quality FLOAT DEFAULT 0 CHECK (compression_quality >= 0 AND compression_quality <= 1),
    aspect_ratio VARCHAR(20),                      -- "16:9", "9:16", "1:1", etc.
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- AUDIENCE & DEMOGRAPHICS TARGETING TABLE
-- Sophisticated audience targeting untuk personalized recommendations
-- ============================================================================
CREATE TABLE IF NOT EXISTS content_demographics (
    id SERIAL PRIMARY KEY,
    content_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,
    
    -- ===== AGE TARGETING DIMENSIONS =====
    appeal_gen_z FLOAT DEFAULT 0 CHECK (appeal_gen_z >= 0 AND appeal_gen_z <= 1),        -- 16-24 years
    appeal_millennial FLOAT DEFAULT 0 CHECK (appeal_millennial >= 0 AND appeal_millennial <= 1), -- 25-40 years  
    appeal_gen_x FLOAT DEFAULT 0 CHECK (appeal_gen_x >= 0 AND appeal_gen_x <= 1),        -- 41-55 years
    appeal_boomer FLOAT DEFAULT 0 CHECK (appeal_boomer >= 0 AND appeal_boomer <= 1),     -- 55+ years
    primary_age_group VARCHAR(50),                 -- dominant age appeal
    
    -- ===== GENDER APPEAL DIMENSIONS =====
    appeal_male FLOAT DEFAULT 0 CHECK (appeal_male >= 0 AND appeal_male <= 1),
    appeal_female FLOAT DEFAULT 0 CHECK (appeal_female >= 0 AND appeal_female <= 1),
    appeal_non_binary FLOAT DEFAULT 0 CHECK (appeal_non_binary >= 0 AND appeal_non_binary <= 1),
    gender_neutrality FLOAT DEFAULT 0 CHECK (gender_neutrality >= 0 AND gender_neutrality <= 1),
    
    -- ===== LIFESTYLE & INTEREST CLUSTERS =====
    interest_technology FLOAT DEFAULT 0 CHECK (interest_technology >= 0 AND interest_technology <= 1),
    interest_lifestyle FLOAT DEFAULT 0 CHECK (interest_lifestyle >= 0 AND interest_lifestyle <= 1),
    interest_sports FLOAT DEFAULT 0 CHECK (interest_sports >= 0 AND interest_sports <= 1),
    interest_arts FLOAT DEFAULT 0 CHECK (interest_arts >= 0 AND interest_arts <= 1),
    interest_business FLOAT DEFAULT 0 CHECK (interest_business >= 0 AND interest_business <= 1),
    interest_health FLOAT DEFAULT 0 CHECK (interest_health >= 0 AND interest_health <= 1),
    interest_food FLOAT DEFAULT 0 CHECK (interest_food >= 0 AND interest_food <= 1),
    interest_travel FLOAT DEFAULT 0 CHECK (interest_travel >= 0 AND interest_travel <= 1),
    interest_gaming FLOAT DEFAULT 0 CHECK (interest_gaming >= 0 AND interest_gaming <= 1),
    interest_fashion FLOAT DEFAULT 0 CHECK (interest_fashion >= 0 AND interest_fashion <= 1),
    dominant_interest VARCHAR(50),                 -- highest scoring interest
    
    -- ===== SOCIOECONOMIC TARGETING =====
    socioeconomic_budget_conscious FLOAT DEFAULT 0 CHECK (socioeconomic_budget_conscious >= 0 AND socioeconomic_budget_conscious <= 1),
    socioeconomic_premium FLOAT DEFAULT 0 CHECK (socioeconomic_premium >= 0 AND socioeconomic_premium <= 1),
    socioeconomic_luxury FLOAT DEFAULT 0 CHECK (socioeconomic_luxury >= 0 AND socioeconomic_luxury <= 1),
    
    -- ===== GEOGRAPHIC & CULTURAL RELEVANCE =====
    geo_malaysia FLOAT DEFAULT 0 CHECK (geo_malaysia >= 0 AND geo_malaysia <= 1),
    geo_southeast_asia FLOAT DEFAULT 0 CHECK (geo_southeast_asia >= 0 AND geo_southeast_asia <= 1),
    geo_global FLOAT DEFAULT 0 CHECK (geo_global >= 0 AND geo_global <= 1),
    cultural_local FLOAT DEFAULT 0 CHECK (cultural_local >= 0 AND cultural_local <= 1),
    cultural_international FLOAT DEFAULT 0 CHECK (cultural_international >= 0 AND cultural_international <= 1),
    language_appeal JSONB,                         -- {"malay": 0.8, "english": 0.6, "mandarin": 0.3}
    
    -- ===== VIEWING CONTEXT =====
    context_mobile_optimized FLOAT DEFAULT 0 CHECK (context_mobile_optimized >= 0 AND context_mobile_optimized <= 1),
    context_desktop_suitable FLOAT DEFAULT 0 CHECK (context_desktop_suitable >= 0 AND context_desktop_suitable <= 1),
    context_commute_friendly FLOAT DEFAULT 0 CHECK (context_commute_friendly >= 0 AND context_commute_friendly <= 1),
    context_social_viewing FLOAT DEFAULT 0 CHECK (context_social_viewing >= 0 AND context_social_viewing <= 1),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- TEMPORAL & TRENDING ANALYSIS TABLE
-- Trend analysis dan social context untuk viral prediction
-- ============================================================================
CREATE TABLE IF NOT EXISTS content_temporal_relevance (
    id SERIAL PRIMARY KEY,
    content_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,
    
    -- ===== TEMPORAL CLASSIFICATION =====
    temporal_trending_now FLOAT DEFAULT 0 CHECK (temporal_trending_now >= 0 AND temporal_trending_now <= 1),
    temporal_seasonal FLOAT DEFAULT 0 CHECK (temporal_seasonal >= 0 AND temporal_seasonal <= 1),
    temporal_evergreen FLOAT DEFAULT 0 CHECK (temporal_evergreen >= 0 AND temporal_evergreen <= 1),
    temporal_news_related FLOAT DEFAULT 0 CHECK (temporal_news_related >= 0 AND temporal_news_related <= 1),
    temporal_event_driven FLOAT DEFAULT 0 CHECK (temporal_event_driven >= 0 AND temporal_event_driven <= 1),
    dominant_temporal_type VARCHAR(50),            -- highest scoring temporal category
    
    -- ===== SOCIAL CONTEXT & VIRAL POTENTIAL =====
    collaboration_potential FLOAT DEFAULT 0 CHECK (collaboration_potential >= 0 AND collaboration_potential <= 1),
    meme_potential FLOAT DEFAULT 0 CHECK (meme_potential >= 0 AND meme_potential <= 1),
    challenge_potential FLOAT DEFAULT 0 CHECK (challenge_potential >= 0 AND challenge_potential <= 1),
    remix_potential FLOAT DEFAULT 0 CHECK (remix_potential >= 0 AND remix_potential <= 1),
    discussion_potential FLOAT DEFAULT 0 CHECK (discussion_potential >= 0 AND discussion_potential <= 1),
    
    -- ===== HASHTAG & TREND ANALYSIS =====
    trending_hashtags TEXT[],                     -- extracted trending tags
    hashtag_relevance_scores JSONB,             -- {"#fyp": 0.9, "#trending": 0.7}
    trend_alignment_score FLOAT DEFAULT 0 CHECK (trend_alignment_score >= 0 AND trend_alignment_score <= 1),
    hashtag_diversity FLOAT DEFAULT 0,           -- variety of hashtag categories
    
    -- ===== TIME-BASED OPTIMIZATION =====
    optimal_posting_time JSONB,                  -- {"weekday": "evening", "weekend": "afternoon"}
    seasonal_relevance JSONB,                    -- {"spring": 0.8, "summer": 0.3, ...}
    holiday_relevance JSONB,                     -- {"christmas": 0.9, "eid": 0.7, ...}
    
    -- ===== PLATFORM-SPECIFIC SCORES =====
    tiktok_suitability FLOAT DEFAULT 0 CHECK (tiktok_suitability >= 0 AND tiktok_suitability <= 1),
    instagram_reels_suitability FLOAT DEFAULT 0 CHECK (instagram_reels_suitability >= 0 AND instagram_reels_suitability <= 1),
    youtube_shorts_suitability FLOAT DEFAULT 0 CHECK (youtube_shorts_suitability >= 0 AND youtube_shorts_suitability <= 1),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- CONTENT SIMILARITY & CLUSTERING TABLE
-- Advanced similarity matching untuk recommendation engine
-- ============================================================================
CREATE TABLE IF NOT EXISTS content_similarity_features (
    id SERIAL PRIMARY KEY,
    content_id BIGINT REFERENCES content_analysis(id) ON DELETE CASCADE,
    
    -- ===== CONTENT FINGERPRINTS =====
    visual_fingerprint FLOAT[],                   -- visual feature vector
    audio_fingerprint FLOAT[],                    -- audio feature vector  
    text_embedding FLOAT[],                       -- text semantic embedding
    combined_embedding FLOAT[],                   -- multi-modal combined embedding
    
    -- ===== CLUSTERING INFORMATION =====
    content_cluster_id INTEGER,                   -- assigned cluster for similar content
    cluster_confidence FLOAT CHECK (cluster_confidence >= 0 AND cluster_confidence <= 1),
    nearest_neighbors BIGINT[],                   -- similar content IDs
    similarity_scores JSONB,                      -- neighbor ID -> similarity score
    
    -- ===== CONTENT UNIQUENESS =====
    uniqueness_score FLOAT DEFAULT 0 CHECK (uniqueness_score >= 0 AND uniqueness_score <= 1),
    novelty_factor FLOAT DEFAULT 0 CHECK (novelty_factor >= 0 AND novelty_factor <= 1),
    oversaturation_risk FLOAT DEFAULT 0 CHECK (oversaturation_risk >= 0 AND oversaturation_risk <= 1),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- PERFORMANCE INDEXES untuk Optimal Query Speed
-- ============================================================================

-- Core classification indexes
CREATE INDEX IF NOT EXISTS idx_content_classifications_content_id ON content_classifications(content_id);
CREATE INDEX IF NOT EXISTS idx_content_classifications_primary_category ON content_classifications(primary_category);
CREATE INDEX IF NOT EXISTS idx_content_classifications_dominant_emotion ON content_classifications(dominant_emotion);
CREATE INDEX IF NOT EXISTS idx_content_classifications_dominant_purpose ON content_classifications(dominant_purpose);
CREATE INDEX IF NOT EXISTS idx_content_classifications_viral_potential ON content_classifications(viral_potential DESC);

-- Style analysis indexes
CREATE INDEX IF NOT EXISTS idx_content_style_analysis_content_id ON content_style_analysis(content_id);
CREATE INDEX IF NOT EXISTS idx_content_style_analysis_dominant_format ON content_style_analysis(dominant_format);
CREATE INDEX IF NOT EXISTS idx_content_style_analysis_production_quality ON content_style_analysis(production_quality DESC);

-- Demographics indexes  
CREATE INDEX IF NOT EXISTS idx_content_demographics_content_id ON content_demographics(content_id);
CREATE INDEX IF NOT EXISTS idx_content_demographics_primary_age_group ON content_demographics(primary_age_group);
CREATE INDEX IF NOT EXISTS idx_content_demographics_dominant_interest ON content_demographics(dominant_interest);

-- Temporal relevance indexes
CREATE INDEX IF NOT EXISTS idx_content_temporal_relevance_content_id ON content_temporal_relevance(content_id);
CREATE INDEX IF NOT EXISTS idx_content_temporal_relevance_trending_now ON content_temporal_relevance(temporal_trending_now DESC);
CREATE INDEX IF NOT EXISTS idx_content_temporal_relevance_hashtags ON content_temporal_relevance USING GIN(trending_hashtags);

-- Similarity features indexes
CREATE INDEX IF NOT EXISTS idx_content_similarity_features_content_id ON content_similarity_features(content_id);
CREATE INDEX IF NOT EXISTS idx_content_similarity_features_cluster_id ON content_similarity_features(content_cluster_id);

-- ============================================================================
-- UTILITY FUNCTIONS untuk Advanced Querying
-- ============================================================================

-- Function untuk calculate overall content score
CREATE OR REPLACE FUNCTION calculate_content_score(p_content_id BIGINT)
RETURNS FLOAT AS $$
DECLARE
    overall_score FLOAT := 0;
    classification_score FLOAT := 0;
    engagement_score FLOAT := 0;
    quality_score FLOAT := 0;
BEGIN
    -- Get classification confidence
    SELECT confidence_aggregate INTO classification_score
    FROM content_classifications 
    WHERE content_id = p_content_id;
    
    -- Get predicted engagement
    SELECT (viral_potential + shareability_score + watch_time_predictor) / 3 
    INTO engagement_score
    FROM content_classifications 
    WHERE content_id = p_content_id;
    
    -- Get production quality
    SELECT production_quality INTO quality_score
    FROM content_style_analysis 
    WHERE content_id = p_content_id;
    
    -- Combined weighted score
    overall_score := (
        COALESCE(classification_score, 0) * 0.3 +
        COALESCE(engagement_score, 0) * 0.5 +
        COALESCE(quality_score, 0) * 0.2
    );
    
    RETURN overall_score;
END;
$$ LANGUAGE plpgsql;

-- Function untuk content recommendation matching
CREATE OR REPLACE FUNCTION get_similar_content(p_content_id BIGINT, p_limit INTEGER DEFAULT 10)
RETURNS TABLE(
    similar_content_id BIGINT,
    similarity_score FLOAT,
    match_reasons TEXT[]
) AS $$
BEGIN
    RETURN QUERY
    WITH content_features AS (
        SELECT 
            cc.primary_category,
            cc.dominant_emotion,
            cc.dominant_purpose,
            cd.primary_age_group,
            cd.dominant_interest
        FROM content_classifications cc
        LEFT JOIN content_demographics cd ON cc.content_id = cd.content_id
        WHERE cc.content_id = p_content_id
    ),
    similar_matches AS (
        SELECT 
            cc2.content_id,
            -- Calculate similarity based on multiple dimensions
            (
                CASE WHEN cc2.primary_category = cf.primary_category THEN 0.3 ELSE 0 END +
                CASE WHEN cc2.dominant_emotion = cf.dominant_emotion THEN 0.2 ELSE 0 END +
                CASE WHEN cc2.dominant_purpose = cf.dominant_purpose THEN 0.2 ELSE 0 END +
                CASE WHEN cd2.primary_age_group = cf.primary_age_group THEN 0.15 ELSE 0 END +
                CASE WHEN cd2.dominant_interest = cf.dominant_interest THEN 0.15 ELSE 0 END
            ) as sim_score,
            ARRAY[
                CASE WHEN cc2.primary_category = cf.primary_category THEN 'same_category' END,
                CASE WHEN cc2.dominant_emotion = cf.dominant_emotion THEN 'same_emotion' END,
                CASE WHEN cc2.dominant_purpose = cf.dominant_purpose THEN 'same_purpose' END,
                CASE WHEN cd2.primary_age_group = cf.primary_age_group THEN 'same_age_group' END,
                CASE WHEN cd2.dominant_interest = cf.dominant_interest THEN 'same_interest' END
            ] as reasons
        FROM content_features cf
        CROSS JOIN content_classifications cc2
        LEFT JOIN content_demographics cd2 ON cc2.content_id = cd2.content_id
        WHERE cc2.content_id != p_content_id
    )
    SELECT 
        sm.content_id,
        sm.sim_score,
        array_remove(sm.reasons, NULL)
    FROM similar_matches sm
    WHERE sm.sim_score > 0
    ORDER BY sm.sim_score DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- MATERIALIZED VIEWS untuk Fast Analytics
-- ============================================================================

-- Top content by engagement prediction
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_top_engagement_content AS
SELECT 
    ca.id,
    ca.file_name,
    ca.file_type,
    cc.primary_category,
    cc.dominant_emotion,
    cc.viral_potential,
    cc.shareability_score,
    cc.watch_time_predictor,
    calculate_content_score(ca.id) as overall_score
FROM content_analysis ca
JOIN content_classifications cc ON ca.id = cc.content_id
WHERE ca.is_latest = TRUE
ORDER BY overall_score DESC;

-- Content performance by category
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_category_performance AS
SELECT 
    cc.primary_category,
    COUNT(*) as content_count,
    AVG(cc.viral_potential) as avg_viral_potential,
    AVG(cc.shareability_score) as avg_shareability,
    AVG(cc.watch_time_predictor) as avg_watch_time_prediction
FROM content_classifications cc
JOIN content_analysis ca ON cc.content_id = ca.id
WHERE ca.is_latest = TRUE
GROUP BY cc.primary_category
ORDER BY avg_viral_potential DESC;

-- Refresh functions untuk materialized views
CREATE OR REPLACE FUNCTION refresh_analytics_views()
RETURNS VOID AS $$
BEGIN
    REFRESH MATERIALIZED VIEW mv_top_engagement_content;
    REFRESH MATERIALIZED VIEW mv_category_performance;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- TRIGGERS untuk Data Consistency
-- ============================================================================

-- Update timestamps trigger
CREATE OR REPLACE FUNCTION update_classification_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply timestamp triggers
CREATE TRIGGER update_content_classifications_timestamp
    BEFORE UPDATE ON content_classifications
    FOR EACH ROW EXECUTE FUNCTION update_classification_timestamp();

CREATE TRIGGER update_content_style_analysis_timestamp
    BEFORE UPDATE ON content_style_analysis  
    FOR EACH ROW EXECUTE FUNCTION update_classification_timestamp();

CREATE TRIGGER update_content_demographics_timestamp
    BEFORE UPDATE ON content_demographics
    FOR EACH ROW EXECUTE FUNCTION update_classification_timestamp();

CREATE TRIGGER update_content_temporal_relevance_timestamp
    BEFORE UPDATE ON content_temporal_relevance
    FOR EACH ROW EXECUTE FUNCTION update_classification_timestamp();

-- ============================================================================
-- SAMPLE DATA VIEWS untuk Development Testing
-- ============================================================================

-- Comprehensive content view dengan all dimensions
CREATE OR REPLACE VIEW vw_content_full_analysis AS
SELECT 
    ca.id,
    ca.file_name,
    ca.file_type,
    ca.analysis_date,
    
    -- Core classifications
    cc.primary_category,
    cc.primary_confidence,
    cc.dominant_emotion,
    cc.dominant_purpose,
    cc.viral_potential,
    cc.shareability_score,
    
    -- Style information
    csa.production_quality,
    csa.dominant_format,
    csa.audio_quality,
    
    -- Demographics
    cd.primary_age_group,
    cd.dominant_interest,
    
    -- Temporal relevance
    ctr.temporal_trending_now,
    ctr.meme_potential,
    
    -- Overall score
    calculate_content_score(ca.id) as overall_score
    
FROM content_analysis ca
LEFT JOIN content_classifications cc ON ca.id = cc.content_id
LEFT JOIN content_style_analysis csa ON ca.id = csa.content_id
LEFT JOIN content_demographics cd ON ca.id = cd.content_id
LEFT JOIN content_temporal_relevance ctr ON ca.id = ctr.content_id
WHERE ca.is_latest = TRUE;

-- ============================================================================
-- SCHEMA COMMENTS untuk Documentation
-- ============================================================================

COMMENT ON TABLE content_classifications IS 'Multi-dimensional content classification dengan percentage scoring untuk advanced recommendation system';
COMMENT ON TABLE content_style_analysis IS 'Visual, audio, dan format analysis untuk detailed content understanding';
COMMENT ON TABLE content_demographics IS 'Audience targeting dimensions untuk personalized recommendations';
COMMENT ON TABLE content_temporal_relevance IS 'Trend analysis dan viral prediction features';
COMMENT ON TABLE content_similarity_features IS 'Content similarity matching untuk recommendation clustering';

COMMENT ON FUNCTION calculate_content_score(BIGINT) IS 'Calculate weighted overall score untuk content ranking';
COMMENT ON FUNCTION get_similar_content(BIGINT, INTEGER) IS 'Find similar content berdasarkan multi-dimensional matching';

-- ============================================================================
-- SUCCESS MESSAGE
-- ============================================================================

DO $$
BEGIN
    RAISE NOTICE '✅ Multi-Dimensional Content Labeling Schema V3 Created Successfully!';
    RAISE NOTICE '🎯 Features: Percentage scoring, viral prediction, audience targeting';  
    RAISE NOTICE '🚀 Ready for TikTok-level recommendation accuracy!';
END $$;