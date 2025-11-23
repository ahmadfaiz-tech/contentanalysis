-- Migration: Add Multidimensional Analysis Tables for V3 Recommendation System
-- Date: 2025-10-13
-- Purpose: Create comprehensive analysis tables that Rust backend uses for storing
--          92-dimensional content analysis data for advanced recommendations

-- ================================================
-- 1. CONTENT CLASSIFICATIONS TABLE
-- ================================================
-- Stores emotional profiles, purposes, and engagement predictions
CREATE TABLE IF NOT EXISTS content_classifications (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES content_analysis(id) ON DELETE CASCADE,

    -- Primary classification
    primary_category VARCHAR(100),
    primary_confidence REAL,
    secondary_category VARCHAR(100),
    secondary_confidence REAL,

    -- Emotional dimensions (8 emotions)
    emotion_happy REAL DEFAULT 0.0,
    emotion_funny REAL DEFAULT 0.0,
    emotion_inspiring REAL DEFAULT 0.0,
    emotion_relaxing REAL DEFAULT 0.0,
    emotion_exciting REAL DEFAULT 0.0,
    emotion_sad REAL DEFAULT 0.0,
    emotion_angry REAL DEFAULT 0.0,
    emotion_surprising REAL DEFAULT 0.0,
    dominant_emotion VARCHAR(50),
    emotion_intensity REAL DEFAULT 0.0,

    -- Purpose dimensions (7 purposes)
    purpose_entertainment REAL DEFAULT 0.0,
    purpose_educational REAL DEFAULT 0.0,
    purpose_promotional REAL DEFAULT 0.0,
    purpose_inspirational REAL DEFAULT 0.0,
    purpose_news REAL DEFAULT 0.0,
    purpose_tutorial REAL DEFAULT 0.0,
    purpose_lifestyle REAL DEFAULT 0.0,
    dominant_purpose VARCHAR(50),

    -- Engagement predictions (6 metrics)
    viral_potential REAL DEFAULT 0.0,
    watch_time_predictor REAL DEFAULT 0.0,
    shareability_score REAL DEFAULT 0.0,
    comment_worthiness REAL DEFAULT 0.0,
    like_probability REAL DEFAULT 0.0,
    save_probability REAL DEFAULT 0.0,

    -- Meta information
    confidence_aggregate REAL DEFAULT 0.0,
    model_version VARCHAR(20) DEFAULT 'v3.0',
    classification_method VARCHAR(50) DEFAULT 'zero-shot',

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Ensure one record per content
    CONSTRAINT unique_content_classification UNIQUE (content_id),

    -- Validate score ranges
    CONSTRAINT check_emotion_scores CHECK (
        emotion_happy >= 0 AND emotion_happy <= 1 AND
        emotion_funny >= 0 AND emotion_funny <= 1 AND
        emotion_inspiring >= 0 AND emotion_inspiring <= 1 AND
        emotion_relaxing >= 0 AND emotion_relaxing <= 1 AND
        emotion_exciting >= 0 AND emotion_exciting <= 1 AND
        emotion_sad >= 0 AND emotion_sad <= 1 AND
        emotion_angry >= 0 AND emotion_angry <= 1 AND
        emotion_surprising >= 0 AND emotion_surprising <= 1 AND
        emotion_intensity >= 0 AND emotion_intensity <= 1
    ),

    CONSTRAINT check_purpose_scores CHECK (
        purpose_entertainment >= 0 AND purpose_entertainment <= 1 AND
        purpose_educational >= 0 AND purpose_educational <= 1 AND
        purpose_promotional >= 0 AND purpose_promotional <= 1 AND
        purpose_inspirational >= 0 AND purpose_inspirational <= 1 AND
        purpose_news >= 0 AND purpose_news <= 1 AND
        purpose_tutorial >= 0 AND purpose_tutorial <= 1 AND
        purpose_lifestyle >= 0 AND purpose_lifestyle <= 1
    ),

    CONSTRAINT check_engagement_predictions CHECK (
        viral_potential >= 0 AND viral_potential <= 1 AND
        watch_time_predictor >= 0 AND watch_time_predictor <= 1 AND
        shareability_score >= 0 AND shareability_score <= 1 AND
        comment_worthiness >= 0 AND comment_worthiness <= 1 AND
        like_probability >= 0 AND like_probability <= 1 AND
        save_probability >= 0 AND save_probability <= 1
    )
);

