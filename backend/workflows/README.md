# Airflow Workflow Orchestration

This directory contains the Airflow workflow orchestration setup for the Mini SDL Platform.

## Overview

The Airflow setup provides automated workflow orchestration for:
- Experiment execution with retry logic and error handling
- AI model training and optimization suggestions
- Data cleanup and maintenance tasks

## Components

### DAGs (Directed Acyclic Graphs)

1. **experiment_execution_dag.py**
   - Main workflow for executing experiments
   - Handles parameter validation, simulation, and result storage
   - Implements retry logic with exponential backoff
   - Requirements: 2.1, 2.2, 2.3, 2.4

2. **optimization_dag.py**
   - AI model training and parameter optimization
   - Generates optimization suggestions based on historical data
   - Runs every 6 hours to update models
   - Requirements: 3.1, 3.2, 3.4, 3.5

3. **data_cleanup_dag.py**
   - Periodic data maintenance and cleanup
   - Removes old experiments and workflow runs
   - Performs database maintenance (VACUUM, ANALYZE)
   - Runs daily

### Configuration Files

1. **airflow.cfg**
   - Main Airflow configuration
   - Configures PostgreSQL backend
   - Sets up logging, retry behavior, and security

2. **setup_airflow.py**
   - Initialization script for Airflow setup
   - Creates necessary directories and connections
   - Sets up environment variables

### Client Integration

1. **airflow_client.py**
   - Python client for interacting with Airflow REST API
   - Used by the FastAPI server to trigger workflows
   - Provides health checks and status monitoring

## Configuration

### Environment Variables

Required:
- `DATABASE_URL`: PostgreSQL connection string
- `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN`: Airflow database connection

Optional:
- `AIRFLOW_URL`: Airflow webserver URL (default: http://localhost:8080)
- `REDIS_URL`: Redis connection for caching (default: redis://redis:6379/0)

### Docker Setup

The Airflow services are configured in `docker-compose.yml`:
- `airflow-init`: Database initialization
- `airflow-webserver`: Web UI (port 8080)
- `airflow-scheduler`: Task scheduler

## Usage

### Starting Airflow

```bash
# Start all services including Airflow
docker-compose up -d

# Check Airflow webserver
curl http://localhost:8080/health
```

### Triggering Workflows

From the API server:
```python
from workflows.airflow_client import trigger_experiment_workflow

# Trigger experiment workflow
dag_run = trigger_experiment_workflow(
    experiment_id=experiment_id,
    parameters={"k": 5.0},
    experiment_type="simulation",
    created_by="api"
)
```

### Monitoring

- **Airflow Web UI**: http://localhost:8080 (admin/admin)
- **API Endpoints**: 
  - `GET /experiments/{id}/workflow` - Get workflow status
  - `POST /experiments/{id}/workflow/retry` - Retry failed workflow

## Workflow Details

### Experiment Execution Workflow

1. **validate_parameters**: Validate experiment parameters
2. **update_status_running**: Update experiment status to running
3. **execute_simulation**: Run the experiment simulation
4. **store_results**: Store results in database
5. **update_status_completed**: Mark experiment as completed
6. **log_workflow_execution**: Log workflow details
7. **handle_failure**: Handle any failures (runs on failure)

### Retry Logic

- **Retries**: 3 attempts with exponential backoff
- **Initial delay**: 1 minute
- **Maximum delay**: 10 minutes
- **Backoff multiplier**: 2x

### Error Handling

- Parameter validation errors
- Simulation execution failures
- Database connection issues
- Airflow service unavailability

## Testing

### Validate DAG Syntax
```bash
python backend/workflows/validate_dags.py
```

### Test Airflow Setup (requires Airflow running)
```bash
python backend/workflows/test_airflow_setup.py
```

### Manual DAG Testing
```bash
# List DAGs
docker-compose exec airflow-scheduler airflow dags list

# Test DAG
docker-compose exec airflow-scheduler airflow dags test experiment_execution_dag 2024-01-01

# Trigger DAG manually
docker-compose exec airflow-scheduler airflow dags trigger experiment_execution_dag
```

## Troubleshooting

### Common Issues

1. **DAG Import Errors**
   - Check Python path in DAG files
   - Verify all dependencies are installed
   - Check DAG syntax with validation script

2. **Database Connection Issues**
   - Verify DATABASE_URL environment variable
   - Check PostgreSQL service is running
   - Ensure database tables are created

3. **Airflow Service Issues**
   - Check docker-compose logs: `docker-compose logs airflow-scheduler`
   - Verify Airflow configuration in airflow.cfg
   - Check health endpoint: `curl http://localhost:8080/health`

4. **Task Execution Failures**
   - Check Airflow logs in web UI
   - Verify task dependencies and imports
   - Check database connectivity from tasks

### Logs

- **Airflow Logs**: Available in web UI under Admin > Logs
- **Container Logs**: `docker-compose logs [service-name]`
- **Task Logs**: Available in Airflow web UI for each task instance

## Security

- Default credentials: admin/admin (change in production)
- Fernet key: Set AIRFLOW__CORE__FERNET_KEY for encryption
- Database credentials: Stored in environment variables
- API authentication: Basic auth for Airflow REST API

## Performance

- **Parallelism**: 32 concurrent tasks
- **DAG Concurrency**: 16 concurrent DAG runs
- **Max Active Runs**: 5 per DAG (experiment_execution_dag)
- **Scheduler Heartbeat**: 5 seconds

## Monitoring and Observability

- Health checks for all services
- Structured logging with correlation IDs
- Metrics available through Airflow web UI
- WebSocket notifications for real-time updates