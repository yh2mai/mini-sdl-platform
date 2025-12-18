#!/usr/bin/env python3
"""
Test script for Airflow setup and DAG validation.

This script tests the Airflow configuration and validates that DAGs
are properly configured and can be loaded.
"""

import os
import sys
from pathlib import Path

# Add backend to path for imports
backend_path = Path(__file__).parent.parent
sys.path.append(str(backend_path))

def test_dag_imports():
    """Test that all DAGs can be imported without errors."""
    
    print("Testing DAG imports...")
    
    try:
        # Test experiment execution DAG
        from workflows.experiment_execution_dag import dag as experiment_dag
        print(f"✓ Experiment DAG loaded: {experiment_dag.dag_id}")
        
        # Test optimization DAG
        from workflows.optimization_dag import dag as optimization_dag
        print(f"✓ Optimization DAG loaded: {optimization_dag.dag_id}")
        
        # Test data cleanup DAG
        from workflows.data_cleanup_dag import dag as cleanup_dag
        print(f"✓ Data cleanup DAG loaded: {cleanup_dag.dag_id}")
        
        return True
        
    except Exception as e:
        print(f"✗ DAG import failed: {e}")
        return False

def test_airflow_client():
    """Test Airflow client functionality."""
    
    print("\nTesting Airflow client...")
    
    try:
        from workflows.airflow_client import AirflowClient
        
        # Create client (this will test basic configuration)
        client = AirflowClient()
        print(f"✓ Airflow client created for: {client.airflow_url}")
        
        # Test health check (may fail if Airflow is not running)
        try:
            is_healthy = client.health_check()
            if is_healthy:
                print("✓ Airflow health check passed")
            else:
                print("⚠ Airflow health check failed (Airflow may not be running)")
        except Exception as e:
            print(f"⚠ Airflow health check error: {e}")
        
        return True
        
    except Exception as e:
        print(f"✗ Airflow client test failed: {e}")
        return False

def test_database_models():
    """Test that database models are properly configured."""
    
    print("\nTesting database models...")
    
    try:
        from data.models import WorkflowRun, AuditLog
        print("✓ Workflow models imported successfully")
        
        # Test model creation (without database connection)
        workflow_run = WorkflowRun(
            experiment_id="00000000-0000-0000-0000-000000000000",
            dag_id="test_dag",
            run_id="test_run",
            status="running"
        )
        print("✓ WorkflowRun model creation test passed")
        
        return True
        
    except Exception as e:
        print(f"✗ Database model test failed: {e}")
        return False

def test_environment_setup():
    """Test that environment variables are properly configured."""
    
    print("\nTesting environment setup...")
    
    # Check required environment variables
    required_vars = [
        "DATABASE_URL",
    ]
    
    optional_vars = [
        "AIRFLOW_URL",
        "REDIS_URL",
    ]
    
    all_good = True
    
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value}")
        else:
            print(f"✗ {var}: Not set (required)")
            all_good = False
    
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"✓ {var}: {value}")
        else:
            print(f"⚠ {var}: Not set (optional, will use default)")
    
    return all_good

def test_dag_structure():
    """Test DAG structure and task dependencies."""
    
    print("\nTesting DAG structure...")
    
    try:
        from workflows.experiment_execution_dag import dag as experiment_dag
        
        # Check DAG properties
        print(f"✓ DAG ID: {experiment_dag.dag_id}")
        print(f"✓ Schedule: {experiment_dag.schedule_interval}")
        print(f"✓ Max active runs: {experiment_dag.max_active_runs}")
        
        # Check tasks
        task_ids = [task.task_id for task in experiment_dag.tasks]
        expected_tasks = [
            'validate_parameters',
            'update_status_running',
            'execute_simulation',
            'store_results',
            'update_status_completed',
            'log_workflow_execution',
            'handle_failure'
        ]
        
        for expected_task in expected_tasks:
            if expected_task in task_ids:
                print(f"✓ Task found: {expected_task}")
            else:
                print(f"✗ Task missing: {expected_task}")
                return False
        
        print(f"✓ Total tasks: {len(task_ids)}")
        return True
        
    except Exception as e:
        print(f"✗ DAG structure test failed: {e}")
        return False

def main():
    """Run all tests."""
    
    print("=== Airflow Setup Test ===")
    print()
    
    tests = [
        ("Environment Setup", test_environment_setup),
        ("Database Models", test_database_models),
        ("DAG Imports", test_dag_imports),
        ("DAG Structure", test_dag_structure),
        ("Airflow Client", test_airflow_client),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n=== Test Summary ===")
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nPassed: {passed}/{total}")
    
    if passed == total:
        print("✓ All tests passed! Airflow setup is ready.")
        return 0
    else:
        print("✗ Some tests failed. Please check the configuration.")
        return 1

if __name__ == "__main__":
    sys.exit(main())