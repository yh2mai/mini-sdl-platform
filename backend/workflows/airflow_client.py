"""
Airflow Client for Mini SDL Platform

This module provides utilities to interact with Airflow from the API server,
including triggering DAGs, checking status, and managing workflow execution.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from uuid import UUID

import requests
from requests.auth import HTTPBasicAuth
from requests.exceptions import RequestException, ConnectionError, Timeout

logger = logging.getLogger(__name__)

class AirflowClientError(Exception):
    """Custom exception for Airflow client errors."""
    pass

class AirflowClient:
    """
    Client for interacting with Airflow REST API.
    
    Provides methods to trigger DAGs, check execution status,
    and manage workflow orchestration from the API server.
    """
    
    def __init__(
        self,
        airflow_url: str = None,
        username: str = "admin",
        password: str = "admin",
        timeout: int = 30,
        use_auth: bool = None
    ):
        """
        Initialize Airflow client.
        
        Args:
            airflow_url: Base URL for Airflow webserver
            username: Airflow username for authentication
            password: Airflow password for authentication
            timeout: Request timeout in seconds
            use_auth: Whether to use authentication (auto-detect if None)
        """
        self.airflow_url = airflow_url or os.getenv("AIRFLOW_URL", "http://localhost:8080")
        self.username = username
        self.password = password
        self.timeout = timeout
        
        # Auto-detect authentication based on environment
        if use_auth is None:
            use_auth = os.getenv("AIRFLOW__WEBSERVER__AUTHENTICATE", "false").lower() == "true"
        
        self.auth = HTTPBasicAuth(username, password) if use_auth else None
        
        # Ensure URL doesn't end with slash
        self.airflow_url = self.airflow_url.rstrip('/')
        
        auth_status = "with authentication" if self.auth else "without authentication"
        logger.info(f"Initialized Airflow client for {self.airflow_url} {auth_status}")
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Dict[str, Any] = None,
        params: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Airflow API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            data: Request body data
            params: Query parameters
            
        Returns:
            Response data as dictionary
            
        Raises:
            AirflowClientError: If request fails
        """
        url = f"{self.airflow_url}/api/v1{endpoint}"
        
        try:
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
            
            response = requests.request(
                method=method,
                url=url,
                auth=self.auth,
                headers=headers,
                json=data,
                params=params,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            
            if response.content:
                return response.json()
            else:
                return {}
                
        except ConnectionError as e:
            raise AirflowClientError(f"Failed to connect to Airflow at {url}: {e}")
        except Timeout as e:
            raise AirflowClientError(f"Request to Airflow timed out: {e}")
        except RequestException as e:
            raise AirflowClientError(f"Airflow API request failed: {e}")
        except json.JSONDecodeError as e:
            raise AirflowClientError(f"Failed to parse Airflow API response: {e}")
    
    def trigger_experiment_dag(
        self,
        experiment_id: UUID,
        parameters: Dict[str, Any],
        experiment_type: str = "simulation",
        created_by: str = "api"
    ) -> Dict[str, Any]:
        """
        Trigger the experiment execution DAG.
        
        Args:
            experiment_id: Unique experiment identifier
            parameters: Experiment parameters (must include 'k')
            experiment_type: Type of experiment
            created_by: User who created the experiment
            
        Returns:
            DAG run information
            
        Raises:
            AirflowClientError: If DAG trigger fails
        """
        dag_id = "experiment_execution_dag"
        
        # Prepare DAG run configuration
        dag_run_config = {
            "experiment_id": str(experiment_id),
            "parameters": parameters,
            "experiment_type": experiment_type,
            "created_by": created_by,
            "triggered_at": datetime.utcnow().isoformat()
        }
        
        # Generate unique run ID
        run_id = f"experiment_{experiment_id}_{int(datetime.utcnow().timestamp())}"
        
        # Prepare request data
        data = {
            "dag_run_id": run_id,
            "conf": dag_run_config
        }
        
        logger.info(f"Triggering DAG {dag_id} for experiment {experiment_id}")
        
        try:
            response = self._make_request(
                method="POST",
                endpoint=f"/dags/{dag_id}/dagRuns",
                data=data
            )
            
            logger.info(f"Successfully triggered DAG run {run_id} for experiment {experiment_id}")
            return response
            
        except AirflowClientError as e:
            logger.error(f"Failed to trigger DAG for experiment {experiment_id}: {e}")
            raise
    
    def get_dag_run_status(self, dag_id: str, run_id: str) -> Dict[str, Any]:
        """
        Get the status of a specific DAG run.
        
        Args:
            dag_id: DAG identifier
            run_id: DAG run identifier
            
        Returns:
            DAG run status information
            
        Raises:
            AirflowClientError: If status check fails
        """
        try:
            response = self._make_request(
                method="GET",
                endpoint=f"/dags/{dag_id}/dagRuns/{run_id}"
            )
            
            return response
            
        except AirflowClientError as e:
            logger.error(f"Failed to get DAG run status for {dag_id}/{run_id}: {e}")
            raise
    
    def get_experiment_dag_runs(self, experiment_id: UUID) -> List[Dict[str, Any]]:
        """
        Get all DAG runs for a specific experiment.
        
        Args:
            experiment_id: Experiment identifier
            
        Returns:
            List of DAG runs for the experiment
            
        Raises:
            AirflowClientError: If query fails
        """
        dag_id = "experiment_execution_dag"
        
        try:
            # Get all DAG runs for the experiment DAG
            response = self._make_request(
                method="GET",
                endpoint=f"/dags/{dag_id}/dagRuns",
                params={"limit": 100, "order_by": "-execution_date"}
            )
            
            # Filter runs for this specific experiment
            experiment_runs = []
            for dag_run in response.get("dag_runs", []):
                if dag_run.get("conf", {}).get("experiment_id") == str(experiment_id):
                    experiment_runs.append(dag_run)
            
            return experiment_runs
            
        except AirflowClientError as e:
            logger.error(f"Failed to get DAG runs for experiment {experiment_id}: {e}")
            raise
    
    def get_task_instances(self, dag_id: str, run_id: str) -> List[Dict[str, Any]]:
        """
        Get task instances for a specific DAG run.
        
        Args:
            dag_id: DAG identifier
            run_id: DAG run identifier
            
        Returns:
            List of task instances
            
        Raises:
            AirflowClientError: If query fails
        """
        try:
            response = self._make_request(
                method="GET",
                endpoint=f"/dags/{dag_id}/dagRuns/{run_id}/taskInstances"
            )
            
            return response.get("task_instances", [])
            
        except AirflowClientError as e:
            logger.error(f"Failed to get task instances for {dag_id}/{run_id}: {e}")
            raise
    
    def cancel_dag_run(self, dag_id: str, run_id: str) -> Dict[str, Any]:
        """
        Cancel a running DAG.
        
        Args:
            dag_id: DAG identifier
            run_id: DAG run identifier
            
        Returns:
            Cancellation response
            
        Raises:
            AirflowClientError: If cancellation fails
        """
        try:
            # Update DAG run state to failed (Airflow's way of cancelling)
            data = {
                "state": "failed"
            }
            
            response = self._make_request(
                method="PATCH",
                endpoint=f"/dags/{dag_id}/dagRuns/{run_id}",
                data=data
            )
            
            logger.info(f"Successfully cancelled DAG run {dag_id}/{run_id}")
            return response
            
        except AirflowClientError as e:
            logger.error(f"Failed to cancel DAG run {dag_id}/{run_id}: {e}")
            raise
    
    def health_check(self) -> bool:
        """
        Check if Airflow is healthy and accessible.
        
        Returns:
            True if Airflow is healthy, False otherwise
        """
        try:
            response = self._make_request(
                method="GET",
                endpoint="/health"
            )
            
            # Check if metadatabase and scheduler are healthy
            metadatabase_status = response.get("metadatabase", {}).get("status")
            scheduler_status = response.get("scheduler", {}).get("status")
            
            is_healthy = (
                metadatabase_status == "healthy" and 
                scheduler_status == "healthy"
            )
            
            logger.info(f"Airflow health check: {'healthy' if is_healthy else 'unhealthy'}")
            return is_healthy
            
        except AirflowClientError as e:
            logger.error(f"Airflow health check failed: {e}")
            return False
    
    def get_dag_info(self, dag_id: str) -> Dict[str, Any]:
        """
        Get information about a specific DAG.
        
        Args:
            dag_id: DAG identifier
            
        Returns:
            DAG information
            
        Raises:
            AirflowClientError: If query fails
        """
        try:
            response = self._make_request(
                method="GET",
                endpoint=f"/dags/{dag_id}"
            )
            
            return response
            
        except AirflowClientError as e:
            logger.error(f"Failed to get DAG info for {dag_id}: {e}")
            raise

# Global client instance
_airflow_client = None

def get_airflow_client() -> AirflowClient:
    """
    Get global Airflow client instance.
    
    Returns:
        AirflowClient instance
    """
    global _airflow_client
    
    if _airflow_client is None:
        _airflow_client = AirflowClient()
    
    return _airflow_client

def trigger_experiment_workflow(
    experiment_id: UUID,
    parameters: Dict[str, Any],
    experiment_type: str = "simulation",
    created_by: str = "api"
) -> Dict[str, Any]:
    """
    Convenience function to trigger experiment workflow.
    
    Args:
        experiment_id: Experiment identifier
        parameters: Experiment parameters
        experiment_type: Type of experiment
        created_by: User who created the experiment
        
    Returns:
        DAG run information
        
    Raises:
        AirflowClientError: If workflow trigger fails
    """
    client = get_airflow_client()
    return client.trigger_experiment_dag(
        experiment_id=experiment_id,
        parameters=parameters,
        experiment_type=experiment_type,
        created_by=created_by
    )

def check_experiment_status(experiment_id: UUID) -> List[Dict[str, Any]]:
    """
    Convenience function to check experiment workflow status.
    
    Args:
        experiment_id: Experiment identifier
        
    Returns:
        List of DAG runs for the experiment
        
    Raises:
        AirflowClientError: If status check fails
    """
    client = get_airflow_client()
    return client.get_experiment_dag_runs(experiment_id)