#!/usr/bin/env python3
"""
Test script for improved traffic violation detection
Demonstrates enhanced accuracy and bounding box marking
"""

import cv2
import numpy as np
import time
from detector import TrafficViolationDetector
from database import ViolationDatabase

def create_test_image_with_violations():
    """Create a test image with various violations for testing"""
    # Create a 800x600 test image
    image = np.zeros((600, 800, 3), dtype=np.uint8)
    
    # Add background (road)
    cv2.rectangle(image, (0, 400), (800, 600), (100, 100, 100), -1)  # Road
    cv2.rectangle(image, (0, 0), (800, 400), (135, 206, 235), -1)    # Sky
    
    # Add lane markings
    for i in range(0, 800, 100):
        cv2.line(image, (i, 500), (i + 50, 500), (255, 255, 255), 3)
    
    # Add a traffic light (red state)
    cv2.rectangle(image, (700, 50), (750, 150), (50, 50, 50), -1)  # Pole
    cv2.circle(image, (725, 80), 15, (0, 0, 255), -1)  # Red light
    
    # Add vehicles and people
    # Car crossing red light (violation)
    cv2.rectangle(image, (200, 450), (300, 520), (0, 0, 255), -1)  # Red car
    cv2.putText(image, "CAR", (220, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    # Motorcycle with person without helmet (violation)
    cv2.rectangle(image, (400, 460), (450, 500), (255, 255, 0), -1)  # Motorcycle
    cv2.rectangle(image, (420, 420), (440, 460), (255, 0, 0), -1)    # Person (no helmet)
    cv2.putText(image, "MOTORCYCLE", (400, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    cv2.putText(image, "PERSON", (420, 410), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    
    # Motorcycle with person with helmet (no violation)
    cv2.rectangle(image, (500, 460), (550, 500), (0, 255, 0), -1)   # Motorcycle
    cv2.rectangle(image, (520, 420), (540, 460), (0, 255, 255), -1)  # Person
    cv2.rectangle(image, (515, 415), (545, 425), (128, 128, 128), -1)  # Helmet
    cv2.putText(image, "MOTORCYCLE", (500, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    cv2.putText(image, "PERSON+HELMET", (515, 410), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    # Add some walking people (not violations)
    cv2.rectangle(image, (100, 420), (120, 480), (255, 0, 255), -1)  # Person walking
    cv2.rectangle(image, (600, 420), (620, 480), (255, 0, 255), -1)  # Person walking
    
    return image

def test_improved_detection():
    """Test the improved detection system"""
    print("🚦 Testing Improved Traffic Violation Detection System")
    print("=" * 60)
    
    # Initialize detector with improved settings
    detector = TrafficViolationDetector(confidence_threshold=0.3)  # Lower threshold for better detection
    
    # Create test image
    print("📸 Creating test image with violations...")
    test_image = create_test_image_with_violations()
    
    # Save test image
    cv2.imwrite("test_violations_image.jpg", test_image)
    print("✅ Test image saved as 'test_violations_image.jpg'")
    
    # Set up detection areas
    print("⚙️ Setting up detection areas...")
    detector.set_stop_line([(0, 500), (800, 500), (800, 520), (0, 520)])  # Stop line
    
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
        cv2.putText(annotated_image, "STOP LINE", (10, 490), 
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
    cv2.imwrite("test_violations_annotated.jpg", annotated_image)
    print("✅ Annotated image saved as 'test_violations_annotated.jpg'")
    
    # Save violations to database
    print("\n💾 Saving violations to database...")
    db = ViolationDatabase("test_violations.db")
    
    for violation in result['violations']:
        violation_id = db.add_violation(
            violation_type=violation['type'],
            location="Test Location",
            confidence=violation.get('confidence'),
            additional_data=violation
        )
        print(f"   - Saved violation ID: {violation_id}")
    
    # Get database stats
    stats = db.get_violation_stats()
    print(f"\n📈 Database Statistics:")
    print(f"   - Total violations: {stats['total_violations']}")
    print(f"   - Violations by type: {stats['violations_by_type']}")
    
    print("\n✅ Test completed successfully!")
    print("\n📁 Generated files:")
    print("   - test_violations_image.jpg (original test image)")
    print("   - test_violations_annotated.jpg (with detections and violations)")
    print("   - test_violations.db (violations database)")

def draw_enhanced_violation_annotation(image: np.ndarray, violation: dict) -> np.ndarray:
    """Draw enhanced violation annotation with bounding boxes"""
    violation_type = violation['type']
    
    # Define colors for different violation types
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

if __name__ == "__main__":
    test_improved_detection()
