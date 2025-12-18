"""
Experiment Simulator for the Mini SDL Platform.
Provides deterministic simulation using the formula: result = 3k + 6
"""

import time
import random
from decimal import Decimal, InvalidOperation
from typing import Dict, Any, Union
from uuid import UUID, uuid4
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.models import ExperimentResult, ExperimentResultCreate

try:
    from monitoring.metrics import simulations_executed_total, simulation_duration_seconds, simulation_errors_total
    from monitoring.logging_config import get_logger
    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False


class SimulationError(Exception):
    """Custom exception for simulation errors."""
    pass


class ParameterValidationError(SimulationError):
    """Exception raised when parameter validation fails."""
    pass


class ExperimentSimulator:
    """
    Deterministic experiment simulator that implements the formula: result = 3k + 6
    
    Responsibilities:
    - Deterministic simulation using formula: result = 3k + 6
    - Parameter validation for numeric k values
    - Realistic execution timing simulation
    - Error condition simulation for testing
    """
    
    def __init__(self, min_execution_time: float = 0.1, max_execution_time: float = 2.0):
        """
        Initialize the experiment simulator.
        
        Args:
            min_execution_time: Minimum simulation execution time in seconds
            max_execution_time: Maximum simulation execution time in seconds
        """
        self.min_execution_time = min_execution_time
        self.max_execution_time = max_execution_time
        # Set random seed for deterministic timing simulation in tests
        self._random_seed = None
    
    def set_random_seed(self, seed: int) -> None:
        """Set random seed for deterministic timing simulation (used in tests)."""
        self._random_seed = seed
        random.seed(seed)
    
    def validate_parameter(self, k: Union[float, int, str, Decimal]) -> bool:
        """
        Validate input parameter k to ensure it's a valid numeric value.
        
        Args:
            k: The input parameter to validate
            
        Returns:
            bool: True if parameter is valid, False otherwise
            
        Raises:
            ParameterValidationError: If parameter is invalid with detailed message
        """
        if k is None:
            raise ParameterValidationError("Parameter k cannot be None")
        
        # Try to convert to Decimal for precise numeric validation
        try:
            if isinstance(k, str):
                # Check for empty or whitespace-only strings
                if not k.strip():
                    raise ParameterValidationError("Parameter k cannot be empty or whitespace")
                decimal_k = Decimal(k.strip())
            else:
                decimal_k = Decimal(str(k))
            
            # Check for special values
            if decimal_k.is_nan():
                raise ParameterValidationError("Parameter k cannot be NaN")
            
            if decimal_k.is_infinite():
                raise ParameterValidationError("Parameter k cannot be infinite")
            
            return True
            
        except (InvalidOperation, ValueError, TypeError) as e:
            raise ParameterValidationError(f"Parameter k must be a valid number, got: {k} ({type(k).__name__})")
    
    def _calculate_result(self, k: Decimal) -> Decimal:
        """
        Calculate the deterministic result using the formula: result = 3k + 6
        
        Args:
            k: Input parameter as Decimal
            
        Returns:
            Decimal: The calculated result
        """
        return 3 * k + 6
    
    def _simulate_execution_time(self) -> float:
        """
        Simulate realistic execution timing.
        
        Returns:
            float: Simulated execution time in seconds
        """
        if self._random_seed is not None:
            # Use deterministic timing for tests
            random.seed(self._random_seed)
        
        # Simulate realistic execution time with some variability
        execution_time = random.uniform(self.min_execution_time, self.max_execution_time)
        
        # Actually sleep for a small portion to make it realistic
        actual_sleep = min(execution_time * 0.1, 0.05)  # Sleep for 10% of simulated time, max 50ms
        time.sleep(actual_sleep)
        
        return execution_time
    
    def simulate(self, k: Union[float, int, str, Decimal], experiment_id: UUID = None) -> ExperimentResultCreate:
        """
        Simulate experiment with input parameter k using the deterministic formula: result = 3k + 6
        
        Args:
            k: Input parameter for the experiment
            experiment_id: UUID of the experiment (optional)
            
        Returns:
            ExperimentResultCreate: The simulation result
            
        Raises:
            ParameterValidationError: If parameter validation fails
            SimulationError: If simulation encounters an error
        """
        start_time = time.time()
        
        if MONITORING_AVAILABLE:
            logger = get_logger(__name__)
            logger.info(f"Starting simulation with k={k}")
        
        # Validate the parameter first
        self.validate_parameter(k)
        
        try:
            # Convert to Decimal for precise calculation
            if isinstance(k, str):
                decimal_k = Decimal(k.strip())
            else:
                decimal_k = Decimal(str(k))
            
            # Simulate execution time
            execution_time = self._simulate_execution_time()
            
            # Calculate the deterministic result: result = 3k + 6
            result_value = self._calculate_result(decimal_k)
            
            # Create metadata with simulation details
            metadata = {
                "formula": "3k + 6",
                "simulation_timestamp": datetime.utcnow().isoformat(),
                "simulator_version": "1.0.0",
                "deterministic": True
            }
            
            # Generate experiment_id if not provided
            if experiment_id is None:
                experiment_id = uuid4()
            
            # Track metrics
            if MONITORING_AVAILABLE:
                simulations_executed_total.inc()
                duration = time.time() - start_time
                simulation_duration_seconds.observe(duration)
                logger.info(
                    f"Simulation completed successfully",
                    extra_fields={
                        'k': float(decimal_k),
                        'result': float(result_value),
                        'duration_seconds': duration
                    }
                )
            
            # Create and return the result
            return ExperimentResultCreate(
                experiment_id=experiment_id,
                input_parameter_k=decimal_k,
                result_value=result_value,
                execution_time=Decimal(str(execution_time)),
                result_metadata=metadata
            )
            
        except Exception as e:
            if MONITORING_AVAILABLE:
                error_type = type(e).__name__
                simulation_errors_total.labels(error_type=error_type).inc()
                logger.error(
                    f"Simulation failed",
                    extra_fields={'error': str(e), 'error_type': error_type}
                )
            
            if isinstance(e, (ParameterValidationError, SimulationError)):
                raise
            else:
                raise SimulationError(f"Unexpected error during simulation: {str(e)}")
    
    def batch_simulate(self, k_values: list, experiment_id: UUID = None) -> list[ExperimentResultCreate]:
        """
        Simulate multiple experiments with different k values.
        
        Args:
            k_values: List of k parameters to simulate
            experiment_id: UUID of the experiment (optional)
            
        Returns:
            list[ExperimentResultCreate]: List of simulation results
        """
        results = []
        for k in k_values:
            result = self.simulate(k, experiment_id)
            results.append(result)
        return results
    
    def verify_result(self, k: Union[float, int, str, Decimal], result: Decimal, tolerance: Decimal = Decimal('0.000001')) -> bool:
        """
        Verify that a result matches the expected formula output.
        
        Args:
            k: Input parameter
            result: Result to verify
            tolerance: Acceptable difference for floating point comparison
            
        Returns:
            bool: True if result matches expected value within tolerance
        """
        self.validate_parameter(k)
        
        if isinstance(k, str):
            decimal_k = Decimal(k.strip())
        else:
            decimal_k = Decimal(str(k))
        
        expected = self._calculate_result(decimal_k)
        return abs(result - expected) <= tolerance