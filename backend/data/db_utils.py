"""
Database utility functions for the Mini SDL Platform.
"""

import os
import logging
from typing import Optional
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from alembic.config import Config
from alembic import command

from .database import db_manager, engine
from .models import Base

logger = logging.getLogger(__name__)

def create_database_if_not_exists(database_url: Optional[str] = None) -> bool:
    """
    Create the database if it doesn't exist.
    
    Args:
        database_url: Database URL. If None, uses environment variable.
        
    Returns:
        True if database was created or already exists, False on error.
    """
    if not database_url:
        database_url = os.getenv(
            "DATABASE_URL", 
            "postgresql://sdl_user:sdl_password@localhost:5432/mini_sdl_platform"
        )
    
    try:
        # Parse the database URL to get connection info
        from urllib.parse import urlparse
        parsed = urlparse(database_url)
        
        # Connect to postgres database to create our target database
        postgres_url = f"postgresql://{parsed.username}:{parsed.password}@{parsed.hostname}:{parsed.port}/postgres"
        postgres_engine = create_engine(postgres_url)
        
        database_name = parsed.path.lstrip('/')
        
        with postgres_engine.connect() as conn:
            # Check if database exists
            result = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": database_name}
            )
            
            if not result.fetchone():
                # Database doesn't exist, create it
                conn.execute(text("COMMIT"))  # End any transaction
                conn.execute(text(f"CREATE DATABASE {database_name}"))
                logger.info(f"Created database: {database_name}")
            else:
                logger.info(f"Database already exists: {database_name}")
        
        postgres_engine.dispose()
        return True
        
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        return False

def run_migrations(database_url: Optional[str] = None) -> bool:
    """
    Run Alembic migrations to create/update database schema.
    
    Args:
        database_url: Database URL. If None, uses environment variable.
        
    Returns:
        True if migrations ran successfully, False on error.
    """
    try:
        # Set up Alembic configuration
        alembic_cfg = Config()
        alembic_cfg.set_main_option("script_location", "alembic")
        
        if database_url:
            alembic_cfg.set_main_option("sqlalchemy.url", database_url)
        else:
            database_url = os.getenv(
                "DATABASE_URL", 
                "postgresql://sdl_user:sdl_password@localhost:5432/mini_sdl_platform"
            )
            alembic_cfg.set_main_option("sqlalchemy.url", database_url)
        
        # Run migrations
        command.upgrade(alembic_cfg, "head")
        logger.info("Database migrations completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error running migrations: {e}")
        return False

def initialize_database(database_url: Optional[str] = None) -> bool:
    """
    Initialize the database by creating it and running migrations.
    
    Args:
        database_url: Database URL. If None, uses environment variable.
        
    Returns:
        True if initialization was successful, False on error.
    """
    logger.info("Initializing database...")
    
    # Create database if it doesn't exist
    if not create_database_if_not_exists(database_url):
        return False
    
    # Run migrations
    if not run_migrations(database_url):
        return False
    
    logger.info("Database initialization completed successfully")
    return True

def reset_database(database_url: Optional[str] = None) -> bool:
    """
    Reset the database by dropping all tables and recreating them.
    WARNING: This will delete all data!
    
    Args:
        database_url: Database URL. If None, uses environment variable.
        
    Returns:
        True if reset was successful, False on error.
    """
    try:
        logger.warning("Resetting database - all data will be lost!")
        
        # Drop all tables
        db_manager.drop_all_tables()
        
        # Run migrations to recreate tables
        if not run_migrations(database_url):
            return False
        
        logger.info("Database reset completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        return False

def check_database_health() -> dict:
    """
    Check the health of the database connection and schema.
    
    Returns:
        Dictionary with health check results.
    """
    health_status = {
        "connection": False,
        "tables_exist": False,
        "can_query": False,
        "error": None
    }
    
    try:
        # Check connection
        health_status["connection"] = db_manager.health_check()
        
        if health_status["connection"]:
            # Check if tables exist
            with engine.connect() as conn:
                result = conn.execute(
                    text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
                )
                tables = [row[0] for row in result.fetchall()]
                
                expected_tables = ['experiments', 'experiment_results', 'optimization_suggestions', 
                                 'workflow_runs', 'audit_log']
                health_status["tables_exist"] = all(table in tables for table in expected_tables)
                
                # Try a simple query
                if health_status["tables_exist"]:
                    conn.execute(text("SELECT COUNT(*) FROM experiments"))
                    health_status["can_query"] = True
        
    except Exception as e:
        health_status["error"] = str(e)
        logger.error(f"Database health check failed: {e}")
    
    return health_status

def get_database_info() -> dict:
    """
    Get information about the database schema and data.
    
    Returns:
        Dictionary with database information.
    """
    info = {
        "tables": {},
        "total_experiments": 0,
        "total_results": 0,
        "total_suggestions": 0
    }
    
    try:
        with engine.connect() as conn:
            # Get table information
            result = conn.execute(
                text("""
                SELECT table_name, 
                       (SELECT COUNT(*) FROM information_schema.columns 
                        WHERE table_name = t.table_name AND table_schema = 'public') as column_count
                FROM information_schema.tables t 
                WHERE table_schema = 'public'
                """)
            )
            
            for row in result.fetchall():
                info["tables"][row[0]] = {"columns": row[1]}
            
            # Get data counts
            if "experiments" in info["tables"]:
                result = conn.execute(text("SELECT COUNT(*) FROM experiments"))
                info["total_experiments"] = result.scalar()
            
            if "experiment_results" in info["tables"]:
                result = conn.execute(text("SELECT COUNT(*) FROM experiment_results"))
                info["total_results"] = result.scalar()
            
            if "optimization_suggestions" in info["tables"]:
                result = conn.execute(text("SELECT COUNT(*) FROM optimization_suggestions"))
                info["total_suggestions"] = result.scalar()
        
    except Exception as e:
        logger.error(f"Error getting database info: {e}")
        info["error"] = str(e)
    
    return info

if __name__ == "__main__":
    # Command line interface for database operations
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python db_utils.py <command>")
        print("Commands: init, reset, health, info")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "init":
        success = initialize_database()
        print("Database initialization:", "SUCCESS" if success else "FAILED")
    elif command == "reset":
        success = reset_database()
        print("Database reset:", "SUCCESS" if success else "FAILED")
    elif command == "health":
        health = check_database_health()
        print("Database health check:")
        for key, value in health.items():
            print(f"  {key}: {value}")
    elif command == "info":
        info = get_database_info()
        print("Database information:")
        for key, value in info.items():
            print(f"  {key}: {value}")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)