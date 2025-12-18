"""
Prometheus metrics for Mini SDL Platform.

This module provides Prometheus metrics for monitoring:
- API request metrics (latency, count, errors)
- Experiment execution metrics
- Database connection metrics
- WebSocket connection metrics
- Workflow execution metrics
"""

from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import CollectorRegistry
from typing import Callable
import time
from functools import wraps


# Create a custom registry for the application
registry = CollectorRegistry()

# API Metrics
api_requests_total = Counter(
    'sdl_api_requests_total',
    'Total number of API requests',
    ['method', 'endpoint', 'status'],
    registry=registry
)

api_request_duration_seconds = Histogram(
    'sdl_api_request_duration_seconds',
    'API request duration in seconds',
    ['method', 'endpoint'],
    registry=registry,
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0)
)

api_request_errors_total = Counter(
    'sdl_api_request_errors_total',
    'Total number of API request errors',
    ['method', 'endpoint', 'error_type'],
    registry=registry
)

# Experiment Metrics
experiments_created_total = Counter(
    'sdl_experiments_created_total',
    'Total number of experiments created',
    ['experiment_type'],
    registry=registry
)

experiments_completed_total = Counter(
    'sdl_experiments_completed_total',
    'Total number of experiments completed',
    ['experiment_type', 'status'],
    registry=registry
)

experiment_execution_duration_seconds = Histogram(
    'sdl_experiment_execution_duration_seconds',
    'Experiment execution duration in seconds',
    ['experiment_type'],
    registry=registry,
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0)
)

experiments_active = Gauge(
    'sdl_experiments_active',
    'Number of currently active experiments',
    registry=registry
)

# Simulation Metrics
simulations_executed_total = Counter(
    'sdl_simulations_executed_total',
    'Total number of simulations executed',
    registry=registry
)

simulation_duration_seconds = Histogram(
    'sdl_simulation_duration_seconds',
    'Simulation execution duration in seconds',
    registry=registry,
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0)
)

simulation_errors_total = Counter(
    'sdl_simulation_errors_total',
    'Total number of simulation errors',
    ['error_type'],
    registry=registry
)

# Database Metrics
db_connections_active = Gauge(
    'sdl_db_connections_active',
    'Number of active database connections',
    registry=registry
)

db_query_duration_seconds = Histogram(
    'sdl_db_query_duration_seconds',
    'Database query duration in seconds',
    ['operation'],
    registry=registry,
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0)
)

db_errors_total = Counter(
    'sdl_db_errors_total',
    'Total number of database errors',
    ['operation', 'error_type'],
    registry=registry
)

# WebSocket Metrics
websocket_connections_active = Gauge(
    'sdl_websocket_connections_active',
    'Number of active WebSocket connections',
    registry=registry
)

websocket_messages_sent_total = Counter(
    'sdl_websocket_messages_sent_total',
    'Total number of WebSocket messages sent',
    ['message_type'],
    registry=registry
)

websocket_messages_received_total = Counter(
    'sdl_websocket_messages_received_total',
    'Total number of WebSocket messages received',
    ['message_type'],
    registry=registry
)

websocket_errors_total = Counter(
    'sdl_websocket_errors_total',
    'Total number of WebSocket errors',
    ['error_type'],
    registry=registry
)

# Workflow Metrics
workflow_runs_total = Counter(
    'sdl_workflow_runs_total',
    'Total number of workflow runs',
    ['dag_id', 'status'],
    registry=registry
)

workflow_duration_seconds = Histogram(
    'sdl_workflow_duration_seconds',
    'Workflow execution duration in seconds',
    ['dag_id'],
    registry=registry,
    buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0)
)

workflow_task_duration_seconds = Histogram(
    'sdl_workflow_task_duration_seconds',
    'Workflow task execution duration in seconds',
    ['dag_id', 'task_id'],
    registry=registry,
    buckets=(0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0)
)

workflow_retries_total = Counter(
    'sdl_workflow_retries_total',
    'Total number of workflow task retries',
    ['dag_id', 'task_id'],
    registry=registry
)

# AI Optimizer Metrics
optimization_suggestions_total = Counter(
    'sdl_optimization_suggestions_total',
    'Total number of optimization suggestions generated',
    ['objective'],
    registry=registry
)

optimization_duration_seconds = Histogram(
    'sdl_optimization_duration_seconds',
    'Optimization execution duration in seconds',
    registry=registry,
    buckets=(0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0)
)

optimization_confidence_score = Histogram(
    'sdl_optimization_confidence_score',
    'Optimization suggestion confidence scores',
    registry=registry,
    buckets=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
)

# System Info
system_info = Info(
    'sdl_system',
    'System information',
    registry=registry
)

# Set system info
system_info.info({
    'version': '0.1.0',
    'platform': 'mini-sdl-platform',
    'component': 'backend'
})


def track_api_request(method: str, endpoint: str):
    """
    Decorator to track API request metrics.
    
    Args:
        method: HTTP method
        endpoint: API endpoint path
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = 'success'
            error_type = None
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = 'error'
                error_type = type(e).__name__
                api_request_errors_total.labels(
                    method=method,
                    endpoint=endpoint,
                    error_type=error_type
                ).inc()
                raise
            finally:
                duration = time.time() - start_time
                api_request_duration_seconds.labels(
                    method=method,
                    endpoint=endpoint
                ).observe(duration)
                api_requests_total.labels(
                    method=method,
                    endpoint=endpoint,
                    status=status
                ).inc()
        
        return wrapper
    return decorator


def track_simulation():
    """
    Decorator to track simulation metrics.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                simulations_executed_total.inc()
                return result
            except Exception as e:
                error_type = type(e).__name__
                simulation_errors_total.labels(error_type=error_type).inc()
                raise
            finally:
                duration = time.time() - start_time
                simulation_duration_seconds.observe(duration)
        
        return wrapper
    return decorator


def track_db_operation(operation: str):
    """
    Decorator to track database operation metrics.
    
    Args:
        operation: Database operation name (e.g., 'select', 'insert', 'update')
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                error_type = type(e).__name__
                db_errors_total.labels(
                    operation=operation,
                    error_type=error_type
                ).inc()
                raise
            finally:
                duration = time.time() - start_time
                db_query_duration_seconds.labels(operation=operation).observe(duration)
        
        return wrapper
    return decorator


def get_metrics() -> tuple[str, str]:
    """
    Get current metrics in Prometheus format.
    
    Returns:
        Tuple of (metrics_data, content_type)
    """
    return generate_latest(registry), CONTENT_TYPE_LATEST
