"""
Tests for monitoring and observability features.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from monitoring.metrics import (
    get_metrics, api_requests_total, experiments_created_total,
    simulations_executed_total
)
from monitoring.logging_config import (
    setup_logging, get_logger, set_correlation_id, get_correlation_id,
    clear_correlation_id, with_correlation_id
)
from monitoring.health import health_checker, HealthStatus, ComponentHealth
from monitoring.performance import (
    PerformanceMetrics, ExperimentPerformance, performance_monitor
)


class TestMetrics:
    """Test Prometheus metrics."""
    
    def test_get_metrics(self):
        """Test metrics endpoint returns data."""
        metrics_data, content_type = get_metrics()
        
        assert metrics_data is not None
        assert isinstance(metrics_data, bytes)
        assert 'text/plain' in content_type
    
    def test_api_requests_counter(self):
        """Test API request counter increments."""
        initial_value = api_requests_total.labels(
            method='GET',
            endpoint='/test',
            status='success'
        )._value.get()
        
        api_requests_total.labels(
            method='GET',
            endpoint='/test',
            status='success'
        ).inc()
        
        new_value = api_requests_total.labels(
            method='GET',
            endpoint='/test',
            status='success'
        )._value.get()
        
        assert new_value == initial_value + 1
    
    def test_experiments_created_counter(self):
        """Test experiments created counter."""
        initial_value = experiments_created_total.labels(
            experiment_type='simulation'
        )._value.get()
        
        experiments_created_total.labels(
            experiment_type='simulation'
        ).inc()
        
        new_value = experiments_created_total.labels(
            experiment_type='simulation'
        )._value.get()
        
        assert new_value == initial_value + 1


class TestLogging:
    """Test structured logging."""
    
    def test_setup_logging(self):
        """Test logging setup."""
        setup_logging(service_name='test-service', log_level='INFO', use_json=True)
        logger = get_logger('test')
        assert logger is not None
    
    def test_correlation_id_management(self):
        """Test correlation ID management."""
        # Clear any existing correlation ID
        clear_correlation_id()
        
        # Set new correlation ID
        correlation_id = set_correlation_id('test-correlation-id')
        assert correlation_id == 'test-correlation-id'
        
        # Get correlation ID
        retrieved_id = get_correlation_id()
        assert retrieved_id == 'test-correlation-id'
        
        # Clear correlation ID
        clear_correlation_id()
        
        # Generate new correlation ID
        new_id = set_correlation_id()
        assert new_id is not None
        assert len(new_id) > 0
    
    @pytest.mark.asyncio
    async def test_with_correlation_id_decorator_async(self):
        """Test correlation ID decorator for async functions."""
        clear_correlation_id()
        
        @with_correlation_id
        async def test_func():
            return get_correlation_id()
        
        correlation_id = await test_func()
        assert correlation_id is not None
        assert len(correlation_id) > 0
    
    def test_with_correlation_id_decorator_sync(self):
        """Test correlation ID decorator for sync functions."""
        clear_correlation_id()
        
        @with_correlation_id
        def test_func():
            return get_correlation_id()
        
        correlation_id = test_func()
        assert correlation_id is not None
        assert len(correlation_id) > 0
    
    def test_structured_logger(self):
        """Test structured logger."""
        logger = get_logger('test')
        
        # Test logging methods
        logger.info('Test info message')
        logger.debug('Test debug message')
        logger.warning('Test warning message')
        logger.error('Test error message')
        
        # Test with extra fields
        logger.info('Test with extra', extra_fields={'key': 'value'})


class TestHealth:
    """Test health check functionality."""
    
    @pytest.mark.asyncio
    async def test_liveness_probe(self):
        """Test liveness probe."""
        result = await health_checker.liveness_probe()
        
        assert result['status'] == 'alive'
        assert 'timestamp' in result
    
    @pytest.mark.asyncio
    async def test_readiness_probe_without_db(self):
        """Test readiness probe without database."""
        result = await health_checker.readiness_probe(db_session=None)
        
        assert result['status'] == 'ready'
        assert 'timestamp' in result
    
    @pytest.mark.asyncio
    async def test_check_system_resources(self):
        """Test system resources check."""
        result = await health_checker.check_system_resources()
        
        assert isinstance(result, ComponentHealth)
        assert result.name == 'system_resources'
        assert result.status in [HealthStatus.HEALTHY, HealthStatus.DEGRADED, HealthStatus.UNHEALTHY]
    
    @pytest.mark.asyncio
    async def test_check_websocket_manager(self):
        """Test WebSocket manager health check."""
        # Mock connection manager
        mock_manager = Mock()
        mock_manager.get_connection_stats.return_value = {
            'active_connections': 10,
            'total_messages_sent': 100
        }
        
        result = await health_checker.check_websocket_manager(mock_manager)
        
        assert isinstance(result, ComponentHealth)
        assert result.name == 'websocket_manager'
        assert result.status == HealthStatus.HEALTHY
    
    def test_component_health_to_dict(self):
        """Test ComponentHealth to_dict method."""
        health = ComponentHealth(
            name='test_component',
            status=HealthStatus.HEALTHY,
            message='Test message',
            details={'key': 'value'},
            response_time_ms=10.5
        )
        
        result = health.to_dict()
        
        assert result['name'] == 'test_component'
        assert result['status'] == 'healthy'
        assert result['message'] == 'Test message'
        assert result['details'] == {'key': 'value'}
        assert result['response_time_ms'] == 10.5
        assert 'timestamp' in result


class TestPerformance:
    """Test performance monitoring."""
    
    def test_performance_metrics_complete(self):
        """Test performance metrics completion."""
        metrics = PerformanceMetrics(
            operation_name='test_operation',
            start_time=1000.0
        )
        
        duration = metrics.complete()
        
        assert metrics.end_time is not None
        assert metrics.duration_seconds is not None
        assert duration == metrics.duration_seconds
    
    def test_experiment_performance_phases(self):
        """Test experiment performance phase tracking."""
        perf = ExperimentPerformance(experiment_id='test-exp-123')
        
        # Start and complete phases
        perf.start_phase('phase1', {'key': 'value'})
        perf.complete_phase('phase1')
        
        perf.start_phase('phase2')
        perf.complete_phase('phase2')
        
        # Get phase breakdown
        breakdown = perf.get_phase_breakdown()
        
        assert 'phase1' in breakdown
        assert 'phase2' in breakdown
        assert breakdown['phase1'] > 0
        assert breakdown['phase2'] > 0
    
    def test_experiment_performance_bottlenecks(self):
        """Test bottleneck identification."""
        perf = ExperimentPerformance(experiment_id='test-exp-123')
        
        # Simulate phases with different durations
        import time
        
        perf.start_phase('fast_phase')
        time.sleep(0.01)
        perf.complete_phase('fast_phase')
        
        perf.start_phase('slow_phase')
        time.sleep(0.05)
        perf.complete_phase('slow_phase')
        
        perf.complete()
        
        # Get bottlenecks (phases taking > 20% of total time)
        bottlenecks = perf.get_bottlenecks(threshold_percent=20.0)
        
        assert len(bottlenecks) > 0
        assert bottlenecks[0]['phase'] == 'slow_phase'
    
    def test_performance_monitor_experiment_tracking(self):
        """Test performance monitor experiment tracking."""
        # Start experiment
        perf = performance_monitor.start_experiment('test-exp-456')
        
        assert perf is not None
        assert perf.experiment_id == 'test-exp-456'
        
        # Get experiment
        retrieved_perf = performance_monitor.get_experiment('test-exp-456')
        assert retrieved_perf == perf
        
        # Complete experiment
        completed_perf = performance_monitor.complete_experiment('test-exp-456')
        assert completed_perf is not None
        assert completed_perf.total_duration_seconds is not None
        
        # Verify it's no longer in active experiments
        assert performance_monitor.get_experiment('test-exp-456') is None
    
    def test_performance_monitor_statistics(self):
        """Test performance monitor statistics."""
        # Clear history
        performance_monitor.clear_history()
        
        # Create and complete some experiments
        for i in range(5):
            perf = performance_monitor.start_experiment(f'test-exp-{i}')
            perf.start_phase('test_phase')
            perf.complete_phase('test_phase')
            performance_monitor.complete_experiment(f'test-exp-{i}')
        
        # Get statistics
        stats = performance_monitor.get_overall_statistics()
        
        assert stats['total_experiments'] == 5
        assert 'experiment_duration' in stats
        assert stats['experiment_duration']['count'] == 5
    
    def test_performance_monitor_recent_experiments(self):
        """Test getting recent experiments."""
        # Clear history
        performance_monitor.clear_history()
        
        # Create and complete experiments
        for i in range(3):
            perf = performance_monitor.start_experiment(f'recent-exp-{i}')
            performance_monitor.complete_experiment(f'recent-exp-{i}')
        
        # Get recent experiments
        recent = performance_monitor.get_recent_experiments(limit=2)
        
        assert len(recent) == 2
        assert recent[0]['experiment_id'] == 'recent-exp-2'  # Most recent first


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
