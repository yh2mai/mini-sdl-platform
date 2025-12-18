# Monitoring and Observability

This module provides comprehensive monitoring and observability features for the Mini SDL Platform.

## Features

### 1. Prometheus Metrics (`metrics.py`)

Exposes Prometheus-compatible metrics for monitoring system performance and health.

**Available Metrics:**

- **API Metrics:**
  - `sdl_api_requests_total` - Total number of API requests (by method, endpoint, status)
  - `sdl_api_request_duration_seconds` - API request duration histogram
  - `sdl_api_request_errors_total` - Total API errors (by method, endpoint, error type)

- **Experiment Metrics:**
  - `sdl_experiments_created_total` - Total experiments created (by type)
  - `sdl_experiments_completed_total` - Total experiments completed (by type, status)
  - `sdl_experiment_execution_duration_seconds` - Experiment execution duration histogram
  - `sdl_experiments_active` - Number of currently active experiments

- **Simulation Metrics:**
  - `sdl_simulations_executed_total` - Total simulations executed
  - `sdl_simulation_duration_seconds` - Simulation duration histogram
  - `sdl_simulation_errors_total` - Total simulation errors (by error type)

- **Database Metrics:**
  - `sdl_db_connections_active` - Active database connections
  - `sdl_db_query_duration_seconds` - Database query duration histogram
  - `sdl_db_errors_total` - Total database errors

- **WebSocket Metrics:**
  - `sdl_websocket_connections_active` - Active WebSocket connections
  - `sdl_websocket_messages_sent_total` - Total WebSocket messages sent
  - `sdl_websocket_messages_received_total` - Total WebSocket messages received
  - `sdl_websocket_errors_total` - Total WebSocket errors

- **Workflow Metrics:**
  - `sdl_workflow_runs_total` - Total workflow runs (by DAG ID, status)
  - `sdl_workflow_duration_seconds` - Workflow execution duration histogram
  - `sdl_workflow_task_duration_seconds` - Workflow task duration histogram
  - `sdl_workflow_retries_total` - Total workflow task retries

- **AI Optimizer Metrics:**
  - `sdl_optimization_suggestions_total` - Total optimization suggestions generated
  - `sdl_optimization_duration_seconds` - Optimization duration histogram
  - `sdl_optimization_confidence_score` - Optimization confidence score histogram

**Endpoints:**

- `GET /metrics` - Prometheus metrics endpoint

**Usage:**

```python
from monitoring.metrics import experiments_created_total, api_request_duration_seconds

# Increment counter
experiments_created_total.labels(experiment_type='simulation').inc()

# Observe histogram value
api_request_duration_seconds.labels(method='GET', endpoint='/experiments').observe(0.5)
```

### 2. Structured Logging (`logging_config.py`)

Provides structured JSON logging with correlation ID tracking for request tracing.

**Features:**

- JSON-formatted logs for easy parsing
- Correlation ID tracking across requests
- Context-aware logging with extra fields
- Automatic log level configuration

**Usage:**

```python
from monitoring.logging_config import setup_logging, get_logger, set_correlation_id

# Setup logging (typically in application startup)
setup_logging(service_name='sdl-api', log_level='INFO', use_json=True)

# Get logger
logger = get_logger(__name__)

# Log with extra fields
logger.info(
    "Experiment created",
    extra_fields={
        'experiment_id': 'abc-123',
        'experiment_type': 'simulation'
    }
)

# Set correlation ID for request tracking
correlation_id = set_correlation_id('request-123')
```

**Log Format:**

```json
{
  "timestamp": "2024-01-01T12:00:00.000Z",
  "level": "INFO",
  "logger": "api.main",
  "message": "Experiment created",
  "service": "sdl-api",
  "correlation_id": "request-123",
  "module": "main",
  "function": "create_experiment",
  "line": 42,
  "extra": {
    "experiment_id": "abc-123",
    "experiment_type": "simulation"
  }
}
```

### 3. Health Checks (`health.py`)

Comprehensive health check system for monitoring component health and readiness.

**Endpoints:**

- `GET /health` - Comprehensive health check (all components)
- `GET /health/live` - Kubernetes liveness probe (is the app alive?)
- `GET /health/ready` - Kubernetes readiness probe (is the app ready to serve traffic?)

**Health Checks:**

- Database connectivity and connection pool status
- Airflow availability
- WebSocket manager status
- System resources (CPU, memory, disk)

**Usage:**

```python
from monitoring.health import health_checker

# Perform comprehensive health check
health_result = await health_checker.perform_health_check(
    db_session=db,
    connection_manager=connection_manager,
    check_airflow=True,
    check_resources=True
)

# Liveness probe (for Kubernetes)
liveness = await health_checker.liveness_probe()

# Readiness probe (for Kubernetes)
readiness = await health_checker.readiness_probe(db_session=db)
```

