"""
Example usage of Traffic Violation Detection System
Demonstrates how to use the system programmatically
"""

import os
import sys
import cv2
import numpy as np
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import ViolationDatabase
from detector import TrafficViolationDetector
from config import ConfigManager

def example_database_usage():
    """Example of database operations"""
    print("=== Database Usage Example ===")
    
    # Initialize database
    db = ViolationDatabase("example_violations.db")
    
    # Add some sample violations
    violations = [
        {
            "type": "red_light_jump",
            "location": "Main Street & First Avenue",
            "confidence": 0.95,
            "data": {"vehicle_type": "car", "speed": 45}
        },
        {
            "type": "helmet_violation", 
            "location": "Highway 101",
            "confidence": 0.87,
            "data": {"vehicle_type": "motorcycle", "rider_count": 1}
        },
        {
            "type": "overspeed",
            "location": "Interstate 5",
            "confidence": 0.92,
            "data": {"speed": 75, "limit": 65}
        }
    ]
    
    print("Adding sample violations...")
    for violation in violations:
        violation_id = db.add_violation(
            violation_type=violation["type"],
            location=violation["location"],
            confidence=violation["confidence"],
            additional_data=violation["data"]
        )
        print(f"Added violation ID {violation_id}: {violation['type']}")
    
    # Retrieve violations
    print("\nRetrieving violations...")
    all_violations = db.get_violations(limit=10)
    print(f"Found {len(all_violations)} violations:")
    
    for violation in all_violations:
        print(f"  ID: {violation['id']}, Type: {violation['violation_type']}, "
              f"Location: {violation['location']}, Confidence: {violation['confidence']}")
    
    # Get statistics
    stats = db.get_violation_stats()
    print(f"\nStatistics: {stats}")
    
    # Clean up
    if os.path.exists("example_violations.db"):
        os.remove("example_violations.db")
    
    print("Database example completed!\n")

def example_detector_usage():
    """Example of detector usage"""
    print("=== Detector Usage Example ===")
    
    try:
        # Initialize detector
        detector = TrafficViolationDetector()
        
        # Create a sample frame with some objects
        frame = create_sample_frame()
        
        # Set up detection areas
        setup_detection_areas(detector, frame.shape[1], frame.shape[0])
        
        # Process frame
        print("Processing sample frame...")
        result = detector.process_frame(frame)
        
        print(f"Detected {len(result['detections'])} objects")
        print(f"Found {len(result['violations'])} violations")
        
        # Display detection results
        for i, detection in enumerate(result['detections']):
            print(f"  Object {i+1}: {detection['class_name']} "
                  f"(confidence: {detection['confidence']:.2f})")
        
        # Display violation results
        for i, violation in enumerate(result['violations']):
            print(f"  Violation {i+1}: {violation['type']} "
                  f"(confidence: {violation.get('confidence', 'N/A')})")
        
        print("Detector example completed!\n")
        
    except Exception as e:
        print(f"Detector example failed: {e}")
        print("This is expected if YOLOv8 model is not available\n")

def example_config_usage():
    """Example of configuration usage"""
    print("=== Configuration Usage Example ===")
    
    # Initialize config manager
    config_manager = ConfigManager("example_config.json")
    
    # Load configuration
    config = config_manager.load_config()
    
    print(f"Current configuration:")
    print(f"  Model path: {config.model_path}")
    print(f"  Confidence threshold: {config.confidence_threshold}")
    print(f"  Speed limit: {config.speed_limit_kmh} km/h")
    print(f"  Parking timeout: {config.parking_timeout_seconds} seconds")
    
    # Modify configuration
    config.confidence_threshold = 0.6
    config.speed_limit_kmh = 60.0
    
    # Save configuration
    config_manager.save_config(config)
    print("Configuration updated and saved!")
    
    # Setup detection areas for a specific frame size
    config = config_manager.setup_detection_areas(1280, 720)
    print(f"\nDetection areas for 1280x720 frame:")
    print(f"  Stop line points: {len(config.stop_line_points)}")
    print(f"  Speed calibration lines: {len(config.speed_calibration_lines)}")
    print(f"  No parking zones: {len(config.no_parking_zones)}")
    print(f"  Lane markings: {len(config.lane_markings)}")
    
    # Clean up
    if os.path.exists("example_config.json"):
        os.remove("example_config.json")
    
    print("Configuration example completed!\n")

def create_sample_frame():
    """Create a sample frame for testing"""
    # Create a 640x480 frame
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Add some colored rectangles to simulate objects
    cv2.rectangle(frame, (100, 100), (200, 200), (255, 0, 0), -1)  # Blue rectangle
    cv2.rectangle(frame, (300, 150), (400, 250), (0, 255, 0), -1)  # Green rectangle
    cv2.rectangle(frame, (500, 200), (600, 300), (0, 0, 255), -1)  # Red rectangle
    
    # Add some text
    cv2.putText(frame, "Sample Traffic Scene", (50, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    return frame

def setup_detection_areas(detector, width, height):
    """Setup detection areas for the detector"""
    # Set stop line
    stop_line = [(0, height//2), (width, height//2), (width, height//2+20), (0, height//2+20)]
    detector.set_stop_line(stop_line)
    
    # Set speed calibration lines
    line1 = [(width//3, height-100), (width//3, height)]
    line2 = [(2*width//3, height-100), (2*width//3, height)]
    detector.set_speed_calibration_lines(line1, line2, 10.0)
    
    # Set no-parking zones
    zones = [
        [(50, 50), (200, 50), (200, 150), (50, 150)],
        [(width-200, 50), (width-50, 50), (width-50, 150), (width-200, 150)]
    ]
    detector.set_no_parking_zones(zones)

def example_api_usage():
    """Example of API usage (simulated)"""
    print("=== API Usage Example ===")
    
    print("To use the API, start the server with: python api.py")
    print("Then you can make requests to:")
    print("  GET  http://localhost:8000/api/violations")
    print("  GET  http://localhost:8000/api/stats")
    print("  POST http://localhost:8000/api/detect")
    print("  GET  http://localhost:8000/docs (API documentation)")
    
    print("\nExample curl commands:")
    print("  # Get all violations")
    print("  curl http://localhost:8000/api/violations")
    print("  \n  # Get violation statistics")
    print("  curl http://localhost:8000/api/stats")
    print("  \n  # Upload video for processing")
    print("  curl -X POST 'http://localhost:8000/api/detect' \\")
    print("       -H 'Content-Type: multipart/form-data' \\")
    print("       -F 'file=@video.mp4'")
    
    print("\nAPI example completed!\n")

def main():
    """Run all examples"""
    print("=" * 60)
    print("Traffic Violation Detection System - Usage Examples")
    print("=" * 60)
    
    # Run examples
    example_database_usage()
    example_config_usage()
    example_detector_usage()
    example_api_usage()
    
    print("=" * 60)
    print("All examples completed!")
    print("=" * 60)
    
    print("\nNext steps:")
    print("1. Run setup: python setup.py")
    print("2. Test system: python test_system.py")
    print("3. Start webcam: python main.py --mode webcam")
    print("4. Start API: python api.py")

if __name__ == "__main__":
    main()
