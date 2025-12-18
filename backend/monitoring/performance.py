"""
Performance monitoring for experiment execution in Mini SDL Platform.

This module provides:
- Experiment execution performance tracking
- Timing measurements and statistics
- Performance metrics collection
- Bottleneck identification
"""

import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import statistics


@dataclass
class PerformanceMetrics:
    """
    Performance metrics for an operation.
    """
    operation_name: str
    start_time: float
    end_time: Optional[float] = None
    duration_seconds: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def complete(self) -> float:
        """
        Mark the operation as complete and calculate duration.
        
        Returns:
            float: Duration in seconds
        """
        self.end_time = time.time()
        self.duration_seconds = self.end_time - self.start_time
        return self.duration_seconds
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary representation.
        
        Returns:
            Dict[str, Any]: Dictionary representation
        """
        return {
            'operation_name': self.operation_name,
            'start_time': datetime.fromtimestamp(self.start_time).isoformat() + 'Z',
            'end_time': datetime.fromtimestamp(self.end_time).isoformat() + 'Z' if self.end_time else None,
            'duration_seconds': self.duration_seconds,
            'duration_ms': self.duration_seconds * 1000 if self.duration_seconds else None,
            'metadata': self.metadata
        }


@dataclass
class ExperimentPerformance:
    """
    Performance tracking for an experiment execution.
    """
    experiment_id: str
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    total_duration_seconds: Optional[float] = None
    phases: Dict[str, PerformanceMetrics] = field(default_factory=dict)
    
    def start_phase(self, phase_name: str, metadata: Optional[Dict[str, Any]] = None) -> PerformanceMetrics:
        """
        Start tracking a phase of the experiment.
        
        Args:
            phase_name: Name of the phase
            metadata: Optional metadata for the phase
            
        Returns:
            PerformanceMetrics: Performance metrics for the phase
        """
        metrics = PerformanceMetrics(
            operation_name=phase_name,
            start_time=time.time(),
            metadata=metadata or {}
        )
        self.phases[phase_name] = metrics
        return metrics
    
    def complete_phase(self, phase_name: str) -> Optional[float]:
        """
        Complete a phase and calculate its duration.
        
        Args:
            phase_name: Name of the phase to complete
            
        Returns:
            Optional[float]: Duration in seconds, or None if phase not found
        """
        if phase_name in self.phases:
            return self.phases[phase_name].complete()
        return None
    
    def complete(self) -> float:
        """
        Mark the experiment as complete and calculate total duration.
        
        Returns:
            float: Total duration in seconds
        """
        self.end_time = time.time()
        self.total_duration_seconds = self.end_time - self.start_time
        return self.total_duration_seconds
    
    def get_phase_breakdown(self) -> Dict[str, float]:
        """
        Get breakdown of time spent in each phase.
        
        Returns:
            Dict[str, float]: Phase names to duration in seconds
        """
        return {
            name: metrics.duration_seconds
            for name, metrics in self.phases.items()
            if metrics.duration_seconds is not None
        }
    
    def get_bottlenecks(self, threshold_percent: float = 20.0) -> List[Dict[str, Any]]:
        """
        Identify performance bottlenecks (phases taking > threshold% of total time).
        
        Args:
            threshold_percent: Percentage threshold for identifying bottlenecks
            
        Returns:
            List[Dict[str, Any]]: List of bottleneck phases
        """
        if not self.total_duration_seconds:
            return []
        
        bottlenecks = []
        for name, metrics in self.phases.items():
            if metrics.duration_seconds:
                percent = (metrics.duration_seconds / self.total_duration_seconds) * 100
                if percent >= threshold_percent:
                    bottlenecks.append({
                        'phase': name,
                        'duration_seconds': metrics.duration_seconds,
                        'percent_of_total': percent
                    })
        
        return sorted(bottlenecks, key=lambda x: x['percent_of_total'], reverse=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary representation.
        
        Returns:
            Dict[str, Any]: Dictionary representation
        """
        return {
            'experiment_id': self.experiment_id,
            'start_time': datetime.fromtimestamp(self.start_time).isoformat() + 'Z',
            'end_time': datetime.fromtimestamp(self.end_time).isoformat() + 'Z' if self.end_time else None,
            'total_duration_seconds': self.total_duration_seconds,
            'total_duration_ms': self.total_duration_seconds * 1000 if self.total_duration_seconds else None,
            'phases': {name: metrics.to_dict() for name, metrics in self.phases.items()},
            'phase_breakdown': self.get_phase_breakdown(),
            'bottlenecks': self.get_bottlenecks()
        }


