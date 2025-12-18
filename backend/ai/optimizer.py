"""
AI Optimizer for the Mini SDL Platform.
Implements Bayesian optimization for parameter suggestions using scikit-optimize.
"""

import logging
from decimal import Decimal
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from uuid import UUID
import time

import numpy as np
import pandas as pd
from skopt import gp_minimize, forest_minimize, gbrt_minimize
from skopt.space import Real
from skopt.acquisition import gaussian_ei, gaussian_pi, gaussian_lcb
from skopt.utils import use_named_args
from sqlalchemy.orm import Session

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.models import (
    ExperimentResult, OptimizationSuggestion, OptimizationSuggestionCreate,
    OptimizationObjective, Experiment
)

try:
    from monitoring.metrics import (
        optimization_suggestions_total, optimization_duration_seconds,
        optimization_confidence_score
    )
    from monitoring.logging_config import get_logger as get_structured_logger
    MONITORING_AVAILABLE = True
    logger = get_structured_logger(__name__)
except ImportError:
    MONITORING_AVAILABLE = False
    logger = logging.getLogger(__name__)


class OptimizationError(Exception):
    """Custom exception for optimization errors."""
    pass


class InsufficientDataError(OptimizationError):
    """Exception raised when there's insufficient data for optimization."""
    pass


