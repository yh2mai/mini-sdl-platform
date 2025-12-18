"""
Airflow Setup Script for Mini SDL Platform

This script initializes Airflow with the correct configuration,
creates necessary connections, and sets up the environment.
"""

import os
import sys
import logging
from pathlib import Path

# Add backend to path for imports
backend_path = Path(__file__).parent.parent
sys.path.append(str(backend_path))

from data.database import get_db_session, engine
from data.models import Base

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_environment_variables():
    """Set up required environment variables for Airflow."""
    
    # Core Airflow settings
    os.environ.setdefault("AIRFLOW_HOME", "/opt/airflow")
    os.environ.setdefault("AIRFLOW__CORE__DAGS_FOLDER", "/opt/airflow/dags")
    os.environ.setdefault("AIRFLOW__CORE__PLUGINS_FOLDER", "/opt/airflow/plugins")
    os.environ.setdefault("AIRFLOW__CORE__BASE_LOG_FOLDER", "/opt/airflow/logs")
    
    # Database configuration
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform"
    )
    os.environ.setdefault("AIRFLOW__DATABASE__SQL_ALCHEMY_CONN", database_url)
    
    # Executor configuration
    os.environ.setdefault("AIRFLOW__CORE__EXECUTOR", "LocalExecutor")
    
    # Security settings
    os.environ.setdefault("AIRFLOW__CORE__FERNET_KEY", "your-fernet-key-here-32-chars-long")
    os.environ.setdefault("AIRFLOW__WEBSERVER__SECRET_KEY", "your-secret-key-here")
    
    # DAG settings
    os.environ.setdefault("AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION", "true")
    os.environ.setdefault("AIRFLOW__CORE__LOAD_EXAMPLES", "false")
    
    # Logging settings
    os.environ.setdefault("AIRFLOW__LOGGING__LOGGING_LEVEL", "INFO")
    
    # Webserver settings
    os.environ.setdefault("AIRFLOW__WEBSERVER__WEB_SERVER_HOST", "0.0.0.0")
    os.environ.setdefault("AIRFLOW__WEBSERVER__WEB_SERVER_PORT", "8080")
    
    # Scheduler settings
    os.environ.setdefault("AIRFLOW__SCHEDULER__SCHEDULER_HEARTBEAT_SEC", "5")
    os.environ.setdefault("AIRFLOW__SCHEDULER__JOB_HEARTBEAT_SEC", "5")
    
    # Retry and error handling settings
    os.environ.setdefault("AIRFLOW__CORE__DEFAULT_TASK_RETRIES", "3")
    os.environ.setdefault("AIRFLOW__CORE__PARALLELISM", "32")
    os.environ.setdefault("AIRFLOW__CORE__DAG_CONCURRENCY", "16")
    os.environ.setdefault("AIRFLOW__CORE__MAX_ACTIVE_RUNS_PER_DAG", "16")
    
    logger.info("Environment variables configured for Airflow")

def create_airflow_directories():
    """Create necessary directories for Airflow."""
    
    directories = [
        "/opt/airflow",
        "/opt/airflow/dags",
        "/opt/airflow/logs",
        "/opt/airflow/plugins",
        "/opt/airflow/config",
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        logger.info(f"Created directory: {directory}")

def initialize_database():
    """Initialize the database with required tables."""
    
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
        
        # Test database connection
        with get_db_session() as db:
            result = db.execute("SELECT 1")
            logger.info("Database connection test successful")
            
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

def setup_airflow_connections():
    """Set up Airflow connections for the SDL platform."""
    
    try:
        from airflow.models import Connection
        from airflow.utils.db import create_session
        
        # Database connection
        database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform"
        )
        
        with create_session() as session:
            # Check if connection already exists
            existing_conn = session.query(Connection).filter(
                Connection.conn_id == "sdl_postgres"
            ).first()
            
            if not existing_conn:
                # Create PostgreSQL connection
                postgres_conn = Connection(
                    conn_id="sdl_postgres",
                    conn_type="postgres",
                    host="postgres",
                    schema="mini_sdl_platform",
                    login="sdl_user",
                    password="sdl_password",
                    port=5432,
                )
                session.add(postgres_conn)
                logger.info("Created PostgreSQL connection")
            
            # Redis connection for caching
            existing_redis = session.query(Connection).filter(
                Connection.conn_id == "sdl_redis"
            ).first()
            
            if not existing_redis:
                redis_conn = Connection(
                    conn_id="sdl_redis",
                    conn_type="redis",
                    host="redis",
                    port=6379,
                    extra='{"db": 0}'
                )
                session.add(redis_conn)
                logger.info("Created Redis connection")
            
            session.commit()
            
    except ImportError:
        logger.warning("Airflow not available, skipping connection setup")
    except Exception as e:
        logger.error(f"Failed to set up Airflow connections: {e}")

def create_airflow_variables():
    """Create Airflow variables for configuration."""
    
    try:
        from airflow.models import Variable
        
        variables = {
            "sdl_database_url": os.getenv(
                "DATABASE_URL",
                "postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform"
            ),
            "sdl_redis_url": os.getenv("REDIS_URL", "redis://redis:6379/0"),
            "sdl_api_url": os.getenv("API_URL", "http://backend:8000"),
            "sdl_log_level": "INFO",
            "sdl_retry_delay_minutes": "1",
            "sdl_max_retries": "3",
        }
        
        for key, value in variables.items():
            try:
                Variable.set(key, value)
                logger.info(f"Set Airflow variable: {key}")
            except Exception as e:
                logger.warning(f"Failed to set variable {key}: {e}")
                
    except ImportError:
        logger.warning("Airflow not available, skipping variable setup")
    except Exception as e:
        logger.error(f"Failed to create Airflow variables: {e}")

def validate_setup():
    """Validate that Airflow setup is correct."""
    
    try:
        # Check environment variables
        required_vars = [
            "AIRFLOW_HOME",
            "AIRFLOW__DATABASE__SQL_ALCHEMY_CONN",
            "AIRFLOW__CORE__EXECUTOR",
        ]
        
        for var in required_vars:
            if not os.getenv(var):
                raise ValueError(f"Required environment variable {var} not set")
        
        # Check directories
        required_dirs = [
            "/opt/airflow/dags",
            "/opt/airflow/logs",
        ]
        
        for directory in required_dirs:
            if not os.path.exists(directory):
                raise FileNotFoundError(f"Required directory {directory} not found")
        
        # Test database connection
        with get_db_session() as db:
            db.execute("SELECT 1")
        
        logger.info("Airflow setup validation successful")
        return True
        
    except Exception as e:
        logger.error(f"Airflow setup validation failed: {e}")
        return False

def main():
    """Main setup function."""
    
    logger.info("Starting Airflow setup for Mini SDL Platform")
    
    try:
        # Set up environment
        setup_environment_variables()
        
        # Create directories
        create_airflow_directories()
        
        # Initialize database
        initialize_database()
        
        # Set up Airflow-specific configuration
        setup_airflow_connections()
        create_airflow_variables()
        
        # Validate setup
        if validate_setup():
            logger.info("Airflow setup completed successfully")
        else:
            logger.error("Airflow setup validation failed")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Airflow setup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()