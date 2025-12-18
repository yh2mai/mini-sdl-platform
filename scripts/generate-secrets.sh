#!/bin/bash
# Generate secure secrets for Mini SDL Platform production deployment
# Alternative to Python script for environments without Python

echo "Mini SDL Platform - Production Secrets Generator"
echo "================================================"
echo ""

# Generate random strings
generate_secret() {
    openssl rand -base64 32 | tr -d "=+/" | cut -c1-32
}

generate_fernet_key() {
    python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" 2>/dev/null || \
    openssl rand -base64 32
}

generate_password() {
    openssl rand -base64 16 | tr -d "=+/" | cut -c1-16
}

# Generate secrets
SECRET_KEY=$(generate_secret)
FERNET_KEY=$(generate_fernet_key)
WEBSERVER_SECRET=$(generate_secret)
DB_PASSWORD=$(generate_password)

echo "Copy these values to your .env file:"
echo ""
echo "SECRET_KEY=$SECRET_KEY"
echo "DB_PASSWORD=$DB_PASSWORD"
echo "POSTGRES_PASSWORD=$DB_PASSWORD"
echo "AIRFLOW__CORE__FERNET_KEY=$FERNET_KEY"
echo "AIRFLOW__WEBSERVER__SECRET_KEY=$WEBSERVER_SECRET"
echo ""
echo "Database URLs:"
echo "DATABASE_URL=postgresql://sdl_user:$DB_PASSWORD@postgres:5432/mini_sdl_platform"
echo "REDIS_URL=redis://redis:6379/0"
echo ""
echo "IMPORTANT:"
echo "- Store these secrets securely"
echo "- Never commit them to version control"
echo "- Use different secrets for each environment"
echo "- Rotate secrets regularly"