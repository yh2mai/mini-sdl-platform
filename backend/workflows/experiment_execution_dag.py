"""
Experiment Execution DAG for Mini SDL Platform

This DAG orchestrates the execution of experiments including:
- Parameter validation
- Experiment simulation
- Result storage
- Error handling and retry logic
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago
from airflow.models import Variable
from airflow.exceptions import AirflowException

# Add the backend directory to Python path for imports
sys.path.append('/opt/airflow')
sys.path.append('/opt/airflow/dags')

# Default arguments for the DAG
default_args = {
    'owner': 'sdl-platform',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=1),
    'retry_exponential_backoff': True,
    'max_retry_delay': timedelta(minutes=10),
}

# Create the DAG
dag = DAG(
    'experiment_execution_dag',
    default_args=default_args,
    description='Execute experiments with simulation and result storage',
    schedule_interval=None,  # Triggered manually or via API
    catchup=False,
    max_active_runs=5,
    tags=['experiment', 'simulation', 'sdl-platform'],
)

def validate_experiment_parameters(**context) -> Dict[str, Any]:
    """
    Validate experiment parameters before execution.
    
    Args:
        context: Airflow context containing DAG run configuration
        
    Returns:
        Dict containing validated parameters
        
    Raises:
        AirflowException: If parameters are invalid
    """
    try:
        # Get parameters from DAG run configuration
        dag_run = context['dag_run']
        if not dag_run or not dag_run.conf:
            raise AirflowException("No configuration provided for DAG run")
        
        experiment_config = dag_run.conf
        experiment_id = experiment_config.get('experiment_id')
        parameters = experiment_config.get('parameters', {})
        
        if not experiment_id:
            raise AirflowException("experiment_id is required in DAG run configuration")
        
        # Validate parameter k
        k_value = parameters.get('k')
        if k_value is None:
            raise AirflowException("Parameter 'k' is required")
        
        try:
            k_float = float(k_value)
        except (ValueError, TypeError) as e:
            raise AirflowException(f"Parameter 'k' must be a valid number: {e}")
        
        # Additional validation constraints can be added here
        if not (-1000 <= k_float <= 1000):
            raise AirflowException("Parameter 'k' must be between -1000 and 1000")
        
        validated_config = {
            'experiment_id': experiment_id,
            'k': k_float,
            'experiment_type': experiment_config.get('experiment_type', 'simulation'),
            'created_by': experiment_config.get('created_by', 'airflow'),
        }
        
        print(f"Validated experiment parameters: {validated_config}")
        return validated_config
        
    except Exception as e:
        print(f"Parameter validation failed: {str(e)}")
        raise AirflowException(f"Parameter validation failed: {str(e)}")

def update_experiment_status(**context) -> None:
    """
    Update experiment status in the database.
    
    Args:
        context: Airflow context
    """
    try:
        import sys
        import os
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import Experiment, ExperimentStatus
        from sqlalchemy.orm import Session
        
        # Get validated parameters from previous task
        ti = context['ti']
        validated_config = ti.xcom_pull(task_ids='validate_parameters')
        experiment_id = validated_config['experiment_id']
        
        # Get status from task instance
        status = context.get('status', ExperimentStatus.RUNNING)
        
        # Update database
        with get_db_session() as db:
            experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
            if not experiment:
                raise AirflowException(f"Experiment {experiment_id} not found")
            
            experiment.status = status
            if status == ExperimentStatus.RUNNING and not experiment.started_at:
                experiment.started_at = datetime.utcnow()
            elif status in [ExperimentStatus.COMPLETED, ExperimentStatus.FAILED, ExperimentStatus.CANCELLED]:
                experiment.completed_at = datetime.utcnow()
            
            db.commit()
            print(f"Updated experiment {experiment_id} status to {status}")
            
    except Exception as e:
        print(f"Failed to update experiment status: {str(e)}")
        raise AirflowException(f"Failed to update experiment status: {str(e)}")

def execute_simulation(**context) -> Dict[str, Any]:
    """
    Execute the experiment simulation using the deterministic formula.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing simulation results
    """
    try:
        import sys
        import time
        from decimal import Decimal
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from simulation.simulator import ExperimentSimulator
        
        # Try to import monitoring
        try:
            from monitoring.performance import performance_monitor
            from monitoring.logging_config import get_logger
            MONITORING_AVAILABLE = True
            logger = get_logger(__name__)
        except ImportError:
            MONITORING_AVAILABLE = False
            logger = None
        
        # Get validated parameters from previous task
        ti = context['ti']
        validated_config = ti.xcom_pull(task_ids='validate_parameters')
        k_value = validated_config['k']
        experiment_id = validated_config['experiment_id']
        
        if MONITORING_AVAILABLE and logger:
            logger.info(
                f"Executing simulation",
                extra_fields={
                    'experiment_id': experiment_id,
                    'k': k_value
                }
            )
        else:
            print(f"Executing simulation for experiment {experiment_id} with k={k_value}")
        
        # Start performance tracking
        if MONITORING_AVAILABLE:
            perf = performance_monitor.get_experiment(experiment_id)
            if perf:
                perf.start_phase('simulation', {'k': k_value})
        
        # Initialize simulator and run simulation
        simulator = ExperimentSimulator()
        start_time = time.time()
        
        # Execute simulation
        result = simulator.simulate(k_value)
        
        execution_time = time.time() - start_time
        
        # Complete performance tracking
        if MONITORING_AVAILABLE:
            perf = performance_monitor.get_experiment(experiment_id)
            if perf:
                perf.complete_phase('simulation')
        
        simulation_result = {
            'experiment_id': experiment_id,
            'input_parameter_k': Decimal(str(k_value)),
            'result_value': result.result_value,
            'execution_time': Decimal(str(execution_time)),
            'result_metadata': result.metadata,
        }
        
        if MONITORING_AVAILABLE and logger:
            logger.info(
                f"Simulation completed",
                extra_fields={
                    'experiment_id': experiment_id,
                    'result': float(result.result_value),
                    'execution_time': execution_time
                }
            )
        else:
            print(f"Simulation completed: {simulation_result}")
        
        return simulation_result
        
    except Exception as e:
        if MONITORING_AVAILABLE and logger:
            logger.error(
                f"Simulation execution failed",
                extra_fields={'error': str(e)}
            )
        else:
            print(f"Simulation execution failed: {str(e)}")
        raise AirflowException(f"Simulation execution failed: {str(e)}")

def store_results(**context) -> None:
    """
    Store experiment results in the database.
    
    Args:
        context: Airflow context
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import ExperimentResult
        
        # Get simulation results from previous task
        ti = context['ti']
        simulation_result = ti.xcom_pull(task_ids='execute_simulation')
        
        print(f"Storing results: {simulation_result}")
        
        # Create result record
        result_record = ExperimentResult(
            experiment_id=simulation_result['experiment_id'],
            input_parameter_k=simulation_result['input_parameter_k'],
            result_value=simulation_result['result_value'],
            execution_time=simulation_result['execution_time'],
            result_metadata=simulation_result['result_metadata'],
        )
        
        # Store in database
        with get_db_session() as db:
            db.add(result_record)
            db.commit()
            print(f"Results stored successfully for experiment {simulation_result['experiment_id']}")
            
    except Exception as e:
        print(f"Failed to store results: {str(e)}")
        raise AirflowException(f"Failed to store results: {str(e)}")