-- Indexes for content_classifications
CREATE INDEX IF NOT EXISTS idx_cc_content_id ON content_classifications(content_id);
CREATE INDEX IF NOT EXISTS idx_cc_primary_category ON content_classifications(primary_category);
CREATE INDEX IF NOT EXISTS idx_cc_dominant_emotion ON content_classifications(dominant_emotion);
CREATE INDEX IF NOT EXISTS idx_cc_dominant_purpose ON content_classifications(dominant_purpose);
CREATE INDEX IF NOT EXISTS idx_cc_viral_potential ON content_classifications(viral_potential DESC);
CREATE INDEX IF NOT EXISTS idx_cc_shareability_score ON content_classifications(shareability_score DESC);

-- ================================================
-- 2. CONTENT DEMOGRAPHICS TABLE
-- ================================================
-- Stores age, gender, interest, geographic, and context targeting data
CREATE TABLE IF NOT EXISTS content_demographics (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES content_analysis(id) ON DELETE CASCADE,

    -- Age targeting dimensions (4 groups)
    appeal_gen_z REAL DEFAULT 0.0,
    appeal_millennial REAL DEFAULT 0.0,
    appeal_gen_x REAL DEFAULT 0.0,
    appeal_boomer REAL DEFAULT 0.0,
    primary_age_group VARCHAR(50),

    -- Gender appeal dimensions (4 metrics)
    appeal_male REAL DEFAULT 0.5,
    appeal_female REAL DEFAULT 0.5,
    appeal_non_binary REAL DEFAULT 0.0,
    gender_neutrality REAL DEFAULT 0.5,

    -- Interest dimensions (10 categories)
    interest_technology REAL DEFAULT 0.0,
    interest_lifestyle REAL DEFAULT 0.0,
    interest_sports REAL DEFAULT 0.0,
    interest_arts REAL DEFAULT 0.0,
    interest_business REAL DEFAULT 0.0,
    interest_health REAL DEFAULT 0.0,
    interest_food REAL DEFAULT 0.0,
    interest_travel REAL DEFAULT 0.0,
    interest_gaming REAL DEFAULT 0.0,
    interest_fashion REAL DEFAULT 0.0,
    dominant_interest VARCHAR(50),

    -- Socioeconomic targeting (3 segments)
    socioeconomic_budget_conscious REAL DEFAULT 0.5,
    socioeconomic_premium REAL DEFAULT 0.3,
    socioeconomic_luxury REAL DEFAULT 0.2,

    -- Geographic relevance (3 regions)
    geo_malaysia REAL DEFAULT 0.8,
    geo_southeast_asia REAL DEFAULT 0.6,
    geo_global REAL DEFAULT 0.4,

    -- Cultural context (2 dimensions)
    cultural_local REAL DEFAULT 0.7,
    cultural_international REAL DEFAULT 0.3,

    -- Viewing context (4 contexts)
    context_mobile_optimized REAL DEFAULT 0.8,
    context_desktop_suitable REAL DEFAULT 0.6,
    context_commute_friendly REAL DEFAULT 0.7,
    context_social_viewing REAL DEFAULT 0.5,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Ensure one record per content
    CONSTRAINT unique_content_demographics UNIQUE (content_id),

    -- Validate score ranges
    CONSTRAINT check_age_appeal CHECK (
        appeal_gen_z >= 0 AND appeal_gen_z <= 1 AND
        appeal_millennial >= 0 AND appeal_millennial <= 1 AND
        appeal_gen_x >= 0 AND appeal_gen_x <= 1 AND
        appeal_boomer >= 0 AND appeal_boomer <= 1
    ),

    CONSTRAINT check_gender_appeal CHECK (
        appeal_male >= 0 AND appeal_male <= 1 AND
        appeal_female >= 0 AND appeal_female <= 1 AND
        appeal_non_binary >= 0 AND appeal_non_binary <= 1 AND
        gender_neutrality >= 0 AND gender_neutrality <= 1
    ),

    CONSTRAINT check_interest_scores CHECK (
        interest_technology >= 0 AND interest_technology <= 1 AND
        interest_lifestyle >= 0 AND interest_lifestyle <= 1 AND
        interest_sports >= 0 AND interest_sports <= 1 AND
        interest_arts >= 0 AND interest_arts <= 1 AND
        interest_business >= 0 AND interest_business <= 1 AND
        interest_health >= 0 AND interest_health <= 1 AND
        interest_food >= 0 AND interest_food <= 1 AND
        interest_travel >= 0 AND interest_travel <= 1 AND
        interest_gaming >= 0 AND interest_gaming <= 1 AND
        interest_fashion >= 0 AND interest_fashion <= 1
    ),

    CONSTRAINT check_socioeconomic CHECK (
        socioeconomic_budget_conscious >= 0 AND socioeconomic_budget_conscious <= 1 AND
        socioeconomic_premium >= 0 AND socioeconomic_premium <= 1 AND
        socioeconomic_luxury >= 0 AND socioeconomic_luxury <= 1
    ),

    CONSTRAINT check_geographic CHECK (
        geo_malaysia >= 0 AND geo_malaysia <= 1 AND
        geo_southeast_asia >= 0 AND geo_southeast_asia <= 1 AND
        geo_global >= 0 AND geo_global <= 1
    ),

    CONSTRAINT check_cultural CHECK (
        cultural_local >= 0 AND cultural_local <= 1 AND
        cultural_international >= 0 AND cultural_international <= 1
    ),

    CONSTRAINT check_context CHECK (
        context_mobile_optimized >= 0 AND context_mobile_optimized <= 1 AND
        context_desktop_suitable >= 0 AND context_desktop_suitable <= 1 AND
        context_commute_friendly >= 0 AND context_commute_friendly <= 1 AND
        context_social_viewing >= 0 AND context_social_viewing <= 1
    )
);

