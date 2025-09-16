#!/usr/bin/env python3
"""
Indian Traffic Sample Data Generator
Creates realistic Indian traffic scenarios for testing
"""

import cv2
import numpy as np
import os
import time
from detector import TrafficViolationDetector
from database import ViolationDatabase

def create_indian_traffic_scenarios():
    """Create realistic Indian traffic scenarios with common violations"""
    
    # Create samples directory
    os.makedirs("indian_traffic_samples", exist_ok=True)
    
    scenarios = []
    
    # Scenario 1: Busy Indian intersection with helmet violations
    print("🚦 Creating Indian intersection scenario...")
    scenario1 = create_indian_intersection_scenario()
    cv2.imwrite("indian_traffic_samples/indian_intersection.jpg", scenario1)
    scenarios.append({
        "file": "indian_traffic_samples/indian_intersection.jpg",
        "description": "Busy Indian intersection with helmet violations",
        "expected_violations": ["helmet_violation", "red_light_jump"]
    })
    
    # Scenario 2: Indian highway with overspeed and lane violations
    print("🛣️ Creating Indian highway scenario...")
    scenario2 = create_indian_highway_scenario()
    cv2.imwrite("indian_traffic_samples/indian_highway.jpg", scenario2)
    scenarios.append({
        "file": "indian_traffic_samples/indian_highway.jpg",
        "description": "Indian highway with overspeed and lane violations",
        "expected_violations": ["overspeed", "lane_violation"]
    })
    
    # Scenario 3: Indian city street with triple riding
    print("🏙️ Creating Indian city street scenario...")
    scenario3 = create_indian_city_street_scenario()
    cv2.imwrite("indian_traffic_samples/indian_city_street.jpg", scenario3)
    scenarios.append({
        "file": "indian_traffic_samples/indian_city_street.jpg",
        "description": "Indian city street with triple riding and mobile phone use",
        "expected_violations": ["triple_riding", "mobile_phone_use"]
    })
    
    # Scenario 4: Indian school zone with illegal parking
    print("🏫 Creating Indian school zone scenario...")
    scenario4 = create_indian_school_zone_scenario()
    cv2.imwrite("indian_traffic_samples/indian_school_zone.jpg", scenario4)
    scenarios.append({
        "file": "indian_traffic_samples/indian_school_zone.jpg",
        "description": "Indian school zone with illegal parking",
        "expected_violations": ["illegal_parking"]
    })
    
    return scenarios

