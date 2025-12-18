# Kubernetes Deployment Guide - Mini SDL Platform

This directory contains Kubernetes manifests for deploying the Mini Self-Driving Laboratory Platform to a Kubernetes cluster.

## Architecture Overview

The platform consists of the following components:
- **PostgreSQL**: Database for storing experiment data and Airflow metadata
- **Redis**: Cache and message broker
- **Backend API**: FastAPI server for experiment management
- **Airflow Webserver**: Web UI for workflow monitoring
- **Airflow Scheduler**: Workflow orchestration engine
- **Frontend**: React-based dashboard

## Prerequisites

1. **Kubernetes Cluster**: v1.24 or higher
2. **kubectl**: Configured to access your cluster
3. **Container Images**: Build and push images to your registry
4. **Ingress Controller**: Nginx Ingress Controller (optional, for external access)
5. **Storage Class**: Default storage class for PersistentVolumeClaims
6. **Metrics Server**: For HorizontalPodAutoscaler (optional)

## Quick Start

### 1. Build and Push Container Images

```bash
# Build backend image
docker build -t your-registry/mini-sdl-backend:latest -f backend/Dockerfile backend/
docker push your-registry/mini-sdl-backend:latest

# Build Airflow image
docker build -t your-registry/mini-sdl-airflow:latest -f backend/Dockerfile.airflow backend/
docker push your-registry/mini-sdl-airflow:latest

# Build frontend image
docker build -t your-registry/mini-sdl-frontend:latest -f frontend/Dockerfile frontend/
docker push your-registry/mini-sdl-frontend:latest
```

### 2. Update Image References

Update the image references in the deployment files to point to your registry:
- `k8s/backend-deployment.yaml`
- `k8s/airflow-init-job.yaml`
- `k8s/airflow-webserver-deployment.yaml`
- `k8s/airflow-scheduler-deployment.yaml`
- `k8s/frontend-deployment.yaml`

### 3. Configure Secrets

**IMPORTANT**: Update the secrets in `k8s/secrets.yaml` with secure values:

```bash
# Generate secure random keys
python -c "import secrets; print(secrets.token_urlsafe(32))"  # For SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # For AIRFLOW__CORE__FERNET_KEY
```

Update the following in `k8s/secrets.yaml`:
- `DB_PASSWORD`: Strong database password
- `SECRET_KEY`: Random secret key for backend
- `AIRFLOW__CORE__FERNET_KEY`: Fernet key for Airflow
- `AIRFLOW__WEBSERVER__SECRET_KEY`: Secret key for Airflow webserver

### 4. Deploy to Kubernetes

```bash
# Create namespace
kubectl apply -f k8s/namespace.yaml

# Create ConfigMaps and Secrets
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml

# Deploy database and cache
kubectl apply -f k8s/postgres-deployment.yaml
kubectl apply -f k8s/redis-deployment.yaml

# Wait for database to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n mini-sdl-platform --timeout=300s

# Initialize Airflow database
kubectl apply -f k8s/airflow-init-job.yaml

# Wait for Airflow initialization to complete
kubectl wait --for=condition=complete job/airflow-init -n mini-sdl-platform --timeout=300s

# Deploy Airflow components
kubectl apply -f k8s/airflow-webserver-deployment.yaml
kubectl apply -f k8s/airflow-scheduler-deployment.yaml

# Deploy backend and frontend
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml

# Apply autoscaling (optional)
kubectl apply -f k8s/hpa.yaml

# Apply network policies (optional, requires network plugin support)
kubectl apply -f k8s/network-policy.yaml

# Deploy ingress (optional, requires ingress controller)
kubectl apply -f k8s/ingress.yaml
```

### 5. Verify Deployment

```bash
# Check all pods are running
kubectl get pods -n mini-sdl-platform

# Check services
kubectl get svc -n mini-sdl-platform

# Check ingress
kubectl get ingress -n mini-sdl-platform

# View logs
kubectl logs -f deployment/backend -n mini-sdl-platform
kubectl logs -f deployment/airflow-scheduler -n mini-sdl-platform
```

## Configuration

### ConfigMaps

Application configuration is stored in `k8s/configmap.yaml`. Update values as needed:
- Database connection settings
- Redis connection settings
- Airflow configuration
- Logging levels

### Secrets

Sensitive data is stored in `k8s/secrets.yaml`. For production, use external secret management:
- **Kubernetes External Secrets Operator**
- **HashiCorp Vault**
- **AWS Secrets Manager**
- **Azure Key Vault**
- **Google Secret Manager**

### Service Discovery

Services are accessible within the cluster using DNS:
- `postgres-service.mini-sdl-platform.svc.cluster.local:5432`
- `redis-service.mini-sdl-platform.svc.cluster.local:6379`
- `backend-service.mini-sdl-platform.svc.cluster.local:8000`
- `airflow-webserver-service.mini-sdl-platform.svc.cluster.local:8080`
- `frontend-service.mini-sdl-platform.svc.cluster.local:80`

### Load Balancing

Load balancing is configured at multiple levels:

1. **Service Level**: ClusterIP services distribute traffic across pods
2. **Ingress Level**: Nginx Ingress Controller provides external load balancing
3. **Autoscaling**: HorizontalPodAutoscaler scales pods based on CPU/memory

## External Access

### Option 1: Ingress (Recommended)

