"""
YOLOv8-based object detection and tracking module
Handles video processing and object detection for traffic violations
"""

import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Dict, Tuple, Optional
import torch
from collections import defaultdict, deque
import time

class TrafficViolationDetector:
    def __init__(self, model_path: str = "yolov8n.pt", confidence_threshold: float = 0.5):
        """
        Initialize the traffic violation detector
        
        Args:
            model_path: Path to YOLOv8 model weights
            confidence_threshold: Minimum confidence for detections
        """
        self.model = YOLO(model_path)
        self.confidence_threshold = confidence_threshold
        
        # Object tracking
        self.tracked_objects = {}
        self.tracking_history = defaultdict(lambda: deque(maxlen=30))  # Last 30 frames
        self.vehicle_centroids = {}
        self.frame_count = 0
        
        # Violation detection parameters
        self.stop_line_polygon = None
        self.speed_calibration_lines = []
        self.no_parking_zones = []
        self.lane_markings = []
        
        # Enhanced class mappings for Indian traffic
        self.class_names = self.model.names
        self.vehicle_classes = ['car', 'truck', 'bus', 'motorcycle', 'bicycle', 'auto-rickshaw', 'scooter']
        self.person_class = 'person'
        self.traffic_light_class = 'traffic light'
        
        # Indian traffic specific classes
        self.indian_vehicle_classes = ['auto-rickshaw', 'scooter', 'bicycle', 'motorcycle', 'car', 'bus', 'truck']
        self.helmet_classes = ['helmet', 'hat', 'cap', 'headgear']
        self.mobile_phone_class = 'cell phone'
        
        # Indian traffic specific parameters
        self.indian_traffic_rules = {
            'helmet_mandatory': True,
            'triple_riding_allowed': False,
            'mobile_phone_while_driving': False,
            'speed_limit_urban': 50,  # km/h
            'speed_limit_highway': 80,  # km/h
            'no_parking_near_schools': True
        }
        
    def set_stop_line(self, polygon_points: List[Tuple[int, int]]):
        """Set the stop line polygon for red light violation detection"""
        self.stop_line_polygon = np.array(polygon_points, np.int32)
    
    def set_speed_calibration_lines(self, line1: List[Tuple[int, int]], 
                                  line2: List[Tuple[int, int]], 
                                  real_distance: float):
        """Set calibration lines for speed measurement"""
        self.speed_calibration_lines = [
            {'points': line1, 'position': 0},
            {'points': line2, 'position': real_distance}
        ]
    
    def set_no_parking_zones(self, zones: List[List[Tuple[int, int]]]):
        """Set no-parking zones"""
        self.no_parking_zones = [np.array(zone, np.int32) for zone in zones]
    
    def set_lane_markings(self, markings: List[Dict]):
        """Set lane markings for lane violation detection"""
        self.lane_markings = markings
    
    def detect_objects(self, frame: np.ndarray) -> List[Dict]:
        """
        Detect objects in the frame using YOLOv8
        
        Args:
            frame: Input video frame
            
        Returns:
            List of detected objects with bounding boxes and confidence scores
        """
        results = self.model(frame, conf=self.confidence_threshold)
        detections = []
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    confidence = box.conf[0].cpu().numpy()
                    class_id = int(box.cls[0].cpu().numpy())
                    class_name = self.class_names[class_id]
                    
                    detections.append({
                        'bbox': [int(x1), int(y1), int(x2), int(y2)],
                        'confidence': float(confidence),
                        'class_id': class_id,
                        'class_name': class_name,
                        'center': [(int(x1) + int(x2)) // 2, (int(y1) + int(y2)) // 2]
                    })
        
        return detections
    
    def track_objects(self, detections: List[Dict]) -> Dict:
        """
        Track objects across frames using simple centroid tracking
        
        Args:
            detections: List of current frame detections
            
        Returns:
            Dictionary mapping object IDs to tracking data
        """
        current_centroids = {}
        tracked_detections = {}
        
        # Extract vehicle centroids
        for det in detections:
            if det['class_name'] in self.vehicle_classes:
                centroid = det['center']
                current_centroids[det['class_name']] = centroid
                tracked_detections[det['class_name']] = det
        
        # Update tracking history
        for vehicle_type, centroid in current_centroids.items():
            self.tracking_history[vehicle_type].append({
                'centroid': centroid,
                'timestamp': time.time(),
                'frame': self.frame_count
            })
        
        self.frame_count += 1
        return tracked_detections
    
    def detect_red_light_violation(self, detections: List[Dict], frame: np.ndarray) -> List[Dict]:
        """Detect red light violations with improved accuracy"""
        violations = []
        
        if self.stop_line_polygon is None:
            return violations
        
        # Find traffic lights
        traffic_lights = [d for d in detections if d['class_name'] == self.traffic_light_class]
        
        # Determine traffic light state with enhanced analysis
        light_state = self._analyze_traffic_light_state_improved(traffic_lights, frame)
        
        if light_state == 'red':
            # Check for vehicles crossing stop line
            vehicles = [d for d in detections if d['class_name'] in self.vehicle_classes]
            
            for vehicle in vehicles:
                if self._is_vehicle_crossing_stop_line_improved(vehicle):
                    # Calculate violation bounding box
                    violation_bbox = self._calculate_red_light_violation_bbox(vehicle, traffic_lights)
                    
                    violations.append({
                        'type': 'red_light_jump',
                        'vehicle': vehicle,
                        'traffic_light': traffic_lights[0] if traffic_lights else None,
                        'violation_bbox': violation_bbox,
                        'confidence': vehicle['confidence'],
                        'timestamp': time.time()
                    })
        
        return violations
    
    def detect_helmet_violation(self, detections: List[Dict]) -> List[Dict]:
        """Detect helmet violations for two-wheelers with improved accuracy"""
        violations = []
        
        # Find motorcycles and persons
        motorcycles = [d for d in detections if d['class_name'] == 'motorcycle']
        persons = [d for d in detections if d['class_name'] == self.person_class]
        
        for motorcycle in motorcycles:
            # Find persons near the motorcycle with tighter distance
            nearby_persons = self._find_nearby_objects(motorcycle, persons, max_distance=80)
            
            for person in nearby_persons:
                # Check if person is on the motorcycle with improved overlap detection
                if self._is_person_on_vehicle_improved(person, motorcycle):
                    # Enhanced helmet detection
                    has_helmet = self._check_for_helmet_improved(person, detections)
                    
                    if not has_helmet:
                        # Calculate violation bounding box
                        violation_bbox = self._calculate_violation_bbox(person, motorcycle)
                        
                        violations.append({
                            'type': 'helmet_violation',
                            'person': person,
                            'motorcycle': motorcycle,
                            'violation_bbox': violation_bbox,
                            'confidence': min(person['confidence'], motorcycle['confidence']),
                            'timestamp': time.time()
                        })
        
        return violations
    
    def detect_lane_violation(self, detections: List[Dict]) -> List[Dict]:
        """Detect lane violations"""
        violations = []
        
        vehicles = [d for d in detections if d['class_name'] in self.vehicle_classes]
        
        for vehicle in vehicles:
            vehicle_id = f"{vehicle['class_name']}_{vehicle['center'][0]}"
            
            # Update vehicle tracking
            if vehicle_id not in self.vehicle_centroids:
                self.vehicle_centroids[vehicle_id] = []
            
            self.vehicle_centroids[vehicle_id].append(vehicle['center'])
            
            # Check for lane violations using tracking history
            if len(self.vehicle_centroids[vehicle_id]) > 5:  # Need some history
                trajectory = self.vehicle_centroids[vehicle_id]
                
                if self._check_lane_violation_trajectory(trajectory):
                    violations.append({
                        'type': 'lane_violation',
                        'vehicle': vehicle,
                        'trajectory': trajectory,
                        'confidence': vehicle['confidence'],
                        'timestamp': time.time()
                    })
        
        return violations
    
    def detect_overspeed(self, detections: List[Dict]) -> List[Dict]:
        """Detect overspeed violations"""
        violations = []
        
        if len(self.speed_calibration_lines) != 2:
            return violations
        
        vehicles = [d for d in detections if d['class_name'] in self.vehicle_classes]
        
        for vehicle in vehicles:
            vehicle_id = f"{vehicle['class_name']}_{vehicle['center'][0]}"
            
            # Check if vehicle crossed calibration lines
            speed_data = self._calculate_vehicle_speed(vehicle_id, vehicle['center'])
            
            if speed_data and speed_data['speed'] > 50:  # 50 km/h speed limit (example)
                violations.append({
                    'type': 'overspeed',
                    'vehicle': vehicle,
                    'speed': speed_data['speed'],
                    'confidence': vehicle['confidence'],
                    'timestamp': time.time()
                })
        
        return violations
    
    def detect_illegal_activities(self, detections: List[Dict]) -> List[Dict]:
        """Detect illegal parking, mobile phone use, and triple riding"""
        violations = []
        
        # Illegal parking detection
        vehicles = [d for d in detections if d['class_name'] in self.vehicle_classes]
        for vehicle in vehicles:
            if self._is_in_no_parking_zone(vehicle['center']):
                # Check if vehicle is stationary (simplified)
                if self._is_vehicle_stationary(vehicle):
                    violations.append({
                        'type': 'illegal_parking',
                        'vehicle': vehicle,
                        'confidence': vehicle['confidence'],
                        'timestamp': time.time()
                    })
        
        # Mobile phone use detection (simplified)
        persons = [d for d in detections if d['class_name'] == self.person_class]
        for person in persons:
            if self._is_using_mobile_phone(person, detections):
                violations.append({
                    'type': 'mobile_phone_use',
                    'person': person,
                    'confidence': person['confidence'],
                    'timestamp': time.time()
                })
        
        # Triple riding detection
        motorcycles = [d for d in detections if d['class_name'] == 'motorcycle']
        for motorcycle in motorcycles:
            nearby_persons = self._find_nearby_objects(motorcycle, persons, max_distance=100)
            if len(nearby_persons) >= 3:
                violations.append({
                    'type': 'triple_riding',
                    'motorcycle': motorcycle,
                    'persons': nearby_persons,
                    'confidence': motorcycle['confidence'],
                    'timestamp': time.time()
                })
        
        return violations
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """
        Process a single frame and detect all violations
        
        Args:
            frame: Input video frame
            
        Returns:
            Dictionary containing all detected violations
        """
        # Detect objects
        detections = self.detect_objects(frame)
        
        # Track objects
        tracked_objects = self.track_objects(detections)
        
        # Detect violations
        all_violations = []
        all_violations.extend(self.detect_red_light_violation(detections, frame))
        all_violations.extend(self.detect_helmet_violation(detections))
        all_violations.extend(self.detect_lane_violation(detections))
        all_violations.extend(self.detect_overspeed(detections))
        all_violations.extend(self.detect_illegal_activities(detections))
        
        return {
            'detections': detections,
            'tracked_objects': tracked_objects,
            'violations': all_violations,
            'frame_count': self.frame_count
        }
    
    # Helper methods
    def _analyze_traffic_light_state(self, traffic_lights: List[Dict], frame: np.ndarray) -> str:
        """Analyze traffic light state (simplified implementation)"""
        # In a real implementation, this would analyze the color of the traffic light
        # For now, return a random state for demonstration
        return 'red' if len(traffic_lights) > 0 else 'green'
    
    def _analyze_traffic_light_state_improved(self, traffic_lights: List[Dict], frame: np.ndarray) -> str:
        """Enhanced traffic light state analysis"""
        if not traffic_lights:
            return 'green'
        
        # For demonstration, we'll use a more sophisticated approach
        # In real implementation, this would analyze the actual light color
        light = traffic_lights[0]
        bbox = light['bbox']
        
        # Extract the traffic light region from the frame
        x1, y1, x2, y2 = bbox
        light_region = frame[y1:y2, x1:x2]
        
        if light_region.size == 0:
            return 'green'
        
        # Analyze the dominant color in the traffic light region
        # This is a simplified color analysis - in reality, you'd use more sophisticated methods
        red_dominance = self._analyze_red_dominance(light_region)
        
        # Threshold for red light detection
        if red_dominance > 0.3:  # 30% red dominance
            return 'red'
        else:
            return 'green'
    
    def _analyze_red_dominance(self, light_region: np.ndarray) -> float:
        """Analyze the dominance of red color in the traffic light region"""
        if light_region.size == 0:
            return 0.0
        
        # Convert to HSV for better color analysis
        hsv = cv2.cvtColor(light_region, cv2.COLOR_BGR2HSV)
        
        # Define red color range in HSV
        lower_red1 = np.array([0, 50, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([170, 50, 50])
        upper_red2 = np.array([180, 255, 255])
        
        # Create masks for red color
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = mask1 + mask2
        
        # Calculate red pixel ratio
        total_pixels = light_region.shape[0] * light_region.shape[1]
        red_pixels = np.sum(red_mask > 0)
        
        return red_pixels / total_pixels if total_pixels > 0 else 0.0
    
    def _is_vehicle_crossing_stop_line_improved(self, vehicle: Dict) -> bool:
        """Improved vehicle stop line crossing detection"""
        if self.stop_line_polygon is None:
            return False
        
        vehicle_bbox = vehicle['bbox']
        vehicle_center = vehicle['center']
        
        # Check if vehicle center is crossing the stop line
        center_crossing = cv2.pointPolygonTest(self.stop_line_polygon, vehicle_center, False) >= 0
        
        # Also check if any part of the vehicle is crossing
        x1, y1, x2, y2 = vehicle_bbox
        vehicle_corners = [(x1, y1), (x2, y1), (x1, y2), (x2, y2)]
        
        corner_crossings = sum(1 for corner in vehicle_corners 
                             if cv2.pointPolygonTest(self.stop_line_polygon, corner, False) >= 0)
        
        # Vehicle is crossing if center or any corner is in the stop line area
        return center_crossing or corner_crossings > 0
    
    def _calculate_red_light_violation_bbox(self, vehicle: Dict, traffic_lights: List[Dict]) -> List[int]:
        """Calculate bounding box for red light violation"""
        vehicle_bbox = vehicle['bbox']
        
        if traffic_lights:
            light_bbox = traffic_lights[0]['bbox']
            # Combine vehicle and traffic light bounding boxes
            vx1, vy1, vx2, vy2 = vehicle_bbox
            lx1, ly1, lx2, ly2 = light_bbox
            
            combined_x1 = min(vx1, lx1)
            combined_y1 = min(vy1, ly1)
            combined_x2 = max(vx2, lx2)
            combined_y2 = max(vy2, ly2)
            
            return [combined_x1, combined_y1, combined_x2, combined_y2]
        else:
            # Just use vehicle bounding box if no traffic light detected
            return vehicle_bbox
    
    def _is_vehicle_crossing_stop_line(self, vehicle_center: Tuple[int, int]) -> bool:
        """Check if vehicle is crossing the stop line"""
        if self.stop_line_polygon is None:
            return False
        
        # Check if vehicle center is inside the stop line polygon
        return cv2.pointPolygonTest(self.stop_line_polygon, vehicle_center, False) >= 0
    
    def _find_nearby_objects(self, reference_obj: Dict, objects: List[Dict], 
                           max_distance: float) -> List[Dict]:
        """Find objects near a reference object"""
        nearby = []
        ref_center = reference_obj['center']
        
        for obj in objects:
            obj_center = obj['center']
            distance = np.sqrt((ref_center[0] - obj_center[0])**2 + 
                             (ref_center[1] - obj_center[1])**2)
            
            if distance <= max_distance:
                nearby.append(obj)
        
        return nearby
    
    def _is_person_on_vehicle(self, person: Dict, vehicle: Dict) -> bool:
        """Check if person is on the vehicle (simplified overlap check)"""
        person_bbox = person['bbox']
        vehicle_bbox = vehicle['bbox']
        
        # Simple overlap check
        return (person_bbox[0] < vehicle_bbox[2] and person_bbox[2] > vehicle_bbox[0] and
                person_bbox[1] < vehicle_bbox[3] and person_bbox[3] > vehicle_bbox[1])
    
    def _check_for_helmet(self, person: Dict, detections: List[Dict]) -> bool:
        """Check if person is wearing a helmet (simplified)"""
        # In a real implementation, this would detect helmet objects
        # For now, return False to simulate helmet violations
        return False
    
    def _check_for_helmet_improved(self, person: Dict, detections: List[Dict]) -> bool:
        """Enhanced helmet detection with better accuracy"""
        # Look for helmet objects near the person's head region
        person_bbox = person['bbox']
        head_region = self._get_head_region(person_bbox)
        
        # Check for helmet objects in the head region
        helmet_objects = [d for d in detections if d['class_name'] == 'helmet']
        
        for helmet in helmet_objects:
            if self._is_helmet_in_head_region(helmet, head_region):
                return True
        
        # Additional check: look for helmet-like objects (hats, caps, etc.)
        hat_objects = [d for d in detections if d['class_name'] in ['hat', 'cap', 'helmet']]
        for hat in hat_objects:
            if self._is_helmet_in_head_region(hat, head_region):
                return True
        
        return False
    
    def _get_head_region(self, person_bbox: List[int]) -> List[int]:
        """Get the head region from person bounding box"""
        x1, y1, x2, y2 = person_bbox
        height = y2 - y1
        head_height = int(height * 0.2)  # Top 20% of person is head region
        
        return [x1, y1, x2, y1 + head_height]
    
    def _is_helmet_in_head_region(self, helmet: Dict, head_region: List[int]) -> bool:
        """Check if helmet is in the head region"""
        helmet_bbox = helmet['bbox']
        hx1, hy1, hx2, hy2 = helmet_bbox
        rx1, ry1, rx2, ry2 = head_region
        
        # Calculate intersection
        intersection_x1 = max(hx1, rx1)
        intersection_y1 = max(hy1, ry1)
        intersection_x2 = min(hx2, rx2)
        intersection_y2 = min(hy2, ry2)
        
        if intersection_x1 < intersection_x2 and intersection_y1 < intersection_y2:
            intersection_area = (intersection_x2 - intersection_x1) * (intersection_y2 - intersection_y1)
            helmet_area = (hx2 - hx1) * (hy2 - hy1)
            overlap_ratio = intersection_area / helmet_area if helmet_area > 0 else 0
            return overlap_ratio > 0.3  # 30% overlap threshold
        
        return False
    
    def _is_person_on_vehicle_improved(self, person: Dict, vehicle: Dict) -> bool:
        """Improved person-vehicle association with better overlap detection"""
        person_bbox = person['bbox']
        vehicle_bbox = vehicle['bbox']
        
        # Calculate intersection over union (IoU)
        iou = self._calculate_iou(person_bbox, vehicle_bbox)
        
        # Also check if person is within vehicle's vertical range
        px1, py1, px2, py2 = person_bbox
        vx1, vy1, vx2, vy2 = vehicle_bbox
        
        # Check if person's center is within vehicle's horizontal bounds
        person_center_x = (px1 + px2) / 2
        vehicle_center_x = (vx1 + vx2) / 2
        
        # Check if person is above vehicle (typical for motorcycle riders)
        person_bottom = py2
        vehicle_top = vy1
        
        # Person should be above vehicle and horizontally aligned
        horizontal_alignment = abs(person_center_x - vehicle_center_x) < (vx2 - vx1) * 0.8
        vertical_position = person_bottom < vehicle_top + (vy2 - vy1) * 0.3
        
        return (iou > 0.1 or horizontal_alignment) and vertical_position
    
    def _calculate_iou(self, bbox1: List[int], bbox2: List[int]) -> float:
        """Calculate Intersection over Union (IoU) of two bounding boxes"""
        x1_1, y1_1, x2_1, y2_1 = bbox1
        x1_2, y1_2, x2_2, y2_2 = bbox2
        
        # Calculate intersection
        intersection_x1 = max(x1_1, x1_2)
        intersection_y1 = max(y1_1, y1_2)
        intersection_x2 = min(x2_1, x2_2)
        intersection_y2 = min(y2_1, y2_2)
        
        if intersection_x1 < intersection_x2 and intersection_y1 < intersection_y2:
            intersection_area = (intersection_x2 - intersection_x1) * (intersection_y2 - intersection_y1)
        else:
            intersection_area = 0
        
        # Calculate union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union_area = area1 + area2 - intersection_area
        
        return intersection_area / union_area if union_area > 0 else 0
    
    def _calculate_violation_bbox(self, person: Dict, vehicle: Dict) -> List[int]:
        """Calculate bounding box that encompasses the violation"""
        person_bbox = person['bbox']
        vehicle_bbox = vehicle['bbox']
        
        # Combine both bounding boxes
        px1, py1, px2, py2 = person_bbox
        vx1, vy1, vx2, vy2 = vehicle_bbox
        
        combined_x1 = min(px1, vx1)
        combined_y1 = min(py1, vy1)
        combined_x2 = max(px2, vx2)
        combined_y2 = max(py2, vy2)
        
        return [combined_x1, combined_y1, combined_x2, combined_y2]
    
    def _check_lane_violation_trajectory(self, trajectory: List[Tuple[int, int]]) -> bool:
        """Check if vehicle trajectory violates lane markings"""
        # Simplified implementation - check if trajectory crosses any prohibited lines
        if len(trajectory) < 2:
            return False
        
        # Check if trajectory crosses any lane markings
        for i in range(len(trajectory) - 1):
            point1 = trajectory[i]
            point2 = trajectory[i + 1]
            
            # Simple line crossing check (would need more sophisticated algorithm in real implementation)
            if self._line_crosses_prohibited_area(point1, point2):
                return True
        
        return False
    
    def _line_crosses_prohibited_area(self, point1: Tuple[int, int], 
                                    point2: Tuple[int, int]) -> bool:
        """Check if line between two points crosses prohibited area"""
        # Simplified implementation
        return False
    
    def _calculate_vehicle_speed(self, vehicle_id: str, current_center: Tuple[int, int]) -> Optional[Dict]:
        """Calculate vehicle speed using calibration lines"""
        if vehicle_id not in self.vehicle_centroids:
            self.vehicle_centroids[vehicle_id] = []
        
        self.vehicle_centroids[vehicle_id].append(current_center)
        
        # Check if vehicle crossed both calibration lines
        # This is a simplified implementation
        return None
    
    def _is_in_no_parking_zone(self, center: Tuple[int, int]) -> bool:
        """Check if point is in no-parking zone"""
        for zone in self.no_parking_zones:
            if cv2.pointPolygonTest(zone, center, False) >= 0:
                return True
        return False
    
    def _is_vehicle_stationary(self, vehicle: Dict) -> bool:
        """Check if vehicle is stationary (simplified)"""
        # In real implementation, would check tracking history
        return True
    
    def _is_using_mobile_phone(self, person: Dict, detections: List[Dict]) -> bool:
        """Check if person is using mobile phone (simplified)"""
        # In real implementation, would detect mobile phone objects
        return False
    
    # Indian Traffic Specific Methods
    
    def _is_mobile_phone_near_person(self, phone: Dict, person: Dict) -> bool:
        """Check if mobile phone is near a person"""
        phone_bbox = phone['bbox']
        person_bbox = person['bbox']
        
        # Calculate distance between phone and person
        phone_center = ((phone_bbox[0] + phone_bbox[2]) / 2, (phone_bbox[1] + phone_bbox[3]) / 2)
        person_center = ((person_bbox[0] + person_bbox[2]) / 2, (person_bbox[1] + person_bbox[3]) / 2)
        
        distance = np.sqrt((phone_center[0] - person_center[0])**2 + (phone_center[1] - person_center[1])**2)
        return distance < 50  # Within 50 pixels
    
    def _calculate_mobile_phone_violation_bbox(self, person: Dict, vehicle: Dict, phone: Dict) -> List[int]:
        """Calculate bounding box for mobile phone violation"""
        person_bbox = person['bbox']
        vehicle_bbox = vehicle['bbox']
        phone_bbox = phone['bbox']
        
        # Combine all bounding boxes
        px1, py1, px2, py2 = person_bbox
        vx1, vy1, vx2, vy2 = vehicle_bbox
        phx1, phy1, phx2, phy2 = phone_bbox
        
        combined_x1 = min(px1, vx1, phx1)
        combined_y1 = min(py1, vy1, phy1)
        combined_x2 = max(px2, vx2, phx2)
        combined_y2 = max(py2, vy2, phy2)
        
        return [combined_x1, combined_y1, combined_x2, combined_y2]
    
    def _calculate_triple_riding_bbox(self, motorcycle: Dict, persons: List[Dict]) -> List[int]:
        """Calculate bounding box for triple riding violation"""
        motorcycle_bbox = motorcycle['bbox']
        
        # Get all person bounding boxes
        person_bboxes = [person['bbox'] for person in persons]
        
        # Find the combined bounding box
        all_x1 = [motorcycle_bbox[0]] + [bbox[0] for bbox in person_bboxes]
        all_y1 = [motorcycle_bbox[1]] + [bbox[1] for bbox in person_bboxes]
        all_x2 = [motorcycle_bbox[2]] + [bbox[2] for bbox in person_bboxes]
        all_y2 = [motorcycle_bbox[3]] + [bbox[3] for bbox in person_bboxes]
        
        combined_x1 = min(all_x1)
        combined_y1 = min(all_y1)
        combined_x2 = max(all_x2)
        combined_y2 = max(all_y2)
        
        return [combined_x1, combined_y1, combined_x2, combined_y2]
    
    def _calculate_auto_rickshaw_violation_bbox(self, auto_rickshaw: Dict, persons: List[Dict]) -> List[int]:
        """Calculate bounding box for auto-rickshaw violation"""
        auto_bbox = auto_rickshaw['bbox']
        
        # Get all person bounding boxes
        person_bboxes = [person['bbox'] for person in persons]
        
        # Find the combined bounding box
        all_x1 = [auto_bbox[0]] + [bbox[0] for bbox in person_bboxes]
        all_y1 = [auto_bbox[1]] + [bbox[1] for bbox in person_bboxes]
        all_x2 = [auto_bbox[2]] + [bbox[2] for bbox in person_bboxes]
        all_y2 = [auto_bbox[3]] + [bbox[3] for bbox in person_bboxes]
        
        combined_x1 = min(all_x1)
        combined_y1 = min(all_y1)
        combined_x2 = max(all_x2)
        combined_y2 = max(all_y2)
        
        return [combined_x1, combined_y1, combined_x2, combined_y2]