**Health Status Response:**

```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00.000Z",
  "checks": [
    {
      "name": "database",
      "status": "healthy",
      "message": "Database connection is healthy",
      "details": {
        "pool_size": 5,
        "checked_out_connections": 2
      },
      "response_time_ms": 5.2
    }
  ],
  "summary": {
    "total_checks": 4,
    "healthy": 4,
    "degraded": 0,
    "unhealthy": 0
  }
}
```

### 4. Performance Monitoring (`performance.py`)

Tracks experiment execution performance and identifies bottlenecks.

**Endpoints:**

- `GET /monitoring/performance` - Overall performance statistics
- `GET /monitoring/performance/{experiment_id}` - Experiment-specific performance metrics

**Features:**

- Phase-level timing for experiment execution
- Bottleneck identification
- Performance statistics and trends
- Slow experiment tracking

**Usage:**

```python
from monitoring.performance import performance_monitor

# Start tracking experiment
perf = performance_monitor.start_experiment('exp-123')

# Track phases
perf.start_phase('validation', {'k': 5.0})
# ... do validation work ...
perf.complete_phase('validation')

perf.start_phase('simulation')
# ... do simulation work ...
perf.complete_phase('simulation')

# Complete experiment
performance_monitor.complete_experiment('exp-123')

# Get statistics
stats = performance_monitor.get_overall_statistics()
recent = performance_monitor.get_recent_experiments(limit=10)
slow = performance_monitor.get_slow_experiments(threshold_seconds=5.0)
```

**Performance Response:**

```json
{
  "experiment_id": "exp-123",
  "start_time": "2024-01-01T12:00:00.000Z",
  "end_time": "2024-01-01T12:00:05.000Z",
  "total_duration_seconds": 5.0,
  "total_duration_ms": 5000.0,
  "phases": {
    "validation": {
      "operation_name": "validation",
      "duration_seconds": 0.5,
      "duration_ms": 500.0
    },
    "simulation": {
      "operation_name": "simulation",
      "duration_seconds": 4.0,
      "duration_ms": 4000.0
    }
  },
  "phase_breakdown": {
    "validation": 0.5,
    "simulation": 4.0
  },
  "bottlenecks": [
    {
      "phase": "simulation",
      "duration_seconds": 4.0,
      "percent_of_total": 80.0
    }
  ]
}
```

## Integration

### FastAPI Integration

The monitoring features are automatically integrated into the FastAPI application through middleware:

```python
# Middleware adds correlation IDs and tracks request metrics
@app.middleware("http")
async def add_correlation_id_middleware(request: Request, call_next):
    # Automatically tracks:
    # - Request duration
    # - Request count
    # - Error rates
    # - Correlation IDs
    ...
```

### Airflow Integration

Airflow DAGs can use monitoring features:

```python
from monitoring.performance import performance_monitor
from monitoring.logging_config import get_logger

logger = get_logger(__name__)

def execute_simulation(**context):
    # Start performance tracking
    perf = performance_monitor.get_experiment(experiment_id)
    if perf:
        perf.start_phase('simulation')
    
    # Log with correlation ID
    logger.info("Starting simulation", extra_fields={'k': k_value})
    
    # ... simulation work ...
    
    # Complete phase
    if perf:
        perf.complete_phase('simulation')
```

## Kubernetes Deployment

### Liveness and Readiness Probes

Configure Kubernetes probes in your deployment:

```yaml
livenessProbe:
  httpGet:
    path: /health/live
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /health/ready
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 5
```

### Prometheus Scraping

Configure Prometheus to scrape metrics:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: sdl-api
  annotations:
    prometheus.io/scrape: "true"
    prometheus.io/port: "8000"
    prometheus.io/path: "/metrics"
```

## Grafana Dashboards

Example Prometheus queries for Grafana dashboards:

**Request Rate:**
```promql
rate(sdl_api_requests_total[5m])
```

**Request Duration (95th percentile):**
```promql
histogram_quantile(0.95, rate(sdl_api_request_duration_seconds_bucket[5m]))
```

**Active Experiments:**
```promql
sdl_experiments_active
```

**Experiment Success Rate:**
```promql
rate(sdl_experiments_completed_total{status="completed"}[5m]) / 
rate(sdl_experiments_completed_total[5m])
```

**Database Connection Pool Usage:**
```promql
sdl_db_connections_active
```

## Testing

Run the monitoring tests:

```bash
pytest backend/monitoring/test_monitoring.py -v
```

## Requirements

The monitoring module requires the following dependencies:

- `prometheus-client>=0.19.0` - Prometheus metrics
- `psutil>=5.9.6` - System resource monitoring
- `aiohttp>=3.9.1` - Async HTTP client for health checks

These are included in `backend/requirements.txt`.
