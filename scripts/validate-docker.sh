#!/bin/bash
# Validate Docker setup for Mini SDL Platform

echo "Mini SDL Platform - Docker Setup Validation"
echo "==========================================="
echo ""

# Check if Docker is installed and running
echo "Checking Docker installation..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed"
    exit 1
fi

if ! docker info &> /dev/null; then
    echo "❌ Docker is not running"
    exit 1
fi

echo "✅ Docker is installed and running"

# Check if Docker Compose is available
echo "Checking Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed"
    exit 1
fi

echo "✅ Docker Compose is available"

# Validate docker-compose.yml
echo "Validating docker-compose.yml..."
if ! docker-compose config &> /dev/null; then
    echo "❌ docker-compose.yml has configuration errors"
    docker-compose config
    exit 1
fi

echo "✅ docker-compose.yml is valid"

# Check if .env file exists
echo "Checking environment configuration..."
if [ ! -f .env ]; then
    echo "⚠️  .env file not found"
    echo "   Creating .env from .env.example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ Created .env file from template"
        echo "   Please review and update the values in .env"
    else
        echo "❌ .env.example not found"
        exit 1
    fi
else
    echo "✅ .env file exists"
fi

# Check required directories
echo "Checking required directories..."
required_dirs=("backend" "frontend" "database" "scripts")
for dir in "${required_dirs[@]}"; do
    if [ ! -d "$dir" ]; then
        echo "❌ Required directory missing: $dir"
        exit 1
    fi
done

echo "✅ All required directories exist"

# Check Dockerfiles
echo "Checking Dockerfiles..."
dockerfiles=("backend/Dockerfile" "backend/Dockerfile.airflow" "frontend/Dockerfile")
for dockerfile in "${dockerfiles[@]}"; do
    if [ ! -f "$dockerfile" ]; then
        echo "❌ Missing Dockerfile: $dockerfile"
        exit 1
    fi
done

echo "✅ All Dockerfiles exist"

# Check if ports are available
echo "Checking port availability..."
ports=(3000 5432 6379 8000 8080)
for port in "${ports[@]}"; do
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo "⚠️  Port $port is already in use"
        echo "   You may need to stop other services or change port mappings"
    fi
done

echo ""
echo "Validation complete!"
echo ""
echo "Next steps:"
echo "1. Review and update .env file with your configuration"
echo "2. Generate production secrets: ./scripts/generate-secrets.sh"
echo "3. Start services: docker-compose up -d"
echo "4. Check service health: docker-compose ps"
echo ""
echo "Access URLs (after starting):"
echo "- Frontend: http://localhost:3000"
echo "- Backend API: http://localhost:8000"
echo "- API Docs: http://localhost:8000/docs"
echo "- Airflow UI: http://localhost:8080"