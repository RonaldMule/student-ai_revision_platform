#!/usr/bin/env python3
"""
Simple database connection test
"""

import psycopg2
import os

def test_database_connection():
    """Test basic database connectivity with different configurations"""
    
    # Try different connection configurations
    configs = [
        {
            'host': 'localhost',
            'port': 5432,
            'dbname': 'smart_learn_uganda',
            'user': 'postgres',
            'password': 'mysecretpassword'
        },
        {
            'host': 'localhost',
            'port': 5432,
            'dbname': 'postgres',  # Default database
            'user': 'postgres',
            'password': 'mysecretpassword'
        },
        {
            'host': '127.0.0.1',
            'port': 5432,
            'dbname': 'postgres',
            'user': 'postgres',
            'password': 'postgres'  # Common default password
        }
    ]
    
    for i, config in enumerate(configs, 1):
        try:
            print(f"Testing configuration {i}: {config['host']}:{config['port']} -> {config['dbname']}")
            conn = psycopg2.connect(**config)
            print(f"✅ SUCCESS: Connected to PostgreSQL!")
            
            # Test basic query
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                version = cur.fetchone()[0]
                print(f"PostgreSQL version: {version}")
                
                # List databases
                cur.execute("SELECT datname FROM pg_database WHERE datistemplate = false;")
                databases = cur.fetchall()
                print(f"Available databases: {[db[0] for db in databases]}")
            
            conn.close()
            print(f"Using configuration: {config}")
            return config
            
        except Exception as e:
            print(f"❌ Configuration {i} failed: {e}")
            continue
    
    print("❌ All database connection attempts failed!")
    return None

if __name__ == "__main__":
    successful_config = test_database_connection()
    if successful_config:
        print("\n🎉 Database connection successful!")
        print("You can now run the mastery tracking migration.")
    else:
        print("\n💡 Troubleshooting tips:")
        print("1. Verify PostgreSQL is running: `pg_isready -h localhost -p 5432`")
        print("2. Check if the database 'smart_learn_uganda' exists")
        print("3. Verify username/password credentials")
        print("4. Check PostgreSQL configuration (pg_hba.conf)")
