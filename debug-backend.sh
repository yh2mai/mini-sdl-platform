#!/bin/bash

echo "Mini SDL Platform - Backend Debug Script"
echo "========================================"

# Check if docker-compose is running
echo ""
echo "Checking Docker Compose status..."
docker compose ps

# Check backend logs
echo ""
echo "Backend logs (last 50 lines):"
echo "------------------------------"
docker compose logs --tail=50 backend

# Check if backend container is running
echo ""
echo "Backend container status:"
echo "------------------------"
docker compose ps backend

# Try to connect to backend health endpoint
echo ""
echo "Testing backend health endpoint..."
echo "--------------------------------"
curl -f http://localhost:8000/health 2>/dev/null && echo "✓ Backend health check passed" || echo "✗ Backend health check failed"

# Check database connection
echo ""
echo "Testing database connection..."
echo "-----------------------------"
docker compose exec postgres pg_isready -U sdl_user -d mini_sdl_platform && echo "✓ Database is ready" || echo "✗ Database is not ready"

# Show environment variables in backend container
echo ""
echo "Backend environment variables:"
echo "-----------------------------"
docker compose exec backend env | grep -E "(DB_|DATABASE_|API_|LOG_)" | sort

echo ""
echo "Debug complete!"
echo ""
echo "To view live logs: docker compose logs -f backend"
echo "To restart backend: docker compose restart backend"
echo "To rebuild backend: docker compose up -d --build backend"