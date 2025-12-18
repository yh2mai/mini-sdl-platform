"""
Data Cleanup DAG for Mini SDL Platform

This DAG handles periodic data maintenance including:
- Cleaning up old experiment data
- Archiving completed workflows
- Database maintenance tasks
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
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
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# Create the DAG
dag = DAG(
    'data_cleanup_dag',
    default_args=default_args,
    description='Periodic data maintenance and cleanup',
    schedule_interval=timedelta(days=1),  # Run daily
    catchup=False,
    max_active_runs=1,
    tags=['maintenance', 'cleanup', 'sdl-platform'],
)

def cleanup_old_experiments(**context) -> Dict[str, Any]:
    """
    Clean up old experiment records based on retention policy.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing cleanup statistics
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import Experiment, ExperimentStatus
        
        # Define retention periods
        failed_retention_days = 7  # Keep failed experiments for 7 days
        cancelled_retention_days = 3  # Keep cancelled experiments for 3 days
        completed_retention_days = 30  # Keep completed experiments for 30 days
        
        cleanup_stats = {
            'failed_deleted': 0,
            'cancelled_deleted': 0,
            'old_completed_deleted': 0,
            'cleanup_timestamp': datetime.utcnow().isoformat()
        }
        
        with get_db_session() as db:
            # Clean up old failed experiments
            failed_cutoff = datetime.utcnow() - timedelta(days=failed_retention_days)
            failed_deleted = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.FAILED,
                Experiment.completed_at < failed_cutoff
            ).delete()
            cleanup_stats['failed_deleted'] = failed_deleted
            
            # Clean up old cancelled experiments
            cancelled_cutoff = datetime.utcnow() - timedelta(days=cancelled_retention_days)
            cancelled_deleted = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.CANCELLED,
                Experiment.completed_at < cancelled_cutoff
            ).delete()
            cleanup_stats['cancelled_deleted'] = cancelled_deleted
            
            # Clean up very old completed experiments (keep recent ones for analysis)
            completed_cutoff = datetime.utcnow() - timedelta(days=completed_retention_days)
            old_completed_deleted = db.query(Experiment).filter(
                Experiment.status == ExperimentStatus.COMPLETED,
                Experiment.completed_at < completed_cutoff
            ).delete()
            cleanup_stats['old_completed_deleted'] = old_completed_deleted
            
            db.commit()
        
        print(f"Experiment cleanup completed: {cleanup_stats}")
        return cleanup_stats
        
    except Exception as e:
        print(f"Failed to cleanup old experiments: {str(e)}")
        raise AirflowException(f"Failed to cleanup old experiments: {str(e)}")

def cleanup_workflow_runs(**context) -> Dict[str, Any]:
    """
    Clean up old workflow run records.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing cleanup statistics
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import WorkflowRun
        
        # Keep workflow runs for 14 days
        retention_days = 14
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        with get_db_session() as db:
            deleted_count = db.query(WorkflowRun).filter(
                WorkflowRun.completed_at < cutoff_date
            ).delete()
            
            db.commit()
        
        cleanup_stats = {
            'workflow_runs_deleted': deleted_count,
            'retention_days': retention_days,
            'cleanup_timestamp': datetime.utcnow().isoformat()
        }
        
        print(f"Workflow runs cleanup completed: {cleanup_stats}")
        return cleanup_stats
        
    except Exception as e:
        print(f"Failed to cleanup workflow runs: {str(e)}")
        raise AirflowException(f"Failed to cleanup workflow runs: {str(e)}")

def cleanup_audit_logs(**context) -> Dict[str, Any]:
    """
    Clean up old audit log records.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing cleanup statistics
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from data.models import AuditLog
        
        # Keep audit logs for 90 days (longer retention for compliance)
        retention_days = 90
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        with get_db_session() as db:
            deleted_count = db.query(AuditLog).filter(
                AuditLog.changed_at < cutoff_date
            ).delete()
            
            db.commit()
        
        cleanup_stats = {
            'audit_logs_deleted': deleted_count,
            'retention_days': retention_days,
            'cleanup_timestamp': datetime.utcnow().isoformat()
        }
        
        print(f"Audit logs cleanup completed: {cleanup_stats}")
        return cleanup_stats
        
    except Exception as e:
        print(f"Failed to cleanup audit logs: {str(e)}")
        raise AirflowException(f"Failed to cleanup audit logs: {str(e)}")

