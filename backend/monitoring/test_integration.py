"""
Integration tests for monitoring endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture
def mock_db():
    """Mock database session."""
    mock_session = Mock()
    mock_session.execute = Mock(return_value=Mock(fetchone=Mock(return_value=(1,))))
    mock_session.get_bind = Mock(return_value=Mock(pool=Mock(
        size=Mock(return_value=5),
        checkedout=Mock(return_value=2),
        overflow=Mock(return_value=0),
        checkedin=Mock(return_value=3)
    )))
    return mock_session


@pytest.fixture
def client(mock_db):
    """Create test client with mocked dependencies."""
    # Mock database manager
    with patch('api.main.db_manager') as mock_db_manager, \
         patch('api.main.get_db') as mock_get_db, \
         patch('api.main.connection_manager') as mock_conn_manager:
        
        mock_db_manager.create_all_tables = Mock()
        mock_db_manager.health_check = Mock(return_value=True)
        mock_get_db.return_value = mock_db
        mock_conn_manager.get_connection_stats = Mock(return_value={
            'active_connections': 5,
            'total_messages_sent': 100
        })
        
        # Import after mocking
        from api.main import app
        
        # Override dependency
        def override_get_db():
            return mock_db
        
        app.dependency_overrides[mock_get_db] = override_get_db
        
        client = TestClient(app)
        yield client


def test_metrics_endpoint(client):
    """Test Prometheus metrics endpoint."""
    response = client.get("/metrics")
    
    assert response.status_code == 200
    assert 'text/plain' in response.headers['content-type']
    assert b'sdl_api_requests_total' in response.content
    assert b'sdl_experiments_created_total' in response.content


def test_health_endpoint(client, mock_db):
    """Test comprehensive health check endpoint."""
    response = client.get("/health")
    
    assert response.status_code in [200, 503]  # May be 503 if Airflow is not available
    data = response.json()
    
    # If unhealthy (503), response is wrapped in 'detail'
    if response.status_code == 503:
        data = data.get('detail', data)
    
    assert 'status' in data
    assert 'timestamp' in data
    assert 'checks' in data
    assert 'summary' in data


def test_liveness_probe(client):
    """Test Kubernetes liveness probe."""
    response = client.get("/health/live")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data['status'] == 'alive'
    assert 'timestamp' in data


def test_readiness_probe(client, mock_db):
    """Test Kubernetes readiness probe."""
    response = client.get("/health/ready")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data['status'] == 'ready'
    assert 'timestamp' in data


def test_performance_stats_endpoint(client):
    """Test performance statistics endpoint."""
    response = client.get("/monitoring/performance")
    
    assert response.status_code == 200
    data = response.json()
    
    assert 'overall_statistics' in data
    assert 'recent_experiments' in data
    assert 'slow_experiments' in data


def test_correlation_id_in_response(client):
    """Test that correlation ID is added to response headers."""
    response = client.get("/")
    
    assert response.status_code == 200
    assert 'X-Correlation-ID' in response.headers
    assert len(response.headers['X-Correlation-ID']) > 0


def test_correlation_id_propagation(client):
    """Test that correlation ID is propagated from request to response."""
    correlation_id = 'test-correlation-123'
    
    response = client.get("/", headers={'X-Correlation-ID': correlation_id})
    
    assert response.status_code == 200
    assert response.headers['X-Correlation-ID'] == correlation_id


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
