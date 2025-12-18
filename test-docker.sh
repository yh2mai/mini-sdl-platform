#!/bin/bash

echo "Testing Docker Compose setup..."
echo "================================"

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "Error: docker-compose is not installed"
    exit 1
fi

echo "✓ Docker Compose is available"

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    echo "Error: docker-compose.yml not found"
    exit 1
fi

echo "✓ docker-compose.yml found"

# Validate docker-compose configuration
echo ""
echo "Validating docker-compose configuration..."
if docker compose config > /dev/null 2>&1 || docker-compose config > /dev/null 2>&1; then
    echo "✓ docker-compose.yml is valid"
else
    echo "✗ docker-compose.yml has errors"
    exit 1
fi

echo ""
echo "Configuration validated successfully!"
echo ""
echo "To start the services, run:"
echo "  docker compose up -d"
echo ""
echo "To view logs:"
echo "  docker compose logs -f"
echo ""
echo "To stop services:"
echo "  docker compose down"
