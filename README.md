# Mini Self-Driving Laboratory Platform

A software system that simulates an autonomous scientific laboratory environment, demonstrating the core concepts of autonomous scientific discovery through workflow orchestration, AI-driven optimization, and real-time visualization.

## Architecture Overview

The platform follows a microservices architecture with the following components:

- **API Layer**: FastAPI-based REST services for experiment control and data access
- **Workflow Layer**: Airflow-based orchestration for experiment execution
- **Simulation Layer**: Deterministic experiment simulation using mathematical models
- **AI Layer**: Machine learning-based parameter optimization
- **Data Layer**: PostgreSQL and object storage for persistent data
- **Frontend Layer**: React-based dashboard for user interaction and visualization

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- PostgreSQL (or use Docker)

### Development Setup

1. **Clone and setup the development environment:**
   ```bash
   git clone <repository-url>
   cd mini-sdl-platform
   python setup.py
   ```

2. **Start the development environment:**
   ```bash
   docker-compose up -d
   ```

3. **Access the applications:**
   - Frontend Dashboard: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Airflow Web UI: http://localhost:8080 (admin/admin)
   - Database: localhost:5432

### Manual Setup (Alternative)

If you prefer to set up components manually:

#### Backend Setup
```bash
cd backend
python setup_venv.py
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Frontend Setup
```bash
cd frontend
npm install
npm start
```

#### Database Setup
```bash
# Using Docker
docker run -d \
  --name mini-sdl-postgres \
  -e POSTGRES_DB=mini_sdl_platform \
  -e POSTGRES_USER=sdl_user \
  -e POSTGRES_PASSWORD=sdl_password \
  -p 5432:5432 \
  -v ./database/init.sql:/docker-entrypoint-initdb.d/init.sql \
  postgres:15-alpine
```

## Project Structure

```
mini-sdl-platform/
├── backend/                    # Python backend services
│   ├── api/                   # FastAPI application
│   ├── workflows/             # Airflow DAGs
│   ├── simulation/            # Experiment simulator
│   ├── ai/                    # AI optimization algorithms
│   ├── data/                  # Database models and utilities
│   ├── requirements.txt       # Python dependencies
│   └── Dockerfile            # Backend container
├── frontend/                  # React frontend application
│   ├── src/                  # React source code
│   ├── public/               # Static assets
│   ├── package.json          # Node.js dependencies
│   └── Dockerfile           # Frontend container
├── database/                 # Database initialization
│   └── init.sql             # Database schema and seed data
├── docker-compose.yml       # Development environment
└── setup.py                # Development setup script
```

## Core Features

### Experiment Simulation
- Deterministic simulation using the formula: `result = 3k + 6`
- Parameter validation and constraint checking
- Realistic execution timing simulation

### Workflow Orchestration
- Airflow-based experiment workflow management
- Retry logic with exponential backoff
- Resource management and scheduling

### AI Optimization
- Bayesian optimization for parameter suggestions
- Model training on historical experiment data
- Confidence scoring and reasoning

### Real-time Dashboard
- Live experiment monitoring through WebSocket connections
- Interactive data visualization with Plotly.js
- Experiment history and comparison tools

### Data Management
- PostgreSQL for structured experiment data
- Audit logging for experiment versioning
- Data integrity validation and constraints

## API Endpoints

### Experiments
- `POST /api/v1/experiments` - Create new experiment
- `GET /api/v1/experiments/{id}` - Get experiment details
- `GET /api/v1/experiments` - List experiments
- `GET /api/v1/experiments/history` - Get experiment history
- `POST /api/v1/experiments/{id}/terminate` - Terminate experiment

### Optimization
- `GET /api/v1/optimization/suggestions` - Get AI suggestions
- `POST /api/v1/optimization/feedback` - Provide feedback on suggestions

### WebSocket
- `WS /ws/experiments` - Real-time experiment updates

## Development

### Running Tests
```bash
# Backend tests
cd backend
source venv/bin/activate
pytest

# Frontend tests
cd frontend
npm test -- --run
```

### Database Migrations
```bash
cd backend
source venv/bin/activate
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

### Adding New Features
1. Update requirements in `requirements.md`
2. Update design in `design.md`
3. Add implementation tasks to `tasks.md`
4. Implement the feature following the task list

## Deployment

### Docker Deployment

For local development or simple production deployments:

```bash
# Development
docker-compose up -d

# Production
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

See [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) for detailed Docker deployment instructions.

### Kubernetes Deployment

For production deployments with high availability and scalability:

```bash
# Quick deployment
cd k8s
./deploy.sh production apply

# Or manually
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml
kubectl apply -f k8s/
```

**Prerequisites:**
- Kubernetes cluster (v1.24+)
- kubectl configured
- Container images built and pushed to registry

**Key Features:**
- ConfigMaps for application configuration
- Secrets for sensitive data (database credentials, API keys)
- Service discovery and load balancing
- Horizontal Pod Autoscaling
- Network policies for security
- Ingress for external access
- Health checks and readiness probes

See [k8s/README.md](k8s/README.md) for comprehensive Kubernetes deployment guide.

## Configuration

### Environment Variables

#### Backend
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string for Airflow
- `AIRFLOW_URL`: Airflow webserver URL
- `SQL_DEBUG`: Enable SQL query logging (true/false)

#### Frontend
- `REACT_APP_API_URL`: Backend API URL

### Database Configuration
The database schema is automatically created using the `database/init.sql` script. It includes:
- Experiment tracking tables
- Result storage with formula validation
- Audit logging for versioning
- Optimization suggestion tracking

## Monitoring and Observability

### Health Checks
- API: `GET /health`
- Database: Built-in PostgreSQL health checks
- Services: Docker health check configurations

### Logging
- Structured logging with correlation IDs
- Airflow workflow execution logs
- Database audit trail

### Metrics
- Prometheus metrics endpoints (planned)
- Performance monitoring for experiment execution
- Real-time dashboard metrics

## Contributing

1. Follow the spec-driven development process
2. Update requirements, design, and tasks documents
3. Implement features according to the task list
4. Write both unit tests and property-based tests
5. Ensure all tests pass before submitting

## License

[License information to be added]

## Support

For questions and support, please refer to the project documentation or create an issue in the repository.