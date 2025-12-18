"""
Main FastAPI application for the Mini SDL Platform API server.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID
import json
import asyncio

from fastapi import FastAPI, HTTPException, Depends, Query, WebSocket, WebSocketDisconnect, Request, Response, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from contextlib import asynccontextmanager
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc
import time
import random

from data.database import db_manager, get_db
from data.models import (
    Experiment, ExperimentResult, ExperimentStatus,
    ExperimentCreate, ExperimentResponse, ExperimentUpdate
)
from api.websocket_manager import connection_manager
from workflows.airflow_client import trigger_experiment_workflow, check_experiment_status, AirflowClientError
from monitoring.metrics import (
    get_metrics, api_requests_total, api_request_duration_seconds,
    experiments_created_total, experiments_active, websocket_connections_active
)
from monitoring.logging_config import setup_logging, get_logger, set_correlation_id, get_correlation_id
from monitoring.health import health_checker
from monitoring.performance import performance_monitor

async def complete_experiment_after_delay(experiment_id: str):
    """
    Background task to complete an experiment after a delay.
    
    Args:
        experiment_id: ID of the experiment to complete
    """
    logger = get_logger(__name__)
    
    # Wait for a random time between 10-30 seconds to simulate processing
    delay = random.uniform(10, 30)
    await asyncio.sleep(delay)
    
    try:
        # Get a fresh database session for the background task
        from data.database import db_manager
        db = db_manager.get_session()
        
        # Fetch the experiment
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        
        if not experiment:
            logger.warning(f"Experiment {experiment_id} not found for completion")
            return
            
        if experiment.status != ExperimentStatus.RUNNING:
            logger.info(f"Experiment {experiment_id} is not running (status: {experiment.status}), skipping completion")
            return
        
        # Simulate successful completion
        experiment.status = ExperimentStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        
        # Add completion metadata
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["completed_at"] = experiment.completed_at.isoformat()
        experiment.experiment_metadata["simulation_duration_seconds"] = delay
        experiment.experiment_metadata["simulated_result"] = f"k={experiment.parameters.get('k', 0)} processed successfully"
        experiment.experiment_metadata["completion_method"] = "automatic_simulation"
        
        db.commit()
        db.refresh(experiment)
        
        logger.info(
            f"Experiment {experiment.id} automatically completed after {delay:.1f} seconds",
            extra_fields={
                'status': experiment.status,
                'duration_seconds': delay
            }
        )
        
        # Try to broadcast completion via WebSocket (best effort)
        try:
            await connection_manager.broadcast_experiment_status(
                experiment.id,
                experiment.status,
                {
                    "completed_at": experiment.completed_at.isoformat(),
                    "duration_seconds": (experiment.completed_at - experiment.started_at).total_seconds(),
                    "simulated_result": experiment.experiment_metadata.get("simulated_result"),
                    "completion_method": "automatic_simulation"
                }
            )
        except Exception as ws_error:
            logger.error(f"Failed to broadcast completion for experiment {experiment_id}: {str(ws_error)}")
        
    except Exception as e:
        logger.error(
            f"Failed to complete simulated experiment {experiment_id}: {str(e)}",
            extra_fields={'error': str(e)}
        )
    finally:
        if 'db' in locals():
            db.close()

def simulate_experiment_completion_sync(experiment_id: str):
    """
    Synchronous version of experiment completion for FastAPI BackgroundTasks.
    
    Args:
        experiment_id: ID of the experiment to complete (as string)
    """
    import time
    import random
    
    logger = get_logger(__name__)
    
    # Wait for a random time between 5-15 seconds to simulate processing
    delay = random.uniform(5, 15)
    time.sleep(delay)
    
    try:
        # Get a fresh database session for the background task
        from data.database import db_manager
        db = db_manager.get_session()
        
        # Fetch the experiment
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        
        if not experiment:
            logger.warning(f"Experiment {experiment_id} not found for completion")
            return
            
        if experiment.status != ExperimentStatus.RUNNING:
            logger.info(f"Experiment {experiment_id} is not running (status: {experiment.status}), skipping completion")
            return
        
        # Simulate successful completion
        experiment.status = ExperimentStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        
        # Calculate result using the formula: result = 3k + 6
        k_value = float(experiment.parameters.get('k', 0))
        result_value = 3 * k_value + 6
        
        # Create experiment result
        experiment_result = ExperimentResult(
            experiment_id=experiment.id,
            input_parameter_k=k_value,
            result_value=result_value,
            execution_time=delay,
            result_metadata={
                "formula": "3k + 6",
                "completion_method": "background_task_sync",
                "simulation_duration": delay
            }
        )
        db.add(experiment_result)
        
        # Add completion metadata
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["completed_at"] = experiment.completed_at.isoformat()
        experiment.experiment_metadata["simulation_duration_seconds"] = delay
        experiment.experiment_metadata["simulated_result"] = f"k={k_value} -> result={result_value}"
        experiment.experiment_metadata["completion_method"] = "background_task_sync"
        
        db.commit()
        db.refresh(experiment)
        db.refresh(experiment_result)
        
        logger.info(
            f"Experiment {experiment.id} background completion successful",
            extra_fields={
                'status': experiment.status,
                'duration_seconds': delay,
                'completion_method': 'background_task_sync'
            }
        )
        
        # Note: WebSocket broadcast is not available in sync context
        # The frontend will get updates through polling or manual refresh
        
    except Exception as e:
        logger.error(
            f"Failed to complete background experiment {experiment_id}: {str(e)}",
            extra_fields={'error': str(e)}
        )
    finally:
        if 'db' in locals():
            db.close()

async def simulate_experiment_completion(experiment_id: UUID, db_session: Session = None):
    """
    Simulate experiment completion after a delay for development purposes.
    
    Args:
        experiment_id: ID of the experiment to complete
        db_session: Database session (unused, kept for compatibility)
    """
    import random
    
    # Wait for a random time between 5-15 seconds to simulate processing (shorter for testing)
    delay = random.uniform(5, 15)
    await asyncio.sleep(delay)
    
    logger = get_logger(__name__)
    
    try:
        # Get a fresh database session for the background task
        from data.database import db_manager
        db = db_manager.get_session()
        
        # Fetch the experiment
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        
        if not experiment:
            logger.warning(f"Experiment {experiment_id} not found for completion")
            return
            
        if experiment.status != ExperimentStatus.RUNNING:
            logger.info(f"Experiment {experiment_id} is not running (status: {experiment.status}), skipping completion")
            return
        
        # Simulate successful completion
        experiment.status = ExperimentStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        
        # Add completion metadata
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["completed_at"] = experiment.completed_at.isoformat()
        experiment.experiment_metadata["simulation_duration_seconds"] = delay
        experiment.experiment_metadata["simulated_result"] = f"k={experiment.parameters.get('k', 0)} processed successfully"
        
        db.commit()
        db.refresh(experiment)
        
        logger.info(
            f"Experiment {experiment.id} simulation completed successfully",
            extra_fields={
                'status': experiment.status,
                'duration_seconds': delay
            }
        )
        
        # Broadcast completion via WebSocket
        try:
            await connection_manager.broadcast_experiment_status(
                experiment.id,
                experiment.status,
                {
                    "completed_at": experiment.completed_at.isoformat(),
                    "duration_seconds": (experiment.completed_at - experiment.started_at).total_seconds(),
                    "simulated_result": experiment.experiment_metadata.get("simulated_result"),
                    "simulation_note": "Experiment completed via simulation"
                }
            )
        except Exception as ws_error:
            logger.error(f"Failed to broadcast completion for experiment {experiment_id}: {str(ws_error)}")
        
    except Exception as e:
        logger.error(
            f"Failed to complete simulated experiment {experiment_id}: {str(e)}",
            extra_fields={'error': str(e)}
        )
    finally:
        if 'db' in locals():
            db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger = get_logger(__name__)
    logger.info("Starting Mini SDL Platform API server...")
    
    # Setup structured logging
    setup_logging(service_name='sdl-api', log_level='INFO', use_json=True)
    
    # Create database tables
    try:
        db_manager.create_all_tables()
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Mini SDL Platform API server...")

# Create FastAPI application
app = FastAPI(
    title="Mini SDL Platform API",
    description="API server for the Mini Self-Driving Laboratory Platform",
    version="0.1.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:80"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware for correlation ID and request tracking
@app.middleware("http")
async def add_correlation_id_middleware(request: Request, call_next):
    """
    Middleware to add correlation ID to requests and track metrics.
    """
    # Get or generate correlation ID
    correlation_id = request.headers.get('X-Correlation-ID')
    if not correlation_id:
        correlation_id = set_correlation_id()
    else:
        set_correlation_id(correlation_id)
    
    # Track request start time
    start_time = time.time()
    
    # Get logger
    logger = get_logger(__name__)
    
    # Log request
    logger.info(
        f"Request started: {request.method} {request.url.path}",
        extra_fields={
            'method': request.method,
            'path': request.url.path,
            'client_host': request.client.host if request.client else None
        }
    )
    
    # Process request
    try:
        response = await call_next(request)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Track metrics
        api_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)
        
        api_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status='success'
        ).inc()
        
        # Add correlation ID to response headers
        response.headers['X-Correlation-ID'] = get_correlation_id()
        
        # Log response
        logger.info(
            f"Request completed: {request.method} {request.url.path}",
            extra_fields={
                'method': request.method,
                'path': request.url.path,
                'status_code': response.status_code,
                'duration_seconds': duration
            }
        )
        
        return response
        
    except Exception as e:
        # Calculate duration
        duration = time.time() - start_time
        
        # Track error metrics
        api_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status='error'
        ).inc()
        
        # Log error
        logger.error(
            f"Request failed: {request.method} {request.url.path}",
            extra_fields={
                'method': request.method,
                'path': request.url.path,
                'error': str(e),
                'duration_seconds': duration
            }
        )
        
        raise

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Mini SDL Platform API",
        "version": "0.1.0",
        "status": "running"
    }

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """
    Comprehensive health check endpoint.
    
    Requirements: 6.5 - Expose metrics and logs for observability tools
    """
    logger = get_logger(__name__)
    logger.info("Health check requested")
    
    try:
        health_result = await health_checker.perform_health_check(
            db_session=db,
            connection_manager=connection_manager,
            check_airflow=False,  # Temporarily disabled due to Airflow configuration issues
            check_resources=True
        )
        
        if health_result['status'] == 'unhealthy':
            raise HTTPException(status_code=503, detail=health_result)
        
        return health_result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail={
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            }
        )

@app.get("/health/live")
async def liveness_probe():
    """
    Kubernetes liveness probe endpoint.
    
    Requirements: 6.5 - Health check endpoints
    """
    return await health_checker.liveness_probe()

@app.get("/health/ready")
async def readiness_probe(db: Session = Depends(get_db)):
    """
    Kubernetes readiness probe endpoint.
    
    Requirements: 6.5 - Health check endpoints
    """
    result = await health_checker.readiness_probe(db_session=db)
    
    if result['status'] != 'ready':
        raise HTTPException(status_code=503, detail=result)
    
    return result

@app.get("/metrics", response_class=PlainTextResponse)
async def metrics_endpoint():
    """
    Prometheus metrics endpoint.
    
    Requirements: 6.5 - Prometheus metrics endpoints
    """
    metrics_data, content_type = get_metrics()
    return Response(content=metrics_data, media_type=content_type)

@app.get("/monitoring/performance")
async def get_performance_stats():
    """
    Get performance monitoring statistics.
    
    Requirements: 6.5 - Performance monitoring for experiment execution
    """
    logger = get_logger(__name__)
    logger.info("Performance statistics requested")
    
    return {
        'overall_statistics': performance_monitor.get_overall_statistics(),
        'recent_experiments': performance_monitor.get_recent_experiments(limit=10),
        'slow_experiments': performance_monitor.get_slow_experiments(threshold_seconds=5.0, limit=10)
    }

@app.get("/monitoring/performance/{experiment_id}")
async def get_experiment_performance(experiment_id: UUID):
    """
    Get performance metrics for a specific experiment.
    
    Requirements: 6.5 - Performance monitoring for experiment execution
    """
    logger = get_logger(__name__)
    logger.info(f"Performance metrics requested for experiment {experiment_id}")
    
    # Check active experiments
    perf = performance_monitor.get_experiment(str(experiment_id))
    if perf:
        return {
            'status': 'active',
            'performance': perf.to_dict()
        }
    
    # Check completed experiments
    for exp in performance_monitor.completed_experiments:
        if exp.experiment_id == str(experiment_id):
            return {
                'status': 'completed',
                'performance': exp.to_dict()
            }
    
    raise HTTPException(
        status_code=404,
        detail=f"Performance data not found for experiment {experiment_id}"
    )

# Experiment Management Endpoints

@app.post("/experiments", response_model=ExperimentResponse, status_code=201)
async def create_experiment(
    experiment_data: ExperimentCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Create a new experiment with parameter validation.
    
    Requirements: 1.1 - Create experiment record and initiate execution
    """
    logger = get_logger(__name__)
    logger.info(
        "Creating new experiment",
        extra_fields={
            'experiment_type': experiment_data.experiment_type,
            'parameters': experiment_data.parameters
        }
    )
    
    try:
        # Create new experiment instance
        experiment = Experiment(
            experiment_type=experiment_data.experiment_type,
            parameters=experiment_data.parameters,
            created_by=experiment_data.created_by,
            status=ExperimentStatus.PENDING
        )
        
        # Add to database
        db.add(experiment)
        db.commit()
        db.refresh(experiment)
        
        # Track metrics
        experiments_created_total.labels(
            experiment_type=experiment_data.experiment_type
        ).inc()
        experiments_active.inc()
        
        # Start performance monitoring
        perf = performance_monitor.start_experiment(str(experiment.id))
        perf.start_phase('creation', {'experiment_type': experiment_data.experiment_type})
        perf.complete_phase('creation')
        
        # For development: Skip Airflow workflow and simulate successful execution
        # TODO: Re-enable Airflow integration once authentication is properly configured
        logger.info(
            f"Simulating workflow execution for experiment {experiment.id} (Airflow temporarily disabled)",
            extra_fields={'experiment_type': experiment.experiment_type}
        )
        
        perf.start_phase('workflow_simulation')
        
        # Simulate successful workflow execution
        experiment.status = ExperimentStatus.RUNNING
        experiment.started_at = datetime.utcnow()
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["simulated_execution"] = True
        experiment.experiment_metadata["note"] = "Airflow workflow temporarily disabled for development"
        
        db.commit()
        db.refresh(experiment)
        
        perf.complete_phase('workflow_simulation')
        
        # Schedule automatic completion using FastAPI BackgroundTasks
        background_tasks.add_task(simulate_experiment_completion_sync, str(experiment.id))
        
        logger.info(
            f"Experiment {experiment.id} simulation started successfully with background completion scheduled",
            extra_fields={'status': experiment.status}
        )
        
        # Broadcast experiment creation via WebSocket
        await connection_manager.broadcast_experiment_status(
            experiment.id,
            experiment.status,
            {
                "experiment_type": experiment.experiment_type,
                "parameters": experiment.parameters,
                "created_by": experiment.created_by,
                "created_at": experiment.created_at.isoformat(),
                "workflow_triggered": experiment.status == ExperimentStatus.RUNNING,
                "auto_completion_scheduled": True
            }
        )
        
        logger.info(
            f"Experiment {experiment.id} created successfully",
            extra_fields={'status': experiment.status}
        )
        
        return experiment
        
    except Exception as e:
        db.rollback()
        logger.error(
            "Failed to create experiment",
            extra_fields={'error': str(e)}
        )
        raise HTTPException(
            status_code=400,
            detail=f"Failed to create experiment: {str(e)}"
        )

