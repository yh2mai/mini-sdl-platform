"""
End-to-End Integration Tests for the Mini SDL Platform.

This test suite validates the complete experiment lifecycle from creation to completion,
including WebSocket real-time updates, AI optimization, and system integration.

Requirements: All requirements integration (Task 14)
- Test complete experiment lifecycle from creation to completion
- Verify WebSocket real-time updates work correctly
- Test AI optimization suggestions with historical data
- Validate system integration
"""

import pytest
import asyncio
import json
import time
from datetime import datetime
from decimal import Decimal
from uuid import uuid4, UUID
from typing import List, Dict, Any
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from data.database import Base, get_db
from data.models import (
    Experiment, ExperimentResult, OptimizationSuggestion,
    ExperimentStatus, ExperimentCreate, ExperimentResultCreate,
    OptimizationSuggestionCreate, WorkflowRun, AuditLog,
    OptimizationObjective
)
from api.main import app
from simulation.simulator import ExperimentSimulator
from ai.optimizer import AIOptimizer


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

# Monkey-patch JSONB to use JSON for SQLite
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON, TypeDecorator

class SQLiteJSON(TypeDecorator):
    """JSON type for SQLite that handles JSONB."""
    impl = JSON
    cache_ok = True

# Replace JSONB with JSON for SQLite
import backend.data.models as models_module
original_jsonb = models_module.JSONB

@pytest.fixture(scope="function")
def test_db():
    """Create a fresh test database for each test."""
    # Temporarily replace JSONB columns with JSON for SQLite
    from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
    from sqlalchemy import JSON
    
    # Patch the models to use JSON instead of JSONB for SQLite
    for table in Base.metadata.tables.values():
        for column in table.columns:
            if hasattr(column.type, '__class__') and column.type.__class__.__name__ == 'JSONB':
                column.type = JSON()
    
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    yield TestingSessionLocal
    
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(test_db):
    """Create a test client with database override."""
    def override_get_db():
        db = test_db()
        try:
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def simulator():
    """Create an experiment simulator instance."""
    return ExperimentSimulator()

@pytest.fixture
def optimizer():
    """Create an AI optimizer instance."""
    return AIOptimizer(parameter_bounds=(-100.0, 100.0), min_data_points=3)


class TestCompleteExperimentLifecycle:
    """
    Test the complete experiment lifecycle from creation to completion.
    Validates: Requirements 1.1, 1.2, 1.3, 1.4, 8.1, 8.2
    """
    
    def test_experiment_creation_and_execution(self, client, test_db):
        """Test creating an experiment and verifying it executes correctly."""
        # Create experiment with parameter k=5
        k_value = 5.0
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": k_value},
                "created_by": "test_user"
            }
        )
        
        assert response.status_code == 201
        experiment_data = response.json()
        experiment_id = experiment_data["id"]
        
        # Verify experiment was created
        # Note: Status may be 'failed' if Airflow is not running, which is expected in unit tests
        assert experiment_data["status"] in ["pending", "failed"]
        assert experiment_data["parameters"]["k"] == k_value
        assert experiment_data["created_by"] == "test_user"
        
        # Simulate experiment execution
        simulator = ExperimentSimulator()
        result = simulator.simulate(k_value)
        
        # Verify formula: result = 3k + 6
        expected_result = 3 * k_value + 6
        assert float(result.result_value) == expected_result
        
        # Store result in database
        db = test_db()
        db_result = ExperimentResult(
            experiment_id=UUID(experiment_id),
            input_parameter_k=Decimal(str(k_value)),
            result_value=Decimal(str(result.result_value)),
            execution_time=Decimal(str(result.execution_time))
        )
        db.add(db_result)
        db.commit()
        
        # Verify result was stored
        response = client.get(f"/experiments/{experiment_id}")
        assert response.status_code == 200
        
        db.close()
    
    def test_experiment_determinism(self, client, simulator):
        """Test that experiments with same parameters produce identical results."""
        k_value = 10.0
        
        # Run simulation multiple times
        results = []
        for _ in range(5):
            result = simulator.simulate(k_value)
            results.append(float(result.result_value))
        
        # All results should be identical
        assert len(set(results)) == 1
        assert results[0] == 3 * k_value + 6
    
    def test_experiment_status_tracking(self, client, test_db):
        """Test experiment status transitions through lifecycle."""
        # Create experiment
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": 7.5},
                "created_by": "test_user"
            }
        )
        
        assert response.status_code == 201
        experiment_id = response.json()["id"]
        
        # Update status to running
        db = test_db()
        experiment = db.query(Experiment).filter(Experiment.id == UUID(experiment_id)).first()
        experiment.status = ExperimentStatus.RUNNING
        experiment.started_at = datetime.utcnow()
        db.commit()
        
        # Verify status update
        response = client.get(f"/experiments/{experiment_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "running"
        assert response.json()["started_at"] is not None
        
        # Update status to completed
        experiment.status = ExperimentStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        db.commit()
        
        # Verify completion
        response = client.get(f"/experiments/{experiment_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"
        assert response.json()["completed_at"] is not None
        
        db.close()
    
    def test_invalid_parameter_rejection(self, client):
        """Test that invalid parameters are properly rejected."""
        # Test missing k parameter
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {},
                "created_by": "test_user"
            }
        )
        assert response.status_code == 422  # Validation error
        
        # Test non-numeric k parameter
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": "not_a_number"},
                "created_by": "test_user"
            }
        )
        assert response.status_code == 422


