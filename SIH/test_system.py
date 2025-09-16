"""
Test script for Traffic Violation Detection System
Tests basic functionality without requiring video input
"""

import os
import sys
import numpy as np
import cv2
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import ViolationDatabase
from detector import TrafficViolationDetector
from config import ConfigManager

def test_database():
    """Test database functionality"""
    print("Testing database...")
    
    # Initialize database
    db = ViolationDatabase("test_violations.db")
    
    # Add test violation
    violation_id = db.add_violation(
        violation_type="test_violation",
        location="Test Location",
        confidence=0.95,
        additional_data={"test": True, "timestamp": datetime.now().isoformat()}
    )
    
    print(f"Added test violation with ID: {violation_id}")
    
    # Retrieve violations
    violations = db.get_violations(limit=10)
    print(f"Retrieved {len(violations)} violations")
    
    # Get stats
    stats = db.get_violation_stats()
    print(f"Database stats: {stats}")
    
    # Clean up
    if os.path.exists("test_violations.db"):
        os.remove("test_violations.db")
    
    print("Database test completed successfully!\n")

def test_detector():
    """Test detector functionality"""
    print("Testing detector...")
    
    try:
        # Initialize detector
        detector = TrafficViolationDetector()
        
        # Create a test frame
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Add some test objects (simplified)
        cv2.rectangle(test_frame, (100, 100), (200, 200), (255, 0, 0), -1)  # Blue rectangle
        cv2.rectangle(test_frame, (300, 150), (400, 250), (0, 255, 0), -1)  # Green rectangle
        
        # Set up detection areas
        detector.set_stop_line([(0, 240), (640, 240), (640, 260), (0, 260)])
        
        # Process frame
        result = detector.process_frame(test_frame)
        
        print(f"Detected {len(result['detections'])} objects")
        print(f"Found {len(result['violations'])} violations")
        print(f"Processed frame {result['frame_count']}")
        
        print("Detector test completed successfully!\n")
        
    except Exception as e:
        print(f"Detector test failed: {e}")
        print("This is expected if YOLOv8 model is not available\n")

def test_config():
    """Test configuration management"""
    print("Testing configuration...")
    
    # Initialize config manager
    config_manager = ConfigManager("test_config.json")
    
    # Load default config
    config = config_manager.load_config()
    
    print(f"Model path: {config.model_path}")
    print(f"Confidence threshold: {config.confidence_threshold}")
    print(f"Speed limit: {config.speed_limit_kmh} km/h")
    
    # Setup detection areas
    config = config_manager.setup_detection_areas(640, 480)
    
    print(f"Stop line points: {len(config.stop_line_points)} points")
    print(f"Speed calibration lines: {len(config.speed_calibration_lines)} lines")
    print(f"No parking zones: {len(config.no_parking_zones)} zones")
    
    # Clean up
    if os.path.exists("test_config.json"):
        os.remove("test_config.json")
    
    print("Configuration test completed successfully!\n")

def test_api_imports():
    """Test API imports"""
    print("Testing API imports...")
    
    try:
        from api import app, ViolationResponse, ViolationStats
        print("API imports successful")
        print("FastAPI app created successfully")
        print("Pydantic models imported successfully")
        print("API test completed successfully!\n")
    except Exception as e:
        print(f"API test failed: {e}\n")

def create_sample_video():
    """Create a sample video for testing"""
    print("Creating sample video...")
    
    # Create a simple test video
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter('sample_test_video.mp4', fourcc, 20.0, (640, 480))
    
    for i in range(100):  # 5 seconds at 20 fps
        # Create frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Add moving rectangle
        x = int(50 + i * 2)
        y = 200
        cv2.rectangle(frame, (x, y), (x + 50, y + 50), (0, 255, 0), -1)
        
        # Add text
        cv2.putText(frame, f"Frame {i}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        
        out.write(frame)
    
    out.release()
    print("Sample video created: sample_test_video.mp4\n")

def main():
    """Run all tests"""
    print("=" * 50)
    print("Traffic Violation Detection System - Test Suite")
    print("=" * 50)
    
    # Run tests
    test_database()
    test_config()
    test_api_imports()
    test_detector()
    create_sample_video()
    
    print("=" * 50)
    print("All tests completed!")
    print("=" * 50)
    
    print("\nNext steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Run the main application: python main.py --mode webcam")
    print("3. Start the API server: python api.py")
    print("4. Test with sample video: python main.py --mode video --input sample_test_video.mp4")

if __name__ == "__main__":
    main()