-- Indexes for content_demographics
CREATE INDEX IF NOT EXISTS idx_cd_content_id ON content_demographics(content_id);
CREATE INDEX IF NOT EXISTS idx_cd_primary_age_group ON content_demographics(primary_age_group);
CREATE INDEX IF NOT EXISTS idx_cd_dominant_interest ON content_demographics(dominant_interest);
CREATE INDEX IF NOT EXISTS idx_cd_appeal_gen_z ON content_demographics(appeal_gen_z DESC);
CREATE INDEX IF NOT EXISTS idx_cd_appeal_millennial ON content_demographics(appeal_millennial DESC);

-- ================================================
-- 3. CONTENT STYLE ANALYSIS TABLE
-- ================================================
-- Stores production quality, formats, audio characteristics, and pacing
CREATE TABLE IF NOT EXISTS content_style_analysis (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES content_analysis(id) ON DELETE CASCADE,

    -- Visual style dimensions (7 metrics)
    production_quality REAL DEFAULT 0.5,
    visual_aesthetics REAL DEFAULT 0.5,
    color_vibrancy VARCHAR(20) DEFAULT 'medium',
    color_palette JSONB,
    scene_complexity REAL DEFAULT 0.5,
    lighting_quality REAL DEFAULT 0.5,
    camera_stability REAL DEFAULT 0.5,

    -- Format dimensions (7 formats)
    format_tutorial REAL DEFAULT 0.0,
    format_showcase REAL DEFAULT 0.0,
    format_story_telling REAL DEFAULT 0.0,
    format_reaction REAL DEFAULT 0.0,
    format_comparison REAL DEFAULT 0.0,
    format_behind_scenes REAL DEFAULT 0.0,
    format_q_and_a REAL DEFAULT 0.0,
    dominant_format VARCHAR(50) DEFAULT 'general',

    -- Audio characteristics (7 metrics)
    audio_quality REAL DEFAULT 0.5,
    has_background_music BOOLEAN DEFAULT FALSE,
    music_genre VARCHAR(50),
    voice_energy_level REAL DEFAULT 0.5,
    audio_clarity REAL DEFAULT 0.5,
    has_narration BOOLEAN DEFAULT FALSE,
    speech_pace REAL DEFAULT 0.5,

    -- Content pacing (3 metrics)
    pacing_fast REAL DEFAULT 0.0,
    pacing_slow REAL DEFAULT 0.0,
    content_density REAL DEFAULT 0.5,

    -- Technical quality (4 metrics)
    optimal_duration_seconds INTEGER,
    resolution_quality VARCHAR(20),
    compression_quality REAL DEFAULT 0.5,
    aspect_ratio VARCHAR(20),

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Ensure one record per content
    CONSTRAINT unique_content_style UNIQUE (content_id),

    -- Validate score ranges
    CONSTRAINT check_visual_scores CHECK (
        production_quality >= 0 AND production_quality <= 1 AND
        visual_aesthetics >= 0 AND visual_aesthetics <= 1 AND
        scene_complexity >= 0 AND scene_complexity <= 1 AND
        lighting_quality >= 0 AND lighting_quality <= 1 AND
        camera_stability >= 0 AND camera_stability <= 1
    ),

    CONSTRAINT check_format_scores CHECK (
        format_tutorial >= 0 AND format_tutorial <= 1 AND
        format_showcase >= 0 AND format_showcase <= 1 AND
        format_story_telling >= 0 AND format_story_telling <= 1 AND
        format_reaction >= 0 AND format_reaction <= 1 AND
        format_comparison >= 0 AND format_comparison <= 1 AND
        format_behind_scenes >= 0 AND format_behind_scenes <= 1 AND
        format_q_and_a >= 0 AND format_q_and_a <= 1
    ),

    CONSTRAINT check_audio_scores CHECK (
        audio_quality >= 0 AND audio_quality <= 1 AND
        voice_energy_level >= 0 AND voice_energy_level <= 1 AND
        audio_clarity >= 0 AND audio_clarity <= 1 AND
        speech_pace >= 0 AND speech_pace <= 1
    ),

    CONSTRAINT check_pacing_scores CHECK (
        pacing_fast >= 0 AND pacing_fast <= 1 AND
        pacing_slow >= 0 AND pacing_slow <= 1 AND
        content_density >= 0 AND content_density <= 1 AND
        compression_quality >= 0 AND compression_quality <= 1
    )
);

