"""
Basic tests for the ExperimentSimulator to verify implementation.
"""

import pytest
from decimal import Decimal
from uuid import uuid4

from .simulator import ExperimentSimulator, ParameterValidationError, SimulationError


def test_basic_simulation():
    """Test basic simulation functionality with the formula 3k + 6."""
    simulator = ExperimentSimulator()
    
    # Test with various k values
    test_cases = [
        (0, 6),      # 3*0 + 6 = 6
        (1, 9),      # 3*1 + 6 = 9
        (2, 12),     # 3*2 + 6 = 12
        (-1, 3),     # 3*(-1) + 6 = 3
        (0.5, 7.5),  # 3*0.5 + 6 = 7.5
    ]
    
    for k, expected in test_cases:
        result = simulator.simulate(k)
        assert result.input_parameter_k == Decimal(str(k))
        assert result.result_value == Decimal(str(expected))
        assert result.execution_time > 0
        assert "formula" in result.result_metadata
        assert result.result_metadata["formula"] == "3k + 6"


def test_parameter_validation():
    """Test parameter validation functionality."""
    simulator = ExperimentSimulator()
    
    # Valid parameters should pass
    valid_params = [0, 1, -1, 0.5, "1.5", Decimal("2.5")]
    for param in valid_params:
        assert simulator.validate_parameter(param) is True
    
    # Invalid parameters should raise ParameterValidationError
    invalid_params = [None, "", "   ", "abc", "NaN", float('inf'), float('-inf')]
    for param in invalid_params:
        with pytest.raises(ParameterValidationError):
            simulator.validate_parameter(param)


def test_deterministic_results():
    """Test that the same parameter produces identical results."""
    simulator = ExperimentSimulator()
    
    k = 2.5
    result1 = simulator.simulate(k)
    result2 = simulator.simulate(k)
    
    # Results should be identical (deterministic)
    assert result1.input_parameter_k == result2.input_parameter_k
    assert result1.result_value == result2.result_value
    # Execution times may vary slightly due to timing simulation


def test_result_verification():
    """Test the result verification functionality."""
    simulator = ExperimentSimulator()
    
    # Test correct results
    assert simulator.verify_result(1, Decimal("9")) is True
    assert simulator.verify_result(0, Decimal("6")) is True
    assert simulator.verify_result(-1, Decimal("3")) is True
    
    # Test incorrect results
    assert simulator.verify_result(1, Decimal("10")) is False
    assert simulator.verify_result(0, Decimal("5")) is False


def test_batch_simulation():
    """Test batch simulation functionality."""
    simulator = ExperimentSimulator()
    
    k_values = [0, 1, 2, 3]
    expected_results = [6, 9, 12, 15]  # 3k + 6 for each k
    
    results = simulator.batch_simulate(k_values)
    
    assert len(results) == len(k_values)
    for i, result in enumerate(results):
        assert result.input_parameter_k == Decimal(str(k_values[i]))
        assert result.result_value == Decimal(str(expected_results[i]))


if __name__ == "__main__":
    # Run basic tests
    test_basic_simulation()
    test_parameter_validation()
    test_deterministic_results()
    test_result_verification()
    test_batch_simulation()
    print("All basic tests passed!")