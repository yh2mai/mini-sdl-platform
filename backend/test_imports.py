#!/usr/bin/env python3
"""
Test script to verify all imports work correctly.
"""

import sys
import os

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

def test_imports():
    """Test all critical imports."""
    print("Testing imports...")
    
    try:
        print("✓ Testing basic imports...")
        import fastapi
        import uvicorn
        import sqlalchemy
        import alembic
        import psycopg2
        print("✓ Basic dependencies imported successfully")
        
        print("✓ Testing application imports...")
        from data.database import db_manager, get_db
        from data.models import Experiment, ExperimentResult, ExperimentStatus
        print("✓ Database modules imported successfully")
        
        from api.websocket_manager import connection_manager
        print("✓ WebSocket manager imported successfully")
        
        from workflows.airflow_client import trigger_experiment_workflow
        print("✓ Airflow client imported successfully")
        
        from monitoring.metrics import get_metrics
        from monitoring.logging_config import setup_logging, get_logger
        from monitoring.health import health_checker
        from monitoring.performance import performance_monitor
        print("✓ Monitoring modules imported successfully")
        
        print("✓ Testing main application...")
        from api.main import app
        print("✓ Main application imported successfully")
        
        print("\n🎉 All imports successful!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_database_connection():
    """Test database connection."""
    print("\nTesting database connection...")
    
    try:
        from data.database import db_manager
        
        # Test database connection
        if db_manager.health_check():
            print("✓ Database connection successful")
            return True
        else:
            print("❌ Database connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Mini SDL Platform - Import Test")
    print("=" * 50)
    
    # Test imports
    imports_ok = test_imports()
    
    # Test database connection (only if imports work)
    db_ok = True
    if imports_ok:
        db_ok = test_database_connection()
    
    print("\n" + "=" * 50)
    if imports_ok and db_ok:
        print("✅ All tests passed! Backend should start successfully.")
        sys.exit(0)
    else:
        print("❌ Some tests failed. Check the errors above.")
        sys.exit(1)