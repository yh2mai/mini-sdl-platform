#!/bin/bash

# Kubernetes Deployment Script for Mini SDL Platform
# Usage: ./deploy.sh [environment] [action]
# Example: ./deploy.sh production apply

set -e

# Configuration
ENVIRONMENT=${1:-development}
ACTION=${2:-apply}
NAMESPACE="mini-sdl-platform"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed"
        exit 1
    fi
    
    # Check cluster connection
    if ! kubectl cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    # Check kustomize (optional)
    if command -v kustomize &> /dev/null; then
        log_info "kustomize found, will use for deployment"
        USE_KUSTOMIZE=true
    else
        log_warn "kustomize not found, will use kubectl apply"
        USE_KUSTOMIZE=false
    fi
    
    log_info "Prerequisites check passed"
}

validate_secrets() {
    log_info "Validating secrets configuration..."
    
    if grep -q "CHANGE_ME" k8s/secrets.yaml; then
        log_error "Secrets contain placeholder values. Please update k8s/secrets.yaml with actual values."
        log_error "Run: python scripts/generate-secrets.py"
        exit 1
    fi
    
    log_info "Secrets validation passed"
}

build_images() {
    log_info "Building container images..."
    
    read -p "Do you want to build and push images? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        REGISTRY=${DOCKER_REGISTRY:-"your-registry"}
        TAG=${IMAGE_TAG:-"latest"}
        
        log_info "Building backend image..."
        docker build -t ${REGISTRY}/mini-sdl-backend:${TAG} -f backend/Dockerfile backend/
        
        log_info "Building Airflow image..."
        docker build -t ${REGISTRY}/mini-sdl-airflow:${TAG} -f backend/Dockerfile.airflow backend/
        
        log_info "Building frontend image..."
        docker build -t ${REGISTRY}/mini-sdl-frontend:${TAG} -f frontend/Dockerfile frontend/
        
        log_info "Pushing images..."
        docker push ${REGISTRY}/mini-sdl-backend:${TAG}
        docker push ${REGISTRY}/mini-sdl-airflow:${TAG}
        docker push ${REGISTRY}/mini-sdl-frontend:${TAG}
        
        log_info "Images built and pushed successfully"
    fi
}

deploy_base() {
    log_info "Deploying base resources..."
    
    # Create namespace
    kubectl apply -f k8s/namespace.yaml
    
    # Create ConfigMaps and Secrets
    kubectl apply -f k8s/configmap.yaml
    kubectl apply -f k8s/secrets.yaml
    
    # Deploy database and cache
    kubectl apply -f k8s/postgres-deployment.yaml
    kubectl apply -f k8s/redis-deployment.yaml
    
    log_info "Waiting for database to be ready..."
    kubectl wait --for=condition=ready pod -l app=postgres -n ${NAMESPACE} --timeout=300s || {
        log_error "Database failed to become ready"
        exit 1
    }
    
    # Initialize Airflow
    log_info "Initializing Airflow..."
    kubectl apply -f k8s/airflow-init-job.yaml
    kubectl wait --for=condition=complete job/airflow-init -n ${NAMESPACE} --timeout=300s || {
        log_warn "Airflow initialization may have failed, check logs"
    }
    
    # Deploy Airflow components
    kubectl apply -f k8s/airflow-webserver-deployment.yaml
    kubectl apply -f k8s/airflow-scheduler-deployment.yaml
    
    # Deploy backend and frontend
    kubectl apply -f k8s/backend-deployment.yaml
    kubectl apply -f k8s/frontend-deployment.yaml
    
    # Apply optional resources
    if [ "$ENVIRONMENT" = "production" ]; then
        log_info "Applying production resources..."
        kubectl apply -f k8s/hpa.yaml
        kubectl apply -f k8s/network-policy.yaml
    fi
    
    # Apply ingress if available
    if [ -f k8s/ingress.yaml ]; then
        kubectl apply -f k8s/ingress.yaml
    fi
    
    log_info "Base deployment completed"
}

deploy_with_kustomize() {
    log_info "Deploying with kustomize..."
    
    if [ -d "k8s/overlays/${ENVIRONMENT}" ]; then
        kubectl apply -k k8s/overlays/${ENVIRONMENT}
    else
        log_warn "No overlay found for ${ENVIRONMENT}, using base"
        kubectl apply -k k8s/
    fi
    
    log_info "Kustomize deployment completed"
}

verify_deployment() {
    log_info "Verifying deployment..."
    
    # Check pod status
    log_info "Pod status:"
    kubectl get pods -n ${NAMESPACE}
    
    # Check services
    log_info "Services:"
    kubectl get svc -n ${NAMESPACE}
    
    # Check ingress
    if kubectl get ingress -n ${NAMESPACE} &> /dev/null; then
        log_info "Ingress:"
        kubectl get ingress -n ${NAMESPACE}
    fi
    
    # Wait for all deployments to be ready
    log_info "Waiting for deployments to be ready..."
    kubectl wait --for=condition=available deployment --all -n ${NAMESPACE} --timeout=300s || {
        log_warn "Some deployments may not be ready"
    }
    
    log_info "Deployment verification completed"
}

show_access_info() {
    log_info "Access Information:"
    echo ""
    echo "To access services locally, use port-forwarding:"
    echo ""
    echo "  Frontend:"
    echo "    kubectl port-forward svc/frontend-service 3000:80 -n ${NAMESPACE}"
    echo "    Access at: http://localhost:3000"
    echo ""
    echo "  Backend API:"
    echo "    kubectl port-forward svc/backend-service 8000:8000 -n ${NAMESPACE}"
    echo "    Access at: http://localhost:8000"
    echo ""
    echo "  Airflow UI:"
    echo "    kubectl port-forward svc/airflow-webserver-service 8080:8080 -n ${NAMESPACE}"
    echo "    Access at: http://localhost:8080"
    echo "    Default credentials: admin/admin"
    echo ""
    
    if kubectl get ingress -n ${NAMESPACE} &> /dev/null; then
        echo "Or access via Ingress:"
        kubectl get ingress -n ${NAMESPACE} -o custom-columns=NAME:.metadata.name,HOSTS:.spec.rules[*].host
    fi
}

cleanup() {
    log_warn "Cleaning up deployment..."
    
    read -p "Are you sure you want to delete all resources? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        kubectl delete namespace ${NAMESPACE}
        log_info "Cleanup completed"
    else
        log_info "Cleanup cancelled"
    fi
}

# Main execution
main() {
    log_info "Mini SDL Platform Kubernetes Deployment"
    log_info "Environment: ${ENVIRONMENT}"
    log_info "Action: ${ACTION}"
    echo ""
    
    case ${ACTION} in
        apply|deploy)
            check_prerequisites
            validate_secrets
            build_images
            
            if [ "$USE_KUSTOMIZE" = true ] && [ -d "k8s/overlays/${ENVIRONMENT}" ]; then
                deploy_with_kustomize
            else
                deploy_base
            fi
            
            verify_deployment
            show_access_info
            ;;
        delete|cleanup)
            cleanup
            ;;
        verify)
            verify_deployment
            ;;
        info)
            show_access_info
            ;;
        *)
            log_error "Unknown action: ${ACTION}"
            echo "Usage: $0 [environment] [action]"
            echo "  environment: development|production (default: development)"
            echo "  action: apply|delete|verify|info (default: apply)"
            exit 1
            ;;
    esac
}

# Run main function
main