def create_indian_intersection_scenario():
    """Create a busy Indian intersection with typical violations"""
    # Create 1280x720 image (HD resolution for better detail)
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    # Background - Indian street scene
    cv2.rectangle(image, (0, 400), (1280, 720), (80, 80, 80), -1)  # Road
    cv2.rectangle(image, (0, 0), (1280, 400), (135, 206, 235), -1)  # Sky
    
    # Add Indian street elements
    # Sidewalks
    cv2.rectangle(image, (0, 350), (1280, 400), (200, 200, 200), -1)  # Sidewalk
    cv2.rectangle(image, (0, 0), (1280, 50), (200, 200, 200), -1)     # Top sidewalk
    
    # Lane markings (Indian style - often faded or missing)
    for i in range(0, 1280, 120):
        cv2.line(image, (i, 500), (i + 60, 500), (255, 255, 255), 2)
        cv2.line(image, (i, 600), (i + 60, 600), (255, 255, 255), 2)
    
    # Traffic light (Indian style - often at corner)
    cv2.rectangle(image, (1150, 50), (1200, 200), (50, 50, 50), -1)  # Pole
    cv2.circle(image, (1175, 80), 20, (0, 0, 255), -1)  # Red light
    cv2.circle(image, (1175, 120), 20, (0, 255, 0), -1)  # Green light
    cv2.circle(image, (1175, 160), 20, (255, 255, 0), -1)  # Yellow light
    
    # Indian vehicles and people
    # Auto-rickshaw (three-wheeler) - very common in India
    cv2.rectangle(image, (200, 450), (280, 520), (255, 165, 0), -1)  # Auto-rickshaw
    cv2.rectangle(image, (220, 420), (240, 450), (255, 0, 0), -1)    # Driver (no helmet)
    cv2.putText(image, "AUTO", (210, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Motorcycle with 3 people (triple riding)
    cv2.rectangle(image, (400, 460), (450, 500), (0, 255, 0), -1)    # Motorcycle
    cv2.rectangle(image, (410, 420), (430, 460), (255, 0, 0), -1)    # Driver
    cv2.rectangle(image, (420, 420), (440, 460), (255, 0, 0), -1)    # Passenger 1
    cv2.rectangle(image, (430, 420), (450, 460), (255, 0, 0), -1)    # Passenger 2
    cv2.putText(image, "BIKE", (400, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    # Car crossing red light
    cv2.rectangle(image, (600, 450), (750, 520), (0, 0, 255), -1)    # Red car
    cv2.putText(image, "CAR", (650, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    # Bus (Indian style)
    cv2.rectangle(image, (800, 420), (950, 550), (255, 255, 0), -1)  # Bus
    cv2.putText(image, "BUS", (850, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Pedestrians crossing (common in India)
    for i in range(3):
        x = 100 + i * 50
        cv2.rectangle(image, (x, 500), (x + 15, 550), (255, 0, 255), -1)  # Pedestrians
    
    # Street vendors (common in Indian streets)
    cv2.rectangle(image, (50, 300), (100, 350), (139, 69, 19), -1)  # Street vendor stall
    
    return image

def create_indian_highway_scenario():
    """Create Indian highway scenario with overspeed violations"""
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    # Highway background
    cv2.rectangle(image, (0, 200), (1280, 720), (100, 100, 100), -1)  # Road
    cv2.rectangle(image, (0, 0), (1280, 200), (135, 206, 235), -1)    # Sky
    
    # Highway lanes
    for i in range(0, 1280, 200):
        cv2.line(image, (i, 400), (i + 100, 400), (255, 255, 255), 3)
        cv2.line(image, (i, 500), (i + 100, 500), (255, 255, 255), 3)
        cv2.line(image, (i, 600), (i + 100, 600), (255, 255, 255), 3)
    
    # Speed limit sign (Indian style)
    cv2.rectangle(image, (50, 50), (150, 100), (255, 255, 255), -1)
    cv2.putText(image, "60", (80, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(image, "km/h", (60, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    # Fast car (overspeed)
    cv2.rectangle(image, (300, 450), (450, 520), (255, 0, 0), -1)    # Fast red car
    cv2.putText(image, "SPEEDING", (320, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    # Truck changing lanes
    cv2.rectangle(image, (600, 400), (800, 500), (0, 255, 255), -1)  # Truck
    cv2.putText(image, "TRUCK", (650, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Motorcycle without helmet
    cv2.rectangle(image, (900, 460), (950, 500), (0, 255, 0), -1)    # Motorcycle
    cv2.rectangle(image, (910, 420), (930, 460), (255, 0, 0), -1)    # Rider (no helmet)
    
    return image

def create_indian_city_street_scenario():
    """Create Indian city street with triple riding and mobile phone use"""
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    # City street background
    cv2.rectangle(image, (0, 400), (1280, 720), (80, 80, 80), -1)  # Road
    cv2.rectangle(image, (0, 0), (1280, 400), (135, 206, 235), -1)  # Sky
    
    # Buildings (Indian style)
    cv2.rectangle(image, (0, 0), (200, 400), (139, 69, 19), -1)    # Building 1
    cv2.rectangle(image, (200, 0), (400, 400), (160, 82, 45), -1)  # Building 2
    cv2.rectangle(image, (1000, 0), (1280, 400), (139, 69, 19), -1) # Building 3
    
    # Street elements
    cv2.rectangle(image, (0, 350), (1280, 400), (200, 200, 200), -1)  # Sidewalk
    
    # Triple riding on motorcycle
    cv2.rectangle(image, (300, 460), (350, 500), (0, 255, 0), -1)    # Motorcycle
    cv2.rectangle(image, (310, 420), (330, 460), (255, 0, 0), -1)    # Driver
    cv2.rectangle(image, (320, 420), (340, 460), (255, 0, 0), -1)    # Passenger 1
    cv2.rectangle(image, (330, 420), (350, 460), (255, 0, 0), -1)    # Passenger 2
    cv2.putText(image, "TRIPLE RIDING", (300, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    # Person using mobile phone while driving
    cv2.rectangle(image, (500, 460), (550, 500), (0, 255, 0), -1)    # Motorcycle
    cv2.rectangle(image, (510, 420), (530, 460), (255, 0, 0), -1)    # Driver
    cv2.rectangle(image, (520, 410), (540, 420), (0, 0, 0), -1)      # Mobile phone
    cv2.putText(image, "MOBILE USE", (500, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    # Auto-rickshaw with passengers
    cv2.rectangle(image, (700, 450), (780, 520), (255, 165, 0), -1)  # Auto-rickshaw
    cv2.rectangle(image, (720, 420), (740, 450), (255, 0, 0), -1)    # Driver
    cv2.rectangle(image, (730, 420), (750, 450), (255, 0, 0), -1)    # Passenger
    cv2.putText(image, "AUTO", (710, 480), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    return image

def create_indian_school_zone_scenario():
    """Create Indian school zone with illegal parking"""
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    
    # School zone background
    cv2.rectangle(image, (0, 400), (1280, 720), (80, 80, 80), -1)  # Road
    cv2.rectangle(image, (0, 0), (1280, 400), (135, 206, 235), -1)  # Sky
    
    # School building
    cv2.rectangle(image, (100, 0), (400, 400), (255, 255, 0), -1)  # School building
    cv2.putText(image, "SCHOOL", (150, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(image, "NO PARKING", (150, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)
    
    # No parking zone (marked)
    cv2.rectangle(image, (0, 450), (500, 500), (255, 0, 0), 3)  # No parking zone border
    
    # Illegally parked vehicles
    cv2.rectangle(image, (50, 460), (150, 520), (0, 0, 255), -1)    # Car 1
    cv2.rectangle(image, (200, 460), (300, 520), (0, 255, 0), -1)   # Car 2
    cv2.rectangle(image, (350, 460), (450, 520), (255, 0, 0), -1)   # Car 3
    
    cv2.putText(image, "ILLEGAL PARKING", (50, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    
    # School children
    for i in range(5):
        x = 600 + i * 30
        cv2.rectangle(image, (x, 500), (x + 15, 550), (255, 0, 255), -1)  # Children
    
    return image

def test_indian_traffic_detection():
    """Test the enhanced detection system with Indian traffic scenarios"""
    print("🇮🇳 Testing Indian Traffic Violation Detection System")
    print("=" * 60)
    
    # Create sample scenarios
    scenarios = create_indian_traffic_scenarios()
    
    # Initialize enhanced detector
    detector = TrafficViolationDetector(confidence_threshold=0.25)  # Lower threshold for better detection
    
    # Set up Indian traffic specific detection zones
    detector.set_stop_line([(0, 500), (1280, 500), (1280, 520), (0, 520)])
    
    # Process each scenario
    total_violations = 0
    results = []
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n📸 Processing Scenario {i}: {scenario['description']}")
        
        # Load and process image
        image = cv2.imread(scenario['file'])
        if image is None:
            print(f"❌ Could not load {scenario['file']}")
            continue
        
        # Process frame
        result = detector.process_frame(image)
        
        print(f"   - Objects detected: {len(result['detections'])}")
        print(f"   - Violations found: {len(result['violations'])}")
        
        # Display violations
        if result['violations']:
            for j, violation in enumerate(result['violations'], 1):
                print(f"     {j}. {violation['type'].replace('_', ' ').upper()}")
                if 'confidence' in violation:
                    print(f"        Confidence: {violation['confidence']:.2f}")
        else:
            print("     No violations detected")
        
        # Create annotated image
        annotated_image = image.copy()
        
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
            annotated_image = draw_indian_violation_annotation(annotated_image, violation)
        
        # Save annotated image
        annotated_file = scenario['file'].replace('.jpg', '_annotated.jpg')
        cv2.imwrite(annotated_file, annotated_image)
        print(f"   ✅ Annotated image saved: {annotated_file}")
        
        total_violations += len(result['violations'])
        results.append({
            'scenario': scenario['description'],
            'violations': len(result['violations']),
            'expected': len(scenario['expected_violations']),
            'file': annotated_file
        })
    
    # Summary
    print(f"\n📊 Detection Summary:")
    print(f"   - Total scenarios processed: {len(scenarios)}")
    print(f"   - Total violations detected: {total_violations}")
    
    for result in results:
        print(f"   - {result['scenario']}: {result['violations']} violations detected")
    
    print(f"\n✅ Indian traffic detection test completed!")
    print(f"📁 Check the 'indian_traffic_samples' directory for results")
    
    return results

def draw_indian_violation_annotation(image: np.ndarray, violation: dict) -> np.ndarray:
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

if __name__ == "__main__":
    test_indian_traffic_detection()
