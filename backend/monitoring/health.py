"""
Health check endpoints and utilities for Mini SDL Platform.

This module provides:
- Comprehensive health checks for all system components
- Dependency health monitoring (database, Airflow, etc.)
- Readiness and liveness probes for Kubernetes
- Detailed health status reporting
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
import asyncio
import time

from sqlalchemy import text
from sqlalchemy.orm import Session


class HealthStatus(str, Enum):
    """Health status enumeration."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ComponentHealth:
    """
    Health status for a system component.
    """
    
    def __init__(
        self,
        name: str,
        status: HealthStatus,
        message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        response_time_ms: Optional[float] = None
    ):
        """
        Initialize component health.
        
        Args:
            name: Component name
            status: Health status
            message: Optional status message
            details: Optional additional details
            response_time_ms: Response time in milliseconds
        """
        self.name = name
        self.status = status
        self.message = message or f"{name} is {status.value}"
        self.details = details or {}
        self.response_time_ms = response_time_ms
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary representation.
        
        Returns:
            Dict[str, Any]: Dictionary representation
        """
        return {
            'name': self.name,
            'status': self.status.value,
            'message': self.message,
            'details': self.details,
            'response_time_ms': self.response_time_ms,
            'timestamp': self.timestamp.isoformat() + 'Z'
        }


class HealthChecker:
    """
    Health checker for system components.
    """
    
    def __init__(self):
        """Initialize health checker."""
        self.checks: List[ComponentHealth] = []
    
    async def check_database(self, db_session: Session) -> ComponentHealth:
        """
        Check database health.
        
        Args:
            db_session: Database session
            
        Returns:
            ComponentHealth: Database health status
        """
        start_time = time.time()
        
        try:
            # Execute simple query to check connection
            result = db_session.execute(text("SELECT 1"))
            result.fetchone()
            
            # Check connection pool status
            engine = db_session.get_bind()
            pool = engine.pool
            
            response_time_ms = (time.time() - start_time) * 1000
            
            return ComponentHealth(
                name='database',
                status=HealthStatus.HEALTHY,
                message='Database connection is healthy',
                details={
                    'pool_size': pool.size(),
                    'checked_out_connections': pool.checkedout(),
                    'overflow': pool.overflow(),
                    'checked_in_connections': pool.checkedin()
                },
                response_time_ms=response_time_ms
            )
            
        except Exception as e:
            response_time_ms = (time.time() - start_time) * 1000
            return ComponentHealth(
                name='database',
                status=HealthStatus.UNHEALTHY,
                message=f'Database connection failed: {str(e)}',
                details={'error': str(e)},
                response_time_ms=response_time_ms
            )
    
    async def check_airflow(self, airflow_url: str = 'http://airflow-webserver:8080') -> ComponentHealth:
        """
        Check Airflow health.
        
        Args:
            airflow_url: Airflow webserver URL
            
        Returns:
            ComponentHealth: Airflow health status
        """
        start_time = time.time()
        
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f'{airflow_url}/health',
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    response_time_ms = (time.time() - start_time) * 1000
                    
                    if response.status == 200:
                        data = await response.json()
                        return ComponentHealth(
                            name='airflow',
                            status=HealthStatus.HEALTHY,
                            message='Airflow is healthy',
                            details=data,
                            response_time_ms=response_time_ms
                        )
                    else:
                        return ComponentHealth(
                            name='airflow',
                            status=HealthStatus.DEGRADED,
                            message=f'Airflow returned status {response.status}',
                            details={'status_code': response.status},
                            response_time_ms=response_time_ms
                        )
                        
        except asyncio.TimeoutError:
            response_time_ms = (time.time() - start_time) * 1000
            return ComponentHealth(
                name='airflow',
                status=HealthStatus.UNHEALTHY,
                message='Airflow health check timed out',
                details={'error': 'timeout'},
                response_time_ms=response_time_ms
            )
        except Exception as e:
            response_time_ms = (time.time() - start_time) * 1000
            return ComponentHealth(
                name='airflow',
                status=HealthStatus.UNHEALTHY,
                message=f'Airflow health check failed: {str(e)}',
                details={'error': str(e)},
                response_time_ms=response_time_ms
            )
    
    async def check_websocket_manager(self, connection_manager) -> ComponentHealth:
        """
        Check WebSocket manager health.
        
        Args:
            connection_manager: WebSocket connection manager instance
            
        Returns:
            ComponentHealth: WebSocket manager health status
        """
        start_time = time.time()
        
        try:
            stats = connection_manager.get_connection_stats()
            response_time_ms = (time.time() - start_time) * 1000
            
            # Consider degraded if too many connections
            max_connections = 1000
            active_connections = stats.get('active_connections', 0)
            
            if active_connections > max_connections * 0.9:
                status = HealthStatus.DEGRADED
                message = f'WebSocket connections near capacity: {active_connections}/{max_connections}'
            else:
                status = HealthStatus.HEALTHY
                message = 'WebSocket manager is healthy'
            
            return ComponentHealth(
                name='websocket_manager',
                status=status,
                message=message,
                details=stats,
                response_time_ms=response_time_ms
            )
            
        except Exception as e:
            response_time_ms = (time.time() - start_time) * 1000
            return ComponentHealth(
                name='websocket_manager',
                status=HealthStatus.UNHEALTHY,
                message=f'WebSocket manager check failed: {str(e)}',
                details={'error': str(e)},
                response_time_ms=response_time_ms
            )
    
    async def check_system_resources(self) -> ComponentHealth:
        """
        Check system resource usage.
        
        Returns:
            ComponentHealth: System resources health status
        """
        start_time = time.time()
        
        try:
            import psutil
            
            # Get CPU usage
            cpu_percent = psutil.cpu_percent(interval=0.1)
            
            # Get memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Get disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            response_time_ms = (time.time() - start_time) * 1000
            
            # Determine status based on resource usage
            if cpu_percent > 90 or memory_percent > 90 or disk_percent > 90:
                status = HealthStatus.UNHEALTHY
                message = 'System resources critically high'
            elif cpu_percent > 75 or memory_percent > 75 or disk_percent > 75:
                status = HealthStatus.DEGRADED
                message = 'System resources elevated'
            else:
                status = HealthStatus.HEALTHY
                message = 'System resources normal'
            
            return ComponentHealth(
                name='system_resources',
                status=status,
                message=message,
                details={
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory_percent,
                    'memory_available_mb': memory.available / (1024 * 1024),
                    'disk_percent': disk_percent,
                    'disk_free_gb': disk.free / (1024 * 1024 * 1024)
                },
                response_time_ms=response_time_ms
            )
            
        except ImportError:
            # psutil not available
            response_time_ms = (time.time() - start_time) * 1000
            return ComponentHealth(
                name='system_resources',
                status=HealthStatus.HEALTHY,
                message='System resource monitoring not available (psutil not installed)',
                details={'monitoring': 'disabled'},
                response_time_ms=response_time_ms
            )
        except Exception as e:
            response_time_ms = (time.time() - start_time) * 1000
            return ComponentHealth(
                name='system_resources',
                status=HealthStatus.DEGRADED,
                message=f'System resource check failed: {str(e)}',
                details={'error': str(e)},
                response_time_ms=response_time_ms
            )
    
    async def perform_health_check(
        self,
        db_session: Optional[Session] = None,
        connection_manager = None,
        check_airflow: bool = True,
        check_resources: bool = True
    ) -> Dict[str, Any]:
        """
        Perform comprehensive health check.
        
        Args:
            db_session: Database session (optional)
            connection_manager: WebSocket connection manager (optional)
            check_airflow: Whether to check Airflow health
            check_resources: Whether to check system resources
            
        Returns:
            Dict[str, Any]: Health check results
        """
        checks = []
        
        # Check database
        if db_session:
            db_health = await self.check_database(db_session)
            checks.append(db_health)
        
        # Check Airflow
        if check_airflow:
            airflow_health = await self.check_airflow()
            checks.append(airflow_health)
        
        # Check WebSocket manager
        if connection_manager:
            ws_health = await self.check_websocket_manager(connection_manager)
            checks.append(ws_health)
        
        # Check system resources
        if check_resources:
            resource_health = await self.check_system_resources()
            checks.append(resource_health)
        
        # Determine overall status
        statuses = [check.status for check in checks]
        if HealthStatus.UNHEALTHY in statuses:
            overall_status = HealthStatus.UNHEALTHY
        elif HealthStatus.DEGRADED in statuses:
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY
        
        return {
            'status': overall_status.value,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'checks': [check.to_dict() for check in checks],
            'summary': {
                'total_checks': len(checks),
                'healthy': sum(1 for c in checks if c.status == HealthStatus.HEALTHY),
                'degraded': sum(1 for c in checks if c.status == HealthStatus.DEGRADED),
                'unhealthy': sum(1 for c in checks if c.status == HealthStatus.UNHEALTHY)
            }
        }
    
    async def liveness_probe(self) -> Dict[str, Any]:
        """
        Kubernetes liveness probe - checks if the application is alive.
        
        Returns:
            Dict[str, Any]: Liveness status
        """
        return {
            'status': 'alive',
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }
    
    async def readiness_probe(
        self,
        db_session: Optional[Session] = None
    ) -> Dict[str, Any]:
        """
        Kubernetes readiness probe - checks if the application is ready to serve traffic.
        
        Args:
            db_session: Database session (optional)
            
        Returns:
            Dict[str, Any]: Readiness status
        """
        checks = []
        
        # Check database connection (critical for readiness)
        if db_session:
            db_health = await self.check_database(db_session)
            checks.append(db_health)
            
            if db_health.status == HealthStatus.UNHEALTHY:
                return {
                    'status': 'not_ready',
                    'reason': 'database_unavailable',
                    'timestamp': datetime.utcnow().isoformat() + 'Z',
                    'checks': [db_health.to_dict()]
                }
        
        return {
            'status': 'ready',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'checks': [check.to_dict() for check in checks]
        }


# Global health checker instance
health_checker = HealthChecker()
