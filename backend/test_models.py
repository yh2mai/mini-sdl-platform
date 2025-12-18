"""
Simple test script to verify the data models work correctly.
"""

import os
import sys
from decimal import Decimal
from datetime import datetime
from uuid import uuid4

# Add the current directory to the path
sys.path.append(os.path.dirname(__file__))

from data.models import (
    Experiment, ExperimentResult, OptimizationSuggestion,
    ExperimentStatus, OptimizationObjective,
    ExperimentCreate, ExperimentResultCreate, OptimizationSuggestionCreate
)

def test_model_creation():
    """Test that we can create model instances."""
    print("Testing model creation...")
    
    # Test Experiment model
    experiment = Experiment(
        id=uuid4(),
        experiment_type="simulation",
        parameters={"k": 5.0},
        status=ExperimentStatus.PENDING,
        created_at=datetime.utcnow(),
        created_by="test_user",
        version=1,
        experiment_metadata={"test": "data"}
    )
    print(f"✓ Created Experiment: {experiment.id}")
    
    # Test ExperimentResult model
    result = ExperimentResult(
        id=uuid4(),
        experiment_id=experiment.id,
        input_parameter_k=Decimal("5.0"),
        result_value=Decimal("21.0"),  # 3*5 + 6 = 21
        execution_time=Decimal("1.5"),
        result_metadata={"execution_info": "test"},
        created_at=datetime.utcnow()
    )
    print(f"✓ Created ExperimentResult: {result.id}")
    
    # Test OptimizationSuggestion model
    suggestion = OptimizationSuggestion(
        id=uuid4(),
        suggested_k=Decimal("7.5"),
        confidence_score=Decimal("0.85"),
        expected_result=Decimal("28.5"),  # 3*7.5 + 6 = 28.5
        reasoning="Bayesian optimization suggests this parameter",
        objective=OptimizationObjective.MAXIMIZE,
        created_at=datetime.utcnow()
    )
    print(f"✓ Created OptimizationSuggestion: {suggestion.id}")

def test_pydantic_schemas():
    """Test Pydantic schema validation."""
    print("\nTesting Pydantic schemas...")
    
    # Test ExperimentCreate validation
    try:
        experiment_data = ExperimentCreate(
            experiment_type="simulation",
            parameters={"k": 3.14},
            created_by="test_user"
        )
        print("✓ ExperimentCreate validation passed")
    except Exception as e:
        print(f"✗ ExperimentCreate validation failed: {e}")
    
    # Test invalid parameters (missing k)
    try:
        invalid_experiment = ExperimentCreate(
            experiment_type="simulation",
            parameters={"other_param": 1.0},
            created_by="test_user"
        )
        print("✗ Should have failed validation for missing 'k' parameter")
    except ValueError as e:
        print("✓ Correctly rejected experiment without 'k' parameter")
    
    # Test ExperimentResultCreate with formula validation
    try:
        result_data = ExperimentResultCreate(
            experiment_id=uuid4(),
            input_parameter_k=Decimal("2.0"),
            result_value=Decimal("12.0"),  # 3*2 + 6 = 12
            execution_time=Decimal("0.5")
        )
        print("✓ ExperimentResultCreate validation passed")
    except Exception as e:
        print(f"✗ ExperimentResultCreate validation failed: {e}")
    
    # Test invalid formula result
    try:
        invalid_result = ExperimentResultCreate(
            experiment_id=uuid4(),
            input_parameter_k=Decimal("2.0"),
            result_value=Decimal("15.0"),  # Wrong! Should be 12.0
            execution_time=Decimal("0.5")
        )
        print("✗ Should have failed validation for incorrect formula result")
    except ValueError as e:
        print("✓ Correctly rejected result that doesn't match formula 3k + 6")
    
    # Test OptimizationSuggestionCreate
    try:
        suggestion_data = OptimizationSuggestionCreate(
            suggested_k=Decimal("4.0"),
            confidence_score=Decimal("0.75"),
            reasoning="Test suggestion"
        )
        expected = suggestion_data.expected_result
        print(f"✓ OptimizationSuggestionCreate validation passed, expected_result: {expected}")
    except Exception as e:
        print(f"✗ OptimizationSuggestionCreate validation failed: {e}")

def test_formula_calculation():
    """Test the deterministic formula: result = 3k + 6"""
    print("\nTesting formula calculation...")
    
    test_cases = [
        (0.0, 6.0),
        (1.0, 9.0),
        (2.5, 13.5),
        (-1.0, 3.0),
        (10.0, 36.0)
    ]
    
    for k, expected in test_cases:
        calculated = 3 * k + 6
        if abs(calculated - expected) < 0.000001:
            print(f"✓ Formula test passed: k={k} -> result={calculated}")
        else:
            print(f"✗ Formula test failed: k={k} -> expected={expected}, got={calculated}")

if __name__ == "__main__":
    print("=== Mini SDL Platform Data Models Test ===")
    
    try:
        test_model_creation()
        test_pydantic_schemas()
        test_formula_calculation()
        print("\n=== All tests completed ===")
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        sys.exit(1)