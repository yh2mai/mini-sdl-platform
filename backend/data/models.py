"""
Core data models for the Mini SDL Platform.
Defines SQLAlchemy models and Pydantic schemas for data validation.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from typing import Dict, Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, String, DateTime, Text, Numeric, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field, validator

Base = declarative_base()

# Enums
class ExperimentStatus(str, Enum):
    """Experiment status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class OptimizationObjective(str, Enum):
    """Optimization objective enumeration."""
    MAXIMIZE = "maximize"
    MINIMIZE = "minimize"

# Status and objective constants (for backward compatibility)
EXPERIMENT_STATUSES = ["pending", "running", "completed", "failed", "cancelled"]
OPTIMIZATION_OBJECTIVES = ["maximize", "minimize"]

# SQLAlchemy Models
class Experiment(Base):
    __tablename__ = "experiments"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    experiment_type = Column(String(100), nullable=False, default="simulation")
    parameters = Column(JSONB, nullable=False)
    status = Column(String(20), nullable=False, default='pending')
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(255), nullable=False, default="system")
    version = Column(Integer, nullable=False, default=1)
    experiment_metadata = Column(JSONB, default={})
    
    # Relationships
    results = relationship("ExperimentResult", back_populates="experiment", cascade="all, delete-orphan")
    workflow_runs = relationship("WorkflowRun", back_populates="experiment", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="experiment", cascade="all, delete-orphan")

class ExperimentResult(Base):
    __tablename__ = "experiment_results"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    experiment_id = Column(PG_UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=False)
    input_parameter_k = Column(Numeric(10, 6), nullable=False)
    result_value = Column(Numeric(10, 6), nullable=False)
    execution_time = Column(Numeric(10, 6), nullable=False, default=0.0)
    result_metadata = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # Relationships
    experiment = relationship("Experiment", back_populates="results")

class OptimizationSuggestion(Base):
    __tablename__ = "optimization_suggestions"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    suggested_k = Column(Numeric(10, 6), nullable=False)
    confidence_score = Column(Numeric(5, 4), nullable=False)
    expected_result = Column(Numeric(10, 6), nullable=False)
    reasoning = Column(Text)
    objective = Column(String(20), nullable=False, default='maximize')
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    used_in_experiment_id = Column(PG_UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=True)

class WorkflowRun(Base):
    __tablename__ = "workflow_runs"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    experiment_id = Column(PG_UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=False)
    dag_id = Column(String(255), nullable=False)
    run_id = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    logs = Column(JSONB, default={})
    
    # Relationships
    experiment = relationship("Experiment", back_populates="workflow_runs")

class AuditLog(Base):
    __tablename__ = "audit_log"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    experiment_id = Column(PG_UUID(as_uuid=True), ForeignKey("experiments.id"), nullable=False)
    action = Column(String(50), nullable=False)
    old_values = Column(JSONB)
    new_values = Column(JSONB)
    changed_by = Column(String(255), nullable=False)
    changed_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    correlation_id = Column(PG_UUID(as_uuid=True), nullable=True)
    
    # Relationships
    experiment = relationship("Experiment", back_populates="audit_logs")

# Pydantic Schemas for API
class ExperimentCreate(BaseModel):
    experiment_type: str = "simulation"
    parameters: Dict[str, Any]
    created_by: str = "system"
    
    @validator('parameters')
    def validate_parameters(cls, v):
        if 'k' not in v:
            raise ValueError('Parameter k is required')
        try:
            float(v['k'])
        except (ValueError, TypeError):
            raise ValueError('Parameter k must be a valid number')
        return v

class ExperimentUpdate(BaseModel):
    status: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    experiment_metadata: Optional[Dict[str, Any]] = None

class ExperimentResponse(BaseModel):
    id: UUID
    experiment_type: str
    parameters: Dict[str, Any]
    status: str
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_by: str
    version: int
    experiment_metadata: Dict[str, Any]
    
    class Config:
        from_attributes = True

class ExperimentResultCreate(BaseModel):
    experiment_id: UUID
    input_parameter_k: Decimal
    result_value: Decimal
    execution_time: Decimal = Decimal('0.0')
    result_metadata: Dict[str, Any] = {}
    
    @validator('result_value')
    def validate_formula(cls, v, values):
        if 'input_parameter_k' in values:
            expected = 3 * values['input_parameter_k'] + 6
            if abs(v - expected) > Decimal('0.000001'):  # Allow for small floating point errors
                raise ValueError(f'Result value {v} does not match formula 3k + 6 = {expected}')
        return v

class ExperimentResultResponse(BaseModel):
    id: UUID
    experiment_id: UUID
    input_parameter_k: Decimal
    result_value: Decimal
    execution_time: Decimal
    result_metadata: Dict[str, Any]
    created_at: datetime
    
    class Config:
        from_attributes = True

class OptimizationSuggestionCreate(BaseModel):
    suggested_k: Decimal
    confidence_score: Decimal = Field(..., ge=0, le=1)
    reasoning: Optional[str] = None
    objective: str = "maximize"
    
    @validator('confidence_score')
    def validate_confidence(cls, v):
        if not (0 <= v <= 1):
            raise ValueError('Confidence score must be between 0 and 1')
        return v
    
    @property
    def expected_result(self) -> Decimal:
        return 3 * self.suggested_k + 6

class OptimizationSuggestionResponse(BaseModel):
    id: UUID
    suggested_k: Decimal
    confidence_score: Decimal
    expected_result: Decimal
    reasoning: Optional[str]
    objective: str
    created_at: datetime
    used_in_experiment_id: Optional[UUID]
    
    class Config:
        from_attributes = True