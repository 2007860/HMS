"""Database migration script to add is_blacklisted column to users table"""
import sqlite3
import os

# Path to database
DB_PATH = 'instance/hospital.db'

def migrate_database():
    """Add is_blacklisted column to users table"""
    if not os.path.exists(DB_PATH):
        print("Database file not found. It will be created when app runs.")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Check if column already exists
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'is_blacklisted' not in columns:
            print("Adding is_blacklisted column to users table...")
            cursor.execute("ALTER TABLE users ADD COLUMN is_blacklisted BOOLEAN DEFAULT 0")
            conn.commit()
            print("[SUCCESS] Migration completed successfully!")
        else:
            print("Column is_blacklisted already exists.")
    
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
    
    finally:
        conn.close()

if __name__ == '__main__':
    migrate_database()
