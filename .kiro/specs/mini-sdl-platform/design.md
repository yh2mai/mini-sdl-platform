# Design Document - Mini Self-Driving Laboratory Platform

## Overview

The Mini Self-Driving Laboratory Platform (SDL) is a distributed software system that simulates autonomous scientific laboratory operations. The platform orchestrates experiments through workflow automation, provides AI-driven optimization, and offers real-time monitoring through a web-based dashboard. The system is designed to demonstrate the core concepts of autonomous scientific discovery without requiring physical laboratory equipment.

The platform follows a microservices architecture with clear separation of concerns:
- **API Layer**: FastAPI-based REST services for experiment control and data access
- **Workflow Layer**: Airflow-based orchestration for experiment execution
- **Simulation Layer**: Deterministic experiment simulation using mathematical models
- **AI Layer**: Machine learning-based parameter optimization
- **Data Layer**: PostgreSQL and object storage for persistent data
- **Frontend Layer**: React-based dashboard for user interaction and visualization

## Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        Dashboard[React Dashboard]
        WebSocket[WebSocket Client]
    end
    
    subgraph "API Layer"
        API[FastAPI Server]
        WS[WebSocket Server]
    end
    
    subgraph "Workflow Layer"
        Airflow[Airflow Scheduler]
        DAGs[Experiment DAGs]
    end
    
    subgraph "Processing Layer"
        Simulator[Experiment Simulator]
        AI[AI Optimizer]
    end
    
    subgraph "Data Layer"
        DB[(PostgreSQL)]
        Storage[(Object Storage)]
    end
    
    Dashboard --> API
    WebSocket --> WS
    API --> Airflow
    API --> DB
    Airflow --> DAGs
    DAGs --> Simulator
    DAGs --> AI
    Simulator --> DB
    AI --> DB
    WS --> DB
```

## Components and Interfaces

### API Server (FastAPI)
**Responsibilities:**
- Experiment lifecycle management (create, read, update, delete)
- Parameter validation and constraint checking
- Data retrieval and aggregation
- Authentication and authorization
- WebSocket connection management for real-time updates

**Key Endpoints:**
- `POST /experiments` - Create new experiment
- `GET /experiments/{id}` - Retrieve experiment details
- `GET /experiments` - List experiments with filtering
- `GET /experiments/history` - Retrieve experiment history
- `POST /experiments/{id}/terminate` - Stop running experiment
- `GET /optimization/suggestions` - Get AI-generated parameter suggestions

### Workflow Orchestrator (Airflow)
**Responsibilities:**
- Experiment workflow execution
- Retry logic and error handling
- Resource management and scheduling
- Workflow monitoring and logging

**Key DAGs:**
- `experiment_execution_dag` - Main experiment workflow
- `optimization_dag` - AI model training and suggestion generation
- `data_cleanup_dag` - Periodic data maintenance

### Experiment Simulator
**Responsibilities:**
- Deterministic simulation using formula: `result = 3k + 6`
- Parameter validation
- Realistic execution timing simulation
- Error condition simulation for testing

**Interface:**
```python
class ExperimentSimulator:
    def simulate(self, k: float) -> ExperimentResult:
        """Simulate experiment with input parameter k"""
        
    def validate_parameter(self, k: float) -> bool:
        """Validate input parameter constraints"""
```

### AI Optimizer
**Responsibilities:**
- Bayesian optimization for parameter suggestions
- Model training on historical experiment data
- Confidence scoring for suggestions
- Multi-objective optimization support

**Interface:**
```python
class AIOptimizer:
    def suggest_parameters(self, objective: str, n_suggestions: int) -> List[Suggestion]:
        """Generate optimized parameter suggestions"""
        
    def update_model(self, experiment_results: List[ExperimentResult]) -> None:
        """Update optimization model with new data"""
```

### Data Layer
**PostgreSQL Schema:**
- `experiments` - Experiment metadata and parameters
- `results` - Experiment results and metrics
- `optimization_history` - AI suggestion tracking
- `workflow_runs` - Airflow execution logs

**Object Storage:**
- Raw experiment data files
- Model artifacts and checkpoints
- Backup snapshots

## Data Models

### Experiment
```python
@dataclass
class Experiment:
    id: UUID
    experiment_type: str
    parameters: Dict[str, Any]  # Contains 'k' parameter
    status: ExperimentStatus
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_by: str
```

### ExperimentResult
```python
@dataclass
class ExperimentResult:
    experiment_id: UUID
    input_parameter_k: float
    result_value: float  # Always equals 3k + 6
    execution_time: float
    metadata: Dict[str, Any]
    created_at: datetime
```

### OptimizationSuggestion
```python
@dataclass
class OptimizationSuggestion:
    suggested_k: float
    confidence_score: float
    expected_result: float  # Predicted using 3k + 6
    reasoning: str
    created_at: datetime
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Experiment Simulation Formula
*For any* numeric input parameter k, when the Experiment_Simulator executes, the result should equal exactly 3k + 6
**Validates: Requirements 8.1**

### Property 2: Simulation Determinism
*For any* parameter k, executing the same experiment multiple times should produce identical results
**Validates: Requirements 8.2**

### Property 3: Experiment Creation and Storage
*For any* valid experiment parameters, submitting an experiment should create a record in the Data_Layer and initiate execution
**Validates: Requirements 1.1, 1.3**

