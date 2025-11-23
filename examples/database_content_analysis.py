#!/usr/bin/env python3
"""
Database Content Analysis Script
Analyzes all content analysis results from database to identify data quality issues
Focus on content from NASI project (not development testing)
"""

import sys
import os
import json
import psycopg2
from datetime import datetime
from collections import defaultdict, Counter
from typing import Dict, List, Any, Optional
import pandas as pd
import msvcrt  # For Windows key detection
import textwrap  # For text wrapping

# Fix Windows console encoding for emoji support + DISABLE OUTPUT BUFFERING
if sys.platform == 'win32':
    import io
    # line_buffering=True forces flush after every line
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'database': 'content_analysis_db',  # Match actual database name from pgAdmin
    'user': 'postgres',                 # Adjust as needed
    'password': 'postgres',             # Adjust as needed
    'port': 5432
}

class DatabaseContentAnalyzer:
    def __init__(self):
        self.connection = None
        self.cursor = None
        self.nasi_content = []
        self.dev_content = []
        self.integration_content = []
        self.analysis_results = {}
        
    def connect_to_database(self):
        """Connect to PostgreSQL database"""
        try:
            self.connection = psycopg2.connect(**DB_CONFIG)
            self.cursor = self.connection.cursor()
            print("✅ Connected to database successfully")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            return False
    
    def fetch_all_content_analysis(self):
        """Fetch all content analysis records from database with multidimensional data"""
        try:
            # Query to get ALL records, not just recent ones - need to include older NASI content
            # Include potential R2 URL fields that might exist in content_analysis table
            query = """
            SELECT 
                ca.id, ca.file_name, ca.file_type, ca.file_path, ca.file_hash,
                ca.analysis_date as analysis_date, ca.labels, ca.confidence_scores, ca.metadata,
                ca.*,  -- Get all fields from content_analysis including potential r2_url field
                cc.primary_category, cc.secondary_category, cc.dominant_emotion, cc.viral_potential,
                cc.purpose_entertainment, cc.purpose_educational, cc.emotion_happy, cc.emotion_funny,
                cd.appeal_gen_z, cd.appeal_millennial, cd.primary_age_group, cd.dominant_interest,
                ctr.temporal_trending_now, ctr.temporal_evergreen, ctr.meme_potential,
                csa.production_quality, csa.visual_aesthetics, csa.dominant_format
            FROM content_analysis ca
            LEFT JOIN content_classifications cc ON ca.id = cc.content_id
            LEFT JOIN content_demographics cd ON ca.id = cd.content_id
            LEFT JOIN content_temporal_relevance ctr ON ca.id = ctr.content_id
            LEFT JOIN content_style_analysis csa ON ca.id = csa.content_id
            ORDER BY ca.id DESC
            """
            
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            
            # Get column names
            columns = [desc[0] for desc in self.cursor.description]
            
            print(f"✅ Fetched {len(results)} content analysis records")
            
            # Convert to list of dictionaries
            content_records = []
            for row in results:
                record = dict(zip(columns, row))
                content_records.append(record)
            
            return content_records
            
        except Exception as e:
            print(f"❌ Failed to fetch content analysis: {e}")
            return []
    
    def classify_content_source(self, records):
        """Classify content as Real NASI content vs Integration Tests vs Development testing"""
        # Reset classification lists
        self.nasi_content = []
        self.dev_content = []
        self.integration_content = []
        
        nasi_patterns = [
            'https://pub-89ed9c97ccab414e92ff866638eb9830.r2.dev',  # NASI R2 bucket with https
            'pub-89ed9c97ccab414e92ff866638eb9830.r2.dev',         # NASI R2 bucket fallback
        ]
        
        integration_patterns = [
            '/tmp/integration_',                             # Integration test files  
            'video_v2025',                                   # Generated integration test names
            'integration_v202509',                           # Integration test pattern
        ]
        
        dev_patterns = [
            'C:\\Users\\Admin\\AppData\\Local\\Temp\\',      # Local development temp files
            'test_upload',                                   # Development test files
            'localhost',                                     # Development localhost
            'example',                                       # Development examples
        ]
        
        # Process all records for classification (removed debug logging)
        print(f"🔍 Analyzing {len(records)} content records...")
        
        for i, record in enumerate(records):
            # Check metadata for R2 URL since it might be stored there
            metadata = record.get('metadata', {})
            if isinstance(metadata, str):
                try:
                    metadata = json.loads(metadata)
                except:
                    metadata = {}
            
            # Ensure metadata is never None
            metadata = metadata or {}
            
            # Check all possible R2 URL field names 
            r2_url = (record.get('r2_url', '') or 
                     record.get('url', '') or 
                     record.get('file_url', '') or
                     metadata.get('r2_url', '') or 
                     metadata.get('url', '') or '')
            file_path = record.get('file_path', '') or ''
            file_name = record.get('file_name', '') or ''
            
            # Check for NASI R2 patterns
            has_r2_url = any(pattern in r2_url for pattern in nasi_patterns)
            
            # Check for integration test patterns
            is_integration = any(pattern in (file_path + file_name) for pattern in integration_patterns)
            
            # Check for development patterns 
            is_dev = any(pattern in (file_path + file_name) for pattern in dev_patterns)
            
            # 3-way classification logic
            if has_r2_url and is_integration:
                # Integration tests uploaded to R2 
                record['source'] = 'integration'
                self.integration_content.append(record)
            elif has_r2_url and not is_integration and not is_dev:
                # Real NASI content with R2 URL, not integration/dev
                record['source'] = 'nasi'
                self.nasi_content.append(record)
            else:
                # Development/local testing
                record['source'] = 'development'
                self.dev_content.append(record)
        
        print(f"📊 Content classification:")
        print(f"   🏢 Real NASI content: {len(self.nasi_content)} records")
        print(f"   🔧 Integration tests: {len(self.integration_content)} records") 
        print(f"   🧪 Development content: {len(self.dev_content)} records")
    
    def analyze_field_completeness(self, content_list, source_name):
        """Analyze which fields are missing or empty"""
        if not content_list:
            return {}
        
        total_records = len(content_list)
        field_stats = defaultdict(lambda: {'total': 0, 'null': 0, 'empty': 0, 'filled': 0})
        
        # Important fields to analyze (updated for multidimensional schema)
        key_fields = [
            'primary_category', 'secondary_category', 'dominant_emotion', 'viral_potential',
            'purpose_entertainment', 'purpose_educational', 'emotion_happy', 'emotion_funny',
            'appeal_gen_z', 'appeal_millennial', 'primary_age_group', 'dominant_interest',
            'temporal_trending_now', 'temporal_evergreen', 'meme_potential',
            'production_quality', 'visual_aesthetics', 'dominant_format'
        ]
        
        for record in content_list:
            for field in key_fields:
                value = record.get(field)
                field_stats[field]['total'] += 1
                
                if value is None:
                    field_stats[field]['null'] += 1
                elif isinstance(value, str) and not value.strip():
                    field_stats[field]['empty'] += 1
                elif isinstance(value, (list, dict)) and len(value) == 0:
                    field_stats[field]['empty'] += 1
                else:
                    field_stats[field]['filled'] += 1
        
        print(f"\n📋 Field Completeness Analysis - {source_name}")
        print("=" * 60)
        
        for field, stats in field_stats.items():
            fill_rate = (stats['filled'] / stats['total']) * 100
            print(f"{field:20} | Fill Rate: {fill_rate:5.1f}% | Filled: {stats['filled']:3} | Null: {stats['null']:3} | Empty: {stats['empty']:3}")
        
        return field_stats
    
    def analyze_categories(self, content_list, source_name):
        """Analyze category distribution and accuracy"""
        if not content_list:
            return
        
        categories = []
        primary_categories = []
        
        for record in content_list:
            # Primary categories (now from content_classifications table)
            if record.get('primary_category'):
                primary_categories.append(record['primary_category'])
            
            # Categories from labels (JSON field in content_analysis)
            labels = record.get('labels')
            if isinstance(labels, str):
                try:
                    labels_parsed = json.loads(labels)
                    if isinstance(labels_parsed, dict):
                        # Extract category names from labels dict
                        categories.extend([k for k, v in labels_parsed.items() if v > 0.5])
                except:
                    pass
            elif isinstance(labels, dict):
                categories.extend([k for k, v in labels.items() if v > 0.5])
        
        print(f"\n🏷️  Category Analysis - {source_name}")
        print("=" * 60)
        
        # Primary category distribution
        if primary_categories:
            primary_counter = Counter(primary_categories)
            print("Primary Categories:")
            for category, count in primary_counter.most_common():
                percentage = (count / len(primary_categories)) * 100
                print(f"  {category:15} : {count:3} ({percentage:4.1f}%)")
        
        # All categories distribution
        if categories:
            all_counter = Counter(categories)
            print("\nAll Categories:")
            for category, count in all_counter.most_common():
                percentage = (count / len(categories)) * 100
                print(f"  {category:15} : {count:3} ({percentage:4.1f}%)")
    
    def analyze_engagement_metrics(self, content_list, source_name):
        """Analyze engagement scores and viral potential"""
        if not content_list:
            return
        
        viral_scores = []
        engagement_scores = []
        
        for record in content_list:
            # Viral potential from content_classifications table
            if record.get('viral_potential') is not None:
                viral_scores.append(float(record['viral_potential']))
            
            # For engagement scores, we can use purpose scores as proxy
            purpose_entertainment = record.get('purpose_entertainment', 0) or 0
            purpose_educational = record.get('purpose_educational', 0) or 0
            if purpose_entertainment > 0 or purpose_educational > 0:
                # Calculate combined engagement score from purpose scores
                engagement_score = (float(purpose_entertainment) + float(purpose_educational)) / 2
                engagement_scores.append(engagement_score)
        
        print(f"\n📊 Engagement Metrics Analysis - {source_name}")
        print("=" * 60)
        
        if viral_scores:
            print("Viral Potential:")
            print(f"  Count: {len(viral_scores)}")
            print(f"  Mean:  {sum(viral_scores)/len(viral_scores):.3f}")
            print(f"  Min:   {min(viral_scores):.3f}")
            print(f"  Max:   {max(viral_scores):.3f}")
            
            # Distribution
            high_viral = sum(1 for score in viral_scores if score >= 0.8)
            medium_viral = sum(1 for score in viral_scores if 0.5 <= score < 0.8)
            low_viral = sum(1 for score in viral_scores if score < 0.5)
            
            print(f"  High (≥0.8):   {high_viral} ({high_viral/len(viral_scores)*100:.1f}%)")
            print(f"  Medium (0.5-0.8): {medium_viral} ({medium_viral/len(viral_scores)*100:.1f}%)")
            print(f"  Low (<0.5):    {low_viral} ({low_viral/len(viral_scores)*100:.1f}%)")
        
        if engagement_scores:
            print("\nEngagement Score:")
            print(f"  Count: {len(engagement_scores)}")
            print(f"  Mean:  {sum(engagement_scores)/len(engagement_scores):.3f}")
            print(f"  Min:   {min(engagement_scores):.3f}")
            print(f"  Max:   {max(engagement_scores):.3f}")
    
    def analyze_content_quality(self, content_list, source_name):
        """Analyze overall content analysis quality"""
        if not content_list:
            return
        
        print(f"\n🔍 Content Quality Analysis - {source_name}")
        print("=" * 60)
        
        # File type distribution
        file_types = Counter(record.get('file_type', 'unknown') for record in content_list)
        print("File Types:")
        for file_type, count in file_types.items():
            percentage = (count / len(content_list)) * 100
            print(f"  {file_type:10} : {count:3} ({percentage:4.1f}%)")
        
        # Analysis completeness
        complete_analysis = 0
        partial_analysis = 0
        minimal_analysis = 0
        
        for record in content_list:
            filled_fields = 0
            key_fields = ['primary_category', 'viral_potential', 'dominant_emotion', 'production_quality']
            
            for field in key_fields:
                value = record.get(field)
                if value is not None and value != '':
                    filled_fields += 1
            
            if filled_fields >= 3:
                complete_analysis += 1
            elif filled_fields >= 2:
                partial_analysis += 1
            else:
                minimal_analysis += 1
        
        print(f"\nAnalysis Quality:")
        print(f"  Complete (3+ fields): {complete_analysis} ({complete_analysis/len(content_list)*100:.1f}%)")
        print(f"  Partial (2+ fields):  {partial_analysis} ({partial_analysis/len(content_list)*100:.1f}%)")
        print(f"  Minimal (<2 fields):  {minimal_analysis} ({minimal_analysis/len(content_list)*100:.1f}%)")
    
    def find_problematic_records(self, content_list, source_name):
        """Find records with specific issues"""
        if not content_list:
            return
        
        print(f"\n⚠️  Problematic Records - {source_name}")
        print("=" * 60)
        
        issues = {
            'missing_primary_category': [],
            'low_engagement_high_viral': [],
            'entertainment_misclassification': [],
            'empty_analysis_result': [],
        }
        
        for record in content_list:
            # Missing primary category
            if not record.get('primary_category'):
                issues['missing_primary_category'].append(record)
            
            # Suspicious engagement vs viral scores
            viral = record.get('viral_potential')
            engagement = record.get('engagement_score')
            if viral and engagement and viral > 0.8 and engagement < 0.3:
                issues['low_engagement_high_viral'].append(record)
            
            # Check for entertainment misclassification (like our dog image)
            primary_cat = record.get('primary_category', '').lower()
            if primary_cat == 'entertainment':
                # Check if it might be misclassified
                analysis_result = record.get('analysis_result') or {}
                if isinstance(analysis_result, str):
                    try:
                        analysis_result = json.loads(analysis_result)
                    except:
                        analysis_result = {}
                
                # Look for animal/pet keywords in analysis
                text_content = str(record.get('text_content') or '')
                if any(word in text_content.lower() for word in ['dog', 'cat', 'pet', 'animal', 'anjing', 'kucing']):
                    issues['entertainment_misclassification'].append(record)
            
            # Empty analysis result
            if not record.get('analysis_result'):
                issues['empty_analysis_result'].append(record)
        
        for issue_type, problematic_records in issues.items():
            if problematic_records:
                print(f"\n{issue_type.replace('_', ' ').title()}: {len(problematic_records)} records")
                for i, record in enumerate(problematic_records[:3]):  # Show first 3
                    print(f"  {i+1}. {record.get('content_id')} - {record.get('file_name', 'unknown')}")
                if len(problematic_records) > 3:
                    print(f"  ... and {len(problematic_records) - 3} more")
    
    def generate_summary_report(self):
        """Generate overall summary report"""
        print(f"\n" + "="*80)
        print("🎯 SUMMARY REPORT")
        print("="*80)
        
        total_records = len(self.nasi_content) + len(self.integration_content) + len(self.dev_content)
        print(f"📊 Total Records Analyzed: {total_records}")
        print(f"   🏢 Real NASI Project: {len(self.nasi_content)}")
        print(f"   🔧 Integration Tests: {len(self.integration_content)}")
        print(f"   🧪 Development: {len(self.dev_content)}")
        
        if self.nasi_content:
            print(f"\n🔍 NASI Project Analysis Focus:")
            
            # Check key metrics from multidimensional analysis
            filled_primary = sum(1 for r in self.nasi_content if r.get('primary_category'))
            filled_viral = sum(1 for r in self.nasi_content if r.get('viral_potential') is not None)
            filled_emotion = sum(1 for r in self.nasi_content if r.get('dominant_emotion'))
            filled_demographics = sum(1 for r in self.nasi_content if r.get('primary_age_group'))
            
            total = len(self.nasi_content)
            print(f"   Primary Category: {filled_primary}/{total} ({filled_primary/total*100:.1f}%)")
            print(f"   Viral Potential:  {filled_viral}/{total} ({filled_viral/total*100:.1f}%)")
            print(f"   Dominant Emotion: {filled_emotion}/{total} ({filled_emotion/total*100:.1f}%)")
            print(f"   Demographics:     {filled_demographics}/{total} ({filled_demographics/total*100:.1f}%)")
        
        print(f"\n💡 Recommendations:")
        print(f"   1. Fix entertainment misclassifications for pet/animal content")
        print(f"   2. Ensure multi-dimensional classifier populates all fields")
        print(f"   3. Improve category accuracy with better semantic analysis")
        print(f"   4. Add missing emotional profiles and detailed classifications")
    
    def interactive_content_selector(self, content_type='nasi'):
        """Interactive selector dengan arrow key navigation untuk pilih content yang nak inspect"""
        content_list = self.nasi_content if content_type == 'nasi' else self.integration_content
        content_label = "Real NASI Project" if content_type == 'nasi' else "Integration Test"
        
        if not content_list:
            print(f"❌ No {content_label.lower()} content available")
            return None
        
        print(f"\n📋 {content_label} Content List:")
        print("=" * 80)
        
        return self.arrow_key_selector(content_list, content_label)
    
    def arrow_key_selector(self, content_list, content_label):
        """Arrow key navigation untuk content selection"""
        selected_index = 0
        first_iteration = True

        # Flush stdin buffer at the start to ensure clean state
        if os.name == 'nt':
            import time
            print("🔧 Initializing input system...", flush=True)
            time.sleep(0.2)  # Increased delay for output to complete
            flushed_count = 0
            while msvcrt.kbhit():
                msvcrt.getch()
                flushed_count += 1
            if flushed_count > 0:
                print(f"🔧 Flushed {flushed_count} buffered key(s)", flush=True)

        while True:
            # Don't clear screen - less disruptive and user can see scroll history
            # os.system('cls' if os.name == 'nt' else 'clear')

            # Only print header on first iteration (avoid duplicate)
            if first_iteration:
                first_iteration = False
            else:
                # Visual separator for updates
                print("\n" + "─" * 80)

            # Show content list dengan highlighting
            for i, record in enumerate(content_list):
                r2_url = (record.get('r2_url', '') or
                         record.get('url', '') or
                         record.get('file_url', '') or '')
                file_name = record.get('file_name', 'unknown')
                record_id = record.get('id', 'unknown')
                analysis_date = record.get('analysis_date', 'unknown')
                file_type = record.get('file_type', 'unknown')

                # Highlight selected item
                prefix = "► " if i == selected_index else "  "
                highlight = "🔍" if i == selected_index else " "

                print(f"{prefix}{highlight} {i+1:2}. ID: {record_id} | {file_name} ({file_type})", flush=True)
                if i == selected_index:
                    print(f"      📅 {analysis_date}", flush=True)
                    print(f"      🔗 {r2_url[:70]}...", flush=True)
                print(flush=True)
            
            # Instructions
            print("=" * 80, flush=True)
            print("🎮 Navigation Controls:", flush=True)
            print("  ↑/↓ Arrow Keys  Navigate up/down", flush=True)
            print("  Enter          Select current item for analysis", flush=True)
            print("  'a' Key        Select ALL items", flush=True)
            print("  'q' Key        Quit without analyzing", flush=True)
            print(f"\n📍 Current Selection: {selected_index + 1}/{len(content_list)}", flush=True)
            print("=" * 80, flush=True)
            print("⏳ WAITING FOR YOUR INPUT - Press a key to navigate...", flush=True)
            print("=" * 80, flush=True)
            sys.stdout.flush()  # Force flush all pending output

            # Get key input
            key = self.get_key_input()
            
            if key == 'up' and selected_index > 0:
                selected_index -= 1
            elif key == 'down' and selected_index < len(content_list) - 1:
                selected_index += 1
            elif key == 'enter':
                return [content_list[selected_index]]
            elif key == 'a':
                return content_list
            elif key == 'q':
                return None
    
    def get_key_input(self):
        """Detect arrow key input untuk navigation"""
        if os.name == 'nt':  # Windows
            # CRITICAL FIX: Flush stdin buffer to remove any buffered input from VSCode task execution
            # This prevents automatic Enter key detection from buffered newlines
            while msvcrt.kbhit():  # While keyboard buffer has data
                msvcrt.getch()     # Read and discard it

            while True:
                print("  🎮 Waiting for keypress...", flush=True)
                key = msvcrt.getch()
                print(f"  ✓ Key detected: {repr(key)}", flush=True)

                if key == b'\xe0':  # Arrow key prefix on Windows
                    key = msvcrt.getch()
                    if key == b'H':  # Up arrow
                        return 'up'
                    elif key == b'P':  # Down arrow
                        return 'down'
                elif key == b'\r':  # Enter
                    return 'enter'
                elif key.lower() == b'a':
                    return 'a'
                elif key.lower() == b'q':
                    return 'q'
                else:
                    # Invalid key pressed - ignore and wait for valid input
                    print(f"  ⚠️  Invalid key. Please use: ↑↓ arrows, Enter, 'a', or 'q'", flush=True)
                    continue
        else:  # Linux/Mac - fallback to regular input
            try:
                choice = input("\nUse arrow keys (up/down), Enter to select, 'a' for all, 'q' to quit: ").strip().lower()
                if choice in ['up', 'u']:
                    return 'up'
                elif choice in ['down', 'd']:
                    return 'down'
                elif choice in ['enter', '']:
                    return 'enter'
                elif choice == 'a':
                    return 'a'
                elif choice == 'q':
                    return 'q'
                return 'invalid'
            except KeyboardInterrupt:
                return 'q'
    
    def comprehensive_v3_analysis(self, selected_content):
        """Comprehensive analysis untuk V3 multidimensional data"""
        print(f"\n🔬 COMPREHENSIVE V3 ANALYSIS")
        print("=" * 80)
        print(f"Analyzing {len(selected_content)} selected content record(s)...")
        
        for i, record in enumerate(selected_content, 1):
            content_id = record.get('id')
            file_name = record.get('file_name', 'unknown')
            
            print(f"\n📄 CONTENT #{i}: {file_name} (ID: {content_id})")
            print("=" * 60)
            
            # Fetch comprehensive data untuk content ini
            comprehensive_data = self.fetch_comprehensive_content_data(content_id)
            
            if comprehensive_data:
                self.display_v3_analysis_results(comprehensive_data)
                self.assess_data_quality(comprehensive_data)
            else:
                print("❌ No comprehensive analysis data found for this content")
        
    def fetch_comprehensive_content_data(self, content_id):
        """Fetch data dari semua V3 tables untuk specific content"""
        try:
            query = """
            SELECT 
                -- Core content_analysis data
                ca.id, ca.file_name, ca.file_type, ca.analysis_date, ca.labels, ca.metadata, ca.analysis_result,
                
                -- content_classifications data  
                cc.primary_category, cc.primary_confidence, cc.secondary_category,
                cc.emotion_happy, cc.emotion_funny, cc.emotion_inspiring, cc.emotion_relaxing, cc.emotion_exciting, cc.emotion_sad, cc.emotion_angry, cc.emotion_surprising, cc.dominant_emotion,
                cc.purpose_entertainment, cc.purpose_educational, cc.purpose_promotional, cc.purpose_inspirational, cc.purpose_news, cc.purpose_tutorial, cc.purpose_lifestyle, cc.dominant_purpose,
                cc.viral_potential, cc.watch_time_predictor, cc.shareability_score, cc.comment_worthiness, cc.like_probability, cc.save_probability,
                
                -- content_style_analysis data
                csa.production_quality, csa.visual_aesthetics, csa.color_vibrancy, csa.color_palette, csa.scene_complexity, csa.lighting_quality, csa.camera_stability, csa.dominant_format,
                csa.audio_quality, csa.has_background_music, csa.voice_energy_level, csa.pacing_fast, csa.pacing_slow, csa.content_density,
                
                -- content_demographics data
                cd.appeal_gen_z, cd.appeal_millennial, cd.primary_age_group,
                cd.interest_technology, cd.interest_lifestyle, cd.interest_sports, cd.interest_arts, cd.interest_business, cd.interest_health, cd.interest_food, cd.interest_travel, cd.interest_gaming, cd.interest_fashion, cd.dominant_interest,
                cd.socioeconomic_budget_conscious, cd.socioeconomic_premium, cd.socioeconomic_luxury,
                cd.geo_malaysia, cd.geo_southeast_asia, cd.geo_global,
                cd.cultural_local, cd.cultural_international,
                cd.context_mobile_optimized, cd.context_desktop_suitable, cd.context_commute_friendly, cd.context_social_viewing,
                
                -- content_temporal_relevance data
                ctr.temporal_trending_now, ctr.temporal_evergreen, ctr.meme_potential,
                ctr.tiktok_suitability, ctr.instagram_reels_suitability,
                
                -- content_similarity_features data
                csf.visual_fingerprint, csf.audio_fingerprint, csf.uniqueness_score,
                
                -- *** NEW: engagement metrics data (TikTok-style) ***
                em.view_count, em.like_count, em.comment_count, em.share_count, em.save_count,
                em.unique_viewers, em.repeat_viewers, em.avg_watch_time, em.total_watch_time, 
                em.completion_rate, em.bounce_rate, em.engagement_rate, em.like_rate, em.comment_rate, em.share_rate,
                em.hours_since_upload, em.is_trending, em.trend_score, em.viral_velocity,
                em.performance_percentile, em.category_rank, em.content_stage, em.days_since_peak, em.peak_engagement_rate,
                em.mobile_engagement_rate, em.desktop_engagement_rate, em.social_sharing_rate,
                em.spam_score, em.authentic_engagement_rate, em.last_engagement_update
                
            FROM content_analysis ca
            LEFT JOIN content_classifications cc ON ca.id = cc.content_id  
            LEFT JOIN content_style_analysis csa ON ca.id = csa.content_id
            LEFT JOIN content_demographics cd ON ca.id = cd.content_id
            LEFT JOIN content_temporal_relevance ctr ON ca.id = ctr.content_id
            LEFT JOIN content_similarity_features csf ON ca.id = csf.content_id
            LEFT JOIN content_engagement_metrics em ON ca.id = em.content_id
            WHERE ca.id = %s
            """
            
            self.cursor.execute(query, (content_id,))
            result = self.cursor.fetchone()
            
            if result:
                # Convert to dict
                columns = [desc[0] for desc in self.cursor.description]
                return dict(zip(columns, result))
            else:
                return None
                
        except Exception as e:
            print(f"❌ Error fetching comprehensive data: {e}")
            return None
    
    def display_v3_analysis_results(self, data):
        """Display comprehensive V3 analysis results"""
        print(f"\n📊 ANALYSIS RESULTS:")
        
        # Core Content Info
        print(f"\n🎯 Core Content:")
        print(f"   File: {data.get('file_name', 'N/A')}")
        print(f"   Type: {data.get('file_type', 'N/A')}")
        print(f"   Date: {data.get('analysis_date', 'N/A')}")
        
        # Classifications
        print(f"\n🏷️  Classifications:")
        print(f"   Primary: {data.get('primary_category', 'NULL')} (confidence: {data.get('primary_confidence', 'NULL')})")
        print(f"   Secondary: {data.get('secondary_category', 'NULL')}")
        print(f"   Dominant Emotion: {data.get('dominant_emotion', 'NULL')}")
        print(f"   Dominant Purpose: {data.get('dominant_purpose', 'NULL')}")
        
        # Complete Emotional Profile
        print(f"\n😄 Emotional Profile:")
        emotions = ['emotion_happy', 'emotion_funny', 'emotion_inspiring', 'emotion_relaxing', 'emotion_exciting', 'emotion_sad', 'emotion_angry', 'emotion_surprising']
        for emotion in emotions:
            value = data.get(emotion, 'NULL')
            print(f"   {emotion.replace('emotion_', '').title()}: {value}")
        
        # Enhanced Engagement Predictions  
        print(f"\n📈 Engagement Predictions:")
        print(f"   Viral Potential: {data.get('viral_potential', 'NULL')}")
        print(f"   Watch Time Predictor: {data.get('watch_time_predictor', 'NULL')}")
        print(f"   Shareability Score: {data.get('shareability_score', 'NULL')}")
        print(f"   Like Probability: {data.get('like_probability', 'NULL')}")
        print(f"   Comment Worthiness: {data.get('comment_worthiness', 'NULL')}")
        print(f"   Save Probability: {data.get('save_probability', 'NULL')}")
        
        # Enhanced Style Analysis
        print(f"\n🎨 Style Analysis:")
        print(f"   Production Quality: {data.get('production_quality', 'NULL')}")
        print(f"   Visual Aesthetics: {data.get('visual_aesthetics', 'NULL')}")
        print(f"   Color Vibrancy: {data.get('color_vibrancy', 'NULL')}")
        print(f"   Color Palette: {data.get('color_palette', 'NULL')}")
        print(f"   Scene Complexity: {data.get('scene_complexity', 'NULL')}")
        print(f"   Lighting Quality: {data.get('lighting_quality', 'NULL')}")
        print(f"   Camera Stability: {data.get('camera_stability', 'NULL')}")
        print(f"   Dominant Format: {data.get('dominant_format', 'NULL')}")
        print(f"   Audio Quality: {data.get('audio_quality', 'NULL')}")
        
        # Enhanced Demographics
        print(f"\n👥 Demographics:")
        print(f"   Primary Age Group: {data.get('primary_age_group', 'NULL')}")
        print(f"   Gen Z Appeal: {data.get('appeal_gen_z', 'NULL')}")
        print(f"   Millennial Appeal: {data.get('appeal_millennial', 'NULL')}")
        print(f"   Dominant Interest: {data.get('dominant_interest', 'NULL')}")
        
        # Complete Interest Categories
        print(f"\n🎯 Interest Categories:")
        interests = ['interest_technology', 'interest_lifestyle', 'interest_sports', 'interest_arts', 'interest_business', 'interest_health', 'interest_food', 'interest_travel', 'interest_gaming', 'interest_fashion']
        for interest in interests:
            value = data.get(interest, 'NULL')
            print(f"   {interest.replace('interest_', '').title()}: {value}")
        
        # Socioeconomic Targeting
        print(f"\n💰 Socioeconomic Targeting:")
        print(f"   Budget Conscious: {data.get('socioeconomic_budget_conscious', 'NULL')}")
        print(f"   Premium Segment: {data.get('socioeconomic_premium', 'NULL')}")
        print(f"   Luxury Segment: {data.get('socioeconomic_luxury', 'NULL')}")
        
        # Geographic Targeting
        print(f"\n🌏 Geographic Targeting:")
        print(f"   Malaysia Appeal: {data.get('geo_malaysia', 'NULL')}")
        print(f"   Southeast Asia Appeal: {data.get('geo_southeast_asia', 'NULL')}")
        print(f"   Global Appeal: {data.get('geo_global', 'NULL')}")
        
        # Cultural Context
        print(f"\n🏛️ Cultural Context:")
        print(f"   Local Cultural Appeal: {data.get('cultural_local', 'NULL')}")
        print(f"   International Appeal: {data.get('cultural_international', 'NULL')}")
        
        # Platform Optimization
        print(f"\n📱 Platform Optimization:")
        print(f"   Mobile Optimized: {data.get('context_mobile_optimized', 'NULL')}")
        print(f"   Desktop Suitable: {data.get('context_desktop_suitable', 'NULL')}")
        print(f"   Commute Friendly: {data.get('context_commute_friendly', 'NULL')}")
        print(f"   Social Viewing: {data.get('context_social_viewing', 'NULL')}")
        
        # Content Pacing
        print(f"\n⏱️ Content Pacing:")
        print(f"   Fast Paced: {data.get('pacing_fast', 'NULL')}")
        print(f"   Slow Paced: {data.get('pacing_slow', 'NULL')}")
        print(f"   Content Density: {data.get('content_density', 'NULL')}")
        
        # Complete Purpose Analysis (before temporal analysis)
        print(f"\n🎯 Complete Purpose Analysis:")
        purposes = ['purpose_entertainment', 'purpose_educational', 'purpose_promotional', 'purpose_inspirational', 'purpose_news', 'purpose_tutorial', 'purpose_lifestyle']
        for purpose in purposes:
            value = data.get(purpose, 'NULL')
            print(f"   {purpose.replace('purpose_', '').title()}: {value}")
        
        # Temporal Relevance
        print(f"\n⏰ Temporal Analysis:")
        print(f"   Trending Now: {data.get('temporal_trending_now', 'NULL')}")
        print(f"   Evergreen: {data.get('temporal_evergreen', 'NULL')}")
        print(f"   Meme Potential: {data.get('meme_potential', 'NULL')}")
        print(f"   TikTok Suitability: {data.get('tiktok_suitability', 'NULL')}")
        
        # *** NEW SECTIONS: TikTok-Style Engagement Metrics ***
        
        # 📊 Real-Time Engagement Metrics
        print(f"\n📊 REAL-TIME ENGAGEMENT METRICS:")
        view_count = data.get('view_count', 0) or 0
        like_count = data.get('like_count', 0) or 0
        comment_count = data.get('comment_count', 0) or 0
        share_count = data.get('share_count', 0) or 0
        save_count = data.get('save_count', 0) or 0
        
        print(f"   👀 Views: {view_count:,}")
        print(f"   👍 Likes: {like_count:,}")
        print(f"   💬 Comments: {comment_count:,}")
        print(f"   🔄 Shares: {share_count:,}")
        print(f"   💾 Saves: {save_count:,}")
        print(f"   👥 Unique Viewers: {data.get('unique_viewers', 'NULL'):,}" if data.get('unique_viewers') else "   👥 Unique Viewers: NULL")
        print(f"   🔁 Repeat Viewers: {data.get('repeat_viewers', 'NULL'):,}" if data.get('repeat_viewers') else "   🔁 Repeat Viewers: NULL")
        
        # 🎯 Engagement Rates & Performance
        print(f"\n🎯 ENGAGEMENT RATES & PERFORMANCE:")
        engagement_rate = data.get('engagement_rate', 'NULL')
        like_rate = data.get('like_rate', 'NULL')
        comment_rate = data.get('comment_rate', 'NULL')
        share_rate = data.get('share_rate', 'NULL')
        
        if engagement_rate != 'NULL' and engagement_rate is not None:
            print(f"   📈 Overall Engagement Rate: {engagement_rate:.3f} ({engagement_rate*100:.1f}%)")
        else:
            print(f"   📈 Overall Engagement Rate: NULL")
            
        if like_rate != 'NULL' and like_rate is not None:
            print(f"   👍 Like Rate: {like_rate:.3f} ({like_rate*100:.1f}%)")
        else:
            print(f"   👍 Like Rate: NULL")
            
        if comment_rate != 'NULL' and comment_rate is not None:
            print(f"   💬 Comment Rate: {comment_rate:.3f} ({comment_rate*100:.1f}%)")
        else:
            print(f"   💬 Comment Rate: NULL")
            
        if share_rate != 'NULL' and share_rate is not None:
            print(f"   🔄 Share Rate: {share_rate:.3f} ({share_rate*100:.1f}%)")
        else:
            print(f"   🔄 Share Rate: NULL")
        
        # ⚡ Watch Time & Retention
        print(f"\n⚡ WATCH TIME & RETENTION:")
        avg_watch_time = data.get('avg_watch_time', 'NULL')
        completion_rate = data.get('completion_rate', 'NULL')
        bounce_rate = data.get('bounce_rate', 'NULL')
        
        if avg_watch_time != 'NULL' and avg_watch_time is not None and avg_watch_time > 0:
            minutes = avg_watch_time // 60
            seconds = avg_watch_time % 60
            print(f"   ⏱️ Average Watch Time: {minutes:02d}:{seconds:02d} ({avg_watch_time}s)")
        else:
            print(f"   ⏱️ Average Watch Time: NULL")
            
        if completion_rate != 'NULL' and completion_rate is not None:
            print(f"   ✅ Completion Rate: {completion_rate:.3f} ({completion_rate*100:.1f}%)")
        else:
            print(f"   ✅ Completion Rate: NULL")
            
        if bounce_rate != 'NULL' and bounce_rate is not None:
            print(f"   ⚠️ Bounce Rate: {bounce_rate:.3f} ({bounce_rate*100:.1f}%)")
        else:
            print(f"   ⚠️ Bounce Rate: NULL")
        
        total_watch_time = data.get('total_watch_time', 'NULL')
        if total_watch_time != 'NULL' and total_watch_time is not None and total_watch_time > 0:
            hours = total_watch_time // 3600
            minutes = (total_watch_time % 3600) // 60
            print(f"   🕐 Total Watch Time: {hours:,}h {minutes:02d}m")
        else:
            print(f"   🕐 Total Watch Time: NULL")
        
        # 🔥 Trending & Viral Metrics
        print(f"\n🔥 TRENDING & VIRAL METRICS:")
        is_trending = data.get('is_trending', False)
        trend_score = data.get('trend_score', 'NULL')
        viral_velocity = data.get('viral_velocity', 'NULL')
        content_stage = data.get('content_stage', 'NULL')
        
        trending_status = "🔥 YES" if is_trending else "❌ NO"
        print(f"   🚀 Currently Trending: {trending_status}")
        
        if trend_score != 'NULL' and trend_score is not None:
            print(f"   📊 Trend Score: {trend_score:.3f} ({trend_score*100:.1f}/100)")
        else:
            print(f"   📊 Trend Score: NULL")
            
        if viral_velocity != 'NULL' and viral_velocity is not None:
            print(f"   ⚡ Viral Velocity: {viral_velocity:.3f}")
        else:
            print(f"   ⚡ Viral Velocity: NULL")
            
        print(f"   🔄 Content Stage: {content_stage.title() if content_stage != 'NULL' and content_stage else 'NULL'}")
        
        # 🏆 Performance Rankings
        print(f"\n🏆 PERFORMANCE RANKINGS:")
        performance_percentile = data.get('performance_percentile', 'NULL')
        category_rank = data.get('category_rank', 'NULL')
        
        if performance_percentile != 'NULL' and performance_percentile is not None:
            if performance_percentile >= 90:
                rank_emoji = "🥇"
            elif performance_percentile >= 75:
                rank_emoji = "🥈" 
            elif performance_percentile >= 50:
                rank_emoji = "🥉"
            else:
                rank_emoji = "📊"
            print(f"   {rank_emoji} Performance Percentile: {performance_percentile:.1f}th percentile")
        else:
            print(f"   📊 Performance Percentile: NULL")
            
        if category_rank != 'NULL' and category_rank is not None and category_rank > 0:
            print(f"   🏅 Category Rank: #{category_rank}")
        else:
            print(f"   🏅 Category Rank: NULL")
        
        # 📱 Platform-Specific Engagement
        print(f"\n📱 PLATFORM-SPECIFIC ENGAGEMENT:")
        mobile_engagement = data.get('mobile_engagement_rate', 'NULL')
        desktop_engagement = data.get('desktop_engagement_rate', 'NULL')
        social_sharing = data.get('social_sharing_rate', 'NULL')
        
        if mobile_engagement != 'NULL' and mobile_engagement is not None:
            print(f"   📱 Mobile Engagement: {mobile_engagement:.3f} ({mobile_engagement*100:.1f}%)")
        else:
            print(f"   📱 Mobile Engagement: NULL")
            
        if desktop_engagement != 'NULL' and desktop_engagement is not None:
            print(f"   💻 Desktop Engagement: {desktop_engagement:.3f} ({desktop_engagement*100:.1f}%)")
        else:
            print(f"   💻 Desktop Engagement: NULL")
            
        if social_sharing != 'NULL' and social_sharing is not None:
            print(f"   🌐 Social Sharing Rate: {social_sharing:.3f} ({social_sharing*100:.1f}%)")
        else:
            print(f"   🌐 Social Sharing Rate: NULL")
        
        # 🛡️ Content Quality & Authenticity
        print(f"\n🛡️ CONTENT QUALITY & AUTHENTICITY:")
        spam_score = data.get('spam_score', 'NULL')
        authentic_engagement = data.get('authentic_engagement_rate', 'NULL')
        last_update = data.get('last_engagement_update', 'NULL')
        hours_since_upload = data.get('hours_since_upload', 'NULL')
        
        if spam_score != 'NULL' and spam_score is not None:
            quality_emoji = "✅" if spam_score < 0.2 else "⚠️" if spam_score < 0.5 else "🚨"
            print(f"   {quality_emoji} Spam Score: {spam_score:.3f} ({spam_score*100:.1f}%)")
        else:
            print(f"   🛡️ Spam Score: NULL")
            
        if authentic_engagement != 'NULL' and authentic_engagement is not None:
            print(f"   ✅ Authentic Engagement: {authentic_engagement:.3f} ({authentic_engagement*100:.1f}%)")
        else:
            print(f"   ✅ Authentic Engagement: NULL")
        
        if hours_since_upload != 'NULL' and hours_since_upload is not None:
            if hours_since_upload < 24:
                time_status = f"{hours_since_upload}h (Fresh)"
            elif hours_since_upload < 168:  # 1 week
                days = hours_since_upload // 24
                time_status = f"{days}d {hours_since_upload % 24}h"
            else:
                days = hours_since_upload // 24
                time_status = f"{days}d (Mature)"
            print(f"   🕒 Content Age: {time_status}")
        else:
            print(f"   🕒 Content Age: NULL")
            
        if last_update != 'NULL' and last_update is not None:
            print(f"   🔄 Last Metrics Update: {last_update}")
        else:
            print(f"   🔄 Last Metrics Update: NULL")
        
        # Extract Ollama Vision Response, AI Summary, Labels, dan Category dari analysis_result JSON
        vision_response = None
        ai_summary = None
        analysis_labels = None
        analysis_category = None
        
        analysis_result = data.get('analysis_result')
        if analysis_result:
            try:
                if isinstance(analysis_result, str):
                    import json
                    analysis_data = json.loads(analysis_result)
                else:
                    analysis_data = analysis_result
                    
                vision_response = analysis_data.get('raw_vision_response')
                ai_summary = analysis_data.get('malay_summary')
                analysis_labels = analysis_data.get('labels', {})
                analysis_category = analysis_data.get('category')
            except:
                pass  # Ignore JSON parsing errors
        
        # Analysis Labels
        print(f"\n🏷️  Analysis Labels:")
        if analysis_labels and isinstance(analysis_labels, dict):
            for label, confidence in analysis_labels.items():
                print(f"   {label}: {confidence}")
        else:
            print(f"   NULL")
        
        # Category Comparison
        print(f"\n📊 Category Comparison:")
        db_category = data.get('primary_category', 'NULL')
        print(f"   Database Category: {db_category}")
        print(f"   Analysis Category: {analysis_category if analysis_category else 'NULL'}")
        if db_category != analysis_category and analysis_category:
            print(f"   Status: ✅ Category override applied (outdoor→animals detection)")
        
        # Ollama Vision Response (FULL CONTENT)
        print(f"\n🤖 Ollama Vision Analysis:")
        if vision_response:
            # Split by paragraphs for better formatting
            paragraphs = vision_response.split('\n\n') if '\n\n' in vision_response else [vision_response]
            for paragraph in paragraphs:
                if paragraph.strip():
                    # Wrap text at 70 characters width
                    wrapped_lines = textwrap.fill(paragraph.strip(), width=70, 
                                                 initial_indent='   ', 
                                                 subsequent_indent='   ')
                    print(wrapped_lines)
                    if paragraph != paragraphs[-1]:  # Add spacing between paragraphs
                        print()
        else:
            print(f"   NULL")
        
        # AI Malay Summary (FULL CONTENT)
        print(f"\n🧠 AI Malay Summary:")
        if ai_summary:
            # Split by sections untuk better formatting
            sections = ai_summary.split('\n\n')
            for section in sections:
                if section.strip():
                    # Handle section headers
                    if section.strip().upper() == section.strip() and len(section.strip()) < 50:
                        print(f"\n   📋 {section.strip()}")
                    elif section.startswith(('1.', '2.', '3.', '4.', '5.')):
                        print(f"\n   {section}")
                    else:
                        # Regular content with word wrapping
                        wrapped_lines = textwrap.fill(section, width=70)
                        for line in wrapped_lines.split('\n'):
                            print(f"   {line}")
        else:
            print(f"   NULL")

        # Similarity Features
        print(f"\n🔍 Similarity Features:")
        print(f"   Uniqueness Score: {data.get('uniqueness_score', 'NULL')}")
        visual_fp = data.get('visual_fingerprint')
        audio_fp = data.get('audio_fingerprint')
        print(f"   Visual Fingerprint: {'Present' if visual_fp else 'NULL'}")
        print(f"   Audio Fingerprint: {'Present' if audio_fp else 'NULL'}")
    
    def assess_data_quality(self, data):
        """Assess data quality untuk comprehensive analysis"""
        print(f"\n🔍 DATA QUALITY ASSESSMENT:")
        print("=" * 40)
        
        # Define field groups - comprehensive (including TikTok-style engagement metrics)
        field_groups = {
            'Core Classifications': ['primary_category', 'dominant_emotion', 'dominant_purpose'],
            'Complete Emotions': ['emotion_happy', 'emotion_funny', 'emotion_inspiring', 'emotion_relaxing', 'emotion_exciting', 'emotion_sad', 'emotion_angry', 'emotion_surprising'],
            'Complete Purposes': ['purpose_entertainment', 'purpose_educational', 'purpose_promotional', 'purpose_inspirational', 'purpose_news', 'purpose_tutorial', 'purpose_lifestyle'],
            'Predicted Engagement': ['viral_potential', 'watch_time_predictor', 'shareability_score', 'comment_worthiness', 'like_probability', 'save_probability'],
            'Real-Time Engagement': ['view_count', 'like_count', 'comment_count', 'share_count', 'save_count', 'unique_viewers', 'repeat_viewers'],
            'Engagement Rates': ['engagement_rate', 'like_rate', 'comment_rate', 'share_rate', 'completion_rate', 'bounce_rate'],
            'Watch Metrics': ['avg_watch_time', 'total_watch_time'],
            'Trending & Viral': ['is_trending', 'trend_score', 'viral_velocity', 'content_stage', 'performance_percentile', 'category_rank'],
            'Platform Engagement': ['mobile_engagement_rate', 'desktop_engagement_rate', 'social_sharing_rate'],
            'Content Quality': ['spam_score', 'authentic_engagement_rate'],
            'Style Analysis': ['production_quality', 'visual_aesthetics', 'dominant_format', 'color_vibrancy', 'scene_complexity', 'lighting_quality', 'camera_stability'],
            'Content Pacing': ['pacing_fast', 'pacing_slow', 'content_density'],
            'Demographics': ['primary_age_group', 'appeal_gen_z', 'appeal_millennial'],
            'Interest Categories': ['interest_technology', 'interest_lifestyle', 'interest_sports', 'interest_arts', 'interest_business', 'interest_health', 'interest_food', 'interest_travel', 'interest_gaming', 'interest_fashion'],
            'Socioeconomic': ['socioeconomic_budget_conscious', 'socioeconomic_premium', 'socioeconomic_luxury'],
            'Geographic': ['geo_malaysia', 'geo_southeast_asia', 'geo_global'],
            'Cultural Context': ['cultural_local', 'cultural_international'],
            'Platform Optimization': ['context_mobile_optimized', 'context_desktop_suitable', 'context_commute_friendly', 'context_social_viewing'],
            'Temporal Analysis': ['temporal_trending_now', 'temporal_evergreen', 'meme_potential', 'tiktok_suitability'],
            'Similarity Features': ['uniqueness_score', 'visual_fingerprint', 'audio_fingerprint']
        }
        
        total_fields = 0
        filled_fields = 0
        missing_fields = []
        
        for group_name, fields in field_groups.items():
            group_filled = 0
            group_total = len(fields)
            group_missing = []
            
            for field in fields:
                total_fields += 1
                value = data.get(field)
                
                if value is not None and value != '' and value != []:
                    filled_fields += 1
                    group_filled += 1
                else:
                    missing_fields.append(field)
                    group_missing.append(field)
            
            fill_rate = (group_filled / group_total) * 100
            status = "✅" if fill_rate >= 80 else "⚠️" if fill_rate >= 50 else "❌"
            print(f"{status} {group_name}: {group_filled}/{group_total} ({fill_rate:.1f}%)")
            
            if group_missing:
                print(f"   Missing: {', '.join(group_missing)}")
        
        # Overall assessment
        overall_fill_rate = (filled_fields / total_fields) * 100
        print(f"\n📊 OVERALL DATA QUALITY:")
        print(f"   Completeness: {filled_fields}/{total_fields} ({overall_fill_rate:.1f}%)")
        
        if overall_fill_rate >= 80:
            print("   Status: ✅ EXCELLENT - Analysis data is comprehensive")
        elif overall_fill_rate >= 60:
            print("   Status: ⚠️ GOOD - Minor gaps in analysis data")
        elif overall_fill_rate >= 40:
            print("   Status: ⚠️ FAIR - Significant gaps in analysis data")
        else:
            print("   Status: ❌ POOR - Major gaps in analysis data")
        
        if missing_fields:
            print(f"\n💡 RECOMMENDATIONS:")
            print("   • Check analyzer components for missing fields")
            print("   • Verify multidimensional classifier is running properly")
            print("   • Consider re-processing content with updated analyzer")
    
    def run_analysis(self):
        """Run complete analysis"""
        print("🔍 Starting Database Content Analysis")
        print("="*50)
        
        # Connect to database
        if not self.connect_to_database():
            return False
        
        # Fetch all records
        all_records = self.fetch_all_content_analysis()
        if not all_records:
            print("❌ No records found")
            return False
        
        # Classify content source
        self.classify_content_source(all_records)
        
        # Interactive content selection based on what's available
        if self.nasi_content:
            print(f"\n🏢 Found {len(self.nasi_content)} Real NASI project content records")
            selected_content = self.interactive_content_selector()
            
            if selected_content:
                self.comprehensive_v3_analysis(selected_content)
            else:
                print("❌ No content selected for analysis")
        elif self.integration_content:
            print(f"\n🔧 Found {len(self.integration_content)} Integration test records")
            print("💡 No real NASI content found - only integration tests")
            print("📖 Integration tests have R2 URLs but are test data, not user uploads")
            
            # Direct flow to integration test inspection
            selected_content = self.interactive_content_selector(content_type='integration')
            if selected_content:
                self.comprehensive_v3_analysis(selected_content)
        else:
            print("❌ No NASI project content or integration tests found")
            print("💡 Only local development/test content detected")
            print("📖 Real user content needs to be uploaded through NASI frontend")
        
        # Generate summary
        self.generate_summary_report()
        
        # Close connection
        if self.connection:
            self.connection.close()
            print(f"\n✅ Analysis completed successfully")
        
        return True

def main():
    """Main function"""
    analyzer = DatabaseContentAnalyzer()
    
    try:
        analyzer.run_analysis()
    except KeyboardInterrupt:
        print(f"\n⚠️ Analysis interrupted by user")
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()