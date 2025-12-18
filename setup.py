#!/usr/bin/env python3
"""
Setup script for the Mini SDL Platform development environment.
This script sets up both backend and frontend development environments.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, cwd=None, shell=True):
    """Run a shell command and handle errors."""
    try:
        result = subprocess.run(command, shell=shell, check=True, cwd=cwd, 
                              capture_output=True, text=True)
        print(f"✓ {command}")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"✗ {command}")
        print(f"Error: {e.stderr}")
        return None

def setup_backend():
    """Set up the backend Python environment."""
    print("\n" + "="*50)
    print("Setting up Backend Environment")
    print("="*50)
    
    backend_dir = Path("backend")
    
    # Run the backend setup script
    if (backend_dir / "setup_venv.py").exists():
        result = run_command("python setup_venv.py", cwd=backend_dir)
        if result is None:
            print("Failed to set up backend environment")
            return False
    else:
        print("Backend setup script not found")
        return False
    
    return True

def setup_frontend():
    """Set up the frontend Node.js environment."""
    print("\n" + "="*50)
    print("Setting up Frontend Environment")
    print("="*50)
    
    frontend_dir = Path("frontend")
    
    # Check if npm is available
    if run_command("npm --version") is None:
        print("npm is not installed. Please install Node.js and npm first.")
        return False
    
    # Install frontend dependencies
    if (frontend_dir / "package.json").exists():
        result = run_command("npm install", cwd=frontend_dir)
        if result is None:
            print("Failed to install frontend dependencies")
            return False
    else:
        print("Frontend package.json not found")
        return False
    
    return True

def setup_docker():
    """Set up Docker environment."""
    print("\n" + "="*50)
    print("Setting up Docker Environment")
    print("="*50)
    
    # Check if Docker is available
    if run_command("docker --version") is None:
        print("Docker is not installed. Please install Docker first.")
        return False
    
    # Check if docker-compose is available
    if run_command("docker-compose --version") is None:
        print("docker-compose is not installed. Please install docker-compose first.")
        return False
    
    print("Docker environment is ready")
    return True

def main():
    """Main setup function."""
    print("Mini SDL Platform Development Environment Setup")
    print("=" * 60)
    
    success = True
    
    # Setup backend
    if not setup_backend():
        success = False
    
    # Setup frontend
    if not setup_frontend():
        success = False
    
    # Setup Docker
    if not setup_docker():
        success = False
    
    print("\n" + "="*60)
    if success:
        print("✓ Development environment setup completed successfully!")
        print("\nNext steps:")
        print("1. Start the development environment:")
        print("   docker-compose up -d")
        print("\n2. Access the applications:")
        print("   - Frontend: http://localhost:3000")
        print("   - Backend API: http://localhost:8000")
        print("   - Airflow: http://localhost:8080 (admin/admin)")
        print("   - Database: localhost:5432")
        print("\n3. To stop the environment:")
        print("   docker-compose down")
    else:
        print("✗ Some components failed to set up. Please check the errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()