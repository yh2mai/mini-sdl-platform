# Docker Deployment Guide

This guide provides instructions for deploying the Mini SDL Platform using Docker and Docker Compose.

## Prerequisites

- Docker Engine 20.10 or later
- Docker Compose 2.0 or later
- At least 4GB of available RAM
- At least 10GB of available disk space

## Quick Start (Development)

1. **Clone the repository and navigate to the project directory**

2. **Create environment configuration**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and update the values as needed, especially:
   - Database credentials
   - Secret keys (generate secure random strings)
   - API URLs

3. **Start all services**
   ```bash
   docker-compose up -d
   ```

4. **Check service health**
   ```bash
   docker-compose ps
   ```

5. **Access the services**
   - Frontend Dashboard: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Airflow UI: http://localhost:8080 (username: admin, password: admin)

## Production Deployment

For production deployment, use the production override file:

```bash
# Set production environment variables
cp .env.example .env
# Edit .env with production values

# Start services with production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Production Checklist

- [ ] Update all secret keys and passwords in `.env`
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS certificates (use a reverse proxy like Nginx or Traefik)
- [ ] Configure backup strategy for PostgreSQL data
- [ ] Set up monitoring and logging
- [ ] Review and adjust resource limits
- [ ] Configure firewall rules

## Service Architecture

The platform consists of the following services:

### Core Services

1. **postgres** - PostgreSQL database (port 5432)
   - Stores experiment data, results, and metadata
   - Health check: `pg_isready`

2. **redis** - Redis cache (port 6379)
   - Used by Airflow for task queuing
   - Health check: `redis-cli ping`

3. **backend** - FastAPI server (port 8000)
   - REST API for experiment management
   - WebSocket server for real-time updates
   - Health check: `GET /health`

4. **airflow-init** - Airflow initialization
   - One-time setup for Airflow database and admin user
   - Runs on startup only

5. **airflow-webserver** - Airflow web UI (port 8080)
   - Workflow monitoring and management
   - Health check: `GET /health`

6. **airflow-scheduler** - Airflow scheduler
   - Executes workflow DAGs
   - Health check: Scheduler job status

7. **frontend** - React application (port 3000)
   - User interface for experiment management
   - Served by Nginx
   - Health check: `GET /`

## Environment Variables

### Database Configuration
- `DB_HOST` - Database host (default: postgres)
- `DB_PORT` - Database port (default: 5432)
- `DB_NAME` - Database name (default: mini_sdl_platform)
- `DB_USER` - Database user (default: sdl_user)
- `DB_PASSWORD` - Database password (CHANGE IN PRODUCTION!)
- `DATABASE_URL` - Full database connection string

### Backend Configuration
- `API_HOST` - API server host (default: 0.0.0.0)
- `API_PORT` - API server port (default: 8000)
- `LOG_LEVEL` - Logging level (INFO, WARNING, ERROR)
- `ENVIRONMENT` - Environment name (development, production)
- `SECRET_KEY` - Application secret key (CHANGE IN PRODUCTION!)
- `CORS_ORIGINS` - Allowed CORS origins

### Airflow Configuration
- `AIRFLOW_URL` - Airflow webserver URL
- `AIRFLOW__CORE__EXECUTOR` - Executor type (LocalExecutor, CeleryExecutor)
- `AIRFLOW__CORE__FERNET_KEY` - Encryption key (CHANGE IN PRODUCTION!)
- `AIRFLOW__WEBSERVER__SECRET_KEY` - Webserver secret (CHANGE IN PRODUCTION!)

### Frontend Configuration
- `REACT_APP_API_URL` - Backend API URL
- `REACT_APP_WS_URL` - WebSocket URL
- `REACT_APP_ENVIRONMENT` - Environment name

## Health Checks

All services include health checks to ensure proper operation:

- **PostgreSQL**: Checks database readiness every 10s
- **Redis**: Pings Redis server every 10s
- **Backend**: Checks `/health` endpoint every 30s
- **Airflow Webserver**: Checks `/health` endpoint every 30s
- **Airflow Scheduler**: Checks scheduler job status every 30s
- **Frontend**: Checks root endpoint every 30s

## Volume Management

### Development Volumes
- `postgres_data` - PostgreSQL data directory
- `./backend` - Backend code (mounted for hot reload)
- `./backend/workflows` - Airflow DAGs (mounted for hot reload)

### Production Volumes
- `postgres_data_prod` - PostgreSQL data directory (persistent)
- No code mounts (code is baked into images)

## Common Operations

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f airflow-scheduler
```