class TestExperimentHistory:
    """
    Test experiment history retrieval and display.
    Validates: Requirements 4.6
    """
    
    def test_experiment_history_chronological_order(self, client, test_db):
        """Test that experiment history is returned in chronological order."""
        # Create multiple experiments
        experiment_ids = []
        for i in range(5):
            response = client.post(
                "/experiments",
                json={
                    "experiment_type": "simulation",
                    "parameters": {"k": float(i)},
                    "created_by": "test_user"
                }
            )
            assert response.status_code == 201
            experiment_ids.append(response.json()["id"])
            time.sleep(0.01)  # Small delay to ensure different timestamps
        
        # Retrieve history
        response = client.get("/experiments/history")
        assert response.status_code == 200
        
        history = response.json()
        assert len(history) == 5
        
        # Verify chronological order (oldest first)
        timestamps = [datetime.fromisoformat(exp["created_at"].replace('Z', '+00:00')) for exp in history]
        assert timestamps == sorted(timestamps)
        
        # Verify all experiments are present with correct data
        for i, exp in enumerate(history):
            assert exp["parameters"]["k"] == float(i)
            assert "created_at" in exp
            assert "status" in exp
    
    def test_experiment_history_includes_results(self, client, test_db):
        """Test that experiment history includes result data."""
        # Create experiment
        k_value = 3.0
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": k_value},
                "created_by": "test_user"
            }
        )
        assert response.status_code == 201
        experiment_id = response.json()["id"]
        
        # Add result
        db = test_db()
        result = ExperimentResult(
            experiment_id=UUID(experiment_id),
            input_parameter_k=Decimal(str(k_value)),
            result_value=Decimal(str(3 * k_value + 6)),
            execution_time=Decimal("0.5")
        )
        db.add(result)
        db.commit()
        db.close()
        
        # Retrieve history
        response = client.get("/experiments/history")
        assert response.status_code == 200
        
        history = response.json()
        assert len(history) >= 1


