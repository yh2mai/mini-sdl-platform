#!/bin/bash

# Deploy Mini SDL Platform application to EC2 instance

set -e

if [ $# -eq 0 ]; then
    echo "Usage: $0 <public-ip-address>"
    echo "Example: $0 54.123.45.67"
    exit 1
fi

PUBLIC_IP=$1
KEY_FILE="mini-sdl-key.pem"

echo "🚀 Deploying Mini SDL Platform to EC2"
echo "====================================="
echo "Target IP: $PUBLIC_IP"

# Check if key file exists
if [ ! -f "$KEY_FILE" ]; then
    echo "❌ Key file $KEY_FILE not found!"
    echo "Make sure you're in the directory with the key file."
    exit 1
fi

# Test SSH connection
echo "🔍 Testing SSH connection..."
if ! ssh -i $KEY_FILE -o ConnectTimeout=10 -o StrictHostKeyChecking=no ec2-user@$PUBLIC_IP "echo 'SSH connection successful'" 2>/dev/null; then
    echo "❌ Cannot connect to EC2 instance. Please check:"
    echo "  • Instance is running and fully initialized"
    echo "  • Security group allows SSH (port 22)"
    echo "  • Key file permissions: chmod 400 $KEY_FILE"
    exit 1
fi

echo "✅ SSH connection successful"

# Create application directory and upload files
echo "📁 Creating application directory..."
ssh -i $KEY_FILE ec2-user@$PUBLIC_IP "mkdir -p ~/mini-sdl-platform"

# Copy docker-compose.yml and related files
echo "📤 Uploading application files..."

# Create a temporary docker-compose file optimized for AWS
cat > docker-compose.aws.yml << 'EOF'
version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: mini_sdl_platform
      POSTGRES_USER: sdl_user
      POSTGRES_PASSWORD: sdl_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./database/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U sdl_user -d mini_sdl_platform"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis for Airflow and caching
  redis:
    image: redis:7-alpine
    restart: unless-stopped
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

  # Backend API Server
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    restart: unless-stopped
    environment:
      # Database Configuration
      DATABASE_URL: postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform
      DB_HOST: postgres
      DB_PORT: 5432
      DB_NAME: mini_sdl_platform
      DB_USER: sdl_user
      DB_PASSWORD: sdl_password
      
      # Redis Configuration
      REDIS_URL: redis://redis:6379/0
      REDIS_HOST: redis
      REDIS_PORT: 6379
      
      # Airflow Configuration
      AIRFLOW_URL: http://airflow-webserver:8080
      
      # Application Configuration
      API_HOST: 0.0.0.0
      API_PORT: 8000
      LOG_LEVEL: INFO
      ENVIRONMENT: production
      
      # Security Configuration
      SECRET_KEY: your-secret-key-change-in-production
      CORS_ORIGINS: "*"
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  # Airflow Database Initialization
  airflow-init:
    build:
      context: ./backend
      dockerfile: Dockerfile.airflow
    environment:
      # Airflow Core Configuration
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform
      AIRFLOW__CORE__FERNET_KEY: 'xXF0sYIu8ZgHfsWyq55paNVaOdq217gdWbuUO8rYCN4='
      AIRFLOW__WEBSERVER__SECRET_KEY: 'your-secret-key-here-change-in-production'
      AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'true'
      AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
      
      # Airflow Webserver Configuration
      AIRFLOW__WEBSERVER__EXPOSE_CONFIG: 'true'
      AIRFLOW__WEBSERVER__RBAC: 'true'
      
      # Logging Configuration
      AIRFLOW__LOGGING__LOGGING_LEVEL: INFO
      
      # Security Configuration (Development Mode - Authentication Disabled)
      AIRFLOW__WEBSERVER__AUTHENTICATE: 'false'
      AIRFLOW__API__AUTH_BACKENDS: 'airflow.api.auth.backend.session'
    depends_on:
      postgres:
        condition: service_healthy
    command: >
      bash -c "
        airflow db init &&
        airflow users create --username admin --firstname Admin --lastname User --role Admin --email admin@example.com --password admin || true
      "

  # Airflow Webserver
  airflow-webserver:
    build:
      context: ./backend
      dockerfile: Dockerfile.airflow
    restart: unless-stopped
    environment:
      # Airflow Core Configuration
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform
      AIRFLOW__CORE__FERNET_KEY: 'xXF0sYIu8ZgHfsWyq55paNVaOdq217gdWbuUO8rYCN4='
      AIRFLOW__WEBSERVER__SECRET_KEY: 'your-secret-key-here-change-in-production'
      AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'true'
      AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
      
      # Airflow Webserver Configuration
      AIRFLOW__WEBSERVER__EXPOSE_CONFIG: 'true'
      AIRFLOW__WEBSERVER__RBAC: 'true'
      AIRFLOW__WEBSERVER__WEB_SERVER_PORT: 8080
      
      # Logging Configuration
      AIRFLOW__LOGGING__LOGGING_LEVEL: INFO
      
      # Security Configuration (Development Mode - Authentication Disabled)
      AIRFLOW__WEBSERVER__AUTHENTICATE: 'false'
      AIRFLOW__API__AUTH_BACKENDS: 'airflow.api.auth.backend.session'
    ports:
      - "8080:8080"
    depends_on:
      postgres:
        condition: service_healthy
      airflow-init:
        condition: service_completed_successfully
    volumes:
      - ./backend/workflows:/opt/airflow/dags
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
    command: ["airflow", "webserver"]

  # Airflow Scheduler
  airflow-scheduler:
    build:
      context: ./backend
      dockerfile: Dockerfile.airflow
    restart: unless-stopped
    environment:
      # Airflow Core Configuration
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql://sdl_user:sdl_password@postgres:5432/mini_sdl_platform
      AIRFLOW__CORE__FERNET_KEY: 'xXF0sYIu8ZgHfsWyq55paNVaOdq217gdWbuUO8rYCN4='
      AIRFLOW__WEBSERVER__SECRET_KEY: 'your-secret-key-here-change-in-production'
      AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'true'
      AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
      
      # Scheduler Configuration
      AIRFLOW__SCHEDULER__DAG_DIR_LIST_INTERVAL: 300
      AIRFLOW__SCHEDULER__CATCHUP_BY_DEFAULT: 'false'
      
      # Logging Configuration
      AIRFLOW__LOGGING__LOGGING_LEVEL: INFO
    depends_on:
      postgres:
        condition: service_healthy
      airflow-init:
        condition: service_completed_successfully
    volumes:
      - ./backend/workflows:/opt/airflow/dags
    healthcheck:
      test: ["CMD-SHELL", "airflow jobs check --job-type SchedulerJob --hostname $(hostname)"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
    command: ["airflow", "scheduler"]

  # Frontend React Application
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        REACT_APP_API_URL: http://${PUBLIC_IP}:8000
        REACT_APP_WS_URL: ws://${PUBLIC_IP}:8000/ws
    restart: unless-stopped
    ports:
      - "3000:80"
    depends_on:
      backend:
        condition: service_started
    environment:
      # React App Configuration
      REACT_APP_API_URL: http://${PUBLIC_IP}:8000
      REACT_APP_WS_URL: ws://${PUBLIC_IP}:8000/ws
      REACT_APP_ENVIRONMENT: production
      
      # Nginx Configuration
      NGINX_HOST: 0.0.0.0
      NGINX_PORT: 80
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s

volumes:
  postgres_data:
EOF

# Replace PUBLIC_IP placeholder
sed "s/\${PUBLIC_IP}/$PUBLIC_IP/g" docker-compose.aws.yml > docker-compose.final.yml

# Upload docker-compose file
scp -i $KEY_FILE docker-compose.final.yml ec2-user@$PUBLIC_IP:~/mini-sdl-platform/docker-compose.yml

# Upload application source code
echo "📤 Uploading source code..."
if [ -d "../backend" ]; then
    scp -i $KEY_FILE -r ../backend ec2-user@$PUBLIC_IP:~/mini-sdl-platform/
else
    echo "⚠️  Backend directory not found. Make sure you're running from the aws-deployment directory."
fi

if [ -d "../frontend" ]; then
    scp -i $KEY_FILE -r ../frontend ec2-user@$PUBLIC_IP:~/mini-sdl-platform/
else
    echo "⚠️  Frontend directory not found. Make sure you're running from the aws-deployment directory."
fi

if [ -d "../database" ]; then
    scp -i $KEY_FILE -r ../database ec2-user@$PUBLIC_IP:~/mini-sdl-platform/
else
    echo "⚠️  Database directory not found. Make sure you're running from the aws-deployment directory."
fi

# Install Docker and Docker Compose on the instance
echo "🐳 Installing Docker and Docker Compose..."
ssh -i $KEY_FILE ec2-user@$PUBLIC_IP << 'EOF'
# Update system
sudo yum update -y

# Install Docker
sudo yum install -y docker git
sudo service docker start
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installations
docker --version
docker-compose --version

echo "✅ Docker and Docker Compose installed!"
EOF

# Deploy the application
echo "🚀 Deploying application..."
ssh -i $KEY_FILE ec2-user@$PUBLIC_IP << 'EOF'
cd ~/mini-sdl-platform

# Start the application
echo "🏗️  Building and starting containers..."
docker-compose up -d --build

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check container status
echo "📊 Container status:"
docker-compose ps

# Check if services are responding
echo "🔍 Testing services..."
curl -f http://localhost:8000/health || echo "Backend not ready yet"
curl -f http://localhost:3000/ || echo "Frontend not ready yet"

echo "✅ Application deployment complete!"
EOF

# Clean up temporary files
rm -f docker-compose.aws.yml docker-compose.final.yml

echo ""
echo "🎉 Deployment Complete!"
echo "====================="
echo ""
echo "🔗 Your application is now available at:"
echo "  • Frontend: http://$PUBLIC_IP:3000"
echo "  • Backend API: http://$PUBLIC_IP:8000"
echo "  • API Documentation: http://$PUBLIC_IP:8000/docs"
echo "  • Airflow Dashboard: http://$PUBLIC_IP:8080 (admin/admin)"
echo ""
echo "📋 Useful Commands:"
echo "  • SSH to instance: ssh -i mini-sdl-key.pem ec2-user@$PUBLIC_IP"
echo "  • View logs: ssh -i mini-sdl-key.pem ec2-user@$PUBLIC_IP 'cd mini-sdl-platform && docker-compose logs'"
echo "  • Restart services: ssh -i mini-sdl-key.pem ec2-user@$PUBLIC_IP 'cd mini-sdl-platform && docker-compose restart'"
echo ""
echo "⚠️  Note: It may take 2-3 minutes for all services to be fully ready."
echo "    If services aren't responding immediately, wait a bit and try again."