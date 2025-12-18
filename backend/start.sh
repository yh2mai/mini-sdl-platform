#!/bin/bash
set -e

echo "==================================="
echo "Starting Mini SDL Platform Backend"
echo "==================================="

# Set Python path
export PYTHONPATH=/app:$PYTHONPATH

echo "Environment variables:"
echo "  DB_HOST: $DB_HOST"
echo "  DB_PORT: $DB_PORT"
echo "  DB_NAME: $DB_NAME"
echo "  DB_USER: $DB_USER"

echo ""
echo "Waiting for PostgreSQL to be ready..."

# Wait for PostgreSQL to be ready with timeout
MAX_RETRIES=30
RETRY_COUNT=0

until PGPASSWORD=$DB_PASSWORD psql -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME" -c '\q' 2>/dev/null; do
  RETRY_COUNT=$((RETRY_COUNT + 1))
  if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
    echo "ERROR: PostgreSQL did not become ready in time"
    exit 1
  fi
  echo "PostgreSQL is unavailable - sleeping (attempt $RETRY_COUNT/$MAX_RETRIES)"
  sleep 2
done

echo "✓ PostgreSQL is up and ready!"

# Run database migrations
echo ""
echo "Running database migrations..."
cd /app

if [ -f "alembic.ini" ]; then
  alembic upgrade head || {
    echo "WARNING: Migration failed or no migrations to run"
  }
else
  echo "WARNING: alembic.ini not found, skipping migrations"
fi

echo ""
echo "✓ Database setup complete"

# Run startup validation
echo ""
echo "Running startup validation..."
python validate_startup.py || {
  echo "ERROR: Startup validation failed"
  echo "Check the errors above and fix them before continuing."
  exit 1
}

echo ""
echo "Starting FastAPI application..."
echo "==================================="

# Start the application
exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