def log_workflow_execution(**context) -> None:
    """
    Log workflow execution details to the database.
    
    Args:
        context: Airflow context
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import WorkflowRun
        
        # Get DAG run information
        dag_run = context['dag_run']
        ti = context['ti']
        validated_config = ti.xcom_pull(task_ids='validate_parameters')
        
        # Create workflow run record
        workflow_run = WorkflowRun(
            experiment_id=validated_config['experiment_id'],
            dag_id=dag_run.dag_id,
            run_id=dag_run.run_id,
            status='completed',
            started_at=dag_run.start_date,
            completed_at=datetime.utcnow(),
            logs={
                'dag_run_id': dag_run.run_id,
                'execution_date': dag_run.execution_date.isoformat() if dag_run.execution_date else None,
                'tasks_completed': ['validate_parameters', 'update_status_running', 'execute_simulation', 'store_results'],
            }
        )
        
        # Store in database
        with get_db_session() as db:
            db.add(workflow_run)
            db.commit()
            print(f"Workflow execution logged for experiment {validated_config['experiment_id']}")
            
    except Exception as e:
        print(f"Failed to log workflow execution: {str(e)}")
        # Don't fail the DAG for logging issues
        print("Continuing despite logging failure")

def handle_failure(**context) -> None:
    """
    Handle workflow failure by updating experiment status and logging error.
    
    Args:
        context: Airflow context
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import Experiment, ExperimentStatus, WorkflowRun
        
        # Get experiment information
        dag_run = context['dag_run']
        if dag_run and dag_run.conf:
            experiment_id = dag_run.conf.get('experiment_id')
            
            if experiment_id:
                # Update experiment status to failed
                with get_db_session() as db:
                    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
                    if experiment:
                        experiment.status = ExperimentStatus.FAILED
                        experiment.completed_at = datetime.utcnow()
                        db.commit()
                
                # Log failed workflow run
                workflow_run = WorkflowRun(
                    experiment_id=experiment_id,
                    dag_id=dag_run.dag_id,
                    run_id=dag_run.run_id,
                    status='failed',
                    started_at=dag_run.start_date,
                    completed_at=datetime.utcnow(),
                    logs={
                        'error': 'Workflow execution failed',
                        'dag_run_id': dag_run.run_id,
                        'failed_task': context.get('task_instance', {}).task_id if context.get('task_instance') else 'unknown',
                    }
                )
                
                with get_db_session() as db:
                    db.add(workflow_run)
                    db.commit()
                
                print(f"Failure handled for experiment {experiment_id}")
        
    except Exception as e:
        print(f"Failed to handle workflow failure: {str(e)}")

# Define tasks
validate_parameters_task = PythonOperator(
    task_id='validate_parameters',
    python_callable=validate_experiment_parameters,
    dag=dag,
)

update_status_running_task = PythonOperator(
    task_id='update_status_running',
    python_callable=update_experiment_status,
    op_kwargs={'status': 'running'},
    dag=dag,
)

execute_simulation_task = PythonOperator(
    task_id='execute_simulation',
    python_callable=execute_simulation,
    dag=dag,
)

store_results_task = PythonOperator(
    task_id='store_results',
    python_callable=store_results,
    dag=dag,
)

update_status_completed_task = PythonOperator(
    task_id='update_status_completed',
    python_callable=update_experiment_status,
    op_kwargs={'status': 'completed'},
    dag=dag,
)

log_workflow_task = PythonOperator(
    task_id='log_workflow_execution',
    python_callable=log_workflow_execution,
    dag=dag,
)

handle_failure_task = PythonOperator(
    task_id='handle_failure',
    python_callable=handle_failure,
    trigger_rule='one_failed',
    dag=dag,
)

# Define task dependencies
validate_parameters_task >> update_status_running_task >> execute_simulation_task >> store_results_task >> update_status_completed_task >> log_workflow_task

# Add failure handling
[validate_parameters_task, update_status_running_task, execute_simulation_task, store_results_task, update_status_completed_task] >> handle_failure_task