Update `k8s/ingress.yaml` with your domain names and deploy:

```bash
kubectl apply -f k8s/ingress.yaml
```

Access the application:
- Frontend: `https://mini-sdl.example.com`
- API: `https://api.mini-sdl.example.com`
- Airflow: `https://airflow.mini-sdl.example.com`

### Option 2: Port Forwarding (Development)

```bash
# Frontend
kubectl port-forward svc/frontend-service 3000:80 -n mini-sdl-platform

# Backend API
kubectl port-forward svc/backend-service 8000:8000 -n mini-sdl-platform

# Airflow UI
kubectl port-forward svc/airflow-webserver-service 8080:8080 -n mini-sdl-platform
```

### Option 3: LoadBalancer Service

Change service type to `LoadBalancer` in deployment files (requires cloud provider support).

## Scaling

### Manual Scaling

```bash
# Scale backend
kubectl scale deployment backend --replicas=5 -n mini-sdl-platform

# Scale frontend
kubectl scale deployment frontend --replicas=3 -n mini-sdl-platform
```

### Automatic Scaling

HorizontalPodAutoscaler is configured in `k8s/hpa.yaml`:
- Backend: 2-10 replicas based on CPU (70%) and memory (80%)
- Frontend: 2-5 replicas based on CPU (70%) and memory (80%)

## Monitoring

### Health Checks

All services have liveness and readiness probes configured:
- **Liveness**: Restarts unhealthy containers
- **Readiness**: Removes unhealthy pods from service endpoints

### Logs

```bash
# View logs for all pods
kubectl logs -l app=backend -n mini-sdl-platform --tail=100 -f

# View logs for specific pod
kubectl logs <pod-name> -n mini-sdl-platform --tail=100 -f

# View logs from previous container (if crashed)
kubectl logs <pod-name> -n mini-sdl-platform --previous
```

### Metrics

If Metrics Server is installed:

```bash
# View resource usage
kubectl top pods -n mini-sdl-platform
kubectl top nodes
```

## Troubleshooting

### Pods Not Starting

```bash
# Describe pod to see events
kubectl describe pod <pod-name> -n mini-sdl-platform

# Check pod logs
kubectl logs <pod-name> -n mini-sdl-platform

# Check events
kubectl get events -n mini-sdl-platform --sort-by='.lastTimestamp'
```

### Database Connection Issues

```bash
# Check if postgres is ready
kubectl get pods -l app=postgres -n mini-sdl-platform

# Test database connection
kubectl exec -it deployment/backend -n mini-sdl-platform -- \
  psql postgresql://sdl_user:password@postgres-service:5432/mini_sdl_platform
```

### Airflow Issues

```bash
# Check Airflow initialization job
kubectl logs job/airflow-init -n mini-sdl-platform

# Check scheduler logs
kubectl logs deployment/airflow-scheduler -n mini-sdl-platform

# Check webserver logs
kubectl logs deployment/airflow-webserver -n mini-sdl-platform
```

### Network Issues

```bash
# Test service connectivity from a pod
kubectl exec -it deployment/backend -n mini-sdl-platform -- \
  curl http://postgres-service:5432

# Check network policies
kubectl get networkpolicies -n mini-sdl-platform
```

## Backup and Recovery

### Database Backup

```bash
# Create backup
kubectl exec deployment/postgres -n mini-sdl-platform -- \
  pg_dump -U sdl_user mini_sdl_platform > backup.sql

# Restore backup
kubectl exec -i deployment/postgres -n mini-sdl-platform -- \
  psql -U sdl_user mini_sdl_platform < backup.sql
```

### Persistent Volume Backup

Use your cloud provider's snapshot functionality or backup tools like Velero.

## Security Best Practices

1. **Secrets Management**: Use external secret management in production
2. **Network Policies**: Enable network policies to restrict pod-to-pod communication
3. **RBAC**: Configure Role-Based Access Control for service accounts
4. **TLS**: Enable TLS for all external endpoints
5. **Image Security**: Scan images for vulnerabilities
6. **Resource Limits**: Set appropriate resource requests and limits
7. **Pod Security**: Use Pod Security Standards/Policies

## Cleanup

```bash
# Delete all resources
kubectl delete namespace mini-sdl-platform

# Or delete individual components
kubectl delete -f k8s/
```

## Production Considerations

1. **High Availability**:
   - Use multiple replicas for all stateless services
   - Consider PostgreSQL replication or managed database service
   - Use Redis Sentinel or managed Redis service

2. **Monitoring and Observability**:
   - Deploy Prometheus and Grafana for metrics
   - Use ELK/EFK stack for centralized logging
   - Implement distributed tracing with Jaeger or Zipkin

3. **CI/CD Integration**:
   - Automate image builds and deployments
   - Use GitOps tools like ArgoCD or Flux
   - Implement blue-green or canary deployments

4. **Cost Optimization**:
   - Use cluster autoscaler
   - Implement pod disruption budgets
   - Use spot/preemptible instances where appropriate

5. **Disaster Recovery**:
   - Regular backups of persistent data
   - Multi-region deployment for critical workloads
   - Document recovery procedures

## Support

For issues or questions, refer to:
- Project documentation in `/README.md`
- Docker deployment guide in `/DOCKER_DEPLOYMENT.md`
- Requirements document in `.kiro/specs/mini-sdl-platform/requirements.md`
