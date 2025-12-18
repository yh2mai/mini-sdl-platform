# Docker Setup Guide

This guide explains how to run the Mini SDL Platform using Docker Compose.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- At least 4GB of available RAM
- At least 10GB of available disk space

## Quick Start

1. **Start all services:**
   ```bash
   docker compose up -d
   ```

2. **View logs:**
   ```bash
   docker compose logs -f
   ```

3. **Check service status:**
   ```bash
   docker compose ps
   ```

4. **Access the services:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Airflow UI: http://localhost:8080 (username: admin, password: admin)

## Services

The platform consists of the following services:

- **postgres**: PostgreSQL database
- **redis**: Redis cache for Airflow
- **backend**: FastAPI backend server
- **airflow-init**: One-time Airflow database initialization
- **airflow-webserver**: Airflow web interface
- **airflow-scheduler**: Airflow task scheduler
- **frontend**: React frontend application

## Troubleshooting

### Services won't start

1. **Check if ports are already in use:**
   ```bash
   # Check if ports 3000, 5432, 6379, 8000, 8080 are available
   netstat -an | grep -E "3000|5432|6379|8000|8080"
   ```

2. **View service logs:**
   ```bash
   docker compose logs backend
   docker compose logs airflow-webserver
   docker compose logs postgres
   ```

3. **Restart a specific service:**
   ```bash
   docker compose restart backend
   ```

### Database connection errors

If the backend can't connect to the database:

1. **Check if PostgreSQL is healthy:**
   ```bash
   docker compose ps postgres
   ```

2. **Manually test database connection:**
   ```bash
   docker compose exec postgres psql -U sdl_user -d mini_sdl_platform -c "SELECT 1;"
   ```

3. **Restart the backend service:**
   ```bash
   docker compose restart backend
   ```

### Airflow initialization fails

If Airflow services fail to start:

1. **Check airflow-init logs:**
   ```bash
   docker compose logs airflow-init
   ```

2. **Manually reinitialize Airflow:**
   ```bash
   docker compose up airflow-init --force-recreate
   ```

3. **Reset Airflow completely:**
   ```bash
   docker compose down -v
   docker compose up -d
   ```

### Frontend can't connect to backend

1. **Check backend health:**
   ```bash
   curl http://localhost:8000/health
   ```

2. **Check CORS configuration** in docker-compose.yml under backend environment

3. **Rebuild frontend:**
   ```bash
   docker compose up -d --build frontend
   ```

## Development Mode

For development with hot-reload:

1. **Backend hot-reload is enabled by default** via the start.sh script

2. **Frontend development mode:**
   ```bash
   cd frontend
   npm start
   ```
   Then access at http://localhost:3000

## Stopping Services

**Stop all services (keep data):**
```bash
docker compose down
```

**Stop and remove all data:**
```bash
docker compose down -v
```

**Stop a specific service:**
```bash
docker compose stop backend
```

## Rebuilding Services

After code changes:

```bash
# Rebuild and restart all services
docker compose up -d --build

# Rebuild specific service
docker compose up -d --build backend
```

## Viewing Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend

# Last 100 lines
docker compose logs --tail=100 backend
```

## Health Checks

All services have health checks configured. Check their status:

```bash
docker compose ps
```

Healthy services will show "healthy" in the status column.

## Environment Variables

Key environment variables can be customized in docker-compose.yml:

- `DATABASE_URL`: PostgreSQL connection string
- `AIRFLOW_URL`: Airflow webserver URL
- `CORS_ORIGINS`: Allowed CORS origins
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Production Deployment

For production:

1. **Change default passwords** in docker-compose.yml:
   - PostgreSQL password
   - Airflow Fernet key
   - Airflow secret key
   - Backend secret key

2. **Use docker-compose.prod.yml:**
   ```bash
   docker compose -f docker-compose.prod.yml up -d
   ```

3. **Enable HTTPS** using a reverse proxy (nginx, traefik)

4. **Set up monitoring** and log aggregation

5. **Configure backups** for PostgreSQL data volume

## Backup and Restore

### Backup Database

```bash
docker compose exec postgres pg_dump -U sdl_user mini_sdl_platform > backup.sql
```

### Restore Database

```bash
docker compose exec -T postgres psql -U sdl_user mini_sdl_platform < backup.sql
```

## Common Commands

```bash
# Start services
docker compose up -d

# Stop services
docker compose down

# Restart service
docker compose restart backend

# View logs
docker compose logs -f backend

# Execute command in container
docker compose exec backend bash

# Check service status
docker compose ps

# Remove all containers and volumes
docker compose down -v

# Rebuild and start
docker compose up -d --build
```