class PerformanceMonitor:
    """
    Performance monitor for tracking experiment execution performance.
    """
    
    def __init__(self):
        """Initialize performance monitor."""
        self.active_experiments: Dict[str, ExperimentPerformance] = {}
        self.completed_experiments: List[ExperimentPerformance] = []
        self.phase_statistics: Dict[str, List[float]] = defaultdict(list)
        self.max_completed_history = 1000  # Keep last 1000 completed experiments
    
    def start_experiment(self, experiment_id: str) -> ExperimentPerformance:
        """
        Start tracking performance for an experiment.
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            ExperimentPerformance: Performance tracker for the experiment
        """
        perf = ExperimentPerformance(experiment_id=experiment_id)
        self.active_experiments[experiment_id] = perf
        return perf
    
    def get_experiment(self, experiment_id: str) -> Optional[ExperimentPerformance]:
        """
        Get performance tracker for an experiment.
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            Optional[ExperimentPerformance]: Performance tracker or None if not found
        """
        return self.active_experiments.get(experiment_id)
    
    def complete_experiment(self, experiment_id: str) -> Optional[ExperimentPerformance]:
        """
        Complete performance tracking for an experiment.
        
        Args:
            experiment_id: Experiment ID
            
        Returns:
            Optional[ExperimentPerformance]: Completed performance tracker or None if not found
        """
        perf = self.active_experiments.pop(experiment_id, None)
        if perf:
            perf.complete()
            
            # Add to completed history
            self.completed_experiments.append(perf)
            
            # Trim history if needed
            if len(self.completed_experiments) > self.max_completed_history:
                self.completed_experiments = self.completed_experiments[-self.max_completed_history:]
            
            # Update phase statistics
            for phase_name, metrics in perf.phases.items():
                if metrics.duration_seconds:
                    self.phase_statistics[phase_name].append(metrics.duration_seconds)
            
            return perf
        return None
    
    def get_phase_statistics(self, phase_name: str) -> Optional[Dict[str, float]]:
        """
        Get statistics for a specific phase across all experiments.
        
        Args:
            phase_name: Name of the phase
            
        Returns:
            Optional[Dict[str, float]]: Statistics or None if no data available
        """
        durations = self.phase_statistics.get(phase_name, [])
        if not durations:
            return None
        
        return {
            'count': len(durations),
            'mean': statistics.mean(durations),
            'median': statistics.median(durations),
            'min': min(durations),
            'max': max(durations),
            'stdev': statistics.stdev(durations) if len(durations) > 1 else 0.0
        }
    
    def get_overall_statistics(self) -> Dict[str, Any]:
        """
        Get overall performance statistics.
        
        Returns:
            Dict[str, Any]: Overall statistics
        """
        if not self.completed_experiments:
            return {
                'total_experiments': 0,
                'active_experiments': len(self.active_experiments)
            }
        
        total_durations = [
            exp.total_duration_seconds
            for exp in self.completed_experiments
            if exp.total_duration_seconds is not None
        ]
        
        stats = {
            'total_experiments': len(self.completed_experiments),
            'active_experiments': len(self.active_experiments),
            'experiment_duration': {
                'count': len(total_durations),
                'mean': statistics.mean(total_durations) if total_durations else 0.0,
                'median': statistics.median(total_durations) if total_durations else 0.0,
                'min': min(total_durations) if total_durations else 0.0,
                'max': max(total_durations) if total_durations else 0.0,
                'stdev': statistics.stdev(total_durations) if len(total_durations) > 1 else 0.0
            },
            'phase_statistics': {
                phase_name: self.get_phase_statistics(phase_name)
                for phase_name in self.phase_statistics.keys()
            }
        }
        
        return stats
    
    def get_recent_experiments(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent completed experiments.
        
        Args:
            limit: Maximum number of experiments to return
            
        Returns:
            List[Dict[str, Any]]: Recent experiments
        """
        recent = self.completed_experiments[-limit:]
        return [exp.to_dict() for exp in reversed(recent)]
    
    def get_slow_experiments(
        self,
        threshold_seconds: float = 10.0,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get experiments that took longer than threshold.
        
        Args:
            threshold_seconds: Duration threshold in seconds
            limit: Maximum number of experiments to return
            
        Returns:
            List[Dict[str, Any]]: Slow experiments
        """
        slow = [
            exp for exp in self.completed_experiments
            if exp.total_duration_seconds and exp.total_duration_seconds > threshold_seconds
        ]
        
        # Sort by duration (slowest first)
        slow.sort(key=lambda x: x.total_duration_seconds or 0, reverse=True)
        
        return [exp.to_dict() for exp in slow[:limit]]
    
    def clear_history(self) -> None:
        """Clear completed experiment history."""
        self.completed_experiments.clear()
        self.phase_statistics.clear()


# Global performance monitor instance
performance_monitor = PerformanceMonitor()
