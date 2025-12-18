"""
Optimization DAG for Mini SDL Platform

This DAG handles AI model training and parameter optimization
based on historical experiment data.
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, List

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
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
    'retries': 2,
    'retry_delay': timedelta(minutes=2),
    'retry_exponential_backoff': True,
    'max_retry_delay': timedelta(minutes=10),
}

# Create the DAG
dag = DAG(
    'optimization_dag',
    default_args=default_args,
    description='AI model training and parameter optimization',
    schedule_interval=timedelta(hours=6),  # Run every 6 hours
    catchup=False,
    max_active_runs=1,
    tags=['optimization', 'ai', 'sdl-platform'],
)

def collect_training_data(**context) -> Dict[str, Any]:
    """
    Collect historical experiment data for model training.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing training data statistics
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import Experiment, ExperimentResult, ExperimentStatus
        from sqlalchemy import func
        
        with get_db_session() as db:
            # Get completed experiments with results
            completed_experiments = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.COMPLETED
            ).count()
            
            # Get total number of results
            total_results = db.query(ExperimentResult).count()
            
            # Get recent results (last 24 hours)
            recent_cutoff = datetime.utcnow() - timedelta(hours=24)
            recent_results = db.query(ExperimentResult).filter(
                ExperimentResult.created_at >= recent_cutoff
            ).count()
            
            # Get parameter range statistics
            k_stats = db.query(
                func.min(ExperimentResult.input_parameter_k).label('min_k'),
                func.max(ExperimentResult.input_parameter_k).label('max_k'),
                func.avg(ExperimentResult.input_parameter_k).label('avg_k'),
                func.count(ExperimentResult.input_parameter_k).label('count_k')
            ).first()
            
            training_data_stats = {
                'completed_experiments': completed_experiments,
                'total_results': total_results,
                'recent_results': recent_results,
                'parameter_stats': {
                    'min_k': float(k_stats.min_k) if k_stats.min_k else None,
                    'max_k': float(k_stats.max_k) if k_stats.max_k else None,
                    'avg_k': float(k_stats.avg_k) if k_stats.avg_k else None,
                    'count_k': k_stats.count_k
                },
                'collection_timestamp': datetime.utcnow().isoformat()
            }
            
            print(f"Collected training data: {training_data_stats}")
            
            # Check if we have enough data for training
            if total_results < 10:
                print("Insufficient data for model training (need at least 10 results)")
                training_data_stats['sufficient_data'] = False
            else:
                training_data_stats['sufficient_data'] = True
            
            return training_data_stats
            
    except Exception as e:
        print(f"Failed to collect training data: {str(e)}")
        raise AirflowException(f"Failed to collect training data: {str(e)}")

def train_optimization_model(**context) -> Dict[str, Any]:
    """
    Train the AI optimization model using collected data.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing model training results
    """
    try:
        import sys
        import numpy as np
        from decimal import Decimal
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import ExperimentResult
        
        # Get training data statistics from previous task
        ti = context['ti']
        training_stats = ti.xcom_pull(task_ids='collect_training_data')
        
        if not training_stats.get('sufficient_data', False):
            print("Skipping model training due to insufficient data")
            return {
                'model_trained': False,
                'reason': 'insufficient_data',
                'training_timestamp': datetime.utcnow().isoformat()
            }
        
        # Fetch actual training data
        with get_db_session() as db:
            results = db.query(ExperimentResult).order_by(
                ExperimentResult.created_at.desc()
            ).limit(1000).all()  # Use last 1000 results for training
            
            if not results:
                raise AirflowException("No training data available")
            
            # Prepare training data
            X = np.array([float(r.input_parameter_k) for r in results])
            y = np.array([float(r.result_value) for r in results])
            
            # Since we know the formula is result = 3k + 6, we can validate our data
            expected_y = 3 * X + 6
            mse = np.mean((y - expected_y) ** 2)
            
            print(f"Training data validation - MSE from expected formula: {mse}")
            
            # For this simulation, we don't need complex ML since we know the formula
            # But we can still compute statistics for optimization suggestions
            k_mean = np.mean(X)
            k_std = np.std(X)
            result_mean = np.mean(y)
            result_std = np.std(y)
            
            model_stats = {
                'model_trained': True,
                'training_samples': len(results),
                'parameter_statistics': {
                    'k_mean': float(k_mean),
                    'k_std': float(k_std),
                    'k_min': float(np.min(X)),
                    'k_max': float(np.max(X))
                },
                'result_statistics': {
                    'result_mean': float(result_mean),
                    'result_std': float(result_std),
                    'result_min': float(np.min(y)),
                    'result_max': float(np.max(y))
                },
                'validation_mse': float(mse),
                'training_timestamp': datetime.utcnow().isoformat()
            }
            
            print(f"Model training completed: {model_stats}")
            return model_stats
            
    except Exception as e:
        print(f"Model training failed: {str(e)}")
        raise AirflowException(f"Model training failed: {str(e)}")