@app.get("/experiments", response_model=List[ExperimentResponse])
async def list_experiments(
    status: Optional[ExperimentStatus] = Query(None, description="Filter by experiment status"),
    experiment_type: Optional[str] = Query(None, description="Filter by experiment type"),
    created_by: Optional[str] = Query(None, description="Filter by creator"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of experiments to return"),
    offset: int = Query(0, ge=0, description="Number of experiments to skip"),
    db: Session = Depends(get_db)
):
    """
    List experiments with optional filtering and pagination.
    
    Requirements: 1.4 - Return current execution state and progress information
    """
    query = db.query(Experiment)
    
    # Apply filters
    if status:
        query = query.filter(Experiment.status == status)
    if experiment_type:
        query = query.filter(Experiment.experiment_type == experiment_type)
    if created_by:
        query = query.filter(Experiment.created_by == created_by)
    
    # Apply pagination and ordering (most recent first)
    experiments = query.order_by(desc(Experiment.created_at)).offset(offset).limit(limit).all()
    
    return experiments

@app.get("/experiments/history")
async def get_experiment_history(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of experiments to return"),
    offset: int = Query(0, ge=0, description="Number of experiments to skip"),
    db: Session = Depends(get_db)
):
    """
    Retrieve experiment history in chronological order with results.
    
    Requirements: 4.6 - Display chronological list of past experiments with parameters, results, and timestamps
    """
    experiments = (
        db.query(Experiment)
        .order_by(asc(Experiment.created_at))  # Chronological order (oldest first)
        .offset(offset)
        .limit(limit)
        .all()
    )
    
    # Build response with results included
    result = []
    for experiment in experiments:
        experiment_data = {
            "id": str(experiment.id),
            "experiment_type": experiment.experiment_type,
            "parameters": experiment.parameters,
            "status": experiment.status,
            "created_at": experiment.created_at.isoformat(),
            "started_at": experiment.started_at.isoformat() if experiment.started_at else None,
            "completed_at": experiment.completed_at.isoformat() if experiment.completed_at else None,
            "created_by": experiment.created_by,
            "version": experiment.version,
            "experiment_metadata": experiment.experiment_metadata or {}
        }
        
        # Add result if it exists
        experiment_result = db.query(ExperimentResult).filter(
            ExperimentResult.experiment_id == experiment.id
        ).first()
        
        if experiment_result:
            experiment_data["result"] = {
                "id": str(experiment_result.id),
                "experiment_id": str(experiment_result.experiment_id),
                "input_parameter_k": float(experiment_result.input_parameter_k),
                "result_value": float(experiment_result.result_value),
                "execution_time": float(experiment_result.execution_time),
                "metadata": experiment_result.result_metadata or {},
                "created_at": experiment_result.created_at.isoformat()
            }
        else:
            experiment_data["result"] = None
            
        result.append(experiment_data)
    
    return result

@app.get("/experiments/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Retrieve a specific experiment by ID.
    
    Requirements: 1.4 - Return current execution state and progress information
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    return experiment

@app.get("/experiments/{experiment_id}/result")
async def get_experiment_result(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Retrieve the result for a specific experiment.
    
    Requirements: Visualization support for experiment results
    """
    # Check if experiment exists
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    # Get the experiment result
    result = db.query(ExperimentResult).filter(
        ExperimentResult.experiment_id == experiment_id
    ).first()
    
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No result found for experiment {experiment_id}"
        )
    
    return {
        "id": str(result.id),
        "experiment_id": str(result.experiment_id),
        "input_parameter_k": float(result.input_parameter_k),
        "result_value": float(result.result_value),
        "execution_time": float(result.execution_time),
        "metadata": result.result_metadata,
        "created_at": result.created_at.isoformat()
    }

@app.patch("/experiments/{experiment_id}", response_model=ExperimentResponse)
async def update_experiment(
    experiment_id: UUID,
    update_data: ExperimentUpdate,
    db: Session = Depends(get_db)
):
    """
    Update experiment status and metadata.
    
    Requirements: 1.4 - Return current execution state and progress information
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    try:
        # Store old status for comparison
        old_status = experiment.status
        
        # Update fields if provided
        if update_data.status is not None:
            experiment.status = update_data.status
        if update_data.started_at is not None:
            experiment.started_at = update_data.started_at
        if update_data.completed_at is not None:
            experiment.completed_at = update_data.completed_at
        if update_data.experiment_metadata is not None:
            experiment.experiment_metadata = update_data.experiment_metadata
        
        db.commit()
        db.refresh(experiment)
        
        # Broadcast status update if status changed
        if update_data.status is not None and old_status != experiment.status:
            additional_data = {
                "old_status": old_status,
                "new_status": experiment.status,
                "updated_at": datetime.utcnow().isoformat()
            }
            
            if experiment.started_at:
                additional_data["started_at"] = experiment.started_at.isoformat()
            if experiment.completed_at:
                additional_data["completed_at"] = experiment.completed_at.isoformat()
            
            await connection_manager.broadcast_experiment_status(
                experiment.id,
                experiment.status,
                additional_data
            )
        
        return experiment
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=f"Failed to update experiment: {str(e)}"
        )

@app.post("/experiments/{experiment_id}/complete", response_model=ExperimentResponse)
async def complete_experiment(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Manually complete a running experiment (for development/testing).
    
    Requirements: Development helper for simulated execution
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    # Check if experiment can be completed
    if experiment.status != ExperimentStatus.RUNNING:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot complete experiment in {experiment.status} status"
        )
    
    try:
        # Store old status
        old_status = experiment.status
        
        # Update experiment status to completed
        experiment.status = ExperimentStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        
        # Calculate result using the formula: result = 3k + 6
        k_value = float(experiment.parameters.get('k', 0))
        result_value = 3 * k_value + 6
        execution_time = (experiment.completed_at - experiment.started_at).total_seconds()
        
        # Create experiment result
        experiment_result = ExperimentResult(
            experiment_id=experiment.id,
            input_parameter_k=k_value,
            result_value=result_value,
            execution_time=execution_time,
            result_metadata={
                "formula": "3k + 6",
                "completion_method": "manual"
            }
        )
        db.add(experiment_result)
        
        # Add completion metadata
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["completed_at"] = experiment.completed_at.isoformat()
        experiment.experiment_metadata["completion_method"] = "manual"
        experiment.experiment_metadata["simulated_result"] = f"k={k_value} -> result={result_value}"
        
        db.commit()
        db.refresh(experiment)
        db.refresh(experiment_result)
        
        # Broadcast completion via WebSocket
        await connection_manager.broadcast_experiment_status(
            experiment.id,
            experiment.status,
            {
                "old_status": old_status,
                "completed_at": experiment.completed_at.isoformat(),
                "duration_seconds": (experiment.completed_at - experiment.started_at).total_seconds(),
                "simulated_result": experiment.experiment_metadata.get("simulated_result"),
                "completion_method": "manual"
            }
        )
        
        return experiment
        
    except Exception as e:
        db.rollback()
        
        # Broadcast error notification
        await connection_manager.broadcast_error_notification(
            f"Failed to complete experiment: {str(e)}",
            error_type="completion_error",
            experiment_id=experiment_id
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to complete experiment: {str(e)}"
        )

@app.post("/experiments/{experiment_id}/terminate", response_model=ExperimentResponse)
async def terminate_experiment(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Terminate a running experiment.
    
    Requirements: 7.5 - Safely stop execution and preserve partial results
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    # Check if experiment can be terminated
    if experiment.status in [ExperimentStatus.COMPLETED, ExperimentStatus.FAILED, ExperimentStatus.CANCELLED]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot terminate experiment in {experiment.status} status"
        )
    
    try:
        # Store old status
        old_status = experiment.status
        
        # Update experiment status to cancelled
        experiment.status = ExperimentStatus.CANCELLED
        experiment.completed_at = datetime.utcnow()
        
        # Add termination metadata
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["terminated_at"] = datetime.utcnow().isoformat()
        experiment.experiment_metadata["termination_reason"] = "user_requested"
        
        db.commit()
        db.refresh(experiment)
        
        # Broadcast termination via WebSocket
        await connection_manager.broadcast_experiment_status(
            experiment.id,
            experiment.status,
            {
                "old_status": old_status,
                "termination_reason": "user_requested",
                "terminated_at": experiment.completed_at.isoformat(),
                "partial_results_preserved": True
            }
        )
        
        return experiment
        
    except Exception as e:
        db.rollback()
        
        # Broadcast error notification
        await connection_manager.broadcast_error_notification(
            f"Failed to terminate experiment: {str(e)}",
            error_type="termination_error",
            experiment_id=experiment_id
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to terminate experiment: {str(e)}"
        )

# Workflow Management Endpoints

@app.get("/experiments/{experiment_id}/workflow")
async def get_experiment_workflow_status(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get detailed workflow status for an experiment.
    
    Requirements: 2.1, 2.3 - Workflow execution and monitoring
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    try:
        # Get workflow status from Airflow
        dag_runs = check_experiment_status(experiment_id)
        
        return {
            "experiment_id": experiment_id,
            "workflow_runs": dag_runs,
            "total_runs": len(dag_runs),
            "latest_run": dag_runs[0] if dag_runs else None
        }
        
    except AirflowClientError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Failed to get workflow status: {str(e)}"
        )

@app.post("/experiments/{experiment_id}/workflow/retry")
async def retry_experiment_workflow(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Retry a failed experiment workflow.
    
    Requirements: 2.2 - Retry logic with exponential backoff
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    # Check if experiment can be retried
    if experiment.status not in [ExperimentStatus.FAILED, ExperimentStatus.CANCELLED]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot retry experiment in {experiment.status} status"
        )
    
    try:
        # Reset experiment status
        experiment.status = ExperimentStatus.PENDING
        experiment.started_at = None
        experiment.completed_at = None
        
        # Update metadata
        if not experiment.experiment_metadata:
            experiment.experiment_metadata = {}
        experiment.experiment_metadata["retry_requested_at"] = datetime.utcnow().isoformat()
        
        db.commit()
        db.refresh(experiment)
        
        # Trigger new workflow
        dag_run_info = trigger_experiment_workflow(
            experiment_id=experiment.id,
            parameters=experiment.parameters,
            experiment_type=experiment.experiment_type,
            created_by=experiment.created_by
        )
        
        # Update experiment status
        experiment.status = ExperimentStatus.RUNNING
        experiment.started_at = datetime.utcnow()
        experiment.experiment_metadata["retry_dag_run"] = dag_run_info
        
        db.commit()
        db.refresh(experiment)
        
        # Broadcast retry notification
        await connection_manager.broadcast_experiment_status(
            experiment.id,
            experiment.status,
            {
                "action": "retry",
                "retry_requested_at": experiment.experiment_metadata["retry_requested_at"],
                "new_dag_run": dag_run_info
            }
        )
        
        return {
            "status": "success",
            "message": "Experiment workflow retry initiated",
            "experiment_id": experiment_id,
            "dag_run_info": dag_run_info
        }
        
    except AirflowClientError as e:
        # If retry fails, mark experiment as failed again
        experiment.status = ExperimentStatus.FAILED
        experiment.completed_at = datetime.utcnow()
        experiment.experiment_metadata["retry_error"] = str(e)
        
        db.commit()
        
        await connection_manager.broadcast_error_notification(
            f"Failed to retry workflow: {str(e)}",
            error_type="workflow_retry_error",
            experiment_id=experiment_id
        )
        
        raise HTTPException(
            status_code=503,
            detail=f"Failed to retry workflow: {str(e)}"
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retry experiment: {str(e)}"
        )

@app.get("/experiments/{experiment_id}/status")
async def get_experiment_status(
    experiment_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get detailed status information for an experiment.
    
    Requirements: 1.4 - Return current execution state and progress information
    """
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    # Calculate execution time if applicable
    execution_time = None
    if experiment.started_at:
        end_time = experiment.completed_at or datetime.utcnow()
        execution_time = (end_time - experiment.started_at).total_seconds()
    
    # Get result count
    result_count = db.query(ExperimentResult).filter(
        ExperimentResult.experiment_id == experiment_id
    ).count()
    
    # Get workflow status from Airflow if available
    workflow_status = None
    try:
        dag_runs = check_experiment_status(experiment_id)
        if dag_runs:
            # Get the most recent DAG run
            latest_run = dag_runs[0]
            workflow_status = {
                "dag_run_id": latest_run.get("dag_run_id"),
                "state": latest_run.get("state"),
                "start_date": latest_run.get("start_date"),
                "end_date": latest_run.get("end_date"),
                "execution_date": latest_run.get("execution_date")
            }
    except AirflowClientError as e:
        # If Airflow is not available, continue without workflow status
        workflow_status = {"error": f"Airflow unavailable: {str(e)}"}
    
    return {
        "experiment_id": experiment.id,
        "status": experiment.status,
        "created_at": experiment.created_at,
        "started_at": experiment.started_at,
        "completed_at": experiment.completed_at,
        "execution_time_seconds": execution_time,
        "result_count": result_count,
        "parameters": experiment.parameters,
        "metadata": experiment.experiment_metadata,
        "workflow_status": workflow_status
    }

# WebSocket Endpoints

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, client_id: Optional[str] = None):
    """
    Main WebSocket endpoint for real-time updates.
    
    Requirements: 7.1 - WebSocket connections for live progress updates
    """
    await connection_manager.connect(websocket, client_id)
    
    try:
        while True:
            # Listen for client messages
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await handle_websocket_message(websocket, message)
            except json.JSONDecodeError:
                await connection_manager.broadcast_error_notification(
                    "Invalid JSON message format",
                    error_type="client_error"
                )
            except Exception as e:
                await connection_manager.broadcast_error_notification(
                    f"Error processing message: {str(e)}",
                    error_type="server_error"
                )
                
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)

@app.websocket("/ws/experiment/{experiment_id}")
async def experiment_websocket_endpoint(websocket: WebSocket, experiment_id: UUID, client_id: Optional[str] = None):
    """
    WebSocket endpoint for experiment-specific updates.
    
    Requirements: 7.1, 7.2 - Experiment-specific real-time updates
    """
    await connection_manager.connect(websocket, client_id)
    await connection_manager.subscribe_to_experiment(websocket, experiment_id)
    
    try:
        while True:
            # Listen for client messages
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await handle_websocket_message(websocket, message, experiment_id)
            except json.JSONDecodeError:
                await connection_manager.broadcast_error_notification(
                    "Invalid JSON message format",
                    error_type="client_error",
                    experiment_id=experiment_id
                )
            except Exception as e:
                await connection_manager.broadcast_error_notification(
                    f"Error processing message: {str(e)}",
                    error_type="server_error",
                    experiment_id=experiment_id
                )
                
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)

async def handle_websocket_message(websocket: WebSocket, message: dict, experiment_id: Optional[UUID] = None):
    """
    Handle incoming WebSocket messages from clients.
    
    Requirements: 7.1, 7.2 - Handle client interactions and subscriptions
    """
    message_type = message.get("type")
    
    if message_type == "subscribe_experiment":
        exp_id = UUID(message.get("experiment_id"))
        await connection_manager.subscribe_to_experiment(websocket, exp_id)
        
    elif message_type == "unsubscribe_experiment":
        exp_id = UUID(message.get("experiment_id"))
        await connection_manager.unsubscribe_from_experiment(websocket, exp_id)
        
    elif message_type == "ping":
        # Respond to ping with pong
        await websocket.send_text(json.dumps({
            "type": "pong",
            "timestamp": datetime.utcnow().isoformat()
        }))
        
    else:
        await connection_manager.broadcast_error_notification(
            f"Unknown message type: {message_type}",
            error_type="client_error",
            experiment_id=experiment_id
        )

@app.get("/ws/stats")
async def get_websocket_stats():
    """
    Get WebSocket connection statistics.
    
    Requirements: 7.1 - Connection monitoring and management
    """
    return connection_manager.get_connection_stats()

# Utility endpoints for WebSocket functionality

@app.post("/experiments/{experiment_id}/progress")
async def update_experiment_progress(
    experiment_id: UUID,
    progress_data: dict,
    db: Session = Depends(get_db)
):
    """
    Update experiment progress and broadcast to WebSocket clients.
    
    Requirements: 7.1, 7.4 - Update progress indicators and estimated completion times
    """
    # Verify experiment exists
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    try:
        # Extract progress data
        progress_percentage = progress_data.get("progress_percentage", 0.0)
        current_step = progress_data.get("current_step", "Unknown")
        estimated_completion = progress_data.get("estimated_completion")
        
        # Parse estimated completion if provided
        estimated_completion_dt = None
        if estimated_completion:
            try:
                estimated_completion_dt = datetime.fromisoformat(estimated_completion.replace('Z', '+00:00'))
            except ValueError:
                pass
        
        # Broadcast progress update
        await connection_manager.broadcast_experiment_progress(
            experiment_id,
            progress_percentage,
            current_step,
            estimated_completion_dt,
            progress_data.get("additional_data", {})
        )
        
        return {
            "status": "success",
            "message": "Progress update broadcasted",
            "experiment_id": experiment_id,
            "progress_percentage": progress_percentage,
            "current_step": current_step
        }
        
    except Exception as e:
        await connection_manager.broadcast_error_notification(
            f"Failed to update progress: {str(e)}",
            error_type="progress_update_error",
            experiment_id=experiment_id
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update progress: {str(e)}"
        )

@app.post("/experiments/{experiment_id}/error")
async def report_experiment_error(
    experiment_id: UUID,
    error_data: dict,
    db: Session = Depends(get_db)
):
    """
    Report an experiment error and broadcast to WebSocket clients.
    
    Requirements: 7.3 - Send real-time notifications for critical errors
    """
    # Verify experiment exists
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    
    if not experiment:
        raise HTTPException(
            status_code=404,
            detail=f"Experiment with ID {experiment_id} not found"
        )
    
    try:
        error_message = error_data.get("error_message", "Unknown error occurred")
        error_type = error_data.get("error_type", "experiment_error")
        
        # Broadcast error notification
        await connection_manager.broadcast_error_notification(
            error_message,
            error_type,
            experiment_id,
            error_data.get("additional_data", {})
        )
        
        return {
            "status": "success",
            "message": "Error notification broadcasted",
            "experiment_id": experiment_id,
            "error_message": error_message,
            "error_type": error_type
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to report error: {str(e)}"
        )

@app.post("/experiments/complete-old")
async def complete_old_running_experiments(
    min_age_seconds: int = Query(10, description="Minimum age in seconds for experiments to be completed"),
    db: Session = Depends(get_db)
):
    """
    Complete running experiments that are older than the specified age.
    
    Args:
        min_age_seconds: Minimum age in seconds for experiments to be auto-completed
    """
    logger = get_logger(__name__)
    
    try:
        from datetime import timedelta, timezone
        
        # Calculate the cutoff time (use timezone-naive datetime to match database)
        cutoff_time = datetime.utcnow() - timedelta(seconds=min_age_seconds)
        
        # Find running experiments older than the cutoff
        old_running_experiments = db.query(Experiment).filter(
            Experiment.status == ExperimentStatus.RUNNING,
            Experiment.started_at < cutoff_time
        ).all()
        
        completed_count = 0
        completed_experiments = []
        
        for experiment in old_running_experiments:
            # Update experiment status to completed
            old_status = experiment.status
            experiment.status = ExperimentStatus.COMPLETED
            experiment.completed_at = datetime.utcnow()
            
            # Calculate age
            age_seconds = (experiment.completed_at - experiment.started_at).total_seconds()
            
            # Add completion metadata
            if not experiment.experiment_metadata:
                experiment.experiment_metadata = {}
            experiment.experiment_metadata["completed_at"] = experiment.completed_at.isoformat()
            experiment.experiment_metadata["completion_method"] = "auto_age_based"
            experiment.experiment_metadata["simulated_result"] = f"k={experiment.parameters.get('k', 0)} processed successfully"
            experiment.experiment_metadata["age_at_completion_seconds"] = age_seconds
            
            completed_count += 1
            completed_experiments.append({
                "id": str(experiment.id),
                "age_seconds": age_seconds
            })
            
            logger.info(
                f"Auto-completed experiment {experiment.id} after {age_seconds:.1f} seconds",
                extra_fields={
                    'experiment_id': str(experiment.id),
                    'completion_method': 'auto_age_based',
                    'age_seconds': age_seconds
                }
            )
            
            # Broadcast completion via WebSocket
            try:
                await connection_manager.broadcast_experiment_status(
                    experiment.id,
                    experiment.status,
                    {
                        "old_status": old_status,
                        "completed_at": experiment.completed_at.isoformat(),
                        "duration_seconds": age_seconds,
                        "simulated_result": experiment.experiment_metadata.get("simulated_result"),
                        "completion_method": "auto_age_based"
                    }
                )
            except Exception as ws_error:
                logger.warning(f"Failed to broadcast completion for experiment {experiment.id}: {str(ws_error)}")
        
        db.commit()
        
        logger.info(
            f"Auto-completion batch completed: {completed_count} experiments",
            extra_fields={
                'completed_count': completed_count,
                'min_age_seconds': min_age_seconds
            }
        )
        
        return {
            "status": "success",
            "message": f"Completed {completed_count} old running experiments",
            "completed_count": completed_count,
            "min_age_seconds": min_age_seconds,
            "completed_experiments": completed_experiments
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to complete old experiments: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to complete old experiments: {str(e)}"
        )

@app.post("/experiments/complete-all")
async def complete_all_running_experiments(db: Session = Depends(get_db)):
    """
    Complete all running experiments (for development/testing).
    
    Requirements: Development helper for bulk completion
    """
    try:
        # Find all running experiments
        running_experiments = db.query(Experiment).filter(
            Experiment.status == ExperimentStatus.RUNNING
        ).all()
        
        completed_count = 0
        
        for experiment in running_experiments:
            # Update experiment status to completed
            experiment.status = ExperimentStatus.COMPLETED
            experiment.completed_at = datetime.utcnow()
            
            # Calculate result using the formula: result = 3k + 6
            k_value = float(experiment.parameters.get('k', 0))
            result_value = 3 * k_value + 6
            execution_time = (experiment.completed_at - experiment.started_at).total_seconds()
            
            # Create experiment result
            experiment_result = ExperimentResult(
                experiment_id=experiment.id,
                input_parameter_k=k_value,
                result_value=result_value,
                execution_time=execution_time,
                result_metadata={
                    "formula": "3k + 6",
                    "completion_method": "bulk_manual"
                }
            )
            db.add(experiment_result)
            
            # Add completion metadata
            if not experiment.experiment_metadata:
                experiment.experiment_metadata = {}
            experiment.experiment_metadata["completed_at"] = experiment.completed_at.isoformat()
            experiment.experiment_metadata["completion_method"] = "bulk_manual"
            experiment.experiment_metadata["simulated_result"] = f"k={k_value} -> result={result_value}"
            
            completed_count += 1
            
            # Broadcast completion via WebSocket
            try:
                await connection_manager.broadcast_experiment_status(
                    experiment.id,
                    experiment.status,
                    {
                        "old_status": "running",
                        "completed_at": experiment.completed_at.isoformat(),
                        "duration_seconds": (experiment.completed_at - experiment.started_at).total_seconds(),
                        "simulated_result": experiment.experiment_metadata.get("simulated_result"),
                        "completion_method": "bulk_manual"
                    }
                )
            except Exception as ws_error:
                # Continue even if WebSocket broadcast fails
                pass
        
        db.commit()
        
        return {
            "status": "success",
            "message": f"Completed {completed_count} running experiments",
            "completed_count": completed_count
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to complete experiments: {str(e)}"
        )

@app.post("/ws/heartbeat")
async def send_heartbeat():
    """
    Send heartbeat to all WebSocket connections.
    
    Requirements: 7.1 - Maintain WebSocket connections
    """
    try:
        await connection_manager.send_heartbeat()
        return {
            "status": "success",
            "message": "Heartbeat sent to all connections",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to send heartbeat: {str(e)}"
        )

@app.post("/experiments/backfill-results")
async def backfill_experiment_results(db: Session = Depends(get_db)):
    """
    Create results for completed experiments that don't have results yet.
    
    Requirements: Development helper for visualization support
    """
    try:
        # Find completed experiments without results
        completed_experiments = db.query(Experiment).filter(
            Experiment.status == ExperimentStatus.COMPLETED
        ).all()
        
        created_count = 0
        
        for experiment in completed_experiments:
            # Check if result already exists
            existing_result = db.query(ExperimentResult).filter(
                ExperimentResult.experiment_id == experiment.id
            ).first()
            
            if existing_result:
                continue  # Skip if result already exists
            
            # Calculate result using the formula: result = 3k + 6
            k_value = float(experiment.parameters.get('k', 0))
            result_value = 3 * k_value + 6
            
            # Calculate execution time
            execution_time = 0.0
            if experiment.started_at and experiment.completed_at:
                execution_time = (experiment.completed_at - experiment.started_at).total_seconds()
            
            # Create experiment result
            experiment_result = ExperimentResult(
                experiment_id=experiment.id,
                input_parameter_k=k_value,
                result_value=result_value,
                execution_time=execution_time,
                result_metadata={
                    "formula": "3k + 6",
                    "completion_method": "backfill",
                    "backfilled_at": datetime.utcnow().isoformat()
                },
                created_at=experiment.completed_at or experiment.created_at
            )
            db.add(experiment_result)
            created_count += 1
        
        db.commit()
        
        return {
            "status": "success",
            "message": f"Created results for {created_count} experiments",
            "created_count": created_count
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to backfill results: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)