def vacuum_database(**context) -> Dict[str, Any]:
    """
    Perform database maintenance operations.
    
    Args:
        context: Airflow context
        
    Returns:
        Dict containing maintenance statistics
    """
    try:
        import sys
        
        # Add paths for imports
        backend_path = '/opt/airflow'
        if backend_path not in sys.path:
            sys.path.append(backend_path)
        
        from data.database import get_db_session
        from sqlalchemy import text
        
        maintenance_stats = {
            'vacuum_completed': False,
            'analyze_completed': False,
            'maintenance_timestamp': datetime.utcnow().isoformat()
        }
        
        with get_db_session() as db:
            # Run VACUUM to reclaim space
            try:
                db.execute(text("VACUUM"))
                maintenance_stats['vacuum_completed'] = True
                print("Database VACUUM completed")
            except Exception as e:
                print(f"VACUUM failed: {e}")
            
            # Run ANALYZE to update statistics
            try:
                db.execute(text("ANALYZE"))
                maintenance_stats['analyze_completed'] = True
                print("Database ANALYZE completed")
            except Exception as e:
                print(f"ANALYZE failed: {e}")
            
            db.commit()
        
        print(f"Database maintenance completed: {maintenance_stats}")
        return maintenance_stats
        
    except Exception as e:
        print(f"Database maintenance failed: {str(e)}")
        # Don't fail the DAG for maintenance issues
        print("Continuing despite maintenance failure")
        return {
            'vacuum_completed': False,
            'analyze_completed': False,
            'error': str(e),
            'maintenance_timestamp': datetime.utcnow().isoformat()
        }

def generate_cleanup_report(**context) -> None:
    """
    Generate a summary report of cleanup activities.
    
    Args:
        context: Airflow context
    """
    try:
        # Get results from previous tasks
        ti = context['ti']
        
        experiment_cleanup = ti.xcom_pull(task_ids='cleanup_old_experiments') or {}
        workflow_cleanup = ti.xcom_pull(task_ids='cleanup_workflow_runs') or {}
        audit_cleanup = ti.xcom_pull(task_ids='cleanup_audit_logs') or {}
        db_maintenance = ti.xcom_pull(task_ids='vacuum_database') or {}
        
        # Generate summary report
        report = {
            'cleanup_date': datetime.utcnow().isoformat(),
            'experiment_cleanup': experiment_cleanup,
            'workflow_cleanup': workflow_cleanup,
            'audit_cleanup': audit_cleanup,
            'database_maintenance': db_maintenance,
            'total_records_deleted': (
                experiment_cleanup.get('failed_deleted', 0) +
                experiment_cleanup.get('cancelled_deleted', 0) +
                experiment_cleanup.get('old_completed_deleted', 0) +
                workflow_cleanup.get('workflow_runs_deleted', 0) +
                audit_cleanup.get('audit_logs_deleted', 0)
            )
        }
        
        print("=== Data Cleanup Report ===")
        print(f"Cleanup Date: {report['cleanup_date']}")
        print(f"Total Records Deleted: {report['total_records_deleted']}")
        print(f"Failed Experiments Deleted: {experiment_cleanup.get('failed_deleted', 0)}")
        print(f"Cancelled Experiments Deleted: {experiment_cleanup.get('cancelled_deleted', 0)}")
        print(f"Old Completed Experiments Deleted: {experiment_cleanup.get('old_completed_deleted', 0)}")
        print(f"Workflow Runs Deleted: {workflow_cleanup.get('workflow_runs_deleted', 0)}")
        print(f"Audit Logs Deleted: {audit_cleanup.get('audit_logs_deleted', 0)}")
        print(f"Database VACUUM: {'Completed' if db_maintenance.get('vacuum_completed') else 'Failed'}")
        print(f"Database ANALYZE: {'Completed' if db_maintenance.get('analyze_completed') else 'Failed'}")
        print("=== End Report ===")
        
    except Exception as e:
        print(f"Failed to generate cleanup report: {str(e)}")
        # Don't fail the DAG for reporting issues
        print("Continuing despite reporting failure")

# Define tasks
cleanup_experiments_task = PythonOperator(
    task_id='cleanup_old_experiments',
    python_callable=cleanup_old_experiments,
    dag=dag,
)

cleanup_workflows_task = PythonOperator(
    task_id='cleanup_workflow_runs',
    python_callable=cleanup_workflow_runs,
    dag=dag,
)

cleanup_audit_task = PythonOperator(
    task_id='cleanup_audit_logs',
    python_callable=cleanup_audit_logs,
    dag=dag,
)

vacuum_db_task = PythonOperator(
    task_id='vacuum_database',
    python_callable=vacuum_database,
    dag=dag,
)

generate_report_task = PythonOperator(
    task_id='generate_cleanup_report',
    python_callable=generate_cleanup_report,
    dag=dag,
)

# Define task dependencies - run cleanup tasks in parallel, then maintenance, then report
[cleanup_experiments_task, cleanup_workflows_task, cleanup_audit_task] >> vacuum_db_task >> generate_report_task