### Property 4: Parameter Validation Rejection
*For any* invalid parameter input, the SDL_Platform should reject the experiment and return detailed validation errors
**Validates: Requirements 1.5, 8.3**

### Property 5: Workflow DAG Execution
*For any* submitted experiment, the Workflow_Orchestrator should execute the appropriate DAG and trigger result analysis upon successful completion
**Validates: Requirements 2.1, 2.3**

### Property 6: Retry Logic Implementation
*For any* workflow step failure, the Workflow_Orchestrator should implement retry logic with exponential backoff
**Validates: Requirements 2.2**

### Property 7: AI Optimization Suggestions
*For any* sufficient historical dataset, the AI_Optimizer should generate parameter suggestions with confidence scores and reasoning
**Validates: Requirements 3.1, 3.4**

### Property 8: Real-time Dashboard Updates
*For any* experiment state change, the Dashboard should reflect updates immediately through WebSocket connections without requiring page refresh
**Validates: Requirements 4.4, 7.1, 7.2**

### Property 9: Experiment History Display
*For any* request for experiment history, the Dashboard should display a chronological list containing all past experiments with parameters, results, and timestamps
**Validates: Requirements 4.6**

### Property 10: Data Integrity Preservation
*For any* stored experiment result, the Data_Layer should preserve the exact input-output relationship and pass integrity verification
**Validates: Requirements 5.4, 8.4, 8.5**

### Property 11: Experiment Versioning and Audit
*For any* experiment creation or modification, the SDL_Platform should assign unique version identifiers and maintain complete audit trails
**Validates: Requirements 9.1, 9.2**

### Property 12: Experiment Reproduction
*For any* reproduction request, the SDL_Platform should recreate exact experimental conditions from stored metadata
**Validates: Requirements 9.3**

## Error Handling

The system implements comprehensive error handling across all layers:

### API Layer Error Handling
- **Parameter Validation Errors**: Return HTTP 400 with detailed field-level validation messages
- **Resource Not Found**: Return HTTP 404 with specific resource identifiers
- **Authentication Errors**: Return HTTP 401/403 with appropriate security headers
- **Rate Limiting**: Return HTTP 429 with retry-after headers
- **Internal Errors**: Return HTTP 500 with correlation IDs for debugging

### Workflow Layer Error Handling
- **Task Failures**: Implement exponential backoff retry with maximum attempt limits
- **Resource Exhaustion**: Queue experiments and provide estimated wait times
- **Dependency Failures**: Gracefully degrade functionality and notify users
- **Timeout Handling**: Implement configurable timeouts with partial result preservation

### Data Layer Error Handling
- **Connection Failures**: Implement connection pooling with automatic reconnection
- **Transaction Failures**: Use database transactions with rollback capabilities
- **Storage Failures**: Implement redundant storage with automatic failover
- **Corruption Detection**: Regular integrity checks with automatic repair attempts

### Frontend Error Handling
- **Network Failures**: Implement retry logic with user feedback
- **WebSocket Disconnections**: Automatic reconnection with state synchronization
- **Rendering Errors**: Graceful degradation with error boundaries
- **User Input Errors**: Real-time validation with helpful error messages

## Testing Strategy

The testing strategy employs a dual approach combining unit testing and property-based testing to ensure comprehensive coverage and correctness validation.

### Unit Testing Approach
Unit tests verify specific examples, edge cases, and integration points:
- **API Endpoint Testing**: Verify correct HTTP responses and error codes
- **Database Integration**: Test CRUD operations and transaction handling
- **WebSocket Communication**: Verify real-time message delivery
- **Authentication/Authorization**: Test security boundaries and access controls
- **Error Scenarios**: Test specific error conditions and recovery mechanisms

### Property-Based Testing Approach
Property-based tests verify universal properties across all valid inputs using **Hypothesis** (Python) for backend services and **fast-check** (TypeScript) for frontend components.

**Configuration Requirements:**
- Each property-based test MUST run a minimum of 100 iterations
- Each test MUST be tagged with the format: '**Feature: mini-sdl-platform, Property {number}: {property_text}**'
- Each correctness property MUST be implemented by a SINGLE property-based test

**Key Property Tests:**
- **Simulation Formula**: Generate random k values and verify result = 3k + 6
- **Parameter Validation**: Generate invalid inputs and verify proper rejection
- **Data Persistence**: Verify experiment data round-trip consistency
- **Workflow Execution**: Test DAG execution across various experiment types
- **Real-time Updates**: Verify WebSocket message delivery for state changes
- **Audit Trail Completeness**: Verify all changes are properly tracked

### Integration Testing
- **End-to-End Workflows**: Test complete experiment lifecycle from submission to completion
- **Service Communication**: Verify proper inter-service communication and data flow
- **Deployment Testing**: Validate Docker and Kubernetes deployment configurations
- **Performance Testing**: Verify system performance under various load conditions

### Test Data Management
- **Deterministic Test Data**: Use fixed seeds for reproducible test results
- **Test Database Isolation**: Each test uses isolated database transactions
- **Mock External Dependencies**: Mock external services to ensure test reliability
- **Test Data Cleanup**: Automatic cleanup of test data after test completion