#!/usr/bin/env python3
"""
Startup validation script for the Mini SDL Platform backend.
This script validates that all components are ready before starting the main application.
"""

import os
import sys
import time
import psycopg2
from typing import Dict, Any

def check_environment_variables() -> Dict[str, Any]:
    """Check that all required environment variables are set."""
    print("Checking environment variables...")
    
    required_vars = [
        'DB_HOST', 'DB_PORT', 'DB_NAME', 'DB_USER', 'DB_PASSWORD',
        'DATABASE_URL'
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        return {
            'status': 'error',
            'message': f'Missing environment variables: {", ".join(missing_vars)}'
        }
    
    return {
        'status': 'ok',
        'message': 'All required environment variables are set',
        'details': {var: os.getenv(var) for var in required_vars if var != 'DB_PASSWORD'}
    }

def check_database_connection() -> Dict[str, Any]:
    """Check database connection."""
    print("Checking database connection...")
    
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST'),
            port=os.getenv('DB_PORT'),
            database=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD')
        )
        
        cursor = conn.cursor()
        cursor.execute('SELECT version();')
        version = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return {
            'status': 'ok',
            'message': 'Database connection successful',
            'details': {'version': version[0] if version else 'unknown'}
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Database connection failed: {str(e)}'
        }

def check_python_imports() -> Dict[str, Any]:
    """Check that all required Python modules can be imported."""
    print("Checking Python imports...")
    
    required_modules = [
        'fastapi', 'uvicorn', 'sqlalchemy', 'alembic', 'psycopg2',
        'pydantic', 'websockets', 'prometheus_client'
    ]
    
    failed_imports = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError as e:
            failed_imports.append(f"{module}: {str(e)}")
    
    if failed_imports:
        return {
            'status': 'error',
            'message': 'Some required modules could not be imported',
            'details': {'failed_imports': failed_imports}
        }
    
    return {
        'status': 'ok',
        'message': 'All required modules imported successfully'
    }

def check_application_imports() -> Dict[str, Any]:
    """Check that application modules can be imported."""
    print("Checking application imports...")
    
    # Add current directory to Python path
    sys.path.insert(0, os.path.dirname(__file__))
    
    try:
        # Test critical application imports
        from data.database import db_manager
        from data.models import Base, Experiment
        from api.main import app
        
        return {
            'status': 'ok',
            'message': 'Application modules imported successfully'
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Application import failed: {str(e)}'
        }

def main():
    """Run all startup validations."""
    print("=" * 60)
    print("Mini SDL Platform - Startup Validation")
    print("=" * 60)
    
    checks = [
        ('Environment Variables', check_environment_variables),
        ('Python Imports', check_python_imports),
        ('Application Imports', check_application_imports),
        ('Database Connection', check_database_connection),
    ]
    
    all_passed = True
    results = []
    
    for check_name, check_func in checks:
        print(f"\n{check_name}:")
        print("-" * len(check_name))
        
        try:
            result = check_func()
            results.append((check_name, result))
            
            if result['status'] == 'ok':
                print(f"✓ {result['message']}")
                if 'details' in result:
                    for key, value in result['details'].items():
                        print(f"  {key}: {value}")
            else:
                print(f"✗ {result['message']}")
                if 'details' in result:
                    for key, value in result['details'].items():
                        print(f"  {key}: {value}")
                all_passed = False
                
        except Exception as e:
            print(f"✗ Check failed with exception: {str(e)}")
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All startup validations passed!")
        print("Backend is ready to start.")
        return 0
    else:
        print("❌ Some validations failed!")
        print("Please fix the issues above before starting the backend.")
        return 1

if __name__ == "__main__":
    sys.exit(main())