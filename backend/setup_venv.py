#!/usr/bin/env python3
"""
Script to set up Python virtual environment for the Mini SDL Platform backend.
Run this script to create and configure the virtual environment with all dependencies.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(command, cwd=None):
    """Run a shell command and handle errors."""
    try:
        result = subprocess.run(command, shell=True, check=True, cwd=cwd, 
                              capture_output=True, text=True)
        print(f"✓ {command}")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"✗ {command}")
        print(f"Error: {e.stderr}")
        return None

def main():
    """Set up the virtual environment."""
    backend_dir = Path(__file__).parent
    venv_path = backend_dir / "venv"
    
    print("Setting up Mini SDL Platform backend environment...")
    
    # Create virtual environment
    if not venv_path.exists():
        print("Creating virtual environment...")
        run_command(f"python -m venv {venv_path}", cwd=backend_dir)
    else:
        print("Virtual environment already exists.")
    
    # Determine activation script path based on OS
    if os.name == 'nt':  # Windows
        activate_script = venv_path / "Scripts" / "activate.bat"
        pip_path = venv_path / "Scripts" / "pip"
    else:  # Unix/Linux/macOS
        activate_script = venv_path / "bin" / "activate"
        pip_path = venv_path / "bin" / "pip"
    
    # Install requirements
    print("Installing Python dependencies...")
    run_command(f"{pip_path} install --upgrade pip", cwd=backend_dir)
    run_command(f"{pip_path} install -r requirements.txt", cwd=backend_dir)
    
    print("\n" + "="*50)
    print("Backend environment setup complete!")
    print(f"Virtual environment created at: {venv_path}")
    print("\nTo activate the environment:")
    if os.name == 'nt':
        print(f"  {activate_script}")
    else:
        print(f"  source {activate_script}")
    print("="*50)

if __name__ == "__main__":
    main()