#!/usr/bin/env python3
"""
Validate DAG syntax without requiring Airflow installation.

This script checks DAG files for syntax errors and basic structure
without importing Airflow modules.
"""

import ast
import sys
from pathlib import Path

def validate_python_syntax(file_path):
    """Validate Python syntax of a file."""
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse the AST to check for syntax errors
        ast.parse(content)
        return True, None
        
    except SyntaxError as e:
        return False, f"Syntax error: {e}"
    except Exception as e:
        return False, f"Error reading file: {e}"

def check_dag_structure(file_path):
    """Check basic DAG structure without importing."""
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for required elements
        checks = {
            'DAG import': 'from airflow import DAG' in content,
            'DAG creation': 'DAG(' in content,
            'default_args': 'default_args' in content,
            'PythonOperator': 'PythonOperator' in content,
            'task dependencies': '>>' in content,
        }
        
        return checks
        
    except Exception as e:
        return {"error": str(e)}

def main():
    """Validate all DAG files."""
    
    print("=== DAG Validation ===")
    
    # Get DAG files
    workflows_dir = Path(__file__).parent
    dag_files = [
        workflows_dir / "experiment_execution_dag.py",
        workflows_dir / "optimization_dag.py",
        workflows_dir / "data_cleanup_dag.py"
    ]
    
    all_valid = True
    
    for dag_file in dag_files:
        print(f"\n--- Validating {dag_file.name} ---")
        
        if not dag_file.exists():
            print(f"✗ File not found: {dag_file}")
            all_valid = False
            continue
        
        # Check syntax
        is_valid, error = validate_python_syntax(dag_file)
        if is_valid:
            print("✓ Python syntax is valid")
        else:
            print(f"✗ {error}")
            all_valid = False
            continue
        
        # Check structure
        structure_checks = check_dag_structure(dag_file)
        if "error" in structure_checks:
            print(f"✗ Structure check failed: {structure_checks['error']}")
            all_valid = False
        else:
            for check_name, passed in structure_checks.items():
                status = "✓" if passed else "✗"
                print(f"{status} {check_name}")
                if not passed:
                    all_valid = False
    
    print(f"\n=== Summary ===")
    if all_valid:
        print("✓ All DAG files are valid!")
        return 0
    else:
        print("✗ Some DAG files have issues.")
        return 1

if __name__ == "__main__":
    sys.exit(main())