-- Indexes for content_style_analysis
CREATE INDEX IF NOT EXISTS idx_csa_content_id ON content_style_analysis(content_id);
CREATE INDEX IF NOT EXISTS idx_csa_dominant_format ON content_style_analysis(dominant_format);
CREATE INDEX IF NOT EXISTS idx_csa_production_quality ON content_style_analysis(production_quality DESC);
CREATE INDEX IF NOT EXISTS idx_csa_visual_aesthetics ON content_style_analysis(visual_aesthetics DESC);

-- ================================================
-- 4. CONTENT TEMPORAL RELEVANCE TABLE
-- ================================================
-- Stores trending indicators, meme potential, and platform suitability
CREATE TABLE IF NOT EXISTS content_temporal_relevance (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES content_analysis(id) ON DELETE CASCADE,

    -- Temporal classification (5 types)
    temporal_trending_now REAL DEFAULT 0.0,
    temporal_seasonal REAL DEFAULT 0.0,
    temporal_evergreen REAL DEFAULT 0.5,
    temporal_news_related REAL DEFAULT 0.0,
    temporal_event_driven REAL DEFAULT 0.0,
    dominant_temporal_type VARCHAR(50) DEFAULT 'evergreen',

    -- Social context & viral potential (5 metrics)
    collaboration_potential REAL DEFAULT 0.0,
    meme_potential REAL DEFAULT 0.0,
    challenge_potential REAL DEFAULT 0.0,
    remix_potential REAL DEFAULT 0.0,
    discussion_potential REAL DEFAULT 0.0,

    -- Trend analysis (2 metrics)
    trend_alignment_score REAL DEFAULT 0.0,
    hashtag_diversity REAL DEFAULT 0.0,

    -- Platform suitability (3 platforms)
    tiktok_suitability REAL DEFAULT 0.7,
    instagram_reels_suitability REAL DEFAULT 0.6,
    youtube_shorts_suitability REAL DEFAULT 0.5,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Ensure one record per content
    CONSTRAINT unique_content_temporal UNIQUE (content_id),

    -- Validate score ranges
    CONSTRAINT check_temporal_scores CHECK (
        temporal_trending_now >= 0 AND temporal_trending_now <= 1 AND
        temporal_seasonal >= 0 AND temporal_seasonal <= 1 AND
        temporal_evergreen >= 0 AND temporal_evergreen <= 1 AND
        temporal_news_related >= 0 AND temporal_news_related <= 1 AND
        temporal_event_driven >= 0 AND temporal_event_driven <= 1 AND
        collaboration_potential >= 0 AND collaboration_potential <= 1 AND
        meme_potential >= 0 AND meme_potential <= 1 AND
        challenge_potential >= 0 AND challenge_potential <= 1 AND
        remix_potential >= 0 AND remix_potential <= 1 AND
        discussion_potential >= 0 AND discussion_potential <= 1 AND
        trend_alignment_score >= 0 AND trend_alignment_score <= 1 AND
        hashtag_diversity >= 0 AND hashtag_diversity <= 1 AND
        tiktok_suitability >= 0 AND tiktok_suitability <= 1 AND
        instagram_reels_suitability >= 0 AND instagram_reels_suitability <= 1 AND
        youtube_shorts_suitability >= 0 AND youtube_shorts_suitability <= 1
    )
);

