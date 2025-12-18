#!/usr/bin/env python3
"""
Generate secure secrets for Mini SDL Platform production deployment.
"""

import secrets
import string
from cryptography.fernet import Fernet


def generate_secret_key(length=32):
    """Generate a secure random secret key."""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def generate_fernet_key():
    """Generate a Fernet key for Airflow encryption."""
    return Fernet.generate_key().decode()


def generate_database_password(length=16):
    """Generate a secure database password."""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def main():
    """Generate and display all required secrets."""
    print("Mini SDL Platform - Production Secrets Generator")
    print("=" * 50)
    print()
    
    # Generate secrets
    secret_key = generate_secret_key()
    fernet_key = generate_fernet_key()
    webserver_secret = generate_secret_key()
    db_password = generate_database_password()
    
    print("Copy these values to your .env file:")
    print()
    print(f"SECRET_KEY={secret_key}")
    print(f"DB_PASSWORD={db_password}")
    print(f"POSTGRES_PASSWORD={db_password}")
    print(f"AIRFLOW__CORE__FERNET_KEY={fernet_key}")
    print(f"AIRFLOW__WEBSERVER__SECRET_KEY={webserver_secret}")
    print()
    print("IMPORTANT:")
    print("- Store these secrets securely")
    print("- Never commit them to version control")
    print("- Use different secrets for each environment")
    print("- Rotate secrets regularly")
    print()
    
    # Generate database URL
    print("Database URLs:")
    print(f"DATABASE_URL=postgresql://sdl_user:{db_password}@postgres:5432/mini_sdl_platform")
    print()


if __name__ == "__main__":
    try:
        main()
    except ImportError as e:
        print("Error: Missing required dependency.")
        print("Install with: pip install cryptography")
        print(f"Details: {e}")
    except Exception as e:
        print(f"Error generating secrets: {e}")