### Restart Services
```bash
# All services
docker-compose restart

# Specific service
docker-compose restart backend
```

### Stop Services
```bash
docker-compose down
```

### Stop and Remove Volumes
```bash
docker-compose down -v
```

### Rebuild Images
```bash
docker-compose build --no-cache
docker-compose up -d
```

### Execute Commands in Containers
```bash
# Backend shell
docker-compose exec backend bash

# Database shell
docker-compose exec postgres psql -U sdl_user -d mini_sdl_platform

# Airflow CLI
docker-compose exec airflow-webserver airflow dags list
```

## Troubleshooting

### Service Won't Start
1. Check logs: `docker-compose logs [service-name]`
2. Verify environment variables in `.env`
3. Ensure ports are not already in use
4. Check disk space: `docker system df`

### Database Connection Issues
1. Verify PostgreSQL is healthy: `docker-compose ps postgres`
2. Check database logs: `docker-compose logs postgres`
3. Test connection: `docker-compose exec postgres pg_isready`

### Airflow Issues
1. Check Airflow initialization: `docker-compose logs airflow-init`
2. Verify scheduler is running: `docker-compose ps airflow-scheduler`
3. Check DAG parsing errors in Airflow UI

### Frontend Not Loading
1. Check backend health: `curl http://localhost:8000/health`
2. Verify Nginx configuration: `docker-compose exec frontend nginx -t`
3. Check browser console for errors

### Performance Issues
1. Check resource usage: `docker stats`
2. Review container logs for errors
3. Adjust resource limits in docker-compose.yml
4. Consider scaling services (add more workers)

## Security Considerations

### Development
- Default credentials are used (NOT SECURE)
- Services are exposed on localhost
- Debug mode is enabled

### Production
- **MUST** change all default passwords and secret keys
- **MUST** use HTTPS with valid SSL certificates
- **SHOULD** use a reverse proxy (Nginx, Traefik)
- **SHOULD** implement rate limiting
- **SHOULD** configure firewall rules
- **SHOULD** enable audit logging
- **SHOULD** implement backup strategy
- **SHOULD** use secrets management (Docker Secrets, Vault)

## Monitoring and Observability

### Health Endpoints
- Backend: `http://localhost:8000/health`
- Airflow: `http://localhost:8080/health`

### Metrics
Consider adding:
- Prometheus for metrics collection
- Grafana for visualization
- ELK stack for log aggregation

### Logging
All services log to stdout/stderr, accessible via:
```bash
docker-compose logs -f
```

## Backup and Recovery

### Database Backup
```bash
# Create backup
docker-compose exec postgres pg_dump -U sdl_user mini_sdl_platform > backup.sql

# Restore backup
docker-compose exec -T postgres psql -U sdl_user mini_sdl_platform < backup.sql
```

### Volume Backup
```bash
# Backup volume
docker run --rm -v mini-sdl-platform_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_data_backup.tar.gz /data

# Restore volume
docker run --rm -v mini-sdl-platform_postgres_data:/data -v $(pwd):/backup alpine tar xzf /backup/postgres_data_backup.tar.gz -C /
```

## Scaling

### Horizontal Scaling
To scale services horizontally:

```bash
# Scale backend API
docker-compose up -d --scale backend=3

# Note: Requires load balancer configuration
```

### Vertical Scaling
Adjust resource limits in docker-compose.yml:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

## Next Steps

- Review [Kubernetes deployment guide](./KUBERNETES_DEPLOYMENT.md) for production orchestration
- Set up CI/CD pipeline for automated deployments
- Configure monitoring and alerting
- Implement backup automation
- Review security hardening checklist