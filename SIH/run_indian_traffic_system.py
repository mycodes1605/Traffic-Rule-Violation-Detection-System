#!/usr/bin/env python3
"""
Run Indian Traffic Violation Detection System
Demonstrates the enhanced system with real-world capabilities
"""

import cv2
import numpy as np
import time
import os
from detector import TrafficViolationDetector
from database import ViolationDatabase
from api import app
import uvicorn
import threading

def create_realistic_indian_traffic_test():
    """Create a more realistic test for Indian traffic detection"""
    print("🇮🇳 Indian Traffic Violation Detection System")
    print("=" * 60)
    
    # Initialize enhanced detector
    detector = TrafficViolationDetector(confidence_threshold=0.25)
    
    # Set up Indian traffic detection zones
    detector.set_stop_line([(0, 400), (1280, 400), (1280, 420), (0, 420)])
    
    # Create a more realistic test image
    print("📸 Creating realistic Indian traffic test image...")
    test_image = create_realistic_indian_scenario()
    
    # Save test image
    cv2.imwrite("indian_traffic_test.jpg", test_image)
    print("✅ Test image saved as 'indian_traffic_test.jpg'")
    
    # Process the image
    print("🔍 Processing image for violations...")
    result = detector.process_frame(test_image)
    
    print(f"📊 Detection Results:")
    print(f"   - Objects detected: {len(result['detections'])}")
    print(f"   - Violations found: {len(result['violations'])}")
    
    # Display detected objects
    print("\n🎯 Detected Objects:")
    for i, detection in enumerate(result['detections']):
        print(f"   {i+1}. {detection['class_name']} (confidence: {detection['confidence']:.2f})")
    
    # Display violations
    print("\n🚨 Violations Detected:")
    if result['violations']:
        for i, violation in enumerate(result['violations']):
            print(f"   {i+1}. {violation['type'].replace('_', ' ').upper()}")
            print(f"      - Confidence: {violation.get('confidence', 'N/A')}")
            if 'violation_bbox' in violation:
                bbox = violation['violation_bbox']
                print(f"      - Bounding Box: ({bbox[0]}, {bbox[1]}) to ({bbox[2]}, {bbox[3]})")
    else:
        print("   No violations detected")
    
    # Create annotated image
    print("\n🎨 Creating annotated image...")
    annotated_image = test_image.copy()
    
    # Draw detection areas
    if detector.stop_line_polygon is not None:
        cv2.polylines(annotated_image, [detector.stop_line_polygon], True, (0, 0, 255), 2)
        cv2.putText(annotated_image, "STOP LINE", (10, 390), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    # Draw all detections
    for detection in result['detections']:
        bbox = detection['bbox']
        class_name = detection['class_name']
        confidence = detection['confidence']
        
        # Draw bounding box
        cv2.rectangle(annotated_image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
        
        # Draw label
        label = f"{class_name}: {confidence:.2f}"
        cv2.putText(annotated_image, label, (bbox[0], bbox[1] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    # Draw violations with enhanced annotations
    for violation in result['violations']:
        annotated_image = draw_enhanced_violation_annotation(annotated_image, violation)
    
    # Save annotated image
    cv2.imwrite("indian_traffic_test_annotated.jpg", annotated_image)
    print("✅ Annotated image saved as 'indian_traffic_test_annotated.jpg'")
    
    # Save violations to database
    print("\n💾 Saving violations to database...")
    db = ViolationDatabase("indian_traffic_violations.db")
    
    for violation in result['violations']:
        violation_id = db.add_violation(
            violation_type=violation['type'],
            location="Indian Traffic Test",
            confidence=violation.get('confidence'),
            additional_data=violation
        )
        print(f"   - Saved violation ID: {violation_id}")
    
    # Get database stats
    stats = db.get_violation_stats()
    print(f"\n📈 Database Statistics:")
    print(f"   - Total violations: {stats['total_violations']}")
    print(f"   - Violations by type: {stats['violations_by_type']}")
    
    return result

def create_realistic_indian_scenario():
    """Create a more realistic Indian traffic scenario"""
    # Create 1280x720 image (HD resolution)
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    # Background - Indian street scene
    cv2.rectangle(image, (0, 300), (1280, 720), (80, 80, 80), -1)  # Road
    cv2.rectangle(image, (0, 0), (1280, 300), (135, 206, 235), -1)  # Sky
    
    # Add realistic street elements
    # Sidewalks
    cv2.rectangle(image, (0, 250), (1280, 300), (200, 200, 200), -1)  # Sidewalk
    cv2.rectangle(image, (0, 0), (1280, 50), (200, 200, 200), -1)     # Top sidewalk
    
    # Lane markings
    for i in range(0, 1280, 120):
        cv2.line(image, (i, 450), (i + 60, 450), (255, 255, 255), 2)
        cv2.line(image, (i, 550), (i + 60, 550), (255, 255, 255), 2)
    
    # Traffic light
    cv2.rectangle(image, (1150, 50), (1200, 200), (50, 50, 50), -1)  # Pole
    cv2.circle(image, (1175, 80), 20, (0, 0, 255), -1)  # Red light
    cv2.circle(image, (1175, 120), 20, (0, 255, 0), -1)  # Green light
    cv2.circle(image, (1175, 160), 20, (255, 255, 0), -1)  # Yellow light
    
    # Add realistic vehicles using OpenCV shapes
    # Car crossing red light
    cv2.rectangle(image, (200, 400), (350, 480), (0, 0, 255), -1)    # Red car body
    cv2.rectangle(image, (220, 380), (330, 400), (0, 0, 255), -1)    # Car roof
    cv2.circle(image, (230, 470), 15, (0, 0, 0), -1)  # Wheel
    cv2.circle(image, (320, 470), 15, (0, 0, 0), -1)  # Wheel
    cv2.putText(image, "CAR", (250, 420), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    # Motorcycle with person (no helmet)
    cv2.rectangle(image, (500, 450), (550, 500), (0, 255, 0), -1)    # Motorcycle
    cv2.rectangle(image, (510, 400), (530, 450), (255, 0, 0), -1)    # Person (no helmet)
    cv2.circle(image, (520, 490), 10, (0, 0, 0), -1)  # Wheel
    cv2.circle(image, (540, 490), 10, (0, 0, 0), -1)  # Wheel
    cv2.putText(image, "BIKE", (500, 440), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    # Auto-rickshaw
    cv2.rectangle(image, (700, 420), (800, 520), (255, 165, 0), -1)  # Auto-rickshaw body
    cv2.rectangle(image, (720, 400), (780, 420), (255, 165, 0), -1)  # Auto-rickshaw roof
    cv2.circle(image, (730, 510), 12, (0, 0, 0), -1)  # Wheel
    cv2.circle(image, (770, 510), 12, (0, 0, 0), -1)  # Wheel
    cv2.putText(image, "AUTO", (720, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Bus
    cv2.rectangle(image, (900, 400), (1050, 550), (255, 255, 0), -1)  # Bus body
    cv2.rectangle(image, (920, 380), (1030, 400), (255, 255, 0), -1)  # Bus roof
    cv2.circle(image, (940, 540), 15, (0, 0, 0), -1)  # Wheel
    cv2.circle(image, (1010, 540), 15, (0, 0, 0), -1)  # Wheel
    cv2.putText(image, "BUS", (950, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Pedestrians
    for i in range(3):
        x = 100 + i * 50
        cv2.rectangle(image, (x, 450), (x + 15, 500), (255, 0, 255), -1)  # Pedestrians
    
    return image

def draw_enhanced_violation_annotation(image: np.ndarray, violation: dict) -> np.ndarray:
    """Draw enhanced violation annotation for Indian traffic scenarios"""
    violation_type = violation['type']
    
    # Indian traffic specific colors
    colors = {
        'red_light_jump': (0, 0, 255),      # Red
        'helmet_violation': (0, 165, 255),  # Orange
        'lane_violation': (255, 0, 0),      # Blue
        'overspeed': (0, 255, 255),         # Yellow
        'illegal_parking': (128, 0, 128),   # Purple
        'mobile_phone_use': (255, 0, 255),  # Magenta
        'triple_riding': (0, 255, 0)        # Green
    }
    
    color = colors.get(violation_type, (255, 255, 255))
    
    # Draw violation bounding box if available
    if 'violation_bbox' in violation:
        bbox = violation['violation_bbox']
        # Draw thick bounding box for violation
        cv2.rectangle(image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 4)
        
        # Draw violation label with background
        label = f"VIOLATION: {violation_type.replace('_', ' ').upper()}"
        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
        
        # Draw background rectangle for label
        cv2.rectangle(image, (bbox[0], bbox[1] - 35), 
                     (bbox[0] + label_size[0] + 10, bbox[1] - 5), color, -1)
        
        # Draw label text
        cv2.putText(image, label, (bbox[0] + 5, bbox[1] - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        # Draw confidence if available
        if 'confidence' in violation:
            conf_text = f"Confidence: {violation['confidence']:.2f}"
            cv2.putText(image, conf_text, (bbox[0], bbox[3] + 25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    
    return image

def start_api_server():
    """Start the API server in a separate thread"""
    print("🚀 Starting API server...")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

def main():
    """Main function to run the Indian traffic detection system"""
    print("🇮🇳 Indian Traffic Violation Detection System")
    print("=" * 60)
    
    # Run the detection test
    result = create_realistic_indian_traffic_test()
    
    print("\n🚀 Starting API server...")
    print("📱 Frontend available at: http://localhost:3000")
    print("🔗 API available at: http://localhost:8000")
    print("📊 API Documentation: http://localhost:8000/docs")
    
    # Start API server in background
    api_thread = threading.Thread(target=start_api_server, daemon=True)
    api_thread.start()
    
    print("\n✅ System is running!")
    print("💡 Upload images through the frontend to test real detection")
    print("🛑 Press Ctrl+C to stop the system")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")

if __name__ == "__main__":
    main()
