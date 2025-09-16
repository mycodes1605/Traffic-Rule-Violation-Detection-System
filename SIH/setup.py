"""
Setup script for Traffic Violation Detection System
Handles installation and initial configuration
"""

import os
import sys
import subprocess
import platform

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("Error: Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"Python version: {sys.version} - OK")
    return True

def install_dependencies():
    """Install required dependencies"""
    print("Installing dependencies...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    print("Creating directories...")
    
    directories = [
        "violation_images",
        "logs",
        "models"
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"Created directory: {directory}")
        else:
            print(f"Directory already exists: {directory}")

def download_yolo_model():
    """Download YOLOv8 model if not present"""
    print("Checking for YOLOv8 model...")
    
    model_path = "yolov8n.pt"
    if os.path.exists(model_path):
        print(f"Model already exists: {model_path}")
        return True
    
    try:
        print("Downloading YOLOv8 model...")
        from ultralytics import YOLO
        model = YOLO(model_path)
        print("YOLOv8 model downloaded successfully!")
        return True
    except Exception as e:
        print(f"Error downloading model: {e}")
        print("Model will be downloaded automatically on first run")
        return False

def test_installation():
    """Test the installation"""
    print("Testing installation...")
    
    try:
        # Test imports
        import cv2
        import numpy as np
        from ultralytics import YOLO
        import fastapi
        import sqlite3
        
        print("All imports successful!")
        
        # Test database
        from database import ViolationDatabase
        db = ViolationDatabase("test_setup.db")
        print("Database test successful!")
        
        # Clean up test database
        if os.path.exists("test_setup.db"):
            os.remove("test_setup.db")
        
        return True
    except Exception as e:
        print(f"Installation test failed: {e}")
        return False

def create_startup_scripts():
    """Create convenient startup scripts"""
    print("Creating startup scripts...")
    
    # Windows batch file
    if platform.system() == "Windows":
        with open("start_webcam.bat", "w") as f:
            f.write("@echo off\n")
            f.write("echo Starting Traffic Violation Detection System (Webcam)\n")
            f.write("python main.py --mode webcam\n")
            f.write("pause\n")
        
        with open("start_api.bat", "w") as f:
            f.write("@echo off\n")
            f.write("echo Starting Traffic Violation Detection System (API)\n")
            f.write("python api.py\n")
            f.write("pause\n")
        
        print("Created start_webcam.bat and start_api.bat")
    
    # Unix shell scripts
    else:
        with open("start_webcam.sh", "w") as f:
            f.write("#!/bin/bash\n")
            f.write("echo 'Starting Traffic Violation Detection System (Webcam)'\n")
            f.write("python main.py --mode webcam\n")
        
        with open("start_api.sh", "w") as f:
            f.write("#!/bin/bash\n")
            f.write("echo 'Starting Traffic Violation Detection System (API)'\n")
            f.write("python api.py\n")
        
        # Make scripts executable
        os.chmod("start_webcam.sh", 0o755)
        os.chmod("start_api.sh", 0o755)
        
        print("Created start_webcam.sh and start_api.sh")

def main():
    """Main setup function"""
    print("=" * 60)
    print("Traffic Violation Detection System - Setup")
    print("=" * 60)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Install dependencies
    if not install_dependencies():
        print("Setup failed during dependency installation")
        sys.exit(1)
    
    # Download model
    download_yolo_model()
    
    # Test installation
    if not test_installation():
        print("Setup completed with warnings - some features may not work")
    else:
        print("Setup completed successfully!")
    
    # Create startup scripts
    create_startup_scripts()
    
    print("\n" + "=" * 60)
    print("Setup Complete!")
    print("=" * 60)
    
    print("\nUsage:")
    print("1. Webcam mode: python main.py --mode webcam")
    print("2. Video file: python main.py --mode video --input video.mp4")
    print("3. API server: python api.py")
    print("4. Run tests: python test_system.py")
    
    print("\nAPI will be available at: http://localhost:8000")
    print("API documentation: http://localhost:8000/docs")

if __name__ == "__main__":
    main()
