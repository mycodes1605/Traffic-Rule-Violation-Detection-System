"""
Main application entry point for Traffic Violation Detection System
Handles video stream processing and real-time violation detection
"""

import cv2
import argparse
import time
import os
from typing import Optional
import numpy as np

from detector import TrafficViolationDetector
from database import ViolationDatabase

class TrafficViolationSystem:
    def __init__(self, model_path: str = "yolov8n.pt", confidence_threshold: float = 0.5):
        """
        Initialize the traffic violation detection system
        
        Args:
            model_path: Path to YOLOv8 model weights
            confidence_threshold: Minimum confidence for detections
        """
        self.detector = TrafficViolationDetector(model_path, confidence_threshold)
        self.db = ViolationDatabase()
        self.running = False
        
        # Create necessary directories
        os.makedirs("violation_images", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
    
    def setup_detection_areas(self, frame_height: int, frame_width: int):
        """Setup detection areas based on frame dimensions"""
        # Set stop line (example: horizontal line across middle of frame)
        stop_line_points = [
            (0, frame_height // 2),
            (frame_width, frame_height // 2),
            (frame_width, frame_height // 2 + 20),
            (0, frame_height // 2 + 20)
        ]
        self.detector.set_stop_line(stop_line_points)
        
        # Set speed calibration lines (example: two vertical lines)
        line1 = [(frame_width // 3, frame_height - 100), (frame_width // 3, frame_height)]
        line2 = [(2 * frame_width // 3, frame_height - 100), (2 * frame_width // 3, frame_height)]
        real_distance = 10.0  # 10 meters
        self.detector.set_speed_calibration_lines(line1, line2, real_distance)
        
        # Set no-parking zones (example: rectangular zones)
        no_parking_zones = [
            [(50, 50), (200, 50), (200, 150), (50, 150)],
            [(frame_width - 200, 50), (frame_width - 50, 50), 
             (frame_width - 50, 150), (frame_width - 200, 150)]
        ]
        self.detector.set_no_parking_zones(no_parking_zones)
        
        # Set lane markings (example: center line)
        lane_markings = [
            {
                'type': 'center_line',
                'points': [(frame_width // 2, 0), (frame_width // 2, frame_height)],
                'prohibited': True
            }
        ]
        self.detector.set_lane_markings(lane_markings)
    
    def process_video_file(self, video_path: str, output_path: Optional[str] = None, 
                          display: bool = True) -> None:
        """
        Process a video file for violations
        
        Args:
            video_path: Path to input video file
            output_path: Path to save output video (optional)
            display: Whether to display video during processing
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            print(f"Error: Could not open video file {video_path}")
            return
        
        # Get video properties
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Setup detection areas
        self.setup_detection_areas(height, width)
        
        # Setup video writer if output path is provided
        out = None
        if output_path:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        frame_count = 0
        total_violations = 0
        
        print(f"Processing video: {video_path}")
        print(f"Resolution: {width}x{height}, FPS: {fps}")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process frame
            result = self.detector.process_frame(frame)
            
            # Draw detection areas
            annotated_frame = self.draw_detection_areas(frame.copy())
            
            # Draw detections
            annotated_frame = self.draw_detections(annotated_frame, result['detections'])
            
            # Draw violations
            annotated_frame = self.draw_violations(annotated_frame, result['violations'])
            
            # Save violations to database
            for violation in result['violations']:
                # Save violation image
                image_filename = f"violation_{int(time.time())}_{frame_count}_{total_violations}.jpg"
                image_path = os.path.join("violation_images", image_filename)
                
                # Draw violation annotations
                violation_image = self.draw_violation_annotations(frame.copy(), violation)
                cv2.imwrite(image_path, violation_image)
                
                # Save to database
                violation_id = self.db.add_violation(
                    violation_type=violation['type'],
                    image_path=image_path,
                    confidence=violation.get('confidence'),
                    additional_data={
                        **violation,
                        'frame_number': frame_count,
                        'video_file': video_path
                    }
                )
                
                total_violations += 1
                print(f"Violation detected: {violation['type']} (ID: {violation_id})")
            
            # Write frame to output video
            if out:
                out.write(annotated_frame)
            
            # Display frame
            if display:
                cv2.imshow('Traffic Violation Detection', annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            frame_count += 1
            
            # Print progress every 100 frames
            if frame_count % 100 == 0:
                print(f"Processed {frame_count} frames, {total_violations} violations detected")
        
        # Cleanup
        cap.release()
        if out:
            out.release()
        cv2.destroyAllWindows()
        
        print(f"Processing complete. Total violations detected: {total_violations}")
    
    def process_webcam(self, camera_index: int = 0, display: bool = True) -> None:
        """
        Process live webcam feed for violations
        
        Args:
            camera_index: Camera index (default: 0)
            display: Whether to display video during processing
        """
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            print(f"Error: Could not open camera {camera_index}")
            return
        
        # Get camera properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Setup detection areas
        self.setup_detection_areas(height, width)
        
        self.running = True
        frame_count = 0
        total_violations = 0
        
        print(f"Starting webcam processing (Camera {camera_index})")
        print(f"Resolution: {width}x{height}")
        print("Press 'q' to quit")
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read from camera")
                break
            
            # Process frame
            result = self.detector.process_frame(frame)
            
            # Draw detection areas
            annotated_frame = self.draw_detection_areas(frame.copy())
            
            # Draw detections
            annotated_frame = self.draw_detections(annotated_frame, result['detections'])
            
            # Draw violations
            annotated_frame = self.draw_violations(annotated_frame, result['violations'])
            
            # Save violations to database
            for violation in result['violations']:
                # Save violation image
                image_filename = f"violation_{int(time.time())}_{frame_count}_{total_violations}.jpg"
                image_path = os.path.join("violation_images", image_filename)
                
                # Draw violation annotations
                violation_image = self.draw_violation_annotations(frame.copy(), violation)
                cv2.imwrite(image_path, violation_image)
                
                # Save to database
                violation_id = self.db.add_violation(
                    violation_type=violation['type'],
                    image_path=image_path,
                    confidence=violation.get('confidence'),
                    additional_data={
                        **violation,
                        'frame_number': frame_count,
                        'source': 'webcam'
                    }
                )
                
                total_violations += 1
                print(f"Violation detected: {violation['type']} (ID: {violation_id})")
            
            # Display frame
            if display:
                cv2.imshow('Traffic Violation Detection', annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    self.running = False
                    break
            
            frame_count += 1
        
        # Cleanup
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"Webcam processing stopped. Total violations detected: {total_violations}")
    
    def draw_detection_areas(self, frame: np.ndarray) -> np.ndarray:
        """Draw detection areas on frame"""
        # Draw stop line
        if self.detector.stop_line_polygon is not None:
            cv2.polylines(frame, [self.detector.stop_line_polygon], True, (0, 0, 255), 2)
            cv2.putText(frame, "Stop Line", 
                       (self.detector.stop_line_polygon[0][0], self.detector.stop_line_polygon[0][1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Draw speed calibration lines
        for i, line in enumerate(self.detector.speed_calibration_lines):
            points = line['points']
            cv2.line(frame, tuple(points[0]), tuple(points[1]), (0, 255, 0), 2)
            cv2.putText(frame, f"Speed Line {i+1}", 
                       (points[0][0], points[0][1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw no-parking zones
        for i, zone in enumerate(self.detector.no_parking_zones):
            cv2.polylines(frame, [zone], True, (0, 0, 255), 2)
            cv2.putText(frame, f"No Parking {i+1}", 
                       (zone[0][0], zone[0][1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        return frame
    
    def draw_detections(self, frame: np.ndarray, detections: list) -> np.ndarray:
        """Draw object detections on frame"""
        for detection in detections:
            bbox = detection['bbox']
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            # Draw bounding box
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (255, 0, 0), 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            cv2.putText(frame, label, (bbox[0], bbox[1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        return frame
    
    def draw_violations(self, frame: np.ndarray, violations: list) -> np.ndarray:
        """Draw violations on frame"""
        for violation in violations:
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
            
            # Draw violation indicator
            cv2.putText(frame, f"VIOLATION: {violation_type}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        return frame
    
    def draw_violation_annotations(self, frame: np.ndarray, violation: dict) -> np.ndarray:
        """Draw enhanced violation annotations with bounding boxes"""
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
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 4)
            
            # Draw violation label with background
            label = f"VIOLATION: {violation_type.replace('_', ' ').upper()}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            
            # Draw background rectangle for label
            cv2.rectangle(frame, (bbox[0], bbox[1] - 35), 
                         (bbox[0] + label_size[0] + 10, bbox[1] - 5), color, -1)
            
            # Draw label text
            cv2.putText(frame, label, (bbox[0] + 5, bbox[1] - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            # Draw confidence if available
            if 'confidence' in violation:
                conf_text = f"Confidence: {violation['confidence']:.2f}"
                cv2.putText(frame, conf_text, (bbox[0], bbox[3] + 25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Draw individual object bounding boxes
        if 'vehicle' in violation:
            bbox = violation['vehicle']['bbox']
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
            cv2.putText(frame, "Vehicle", (bbox[0], bbox[1] - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        if 'person' in violation:
            bbox = violation['person']['bbox']
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (255, 0, 0), 2)
            cv2.putText(frame, "Person", (bbox[0], bbox[1] - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        
        if 'motorcycle' in violation:
            bbox = violation['motorcycle']['bbox']
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 255), 2)
            cv2.putText(frame, "Motorcycle", (bbox[0], bbox[1] - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        if 'traffic_light' in violation and violation['traffic_light']:
            bbox = violation['traffic_light']['bbox']
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 0, 255), 2)
            cv2.putText(frame, "Traffic Light", (bbox[0], bbox[1] - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Add timestamp
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, timestamp, (10, frame.shape[0] - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame

def main():
    """Main function to run the traffic violation detection system"""
    parser = argparse.ArgumentParser(description='Traffic Violation Detection System')
    parser.add_argument('--mode', choices=['video', 'webcam', 'api'], default='webcam',
                       help='Mode of operation')
    parser.add_argument('--input', type=str, help='Input video file path')
    parser.add_argument('--output', type=str, help='Output video file path')
    parser.add_argument('--model', type=str, default='yolov8n.pt',
                       help='Path to YOLOv8 model weights')
    parser.add_argument('--confidence', type=float, default=0.5,
                       help='Confidence threshold for detections')
    parser.add_argument('--camera', type=int, default=0,
                       help='Camera index for webcam mode')
    parser.add_argument('--no-display', action='store_true',
                       help='Disable video display')
    
    args = parser.parse_args()
    
    # Initialize system
    system = TrafficViolationSystem(args.model, args.confidence)
    
    if args.mode == 'video':
        if not args.input:
            print("Error: Input video file required for video mode")
            return
        
        system.process_video_file(args.input, args.output, not args.no_display)
    
    elif args.mode == 'webcam':
        system.process_webcam(args.camera, not args.no_display)
    
    elif args.mode == 'api':
        print("Starting API server...")
        print("Run 'python api.py' to start the FastAPI server")
        print("API will be available at http://localhost:8000")

if __name__ == "__main__":
    main()