class AIOptimizer:
    """
    AI-driven experiment optimizer using Bayesian optimization.
    
    Responsibilities:
    - Bayesian optimization for parameter suggestions
    - Model training on historical experiment data
    - Confidence scoring for suggestions
    - Multi-objective optimization support
    """
    
    def __init__(self, 
                 parameter_bounds: Tuple[float, float] = (-100.0, 100.0),
                 min_data_points: int = 3,
                 n_calls: int = 50,
                 random_state: int = 42):
        """
        Initialize the AI optimizer.
        
        Args:
            parameter_bounds: Tuple of (min, max) bounds for parameter k
            min_data_points: Minimum number of data points required for optimization
            n_calls: Number of optimization calls for Bayesian optimization
            random_state: Random state for reproducible results
        """
        self.parameter_bounds = parameter_bounds
        self.min_data_points = min_data_points
        self.n_calls = n_calls
        self.random_state = random_state
        
        # Define the parameter space for optimization
        self.space = [Real(parameter_bounds[0], parameter_bounds[1], name='k')]
        
        # Store optimization history
        self.optimization_history: List[Dict[str, Any]] = []
        
        # Cache for trained models
        self._model_cache: Dict[str, Any] = {}
        
        logger.info(f"AIOptimizer initialized with bounds {parameter_bounds}, "
                   f"min_data_points={min_data_points}, n_calls={n_calls}")
    
    def _fetch_historical_data(self, db_session: Session, 
                              limit: Optional[int] = None) -> pd.DataFrame:
        """
        Fetch historical experiment data from the database.
        
        Args:
            db_session: Database session
            limit: Maximum number of records to fetch (None for all)
            
        Returns:
            pd.DataFrame: Historical experiment data
        """
        query = (db_session.query(ExperimentResult)
                .join(Experiment)
                .filter(Experiment.status == 'completed')
                .order_by(ExperimentResult.created_at.desc()))
        
        if limit:
            query = query.limit(limit)
        
        results = query.all()
        
        if not results:
            return pd.DataFrame(columns=['k', 'result', 'execution_time', 'created_at'])
        
        data = []
        for result in results:
            data.append({
                'k': float(result.input_parameter_k),
                'result': float(result.result_value),
                'execution_time': float(result.execution_time),
                'created_at': result.created_at
            })
        
        return pd.DataFrame(data)
    
    def _validate_historical_data(self, data: pd.DataFrame) -> bool:
        """
        Validate historical data for optimization.
        
        Args:
            data: Historical experiment data
            
        Returns:
            bool: True if data is valid for optimization
            
        Raises:
            InsufficientDataError: If data is insufficient for optimization
        """
        if data.empty:
            raise InsufficientDataError("No historical experiment data available")
        
        if len(data) < self.min_data_points:
            raise InsufficientDataError(
                f"Insufficient data points: {len(data)} < {self.min_data_points}"
            )
        
        # Check for required columns
        required_columns = ['k', 'result']
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            raise OptimizationError(f"Missing required columns: {missing_columns}")
        
        # Check for NaN values
        if data[required_columns].isnull().any().any():
            raise OptimizationError("Historical data contains NaN values")
        
        return True
    
    def _prepare_optimization_data(self, data: pd.DataFrame, 
                                 objective: OptimizationObjective) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare data for optimization.
        
        Args:
            data: Historical experiment data
            objective: Optimization objective (maximize or minimize)
            
        Returns:
            Tuple[np.ndarray, np.ndarray]: X (parameters) and y (objectives) arrays
        """
        X = data[['k']].values
        y = data['result'].values
        
        # For minimization, negate the objective values
        if objective == OptimizationObjective.MINIMIZE:
            y = -y
        
        return X, y
    
    def _calculate_confidence_score(self, 
                                  suggested_k: float,
                                  historical_data: pd.DataFrame,
                                  acquisition_value: float = None) -> float:
        """
        Calculate confidence score for a suggestion.
        
        Args:
            suggested_k: Suggested parameter value
            historical_data: Historical experiment data
            acquisition_value: Acquisition function value (optional)
            
        Returns:
            float: Confidence score between 0 and 1
        """
        # Base confidence from data density around the suggestion
        k_values = historical_data['k'].values
        distances = np.abs(k_values - suggested_k)
        
        # Calculate local data density (inverse of minimum distance)
        min_distance = np.min(distances) if len(distances) > 0 else 1.0
        density_score = 1.0 / (1.0 + min_distance)
        
        # Data quantity score (more data = higher confidence)
        quantity_score = min(len(historical_data) / (self.min_data_points * 3), 1.0)
        
        # Acquisition function score (if available)
        acquisition_score = 0.5  # Default neutral score
        if acquisition_value is not None:
            # Normalize acquisition value to [0, 1] range
            acquisition_score = max(0.0, min(1.0, acquisition_value))
        
        # Combine scores with weights
        confidence = (0.4 * density_score + 
                     0.3 * quantity_score + 
                     0.3 * acquisition_score)
        
        return min(1.0, max(0.0, confidence))
    
    def _generate_reasoning(self, 
                          suggested_k: float,
                          expected_result: float,
                          confidence_score: float,
                          objective: OptimizationObjective,
                          historical_data: pd.DataFrame) -> str:
        """
        Generate human-readable reasoning for the suggestion.
        
        Args:
            suggested_k: Suggested parameter value
            expected_result: Expected result from the formula
            confidence_score: Confidence score for the suggestion
            objective: Optimization objective
            historical_data: Historical experiment data
            
        Returns:
            str: Human-readable reasoning
        """
        reasoning_parts = []
        
        # Objective-based reasoning
        if objective == OptimizationObjective.MAXIMIZE:
            reasoning_parts.append(f"Suggested k={suggested_k:.3f} to maximize result")
        else:
            reasoning_parts.append(f"Suggested k={suggested_k:.3f} to minimize result")
        
        # Expected result
        reasoning_parts.append(f"Expected result: {expected_result:.3f} (using formula 3k + 6)")
        
        # Data-based reasoning
        if not historical_data.empty:
            best_k = historical_data.loc[historical_data['result'].idxmax(), 'k']
            best_result = historical_data.loc[historical_data['result'].idxmax(), 'result']
            
            if objective == OptimizationObjective.MAXIMIZE:
                if expected_result > best_result:
                    reasoning_parts.append(f"This should improve upon best result {best_result:.3f} from k={best_k:.3f}")
                else:
                    reasoning_parts.append(f"Exploring parameter space (current best: {best_result:.3f})")
            else:
                worst_result = historical_data['result'].min()
                if expected_result < worst_result:
                    reasoning_parts.append(f"This should improve upon worst result {worst_result:.3f}")
        
        # Confidence reasoning
        if confidence_score > 0.75:
            reasoning_parts.append("High confidence based on data density and model certainty")
        elif confidence_score > 0.5:
            reasoning_parts.append("Moderate confidence - some uncertainty in prediction")
        else:
            reasoning_parts.append("Lower confidence - limited data in this parameter region")
        
        return ". ".join(reasoning_parts) + "."
    
    def suggest_parameters(self, 
                         db_session: Session,
                         objective: OptimizationObjective = OptimizationObjective.MAXIMIZE,
                         n_suggestions: int = 1) -> List[OptimizationSuggestionCreate]:
        """
        Generate optimized parameter suggestions using Bayesian optimization.
        
        Args:
            db_session: Database session for fetching historical data
            objective: Optimization objective (maximize or minimize)
            n_suggestions: Number of suggestions to generate
            
        Returns:
            List[OptimizationSuggestionCreate]: List of optimization suggestions
            
        Raises:
            InsufficientDataError: If insufficient historical data is available
            OptimizationError: If optimization fails
        """
        start_time = time.time()
        
        if MONITORING_AVAILABLE:
            logger.info(
                f"Generating parameter suggestions",
                extra_fields={
                    'n_suggestions': n_suggestions,
                    'objective': objective.value
                }
            )
        else:
            logger.info(f"Generating {n_suggestions} parameter suggestions with objective: {objective}")
        
        try:
            # Fetch and validate historical data
            historical_data = self._fetch_historical_data(db_session)
            self._validate_historical_data(historical_data)
            
            # Prepare data for optimization
            X, y = self._prepare_optimization_data(historical_data, objective)
            
            suggestions = []
            
            for i in range(n_suggestions):
                # Use Gaussian Process optimization with different acquisition functions
                acquisition_functions = ['EI', 'PI', 'LCB']
                acq_func = acquisition_functions[i % len(acquisition_functions)]
                
                # Define objective function for optimization
                @use_named_args(self.space)
                def objective_function(k):
                    # Since we know the formula (3k + 6), we can use it directly
                    # In a real scenario, this would be the expensive function to optimize
                    result = 3 * k + 6
                    
                    # For minimization, return negative value
                    if objective == OptimizationObjective.MINIMIZE:
                        return -result
                    return -result  # scikit-optimize minimizes, so negate for maximization
                
                # Perform Bayesian optimization
                result = gp_minimize(
                    func=objective_function,
                    dimensions=self.space,
                    n_calls=min(self.n_calls, 20),  # Limit calls for efficiency
                    x0=X.tolist() if len(X) > 0 else None,
                    y0=(-y).tolist() if len(y) > 0 else None,  # scikit-optimize minimizes
                    acq_func=acq_func,  # Keep uppercase
                    random_state=self.random_state + i,
                    n_initial_points=max(1, min(5, len(X)))
                )
                
                # Extract the best suggestion
                suggested_k = float(result.x[0])
                
                # Calculate expected result using the known formula
                expected_result = 3 * suggested_k + 6
                
                # Calculate confidence score
                acquisition_value = None
                if hasattr(result, 'func_vals') and len(result.func_vals) > 0:
                    # Use the best function value as a proxy for acquisition value
                    best_val = min(result.func_vals)
                    acquisition_value = 1.0 / (1.0 + abs(best_val))
                
                confidence_score = self._calculate_confidence_score(
                    suggested_k, historical_data, acquisition_value
                )
                
                # Generate reasoning
                reasoning = self._generate_reasoning(
                    suggested_k, expected_result, confidence_score, 
                    objective, historical_data
                )
                
                # Create suggestion
                suggestion = OptimizationSuggestionCreate(
                    suggested_k=Decimal(str(suggested_k)),
                    confidence_score=Decimal(str(confidence_score)),
                    reasoning=reasoning,
                    objective=objective
                )
                
                suggestions.append(suggestion)
                
                # Track metrics
                if MONITORING_AVAILABLE:
                    optimization_suggestions_total.labels(objective=objective.value).inc()
                    optimization_confidence_score.observe(float(confidence_score))
                
                # Store in optimization history
                self.optimization_history.append({
                    'suggested_k': suggested_k,
                    'expected_result': expected_result,
                    'confidence_score': confidence_score,
                    'objective': objective.value,
                    'acquisition_function': acq_func,
                    'timestamp': datetime.utcnow(),
                    'data_points_used': len(historical_data)
                })
            
            # Track duration
            if MONITORING_AVAILABLE:
                duration = time.time() - start_time
                optimization_duration_seconds.observe(duration)
                logger.info(
                    f"Successfully generated suggestions",
                    extra_fields={
                        'n_suggestions': len(suggestions),
                        'duration_seconds': duration
                    }
                )
            else:
                logger.info(f"Successfully generated {len(suggestions)} suggestions")
            
            return suggestions
            
        except InsufficientDataError:
            raise
        except Exception as e:
            logger.error(f"Optimization failed: {str(e)}")
            raise OptimizationError(f"Failed to generate parameter suggestions: {str(e)}")
    
    def update_model(self, db_session: Session) -> Dict[str, Any]:
        """
        Update optimization model with new experiment data.
        
        Args:
            db_session: Database session for fetching latest data
            
        Returns:
            Dict[str, Any]: Update statistics and model information
        """
        logger.info("Updating optimization model with latest experiment data")
        
        try:
            # Fetch latest historical data
            historical_data = self._fetch_historical_data(db_session)
            
            if historical_data.empty:
                logger.warning("No historical data available for model update")
                return {
                    'status': 'no_data',
                    'data_points': 0,
                    'last_updated': datetime.utcnow()
                }
            
            # Update model cache with latest data statistics
            self._model_cache = {
                'data_points': len(historical_data),
                'parameter_range': {
                    'min_k': float(historical_data['k'].min()),
                    'max_k': float(historical_data['k'].max()),
                    'mean_k': float(historical_data['k'].mean()),
                    'std_k': float(historical_data['k'].std())
                },
                'result_range': {
                    'min_result': float(historical_data['result'].min()),
                    'max_result': float(historical_data['result'].max()),
                    'mean_result': float(historical_data['result'].mean()),
                    'std_result': float(historical_data['result'].std())
                },
                'last_updated': datetime.utcnow(),
                'data_quality': self._assess_data_quality(historical_data)
            }
            
            logger.info(f"Model updated with {len(historical_data)} data points")
            
            return {
                'status': 'updated',
                'data_points': len(historical_data),
                'last_updated': self._model_cache['last_updated'],
                'data_quality': self._model_cache['data_quality']
            }
            
        except Exception as e:
            logger.error(f"Model update failed: {str(e)}")
            raise OptimizationError(f"Failed to update model: {str(e)}")
    
    def _assess_data_quality(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Assess the quality of historical data for optimization.
        
        Args:
            data: Historical experiment data
            
        Returns:
            Dict[str, Any]: Data quality assessment
        """
        if data.empty:
            return {'score': 0.0, 'issues': ['No data available']}
        
        issues = []
        score = 1.0
        
        # Check data quantity
        if len(data) < self.min_data_points:
            issues.append(f"Insufficient data points: {len(data)} < {self.min_data_points}")
            score *= 0.5
        
        # Check parameter space coverage
        k_range = data['k'].max() - data['k'].min()
        expected_range = self.parameter_bounds[1] - self.parameter_bounds[0]
        coverage = k_range / expected_range if expected_range > 0 else 0
        
        if coverage < 0.1:
            issues.append("Limited parameter space coverage")
            score *= 0.8
        elif coverage < 0.3:
            issues.append("Moderate parameter space coverage")
            score *= 0.9
        
        # Check for formula consistency (should be exactly 3k + 6)
        expected_results = 3 * data['k'] + 6
        result_errors = np.abs(data['result'] - expected_results)
        max_error = result_errors.max()
        
        if max_error > 0.001:  # Allow for small floating point errors
            issues.append(f"Formula inconsistency detected (max error: {max_error:.6f})")
            score *= 0.7
        
        # Check for duplicate parameters
        duplicates = data['k'].duplicated().sum()
        if duplicates > len(data) * 0.5:
            issues.append("High number of duplicate parameters")
            score *= 0.8
        
        return {
            'score': max(0.0, min(1.0, score)),
            'issues': issues,
            'coverage': coverage,
            'max_formula_error': float(max_error) if len(data) > 0 else 0.0,
            'duplicate_ratio': duplicates / len(data) if len(data) > 0 else 0.0
        }
    
    def get_optimization_history(self) -> List[Dict[str, Any]]:
        """
        Get the optimization history.
        
        Returns:
            List[Dict[str, Any]]: List of optimization history entries
        """
        return self.optimization_history.copy()
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get current model information and statistics.
        
        Returns:
            Dict[str, Any]: Model information and statistics
        """
        return {
            'parameter_bounds': self.parameter_bounds,
            'min_data_points': self.min_data_points,
            'n_calls': self.n_calls,
            'random_state': self.random_state,
            'optimization_history_length': len(self.optimization_history),
            'model_cache': self._model_cache.copy() if self._model_cache else None
        }