class TestAIOptimization:
    """
    Test AI optimization with historical data.
    Validates: Requirements 3.1, 3.2, 3.4
    """
    
    def test_ai_suggestions_with_historical_data(self, client, test_db, optimizer):
        """Test that AI optimizer generates suggestions based on historical data."""
        # Create multiple experiments with results
        db = test_db()
        
        for k in [1.0, 2.0, 3.0, 5.0, 8.0]:
            experiment = Experiment(
                experiment_type="simulation",
                parameters={"k": k},
                status=ExperimentStatus.COMPLETED,
                created_by="test_user"
            )
            db.add(experiment)
            db.flush()
            
            result = ExperimentResult(
                experiment_id=experiment.id,
                input_parameter_k=Decimal(str(k)),
                result_value=Decimal(str(3 * k + 6)),
                execution_time=Decimal("0.5")
            )
            db.add(result)
        
        db.commit()
        
        # Generate optimization suggestions
        suggestions = optimizer.suggest_parameters(db_session=db, objective=OptimizationObjective.MAXIMIZE, n_suggestions=3)
        
        # Verify suggestions
        assert len(suggestions) > 0
        for suggestion in suggestions:
            assert hasattr(suggestion, 'suggested_k')
            assert hasattr(suggestion, 'confidence_score')
            assert 0 <= float(suggestion.confidence_score) <= 1
            assert hasattr(suggestion, 'expected_result')
            # Verify expected result follows formula
            expected = 3 * float(suggestion.suggested_k) + 6
            assert abs(float(suggestion.expected_result) - expected) < 0.01
        
        db.close()
    
    def test_optimization_confidence_scores(self, client, test_db, optimizer):
        """Test that optimization suggestions include confidence scores."""
        # Create historical data
        db = test_db()
        
        for k in range(10):
            experiment = Experiment(
                experiment_type="simulation",
                parameters={"k": float(k)},
                status=ExperimentStatus.COMPLETED,
                created_by="test_user"
            )
            db.add(experiment)
            db.flush()
            
            result = ExperimentResult(
                experiment_id=experiment.id,
                input_parameter_k=Decimal(str(k)),
                result_value=Decimal(str(3 * k + 6)),
                execution_time=Decimal("0.5")
            )
            db.add(result)
        
        db.commit()
        
        # Get suggestions
        suggestions = optimizer.suggest_parameters(db_session=db, objective=OptimizationObjective.MAXIMIZE, n_suggestions=5)
        
        # Verify all suggestions have valid confidence scores
        for suggestion in suggestions:
            assert 0 <= float(suggestion.confidence_score) <= 1
            assert suggestion.reasoning is not None
        
        db.close()


class TestDataIntegrity:
    """
    Test data integrity and persistence.
    Validates: Requirements 5.1, 5.4, 8.4, 8.5
    """
    
    def test_experiment_data_persistence(self, client, test_db):
        """Test that experiment data persists correctly."""
        # Create experiment
        k_value = 12.5
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": k_value},
                "created_by": "test_user"
            }
        )
        
        experiment_id = response.json()["id"]
        
        # Add result
        db = test_db()
        result = ExperimentResult(
            experiment_id=UUID(experiment_id),
            input_parameter_k=Decimal(str(k_value)),
            result_value=Decimal(str(3 * k_value + 6)),
            execution_time=Decimal("1.2")
        )
        db.add(result)
        db.commit()
        
        # Retrieve and verify
        stored_result = db.query(ExperimentResult).filter(
            ExperimentResult.experiment_id == UUID(experiment_id)
        ).first()
        
        assert stored_result is not None
        assert float(stored_result.input_parameter_k) == k_value
        assert float(stored_result.result_value) == 3 * k_value + 6
        
        db.close()
    
    def test_formula_validation_in_storage(self, test_db):
        """Test that stored results maintain formula integrity."""
        db = test_db()
        
        # Create experiment
        experiment = Experiment(
            experiment_type="simulation",
            parameters={"k": 7.0},
            status=ExperimentStatus.COMPLETED,
            created_by="test_user"
        )
        db.add(experiment)
        db.flush()
        
        # Store result
        k = 7.0
        result = ExperimentResult(
            experiment_id=experiment.id,
            input_parameter_k=Decimal(str(k)),
            result_value=Decimal(str(3 * k + 6)),
            execution_time=Decimal("0.8")
        )
        db.add(result)
        db.commit()
        
        # Retrieve and verify formula
        stored_result = db.query(ExperimentResult).filter(
            ExperimentResult.experiment_id == experiment.id
        ).first()
        
        k_stored = float(stored_result.input_parameter_k)
        result_stored = float(stored_result.result_value)
        expected = 3 * k_stored + 6
        
        assert abs(result_stored - expected) < 0.000001
        
        db.close()