def generate_optimization_suggestions(**context) -> Dict[str, Any]:
    """
    Generate parameter optimization suggestions based on trained model.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing optimization suggestions
    """
    try:
        import sys
        import numpy as np
        from decimal import Decimal
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import OptimizationSuggestion, OptimizationObjective
        
        # Get model training results from previous task
        ti = context['ti']
        model_stats = ti.xcom_pull(task_ids='train_optimization_model')
        
        if not model_stats.get('model_trained', False):
            print("Skipping suggestion generation - model not trained")
            return {
                'suggestions_generated': False,
                'reason': 'model_not_trained',
                'generation_timestamp': datetime.utcnow().isoformat()
            }
        
        # Generate suggestions based on parameter statistics
        param_stats = model_stats['parameter_statistics']
        k_mean = param_stats['k_mean']
        k_std = param_stats['k_std']
        k_min = param_stats['k_min']
        k_max = param_stats['k_max']
        
        # Generate diverse suggestions
        suggestions = []
        
        # Suggestion 1: Explore higher values (maximize result)
        k_high = min(k_mean + 2 * k_std, k_max + 10)  # Explore beyond current range
        suggestions.append({
            'suggested_k': k_high,
            'confidence_score': 0.8,
            'reasoning': f'Exploring higher parameter values to maximize results. Based on mean={k_mean:.2f}, std={k_std:.2f}',
            'objective': OptimizationObjective.MAXIMIZE
        })
        
        # Suggestion 2: Explore lower values (for completeness)
        k_low = max(k_mean - 2 * k_std, k_min - 10)  # Explore beyond current range
        suggestions.append({
            'suggested_k': k_low,
            'confidence_score': 0.7,
            'reasoning': f'Exploring lower parameter values for comprehensive coverage. Based on mean={k_mean:.2f}, std={k_std:.2f}',
            'objective': OptimizationObjective.MINIMIZE
        })
        
        # Suggestion 3: Explore around optimal region
        k_optimal = k_mean + k_std  # Slightly above mean
        suggestions.append({
            'suggested_k': k_optimal,
            'confidence_score': 0.9,
            'reasoning': f'Exploring around statistically promising region. Based on historical data analysis',
            'objective': OptimizationObjective.MAXIMIZE
        })
        
        # Store suggestions in database
        stored_suggestions = []
        with get_db_session() as db:
            for suggestion in suggestions:
                # Calculate expected result using the known formula
                expected_result = 3 * suggestion['suggested_k'] + 6
                
                suggestion_record = OptimizationSuggestion(
                    suggested_k=Decimal(str(suggestion['suggested_k'])),
                    confidence_score=Decimal(str(suggestion['confidence_score'])),
                    expected_result=Decimal(str(expected_result)),
                    reasoning=suggestion['reasoning'],
                    objective=suggestion['objective']
                )
                
                db.add(suggestion_record)
                stored_suggestions.append({
                    'suggested_k': suggestion['suggested_k'],
                    'expected_result': expected_result,
                    'confidence_score': suggestion['confidence_score'],
                    'reasoning': suggestion['reasoning'],
                    'objective': suggestion['objective'].value
                })
            
            db.commit()
        
        result = {
            'suggestions_generated': True,
            'num_suggestions': len(stored_suggestions),
            'suggestions': stored_suggestions,
            'generation_timestamp': datetime.utcnow().isoformat()
        }
        
        print(f"Generated optimization suggestions: {result}")
        return result
        
    except Exception as e:
        print(f"Failed to generate optimization suggestions: {str(e)}")
        raise AirflowException(f"Failed to generate optimization suggestions: {str(e)}")

def cleanup_old_suggestions(**context) -> None:
    """
    Clean up old optimization suggestions to prevent database bloat.
    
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
        from data.models import OptimizationSuggestion
        
        # Delete suggestions older than 7 days that haven't been used
        cutoff_date = datetime.utcnow() - timedelta(days=7)
        
        with get_db_session() as db:
            deleted_count = db.query(OptimizationSuggestion).filter(
                OptimizationSuggestion.created_at < cutoff_date,
                OptimizationSuggestion.used_in_experiment_id.is_(None)
            ).delete()
            
            db.commit()
            
            print(f"Cleaned up {deleted_count} old optimization suggestions")
            
    except Exception as e:
        print(f"Failed to cleanup old suggestions: {str(e)}")
        # Don't fail the DAG for cleanup issues
        print("Continuing despite cleanup failure")

# Define tasks
collect_data_task = PythonOperator(
    task_id='collect_training_data',
    python_callable=collect_training_data,
    dag=dag,
)

train_model_task = PythonOperator(
    task_id='train_optimization_model',
    python_callable=train_optimization_model,
    dag=dag,
)

generate_suggestions_task = PythonOperator(
    task_id='generate_optimization_suggestions',
    python_callable=generate_optimization_suggestions,
    dag=dag,
)

cleanup_task = PythonOperator(
    task_id='cleanup_old_suggestions',
    python_callable=cleanup_old_suggestions,
    dag=dag,
)

# Define task dependencies
collect_data_task >> train_model_task >> generate_suggestions_task >> cleanup_task