"""
Tests for the AI Optimizer module.
Includes unit tests and property-based tests for Bayesian optimization functionality.
"""

import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from uuid import uuid4
from unittest.mock import Mock, patch
import pandas as pd
import numpy as np
from hypothesis import given, strategies as st, settings, assume
from sqlalchemy.orm import Session

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai.optimizer import AIOptimizer, OptimizationError, InsufficientDataError
from data.models import (
    ExperimentResult, Experiment, OptimizationObjective, 
    OptimizationSuggestionCreate, ExperimentStatus
)


class TestAIOptimizer:
    """Unit tests for AIOptimizer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.optimizer = AIOptimizer(
            parameter_bounds=(-10.0, 10.0),
            min_data_points=3,
            n_calls=10,
            random_state=42
        )
        self.mock_session = Mock(spec=Session)
    
    def create_mock_experiment_result(self, k_value: float, experiment_id=None):
        """Create a mock experiment result for testing."""
        if experiment_id is None:
            experiment_id = uuid4()
        
        result = Mock(spec=ExperimentResult)
        result.input_parameter_k = Decimal(str(k_value))
        result.result_value = Decimal(str(3 * k_value + 6))  # Formula: 3k + 6
        result.execution_time = Decimal('1.0')
        result.created_at = datetime.utcnow()
        
        return result
    
    def create_mock_experiment(self, status=ExperimentStatus.COMPLETED):
        """Create a mock experiment for testing."""
        experiment = Mock(spec=Experiment)
        experiment.status = status
        return experiment
    
    def test_initialization(self):
        """Test AIOptimizer initialization."""
        optimizer = AIOptimizer(
            parameter_bounds=(-5.0, 5.0),
            min_data_points=5,
            n_calls=20,
            random_state=123
        )
        
        assert optimizer.parameter_bounds == (-5.0, 5.0)
        assert optimizer.min_data_points == 5
        assert optimizer.n_calls == 20
        assert optimizer.random_state == 123
        assert len(optimizer.space) == 1
        assert optimizer.space[0].low == -5.0
        assert optimizer.space[0].high == 5.0
    
    def test_fetch_historical_data_empty(self):
        """Test fetching historical data when no data exists."""
        # Mock empty query result
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = []
        
        self.mock_session.query.return_value = mock_query
        
        data = self.optimizer._fetch_historical_data(self.mock_session)
        
        assert data.empty
        assert list(data.columns) == ['k', 'result', 'execution_time', 'created_at']
    
    def test_fetch_historical_data_with_results(self):
        """Test fetching historical data with existing results."""
        # Create mock results
        results = [
            self.create_mock_experiment_result(1.0),
            self.create_mock_experiment_result(2.0),
            self.create_mock_experiment_result(3.0)
        ]
        
        # Mock query result
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = results
        
        self.mock_session.query.return_value = mock_query
        
        data = self.optimizer._fetch_historical_data(self.mock_session)
        
        assert len(data) == 3
        assert list(data['k']) == [1.0, 2.0, 3.0]
        assert list(data['result']) == [9.0, 12.0, 15.0]  # 3k + 6
    
    def test_validate_historical_data_empty(self):
        """Test validation with empty data."""
        empty_data = pd.DataFrame()
        
        with pytest.raises(InsufficientDataError, match="No historical experiment data available"):
            self.optimizer._validate_historical_data(empty_data)
    
    def test_validate_historical_data_insufficient(self):
        """Test validation with insufficient data points."""
        insufficient_data = pd.DataFrame({
            'k': [1.0, 2.0],
            'result': [9.0, 12.0]
        })
        
        with pytest.raises(InsufficientDataError, match="Insufficient data points"):
            self.optimizer._validate_historical_data(insufficient_data)
    
    def test_validate_historical_data_missing_columns(self):
        """Test validation with missing required columns."""
        invalid_data = pd.DataFrame({
            'k': [1.0, 2.0, 3.0],
            'wrong_column': [9.0, 12.0, 15.0]
        })
        
        with pytest.raises(OptimizationError, match="Missing required columns"):
            self.optimizer._validate_historical_data(invalid_data)
    
    def test_validate_historical_data_nan_values(self):
        """Test validation with NaN values."""
        nan_data = pd.DataFrame({
            'k': [1.0, np.nan, 3.0],
            'result': [9.0, 12.0, 15.0]
        })
        
        with pytest.raises(OptimizationError, match="Historical data contains NaN values"):
            self.optimizer._validate_historical_data(nan_data)
    
    def test_validate_historical_data_valid(self):
        """Test validation with valid data."""
        valid_data = pd.DataFrame({
            'k': [1.0, 2.0, 3.0, 4.0],
            'result': [9.0, 12.0, 15.0, 18.0]
        })
        
        assert self.optimizer._validate_historical_data(valid_data) is True
    
    def test_prepare_optimization_data_maximize(self):
        """Test data preparation for maximization."""
        data = pd.DataFrame({
            'k': [1.0, 2.0, 3.0],
            'result': [9.0, 12.0, 15.0]
        })
        
        X, y = self.optimizer._prepare_optimization_data(data, OptimizationObjective.MAXIMIZE)
        
        np.testing.assert_array_equal(X, [[1.0], [2.0], [3.0]])
        np.testing.assert_array_equal(y, [9.0, 12.0, 15.0])
    
    def test_prepare_optimization_data_minimize(self):
        """Test data preparation for minimization."""
        data = pd.DataFrame({
            'k': [1.0, 2.0, 3.0],
            'result': [9.0, 12.0, 15.0]
        })
        
        X, y = self.optimizer._prepare_optimization_data(data, OptimizationObjective.MINIMIZE)
        
        np.testing.assert_array_equal(X, [[1.0], [2.0], [3.0]])
        np.testing.assert_array_equal(y, [-9.0, -12.0, -15.0])  # Negated for minimization
    
    def test_calculate_confidence_score(self):
        """Test confidence score calculation."""
        data = pd.DataFrame({
            'k': [1.0, 2.0, 3.0, 4.0, 5.0],
            'result': [9.0, 12.0, 15.0, 18.0, 21.0]
        })
        
        # Test confidence for a point close to existing data
        confidence_close = self.optimizer._calculate_confidence_score(2.5, data)
        
        # Test confidence for a point far from existing data
        confidence_far = self.optimizer._calculate_confidence_score(10.0, data)
        
        # Confidence should be higher for points closer to existing data
        assert 0.0 <= confidence_close <= 1.0
        assert 0.0 <= confidence_far <= 1.0
        assert confidence_close > confidence_far
    
    def test_generate_reasoning(self):
        """Test reasoning generation."""
        data = pd.DataFrame({
            'k': [1.0, 2.0, 3.0],
            'result': [9.0, 12.0, 15.0]
        })
        
        reasoning = self.optimizer._generate_reasoning(
            suggested_k=4.0,
            expected_result=18.0,
            confidence_score=0.8,
            objective=OptimizationObjective.MAXIMIZE,
            historical_data=data
        )
        
        assert isinstance(reasoning, str)
        assert "k=4.000" in reasoning
        assert "maximize" in reasoning
        assert "18.000" in reasoning
        assert "3k + 6" in reasoning
        assert "High confidence" in reasoning
    
    def test_suggest_parameters_insufficient_data(self):
        """Test parameter suggestion with insufficient data."""
        # Mock empty query result
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = []
        
        self.mock_session.query.return_value = mock_query
        
        with pytest.raises(InsufficientDataError):
            self.optimizer.suggest_parameters(self.mock_session)
    
    def test_suggest_parameters_success(self):
        """Test successful parameter suggestion."""
        # Create mock results with sufficient data
        results = [
            self.create_mock_experiment_result(k) 
            for k in [1.0, 2.0, 3.0, 4.0, 5.0]
        ]
        
        # Mock query result
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = results
        
        self.mock_session.query.return_value = mock_query
        
        suggestions = self.optimizer.suggest_parameters(
            self.mock_session,
            objective=OptimizationObjective.MAXIMIZE,
            n_suggestions=2
        )
        
        assert len(suggestions) == 2
        for suggestion in suggestions:
            assert isinstance(suggestion, OptimizationSuggestionCreate)
            assert isinstance(suggestion.suggested_k, Decimal)
            assert 0.0 <= float(suggestion.confidence_score) <= 1.0
            assert suggestion.objective == OptimizationObjective.MAXIMIZE
            assert suggestion.reasoning is not None
            
            # Verify expected result matches formula
            expected = 3 * float(suggestion.suggested_k) + 6
            assert abs(float(suggestion.expected_result) - expected) < 0.001
    
    def test_update_model_no_data(self):
        """Test model update with no data."""
        # Mock empty query result
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = []
        
        self.mock_session.query.return_value = mock_query
        
        result = self.optimizer.update_model(self.mock_session)
        
        assert result['status'] == 'no_data'
        assert result['data_points'] == 0
        assert 'last_updated' in result
    
    def test_update_model_with_data(self):
        """Test model update with data."""
        # Create mock results
        results = [
            self.create_mock_experiment_result(k) 
            for k in [1.0, 2.0, 3.0, 4.0, 5.0]
        ]
        
        # Mock query result
        mock_query = Mock()
        mock_query.join.return_value = mock_query
        mock_query.filter.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.all.return_value = results
        
        self.mock_session.query.return_value = mock_query
        
        result = self.optimizer.update_model(self.mock_session)
        
        assert result['status'] == 'updated'
        assert result['data_points'] == 5
        assert 'last_updated' in result
        assert 'data_quality' in result
    
    def test_assess_data_quality_empty(self):
        """Test data quality assessment with empty data."""
        empty_data = pd.DataFrame()
        quality = self.optimizer._assess_data_quality(empty_data)
        
        assert quality['score'] == 0.0
        assert 'No data available' in quality['issues']
    
    def test_assess_data_quality_good(self):
        """Test data quality assessment with good data."""
        # Create data that follows the formula exactly
        k_values = np.linspace(-5, 5, 20)
        results = 3 * k_values + 6
        
        good_data = pd.DataFrame({
            'k': k_values,
            'result': results
        })
        
        quality = self.optimizer._assess_data_quality(good_data)
        
        assert quality['score'] > 0.8  # Should be high quality
        assert quality['max_formula_error'] < 0.001  # Should match formula exactly
    
    def test_get_optimization_history(self):
        """Test getting optimization history."""
        # Initially empty
        history = self.optimizer.get_optimization_history()
        assert history == []
        
        # Add some history
        self.optimizer.optimization_history.append({
            'suggested_k': 1.0,
            'confidence_score': 0.8,
            'timestamp': datetime.utcnow()
        })
        
        history = self.optimizer.get_optimization_history()
        assert len(history) == 1
        assert history[0]['suggested_k'] == 1.0
    
    def test_get_model_info(self):
        """Test getting model information."""
        info = self.optimizer.get_model_info()
        
        assert info['parameter_bounds'] == (-10.0, 10.0)
        assert info['min_data_points'] == 3
        assert info['n_calls'] == 10
        assert info['random_state'] == 42
        assert info['optimization_history_length'] == 0


class TestAIOptimizerPropertyBased:
    """Property-based tests for AIOptimizer."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.optimizer = AIOptimizer(
            parameter_bounds=(-100.0, 100.0),
            min_data_points=3,
            random_state=42
        )
    
    @given(st.lists(
        st.floats(min_value=-50.0, max_value=50.0, allow_nan=False, allow_infinity=False),
        min_size=3,
        max_size=20
    ))
    @settings(max_examples=50, deadline=None)
    def test_property_confidence_scores_valid_range(self, k_values):
        """
        **Feature: mini-sdl-platform, Property 7: AI Optimization Suggestions**
        **Validates: Requirements 3.1, 3.4**
        
        Property: For any sufficient historical dataset, confidence scores should be between 0 and 1.
        """
        assume(len(set(k_values)) >= 3)  # Ensure we have unique values
        
        # Create historical data
        data = pd.DataFrame({
            'k': k_values,
            'result': [3 * k + 6 for k in k_values],
            'execution_time': [1.0] * len(k_values),
            'created_at': [datetime.utcnow()] * len(k_values)
        })
        
        # Test confidence calculation for various suggested values
        for suggested_k in [-10.0, 0.0, 10.0]:
            confidence = self.optimizer._calculate_confidence_score(suggested_k, data)
            assert 0.0 <= confidence <= 1.0, f"Confidence {confidence} not in [0,1] for k={suggested_k}"
    
    @given(st.floats(min_value=-10.0, max_value=10.0, allow_nan=False, allow_infinity=False))
    @settings(max_examples=50)
    def test_property_expected_result_formula(self, k_value):
        """
        **Feature: mini-sdl-platform, Property 7: AI Optimization Suggestions**
        **Validates: Requirements 3.1, 3.4**
        
        Property: For any parameter k, the expected result should equal 3k + 6.
        """
        expected_result = 3 * k_value + 6
        
        # Test through OptimizationSuggestionCreate
        suggestion = OptimizationSuggestionCreate(
            suggested_k=Decimal(str(k_value)),
            confidence_score=Decimal('0.5')
        )
        
        calculated_expected = float(suggestion.expected_result)
        assert abs(calculated_expected - expected_result) < 0.000001, \
            f"Expected result {calculated_expected} != formula result {expected_result}"
    
    @given(st.lists(
        st.floats(min_value=-20.0, max_value=20.0, allow_nan=False, allow_infinity=False),
        min_size=5,
        max_size=15
    ))
    @settings(max_examples=30, deadline=None)
    def test_property_data_quality_assessment_consistency(self, k_values):
        """
        **Feature: mini-sdl-platform, Property 7: AI Optimization Suggestions**
        **Validates: Requirements 3.1, 3.4**
        
        Property: For any dataset following the formula 3k + 6, data quality should be high.
        """
        assume(len(set(k_values)) >= 5)  # Ensure unique values
        
        # Create perfect data following the formula
        perfect_data = pd.DataFrame({
            'k': k_values,
            'result': [3 * k + 6 for k in k_values]
        })
        
        quality = self.optimizer._assess_data_quality(perfect_data)
        
        # Quality score should be high for perfect formula data
        assert quality['score'] >= 0.7, f"Quality score {quality['score']} too low for perfect data"
        assert quality['max_formula_error'] < 0.001, "Formula error should be minimal for perfect data"
    
    @given(
        st.lists(
            st.floats(min_value=-10.0, max_value=10.0, allow_nan=False, allow_infinity=False),
            min_size=3,
            max_size=10
        ),
        st.sampled_from([OptimizationObjective.MAXIMIZE, OptimizationObjective.MINIMIZE])
    )
    @settings(max_examples=20, deadline=None)
    def test_property_optimization_data_preparation(self, k_values, objective):
        """
        **Feature: mini-sdl-platform, Property 7: AI Optimization Suggestions**
        **Validates: Requirements 3.1, 3.4**
        
        Property: For any objective and data, preparation should preserve parameter values and handle objectives correctly.
        """
        assume(len(set(k_values)) >= 3)
        
        data = pd.DataFrame({
            'k': k_values,
            'result': [3 * k + 6 for k in k_values]
        })
        
        X, y = self.optimizer._prepare_optimization_data(data, objective)
        
        # X should preserve k values
        assert X.shape == (len(k_values), 1)
        np.testing.assert_array_almost_equal(X.flatten(), k_values)
        
        # y should be results or negated results based on objective
        expected_results = np.array([3 * k + 6 for k in k_values])
        if objective == OptimizationObjective.MINIMIZE:
            expected_results = -expected_results
        
        np.testing.assert_array_almost_equal(y, expected_results)


if __name__ == "__main__":
    pytest.main([__file__])