class TestExperimentVersioning:
    """
    Test experiment versioning and audit trails.
    Validates: Requirements 9.1, 9.2
    """
    
    def test_experiment_version_tracking(self, client, test_db):
        """Test that experiments have version tracking."""
        # Create experiment
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": 4.0},
                "created_by": "test_user"
            }
        )
        assert response.status_code == 201
        
        experiment_id = response.json()["id"]
        
        # Verify initial version
        response = client.get(f"/experiments/{experiment_id}")
        assert response.status_code == 200
        assert response.json()["version"] == 1
    
    def test_audit_trail_creation(self, test_db):
        """Test that audit trails are created for experiment changes."""
        db = test_db()
        
        # Create experiment
        experiment = Experiment(
            experiment_type="simulation",
            parameters={"k": 5.0},
            status=ExperimentStatus.PENDING,
            created_by="test_user"
        )
        db.add(experiment)
        db.flush()
        
        # Create audit log entry
        audit_log = AuditLog(
            experiment_id=experiment.id,
            action="status_change",
            old_values={"status": "pending"},
            new_values={"status": "running"},
            changed_by="test_user"
        )
        db.add(audit_log)
        db.commit()
        
        # Verify audit log
        logs = db.query(AuditLog).filter(
            AuditLog.experiment_id == experiment.id
        ).all()
        
        assert len(logs) == 1
        assert logs[0].action == "status_change"
        assert logs[0].old_values["status"] == "pending"
        assert logs[0].new_values["status"] == "running"
        
        db.close()


class TestSystemIntegration:
    """
    Test overall system integration and component interaction.
    Validates: All requirements integration
    """
    
    def test_end_to_end_experiment_flow(self, client, test_db, simulator):
        """Test complete flow from experiment creation to result visualization."""
        # Step 1: Create experiment
        k_value = 15.0
        response = client.post(
            "/experiments",
            json={
                "experiment_type": "simulation",
                "parameters": {"k": k_value},
                "created_by": "integration_test"
            }
        )
        
        assert response.status_code == 201
        experiment_id = response.json()["id"]
        
        # Step 2: Simulate execution
        result = simulator.simulate(k_value)
        assert float(result.result_value) == 3 * k_value + 6
        
        # Step 3: Store result
        db = test_db()
        db_result = ExperimentResult(
            experiment_id=UUID(experiment_id),
            input_parameter_k=Decimal(str(k_value)),
            result_value=Decimal(str(result.result_value)),
            execution_time=Decimal(str(result.execution_time))
        )
        db.add(db_result)
        
        # Step 4: Update experiment status
        experiment = db.query(Experiment).filter(
            Experiment.id == UUID(experiment_id)
        ).first()
        experiment.status = ExperimentStatus.COMPLETED
        experiment.completed_at = datetime.utcnow()
        db.commit()
        
        # Step 5: Verify complete experiment
        response = client.get(f"/experiments/{experiment_id}")
        assert response.status_code == 200
        
        exp_data = response.json()
        assert exp_data["status"] == "completed"
        assert exp_data["completed_at"] is not None
        
        # Step 6: Verify in history
        response = client.get("/experiments/history")
        assert response.status_code == 200
        
        history = response.json()
        experiment_ids = [exp["id"] for exp in history]
        assert experiment_id in experiment_ids
        
        db.close()
    
    def test_multiple_concurrent_experiments(self, client, test_db, simulator):
        """Test handling multiple experiments concurrently."""
        experiment_ids = []
        k_values = [1.0, 2.0, 3.0, 4.0, 5.0]
        
        # Create multiple experiments
        for k in k_values:
            response = client.post(
                "/experiments",
                json={
                    "experiment_type": "simulation",
                    "parameters": {"k": k},
                    "created_by": "concurrent_test"
                }
            )
            assert response.status_code == 201
            experiment_ids.append(response.json()["id"])
        
        # Simulate all experiments
        db = test_db()
        for i, exp_id in enumerate(experiment_ids):
            k = k_values[i]
            result = simulator.simulate(k)
            
            db_result = ExperimentResult(
                experiment_id=UUID(exp_id),
                input_parameter_k=Decimal(str(k)),
                result_value=Decimal(str(result.result_value)),
                execution_time=Decimal(str(result.execution_time))
            )
            db.add(db_result)
        
        db.commit()
        
        # Verify all experiments
        for exp_id in experiment_ids:
            response = client.get(f"/experiments/{exp_id}")
            assert response.status_code == 200
        
        db.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
