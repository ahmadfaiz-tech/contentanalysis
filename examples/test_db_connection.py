#!/usr/bin/env python3
"""
Simple test script to verify database connection and check content_analysis table
"""

import psycopg2
import json

# Database connection parameters - adjust as needed
DB_CONFIG = {
    'host': 'localhost',
    'database': 'content_analysis_db',  # Match actual database name from pgAdmin
    'user': 'postgres',         
    'password': 'postgres',     
    'port': 5432
}

def test_connection():
    """Test database connection"""
    try:
        # Try to connect
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("✅ Database connection successful!")
        
        # Check if content_analysis table exists
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_name = 'content_analysis'
        """)
        
        if cursor.fetchone():
            print("✅ content_analysis table found")
            
            # Count records
            cursor.execute("SELECT COUNT(*) FROM content_analysis")
            count = cursor.fetchone()[0]
            print(f"📊 Total records: {count}")
            
            # Show recent records
            cursor.execute("""
                SELECT content_id, file_name, file_type, primary_category, analysis_date 
                FROM content_analysis 
                ORDER BY analysis_date DESC 
                LIMIT 5
            """)
            
            records = cursor.fetchall()
            print(f"\n📋 Recent 5 records:")
            for i, record in enumerate(records, 1):
                print(f"  {i}. {record[0]} - {record[1]} ({record[2]}) - {record[3]} - {record[4]}")
            
            # Show NASI vs development content
            cursor.execute("""
                SELECT 
                    COUNT(*) FILTER (WHERE r2_url LIKE '%pub-89ed9c97ccab414e92ff866638eb9830%') as nasi_count,
                    COUNT(*) FILTER (WHERE file_path LIKE '%/tmp/%' OR file_name LIKE '%test%') as dev_count,
                    COUNT(*) as total_count
                FROM content_analysis
            """)
            
            result = cursor.fetchone()
            print(f"\n📊 Content source distribution:")
            print(f"   🏢 NASI project: {result[0]} records")
            print(f"   🧪 Development: {result[1]} records") 
            print(f"   📦 Total: {result[2]} records")
            
        else:
            print("❌ content_analysis table not found")
            
            # Show available tables
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            
            tables = cursor.fetchall()
            print(f"📋 Available tables:")
            for table in tables:
                print(f"   - {table[0]}")
        
        conn.close()
        return True
        
    except psycopg2.OperationalError as e:
        if "database" in str(e) and "does not exist" in str(e):
            print(f"❌ Database '{DB_CONFIG['database']}' does not exist")
            print(f"💡 Try common database names: nasi, postgres, nasiproject")
        elif "password authentication failed" in str(e):
            print(f"❌ Authentication failed")
            print(f"💡 Check username/password: {DB_CONFIG['user']}")
        elif "could not connect to server" in str(e):
            print(f"❌ Could not connect to PostgreSQL server")
            print(f"💡 Check if PostgreSQL is running on {DB_CONFIG['host']}:{DB_CONFIG['port']}")
        else:
            print(f"❌ Connection error: {e}")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Testing database connection...")
    print(f"Database: {DB_CONFIG['database']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print("-" * 50)
    
    if test_connection():
        print(f"\n✅ Database test completed successfully")
        print(f"💡 You can now run: python database_content_analysis.py")
    else:
        print(f"\n❌ Database test failed")
        print(f"💡 Please check database configuration in DB_CONFIG")