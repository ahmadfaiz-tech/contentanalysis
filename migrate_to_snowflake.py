#!/usr/bin/env python3
"""
Database Migration Script - Upgrade to Snowflake IDs

This script migrates the existing database to support Snowflake IDs,
allowing infinite re-analysis of same files.

Usage:
    python migrate_to_snowflake.py [--apply]
    
    Without --apply: Shows migration plan (dry run)
    With --apply: Executes the migration

Author: Content Analysis Team
Date: 2025
"""

import sys
import os
import argparse
import psycopg2
from psycopg2.extras import RealDictCursor
from loguru import logger
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.dirname(__file__))
from src.database.connection import DatabaseConnection

load_dotenv()


class SnowflakeMigration:
    """Handle database migration to Snowflake ID system"""
    
    def __init__(self):
        self.db = DatabaseConnection()
        logger.info("Migration tool initialized")
        
    def check_current_schema(self):
        """Check current database schema status"""
        logger.info("Checking current database schema...")
        
        with self.db.get_cursor() as cursor:
            # Check if file_hash has UNIQUE constraint
            cursor.execute("""
                SELECT constraint_name
                FROM information_schema.table_constraints
                WHERE table_name = 'content_analysis'
                AND constraint_type = 'UNIQUE'
            """)
            constraints = cursor.fetchall()
            
            # Check column data types
            cursor.execute("""
                SELECT column_name, data_type, character_maximum_length
                FROM information_schema.columns
                WHERE table_name = 'content_analysis'
                AND column_name IN ('id', 'analysis_version', 'model_version', 'is_latest')
            """)
            columns = {row['column_name']: row for row in cursor.fetchall()}
            
            # Check existing records
            cursor.execute("SELECT COUNT(*) as count FROM content_analysis")
            record_count = cursor.fetchone()['count']
            
        logger.info(f"Found {len(constraints)} UNIQUE constraints")
        logger.info(f"Found {record_count} existing records")
        
        return {
            'constraints': constraints,
            'columns': columns,
            'record_count': record_count
        }
    
    def generate_migration_sql(self):
        """Generate SQL statements for migration"""
        migration_steps = []
        
        # Step 1: Drop UNIQUE constraint on file_hash
        migration_steps.append({
            'description': 'Remove UNIQUE constraint from file_hash',
            'sql': """
                ALTER TABLE IF EXISTS content_analysis 
                DROP CONSTRAINT IF EXISTS content_analysis_file_hash_key;
            """
        })
        
        # Step 2: Add new columns if they don't exist
        migration_steps.append({
            'description': 'Add analysis_version column',
            'sql': """
                ALTER TABLE content_analysis 
                ADD COLUMN IF NOT EXISTS analysis_version INTEGER DEFAULT 1;
            """
        })
        
        migration_steps.append({
            'description': 'Add model_version column',
            'sql': """
                ALTER TABLE content_analysis 
                ADD COLUMN IF NOT EXISTS model_version VARCHAR(50);
            """
        })
        
        migration_steps.append({
            'description': 'Add is_latest column',
            'sql': """
                ALTER TABLE content_analysis 
                ADD COLUMN IF NOT EXISTS is_latest BOOLEAN DEFAULT TRUE;
            """
        })
        
        # Step 3: Change ID column to BIGINT
        migration_steps.append({
            'description': 'Change ID column to BIGINT for Snowflake IDs',
            'sql': """
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 
                        FROM information_schema.columns 
                        WHERE table_name = 'content_analysis' 
                        AND column_name = 'id' 
                        AND data_type = 'integer'
                    ) THEN
                        ALTER TABLE content_analysis ALTER COLUMN id TYPE BIGINT;
                        RAISE NOTICE 'ID column converted to BIGINT';
                    END IF;
                END $$;
            """
        })
        
        # Step 4: Update recommendation_features foreign key
        migration_steps.append({
            'description': 'Update foreign key references',
            'sql': """
                ALTER TABLE IF EXISTS recommendation_features 
                ALTER COLUMN content_id TYPE BIGINT;
            """
        })
        
        # Step 5: Create new indexes
        migration_steps.append({
            'description': 'Create index on file_hash and version',
            'sql': """
                CREATE INDEX IF NOT EXISTS idx_content_analysis_hash_version 
                ON content_analysis(file_hash, analysis_version DESC);
            """
        })
        
        migration_steps.append({
            'description': 'Create index on is_latest flag',
            'sql': """
                CREATE INDEX IF NOT EXISTS idx_content_analysis_is_latest 
                ON content_analysis(is_latest) WHERE is_latest = TRUE;
            """
        })
        
        # Step 6: Create version tracking function
        migration_steps.append({
            'description': 'Create function to get next analysis version',
            'sql': """
                CREATE OR REPLACE FUNCTION get_next_analysis_version(p_file_hash VARCHAR)
                RETURNS INTEGER AS $$
                DECLARE
                    next_version INTEGER;
                BEGIN
                    SELECT COALESCE(MAX(analysis_version), 0) + 1
                    INTO next_version
                    FROM content_analysis
                    WHERE file_hash = p_file_hash;
                    
                    RETURN next_version;
                END;
                $$ LANGUAGE plpgsql;
            """
        })
        
        # Step 7: Create trigger to mark latest analysis
        migration_steps.append({
            'description': 'Create trigger to automatically mark latest analysis',
            'sql': """
                CREATE OR REPLACE FUNCTION mark_latest_analysis()
                RETURNS TRIGGER AS $$
                BEGIN
                    -- Set all previous analyses of same file to not latest
                    UPDATE content_analysis
                    SET is_latest = FALSE
                    WHERE file_hash = NEW.file_hash
                    AND id != NEW.id;
                    
                    -- Ensure new record is marked as latest
                    NEW.is_latest = TRUE;
                    
                    RETURN NEW;
                END;
                $$ LANGUAGE plpgsql;
                
                DROP TRIGGER IF EXISTS mark_latest_analysis_trigger ON content_analysis;
                
                CREATE TRIGGER mark_latest_analysis_trigger
                    BEFORE INSERT ON content_analysis
                    FOR EACH ROW
                    EXECUTE FUNCTION mark_latest_analysis();
            """
        })
        
        # Step 8: Create helpful views
        migration_steps.append({
            'description': 'Create view for re-analysis statistics',
            'sql': """
                CREATE OR REPLACE VIEW reanalysis_stats AS
                SELECT 
                    file_hash,
                    MIN(file_name) as file_name,
                    COUNT(*) as analysis_count,
                    MAX(analysis_version) as latest_version,
                    MIN(analysis_date) as first_analyzed,
                    MAX(analysis_date) as last_analyzed,
                    AVG(processing_time) as avg_processing_time
                FROM content_analysis
                GROUP BY file_hash
                HAVING COUNT(*) > 1
                ORDER BY analysis_count DESC;
            """
        })
        
        migration_steps.append({
            'description': 'Create view for latest analyses only',
            'sql': """
                CREATE OR REPLACE VIEW latest_content_analysis AS
                SELECT *
                FROM content_analysis
                WHERE is_latest = TRUE;
            """
        })
        
        return migration_steps
    
    def apply_migration(self, dry_run=True):
        """Apply migration to database"""
        migration_steps = self.generate_migration_sql()
        
        logger.info("="*60)
        logger.info(f"Migration Plan - {'DRY RUN' if dry_run else 'APPLYING'}")
        logger.info("="*60)
        
        for i, step in enumerate(migration_steps, 1):
            logger.info(f"\nStep {i}: {step['description']}")
            
            if not dry_run:
                try:
                    with self.db.get_cursor() as cursor:
                        cursor.execute(step['sql'])
                        affected = cursor.rowcount
                        logger.success(f"  ✅ Executed successfully (affected rows: {affected})")
                except Exception as e:
                    logger.error(f"  ❌ Failed: {e}")
                    if "already exists" not in str(e):
                        raise
        
        if dry_run:
            logger.warning("\n⚠️ This was a DRY RUN. Use --apply to execute migration")
        else:
            logger.success("\n✅ Migration completed successfully!")
            logger.info("🎉 Database now supports infinite re-analysis with Snowflake IDs!")
    
    def verify_migration(self):
        """Verify migration was successful"""
        logger.info("\nVerifying migration...")
        
        with self.db.get_cursor() as cursor:
            # Check if constraints are removed
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.table_constraints
                WHERE table_name = 'content_analysis'
                AND constraint_name = 'content_analysis_file_hash_key'
            """)
            constraint_exists = cursor.fetchone()['count'] > 0
            
            # Check new columns exist
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.columns
                WHERE table_name = 'content_analysis'
                AND column_name IN ('analysis_version', 'model_version', 'is_latest')
            """)
            new_columns_count = cursor.fetchone()['count']
            
            # Check ID column type
            cursor.execute("""
                SELECT data_type
                FROM information_schema.columns
                WHERE table_name = 'content_analysis'
                AND column_name = 'id'
            """)
            id_type = cursor.fetchone()['data_type']
        
        success = not constraint_exists and new_columns_count == 3 and id_type == 'bigint'
        
        if success:
            logger.success("✅ Migration verified successfully!")
            logger.info("  • UNIQUE constraint removed: YES")
            logger.info("  • New columns added: YES")
            logger.info("  • ID column is BIGINT: YES")
            logger.info("\n🚀 Ready for infinite re-analysis!")
        else:
            logger.error("❌ Migration verification failed!")
            logger.info(f"  • UNIQUE constraint exists: {constraint_exists}")
            logger.info(f"  • New columns count: {new_columns_count}/3")
            logger.info(f"  • ID column type: {id_type}")
        
        return success


def main():
    """Main migration function"""
    parser = argparse.ArgumentParser(
        description="Migrate database to support Snowflake IDs for infinite re-analysis"
    )
    parser.add_argument(
        "--apply", 
        action="store_true",
        help="Apply migration (without this flag, only shows plan)"
    )
    parser.add_argument(
        "--verify", 
        action="store_true",
        help="Verify migration status"
    )
    
    args = parser.parse_args()
    
    try:
        migration = SnowflakeMigration()
        
        if args.verify:
            migration.verify_migration()
        else:
            # Check current schema
            current_schema = migration.check_current_schema()
            logger.info(f"\nCurrent database has {current_schema['record_count']} records")
            
            # Apply migration
            migration.apply_migration(dry_run=not args.apply)
            
            # Verify if applied
            if args.apply:
                migration.verify_migration()
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()