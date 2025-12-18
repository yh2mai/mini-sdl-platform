# Monitoring Quick Start Guide

## For Developers

### Adding Metrics to Your Code

```python
from monitoring.metrics import experiments_created_total, api_request_duration_seconds

# Increment a counter
experiments_created_total.labels(experiment_type='simulation').inc()

# Observe a histogram value (duration in seconds)
api_request_duration_seconds.labels(method='GET', endpoint='/experiments').observe(0.5)
```

### Adding Structured Logging

```python
from monitoring.logging_config import get_logger

logger = get_logger(__name__)

# Simple log
logger.info("Experiment created")

# Log with extra fields
logger.info(
    "Experiment created successfully",
    extra_fields={
        'experiment_id': str(experiment.id),
        'experiment_type': experiment.experiment_type,
        'parameters': experiment.parameters
    }
)

# Log errors with exception info
try:
    # ... your code ...
except Exception as e:
    logger.exception(
        "Failed to create experiment",
        extra_fields={'error_type': type(e).__name__}
    )
```

### Tracking Performance

```python
from monitoring.performance import performance_monitor

# Start tracking an experiment
perf = performance_monitor.start_experiment(str(experiment_id))

# Track a phase
perf.start_phase('validation', {'k': k_value})
# ... do validation work ...
perf.complete_phase('validation')

# Track another phase
perf.start_phase('simulation')
# ... do simulation work ...
perf.complete_phase('simulation')

# Complete the experiment
performance_monitor.complete_experiment(str(experiment_id))
```

### Using Correlation IDs

```python
from monitoring.logging_config import set_correlation_id, get_correlation_id

# Set a correlation ID (usually done by middleware)
correlation_id = set_correlation_id('my-correlation-id')

# Get the current correlation ID
current_id = get_correlation_id()

# Use decorator for automatic correlation ID management
from monitoring.logging_config import with_correlation_id

@with_correlation_id
async def my_async_function():
    # Correlation ID is automatically managed
    logger = get_logger(__name__)
    logger.info("This log will have a correlation ID")
```

## For Operations

### Accessing Metrics

```bash
# Get Prometheus metrics
curl http://localhost:8000/metrics

# Example output:
# sdl_api_requests_total{method="GET",endpoint="/experiments",status="success"} 42.0
# sdl_experiments_active 5.0
```

### Health Checks

```bash
# Comprehensive health check
curl http://localhost:8000/health

# Liveness probe (for Kubernetes)
curl http://localhost:8000/health/live

# Readiness probe (for Kubernetes)
curl http://localhost:8000/health/ready
```

### Performance Monitoring

```bash
# Get overall performance statistics
curl http://localhost:8000/monitoring/performance

# Get performance for specific experiment
curl http://localhost:8000/monitoring/performance/{experiment_id}
```

### Viewing Logs

Logs are output to stdout in JSON format:

```bash
# View logs (Docker)
docker logs sdl-api

# View logs (Kubernetes)
kubectl logs -f deployment/sdl-api

# Parse JSON logs with jq
kubectl logs deployment/sdl-api | jq 'select(.level=="ERROR")'

# Filter by correlation ID
kubectl logs deployment/sdl-api | jq 'select(.correlation_id=="abc-123")'
```

## Prometheus Queries

### Request Rate
```promql
rate(sdl_api_requests_total[5m])
```

### Request Duration (95th percentile)
```promql
histogram_quantile(0.95, rate(sdl_api_request_duration_seconds_bucket[5m]))
```

### Error Rate
```promql
rate(sdl_api_request_errors_total[5m])
```

### Active Experiments
```promql
sdl_experiments_active
```

### Experiment Success Rate
```promql
rate(sdl_experiments_completed_total{status="completed"}[5m]) / 
rate(sdl_experiments_completed_total[5m])
```

### Simulation Duration (median)
```promql
histogram_quantile(0.5, rate(sdl_simulation_duration_seconds_bucket[5m]))
```

## Grafana Dashboard

Example dashboard panels:

1. **Request Rate:** Line graph of `rate(sdl_api_requests_total[5m])`
2. **Request Duration:** Heatmap of `sdl_api_request_duration_seconds`
3. **Active Experiments:** Gauge of `sdl_experiments_active`
4. **Error Rate:** Line graph of `rate(sdl_api_request_errors_total[5m])`
5. **Database Connections:** Gauge of `sdl_db_connections_active`
6. **System Resources:** Multi-stat panel with CPU, memory, disk

## Alerting Rules

Example Prometheus alert rules:

```yaml
groups:
  - name: sdl_platform
    rules:
      - alert: HighErrorRate
        expr: rate(sdl_api_request_errors_total[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          
      - alert: DatabaseConnectionPoolExhausted
        expr: sdl_db_connections_active >= 10
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Database connection pool exhausted"
          
      - alert: HighExperimentFailureRate
        expr: |
          rate(sdl_experiments_completed_total{status="failed"}[5m]) /
          rate(sdl_experiments_completed_total[5m]) > 0.2
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High experiment failure rate"
```

## Troubleshooting

### No Metrics Appearing

1. Check that the `/metrics` endpoint is accessible
2. Verify Prometheus is configured to scrape the endpoint
3. Check for firewall rules blocking access

### Logs Not Structured

1. Verify `setup_logging()` is called during application startup
2. Check that `use_json=True` is set
3. Ensure you're using `get_logger()` instead of standard `logging.getLogger()`

### Correlation IDs Missing

1. Verify the middleware is installed in FastAPI
2. Check that requests are going through the middleware
3. For manual correlation ID management, ensure `set_correlation_id()` is called

### Performance Data Not Available

1. Verify `performance_monitor.start_experiment()` is called
2. Check that phases are being tracked with `start_phase()` and `complete_phase()`
3. Ensure `complete_experiment()` is called when the experiment finishes

## Best Practices

1. **Always use structured logging** with extra fields for important context
2. **Track metrics at key points** in your code (creation, completion, errors)
3. **Use correlation IDs** to trace requests across services
4. **Monitor performance** for long-running operations
5. **Set up alerts** for critical metrics (error rates, resource usage)
6. **Create dashboards** for key business metrics
7. **Review logs regularly** to identify patterns and issues
8. **Test monitoring** in development before deploying to production
