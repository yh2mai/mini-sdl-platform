# Data Layer - Mini SDL Platform

This directory contains the data layer components for the Mini Self-Driving Laboratory Platform.

## Components

### Models (`models.py`)
- **SQLAlchemy Models**: Database table definitions for all entities
- **Pydantic Schemas**: Data validation and serialization schemas for API
- **Enums**: Status and objective type definitions

#### Core Models:
- `Experiment`: Main experiment entity with parameters, status, and metadata
- `ExperimentResult`: Results from experiment execution (formula: result = 3k + 6)
- `OptimizationSuggestion`: AI-generated parameter suggestions
- `WorkflowRun`: Airflow workflow execution tracking
- `AuditLog`: Change tracking for experiments

### Database Connection (`database.py`)
- Database engine configuration with connection pooling
- Session management for SQLAlchemy
- Health check utilities
- Dependency injection support for FastAPI

### Database Utilities (`db_utils.py`)
- Database initialization and migration management
- Health check and information gathering
- Command-line interface for database operations

## Database Schema

The database uses PostgreSQL with the following key features:
- UUID primary keys for all entities
- JSONB columns for flexible metadata storage
- Enum types for status and objective values
- Foreign key relationships with cascade deletes
- Timezone-aware datetime columns

## Migration Management

Database migrations are managed using Alembic:

```bash
# Initialize database (creates DB and runs migrations)
python -m data.db_utils init

# Check database health
python -m data.db_utils health

# Get database information
python -m data.db_utils info

# Reset database (WARNING: deletes all data)
python -m data.db_utils reset
```

## Formula Validation

The system enforces the deterministic formula `result = 3k + 6` through:
- Pydantic validation in `ExperimentResultCreate`
- Property-based testing (to be implemented)
- Database constraints and checks

## Environment Variables

- `DATABASE_URL`: PostgreSQL connection string (default: `postgresql://sdl_user:sdl_password@localhost:5432/mini_sdl_platform`)
- `SQL_DEBUG`: Enable SQL query logging (default: `false`)

## Testing

Run the model tests:
```bash
python test_models.py
```

This validates:
- Model creation and relationships
- Pydantic schema validation
- Formula calculation correctness
- Parameter validation rules