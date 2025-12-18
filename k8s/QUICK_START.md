# Kubernetes Quick Start Guide

## Prerequisites Checklist

- [ ] Kubernetes cluster running (v1.24+)
- [ ] kubectl installed and configured
- [ ] Docker installed (for building images)
- [ ] Access to container registry

## 5-Minute Deployment

### Step 1: Generate Secrets (1 minute)

```bash
# Generate secure secrets
python k8s/generate-k8s-secrets.py

# This creates k8s/secrets.yaml with secure random values
```

### Step 2: Build and Push Images (2 minutes)

```bash
# Set your registry
export DOCKER_REGISTRY="your-registry"
export IMAGE_TAG="latest"

# Build images
docker build -t ${DOCKER_REGISTRY}/mini-sdl-backend:${IMAGE_TAG} -f backend/Dockerfile backend/
docker build -t ${DOCKER_REGISTRY}/mini-sdl-airflow:${IMAGE_TAG} -f backend/Dockerfile.airflow backend/
docker build -t ${DOCKER_REGISTRY}/mini-sdl-frontend:${IMAGE_TAG} -f frontend/Dockerfile frontend/

# Push images
docker push ${DOCKER_REGISTRY}/mini-sdl-backend:${IMAGE_TAG}
docker push ${DOCKER_REGISTRY}/mini-sdl-airflow:${IMAGE_TAG}
docker push ${DOCKER_REGISTRY}/mini-sdl-frontend:${IMAGE_TAG}
```

### Step 3: Update Image References (30 seconds)

Update the image names in these files to match your registry:
- `k8s/backend-deployment.yaml`
- `k8s/airflow-init-job.yaml`
- `k8s/airflow-webserver-deployment.yaml`
- `k8s/airflow-scheduler-deployment.yaml`
- `k8s/frontend-deployment.yaml`

Or use kustomization:
```bash
# Edit k8s/kustomization.yaml
# Update the images section with your registry
```

### Step 4: Deploy (1.5 minutes)

```bash
# Using the deployment script (recommended)
cd k8s
./deploy.sh production apply

# Or manually
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml
kubectl apply -f k8s/postgres-deployment.yaml
kubectl apply -f k8s/redis-deployment.yaml

# Wait for database
kubectl wait --for=condition=ready pod -l app=postgres -n mini-sdl-platform --timeout=300s

# Initialize Airflow
kubectl apply -f k8s/airflow-init-job.yaml
kubectl wait --for=condition=complete job/airflow-init -n mini-sdl-platform --timeout=300s

# Deploy services
kubectl apply -f k8s/airflow-webserver-deployment.yaml
kubectl apply -f k8s/airflow-scheduler-deployment.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml

# Optional: Apply autoscaling and networking
kubectl apply -f k8s/hpa.yaml
kubectl apply -f k8s/network-policy.yaml
kubectl apply -f k8s/ingress.yaml
```

## Access the Application

### Option 1: Port Forwarding (Quick Test)

```bash
# Frontend
kubectl port-forward svc/frontend-service 3000:80 -n mini-sdl-platform &

# Backend
kubectl port-forward svc/backend-service 8000:8000 -n mini-sdl-platform &

# Airflow
kubectl port-forward svc/airflow-webserver-service 8080:8080 -n mini-sdl-platform &

# Access:
# - Frontend: http://localhost:3000
# - Backend: http://localhost:8000
# - Airflow: http://localhost:8080 (admin/admin)
```

### Option 2: Ingress (Production)

Update `k8s/ingress.yaml` with your domain names and apply:

```bash
kubectl apply -f k8s/ingress.yaml

# Access via:
# - https://mini-sdl.example.com
# - https://api.mini-sdl.example.com
# - https://airflow.mini-sdl.example.com
```

## Verify Deployment

```bash
# Check all pods are running
kubectl get pods -n mini-sdl-platform

# Check services
kubectl get svc -n mini-sdl-platform

# Check logs
kubectl logs -f deployment/backend -n mini-sdl-platform
```

## Common Issues

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n mini-sdl-platform

# Check logs
kubectl logs <pod-name> -n mini-sdl-platform
```

### Image Pull Errors

```bash
# Verify image names
kubectl get pods -n mini-sdl-platform -o jsonpath='{.items[*].spec.containers[*].image}'

# Check image pull secrets if using private registry
kubectl create secret docker-registry regcred \
  --docker-server=<your-registry> \
  --docker-username=<username> \
  --docker-password=<password> \
  -n mini-sdl-platform
```

### Database Connection Issues

```bash
# Check postgres is ready
kubectl get pods -l app=postgres -n mini-sdl-platform

# Test connection
kubectl exec -it deployment/backend -n mini-sdl-platform -- \
  psql postgresql://sdl_user:password@postgres-service:5432/mini_sdl_platform
```

## Cleanup

```bash
# Delete everything
kubectl delete namespace mini-sdl-platform

# Or use the script
./k8s/deploy.sh production delete
```

## Next Steps

1. Configure monitoring (Prometheus/Grafana)
2. Set up centralized logging (ELK/EFK)
3. Configure TLS certificates (cert-manager)
4. Set up CI/CD pipeline
5. Configure backup strategy

For detailed information, see [k8s/README.md](README.md)