-- Indexes for content_temporal_relevance
CREATE INDEX IF NOT EXISTS idx_ctr_content_id ON content_temporal_relevance(content_id);
CREATE INDEX IF NOT EXISTS idx_ctr_dominant_temporal_type ON content_temporal_relevance(dominant_temporal_type);
CREATE INDEX IF NOT EXISTS idx_ctr_meme_potential ON content_temporal_relevance(meme_potential DESC);
CREATE INDEX IF NOT EXISTS idx_ctr_tiktok_suitability ON content_temporal_relevance(tiktok_suitability DESC);

-- ================================================
-- 5. CONTENT SIMILARITY FEATURES TABLE
-- ================================================
-- Stores embeddings, fingerprints, clustering, and uniqueness metrics
CREATE TABLE IF NOT EXISTS content_similarity_features (
    id BIGSERIAL PRIMARY KEY,
    content_id BIGINT NOT NULL REFERENCES content_analysis(id) ON DELETE CASCADE,

    -- Embeddings and fingerprints (stored as REAL arrays for PostgreSQL vector operations)
    visual_fingerprint REAL[],
    audio_fingerprint REAL[],
    text_embedding REAL[],
    combined_embedding REAL[],

    -- Clustering information (2 metrics)
    content_cluster_id INTEGER,
    cluster_confidence REAL,

    -- Uniqueness metrics (3 scores)
    uniqueness_score REAL DEFAULT 0.5,
    novelty_factor REAL DEFAULT 0.5,
    oversaturation_risk REAL DEFAULT 0.0,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Ensure one record per content
    CONSTRAINT unique_content_similarity UNIQUE (content_id),

    -- Validate score ranges
    CONSTRAINT check_similarity_scores CHECK (
        uniqueness_score >= 0 AND uniqueness_score <= 1 AND
        novelty_factor >= 0 AND novelty_factor <= 1 AND
        oversaturation_risk >= 0 AND oversaturation_risk <= 1 AND
        (cluster_confidence IS NULL OR (cluster_confidence >= 0 AND cluster_confidence <= 1))
    )
);

-- Indexes for content_similarity_features
CREATE INDEX IF NOT EXISTS idx_csf_content_id ON content_similarity_features(content_id);
CREATE INDEX IF NOT EXISTS idx_csf_content_cluster_id ON content_similarity_features(content_cluster_id);
CREATE INDEX IF NOT EXISTS idx_csf_uniqueness_score ON content_similarity_features(uniqueness_score DESC);

-- ================================================
-- SUMMARY
-- ================================================
-- Total fields added across all tables: 92+
-- This enables comprehensive multidimensional content analysis and recommendations
-- All tables have foreign key constraints to content_analysis for referential integrity
-- Indexes added for common query patterns in recommendation engine
