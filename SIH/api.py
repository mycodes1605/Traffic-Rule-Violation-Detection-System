"""
FastAPI REST API for Traffic Violation Detection System
Provides endpoints for violation data and system management
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import json
from datetime import datetime
import cv2
import numpy as np
from io import BytesIO
from PIL import Image

from database import ViolationDatabase
from detector import TrafficViolationDetector

# Initialize FastAPI app
app = FastAPI(
    title="Traffic Violation Detection System",
    description="Backend API for detecting and managing traffic violations",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database and detector
db = ViolationDatabase()
detector = TrafficViolationDetector()

# Pydantic models
class ViolationResponse(BaseModel):
    id: int
    violation_type: str
    timestamp: str
    location: Optional[str]
    image_path: Optional[str]
    confidence: Optional[float]
    vehicle_id: Optional[str]
    additional_data: Optional[Dict[str, Any]]

class ViolationStats(BaseModel):
    total_violations: int
    violations_by_type: Dict[str, int]
    recent_violations_24h: int

class DetectionConfig(BaseModel):
    stop_line_points: Optional[List[List[int]]] = None
    speed_calibration_lines: Optional[Dict[str, Any]] = None
    no_parking_zones: Optional[List[List[List[int]]]] = None
    lane_markings: Optional[List[Dict[str, Any]]] = None

# API Endpoints

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Traffic Violation Detection System API",
        "version": "1.0.0",
        "endpoints": {
            "violations": "/api/violations",
            "stats": "/api/stats",
            "detect": "/api/detect",
            "config": "/api/config"
        }
    }

@app.get("/api/violations", response_model=List[ViolationResponse])
async def get_violations(
    limit: int = 100,
    offset: int = 0,
    violation_type: Optional[str] = None
):
    """
    Get violations with optional filtering
    
    Args:
        limit: Maximum number of violations to return
        offset: Number of violations to skip
        violation_type: Filter by specific violation type
    """
    try:
        violations = db.get_violations(limit=limit, offset=offset, violation_type=violation_type)
        return violations
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving violations: {str(e)}")

@app.get("/api/violations/{violation_id}", response_model=ViolationResponse)
async def get_violation(violation_id: int):
    """Get a specific violation by ID"""
    try:
        violation = db.get_violation_by_id(violation_id)
        if violation is None:
            raise HTTPException(status_code=404, detail="Violation not found")
        return violation
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving violation: {str(e)}")

@app.get("/api/stats", response_model=ViolationStats)
async def get_violation_stats():
    """Get violation statistics"""
    try:
        stats = db.get_violation_stats()
        return ViolationStats(**stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving stats: {str(e)}")

@app.post("/api/detect")
async def detect_violations(
    file: UploadFile = File(...),
    config: Optional[str] = Form(None)
):
    """
    Detect violations in uploaded video/image file
    
    Args:
        file: Video or image file to process
        config: JSON string containing detection configuration
    """
    try:
        # Parse configuration if provided
        detection_config = None
        if config:
            detection_config = json.loads(config)
        
        # Read file content
        content = await file.read()
        
        # Determine file type
        file_extension = file.filename.split('.')[-1].lower()
        
        if file_extension in ['jpg', 'jpeg', 'png', 'bmp']:
            # Process image
            return await process_image(content, detection_config)
        elif file_extension in ['mp4', 'avi', 'mov', 'mkv']:
            # Process video
            return await process_video(content, detection_config)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/api/config")
async def update_detection_config(config: DetectionConfig):
    """Update detection configuration"""
    try:
        # Update detector configuration
        if config.stop_line_points:
            stop_line = [tuple(point) for point in config.stop_line_points]
            detector.set_stop_line(stop_line)
        
        if config.speed_calibration_lines:
            line1 = [tuple(point) for point in config.speed_calibration_lines.get('line1', [])]
            line2 = [tuple(point) for point in config.speed_calibration_lines.get('line2', [])]
            real_distance = config.speed_calibration_lines.get('real_distance', 10.0)
            detector.set_speed_calibration_lines(line1, line2, real_distance)
        
        if config.no_parking_zones:
            zones = [[tuple(point) for point in zone] for zone in config.no_parking_zones]
            detector.set_no_parking_zones(zones)
        
        if config.lane_markings:
            detector.set_lane_markings(config.lane_markings)
        
        return {"message": "Configuration updated successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating configuration: {str(e)}")

@app.get("/api/violations/{violation_id}/image")
async def get_violation_image(violation_id: int):
    """Get violation image by ID"""
    try:
        violation = db.get_violation_by_id(violation_id)
        if violation is None:
            raise HTTPException(status_code=404, detail="Violation not found")
        
        image_path = violation.get('image_path')
        if not image_path or not os.path.exists(image_path):
            raise HTTPException(status_code=404, detail="Violation image not found")
        
        return FileResponse(image_path)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving image: {str(e)}")

# Helper functions

async def process_image(content: bytes, config: Optional[Dict] = None) -> Dict:
    """Process image for violations"""
    try:
        # Convert bytes to OpenCV image
        nparr = np.frombuffer(content, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image format")
        
        # Process frame
        result = detector.process_frame(image)
        
        # Save violations to database
        saved_violations = []
        for violation in result['violations']:
            # Save violation image
            image_filename = f"violation_{int(datetime.now().timestamp())}_{len(saved_violations)}.jpg"
            image_path = os.path.join("violation_images", image_filename)
            
            # Create directory if it doesn't exist
            os.makedirs("violation_images", exist_ok=True)
            
            # Draw bounding boxes on image
            annotated_image = draw_violation_annotations(image.copy(), violation)
            cv2.imwrite(image_path, annotated_image)
            
            # Save to database
            violation_id = db.add_violation(
                violation_type=violation['type'],
                image_path=image_path,
                confidence=violation.get('confidence'),
                additional_data=violation
            )
            
            saved_violations.append({
                'id': violation_id,
                'type': violation['type'],
                'confidence': violation.get('confidence'),
                'timestamp': datetime.now().isoformat()
            })
        
        return {
            'message': 'Image processed successfully',
            'violations_detected': len(result['violations']),
            'violations': saved_violations,
            'objects_detected': len(result['detections'])
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")

async def process_video(content: bytes, config: Optional[Dict] = None) -> Dict:
    """Process video for violations"""
    try:
        # Save video to temporary file
        temp_video_path = f"temp_video_{int(datetime.now().timestamp())}.mp4"
        with open(temp_video_path, 'wb') as f:
            f.write(content)
        
        # Process video
        cap = cv2.VideoCapture(temp_video_path)
        total_violations = []
        frame_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every 10th frame to reduce processing load
            if frame_count % 10 == 0:
                result = detector.process_frame(frame)
                
                # Save violations
                for violation in result['violations']:
                    # Save violation image
                    image_filename = f"violation_{int(datetime.now().timestamp())}_{frame_count}_{len(total_violations)}.jpg"
                    image_path = os.path.join("violation_images", image_filename)
                    
                    # Create directory if it doesn't exist
                    os.makedirs("violation_images", exist_ok=True)
                    
                    # Draw bounding boxes on image
                    annotated_image = draw_violation_annotations(frame.copy(), violation)
                    cv2.imwrite(image_path, annotated_image)
                    
                    # Save to database
                    violation_id = db.add_violation(
                        violation_type=violation['type'],
                        image_path=image_path,
                        confidence=violation.get('confidence'),
                        additional_data={
                            **violation,
                            'frame_number': frame_count
                        }
                    )
                    
                    total_violations.append({
                        'id': violation_id,
                        'type': violation['type'],
                        'confidence': violation.get('confidence'),
                        'frame_number': frame_count,
                        'timestamp': datetime.now().isoformat()
                    })
            
            frame_count += 1
        
        cap.release()
        
        # Clean up temporary file
        if os.path.exists(temp_video_path):
            os.remove(temp_video_path)
        
        return {
            'message': 'Video processed successfully',
            'total_frames': frame_count,
            'violations_detected': len(total_violations),
            'violations': total_violations
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing video: {str(e)}")

def draw_violation_annotations(image: np.ndarray, violation: Dict) -> np.ndarray:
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
    
    # Draw individual object bounding boxes
    if 'vehicle' in violation:
        bbox = violation['vehicle']['bbox']
        cv2.rectangle(image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
        cv2.putText(image, "Vehicle", (bbox[0], bbox[1] - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    if 'person' in violation:
        bbox = violation['person']['bbox']
        cv2.rectangle(image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (255, 0, 0), 2)
        cv2.putText(image, "Person", (bbox[0], bbox[1] - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    
    if 'motorcycle' in violation:
        bbox = violation['motorcycle']['bbox']
        cv2.rectangle(image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 255), 2)
        cv2.putText(image, "Motorcycle", (bbox[0], bbox[1] - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    
    if 'traffic_light' in violation and violation['traffic_light']:
        bbox = violation['traffic_light']['bbox']
        cv2.rectangle(image, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 0, 255), 2)
        cv2.putText(image, "Traffic Light", (bbox[0], bbox[1] - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    
    # Add timestamp
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    cv2.putText(image, timestamp, (10, image.shape[0] - 20), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    return image

# Data Management Endpoints

@app.delete("/api/violations/delete-by-type")
async def delete_violations_by_type(violation_types: List[str]):
    """Delete violations by specific types"""
    try:
        db = ViolationDatabase("traffic_violations.db")
        deleted_count = db.delete_violations_by_type(violation_types)
        
        return {
            "message": f"Successfully deleted {deleted_count} violations",
            "deleted_count": deleted_count,
            "deleted_types": violation_types
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting violations: {str(e)}")

@app.delete("/api/violations/delete-by-date-range")
async def delete_violations_by_date_range(start_date: str, end_date: str):
    """Delete violations within a date range"""
    try:
        db = ViolationDatabase("traffic_violations.db")
        deleted_count = db.delete_violations_by_date_range(start_date, end_date)
        
        return {
            "message": f"Successfully deleted {deleted_count} violations",
            "deleted_count": deleted_count,
            "date_range": {"start": start_date, "end": end_date}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting violations: {str(e)}")

@app.delete("/api/violations/{violation_id}")
async def delete_violation_by_id(violation_id: int):
    """Delete a specific violation by ID"""
    try:
        db = ViolationDatabase("traffic_violations.db")
        success = db.delete_violation_by_id(violation_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Violation not found")
        
        return {
            "message": f"Successfully deleted violation {violation_id}",
            "violation_id": violation_id
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting violation: {str(e)}")

@app.delete("/api/violations/delete-all")
async def delete_all_violations():
    """Delete all violations and associated data"""
    try:
        db = ViolationDatabase("traffic_violations.db")
        deleted_count = db.delete_all_violations()
        
        return {
            "message": f"Successfully deleted all {deleted_count} violations",
            "deleted_count": deleted_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting all violations: {str(e)}")

@app.get("/api/violation-types")
async def get_violation_types():
    """Get all unique violation types in the database"""
    try:
        db = ViolationDatabase("traffic_violations.db")
        types = db.get_violation_types()
        
        return {
            "violation_types": types,
            "count": len(types)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving violation types: {str(e)}")

@app.get("/api/violations/by-type/{violation_type}")
async def get_violations_by_type(violation_type: str, limit: int = 100):
    """Get violations by specific type"""
    try:
        db = ViolationDatabase("traffic_violations.db")
        violations = db.get_violations_by_type(violation_type, limit)
        
        return {
            "violations": violations,
            "violation_type": violation_type,
            "count": len(violations)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving violations: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
