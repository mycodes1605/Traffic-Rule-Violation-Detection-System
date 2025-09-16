"""
Configuration module for Traffic Violation Detection System
Contains default settings and configuration management
"""

import os
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass

@dataclass
class DetectionConfig:
    """Configuration for violation detection parameters"""
    
    # Model settings
    model_path: str = "yolov8n.pt"
    confidence_threshold: float = 0.5
    nms_threshold: float = 0.4
    
    # Detection areas (will be set based on video dimensions)
    stop_line_points: List[Tuple[int, int]] = None
    speed_calibration_lines: List[Dict[str, Any]] = None
    no_parking_zones: List[List[Tuple[int, int]]] = None
    lane_markings: List[Dict[str, Any]] = None
    
    # Speed detection
    speed_limit_kmh: float = 50.0
    speed_calibration_distance_m: float = 10.0
    
    # Parking detection
    parking_timeout_seconds: int = 30
    
    # Tracking
    max_tracking_history: int = 30
    tracking_distance_threshold: float = 100.0
    
    # Database
    database_path: str = "violations.db"
    
    # Output
    violation_images_dir: str = "violation_images"
    logs_dir: str = "logs"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    def __post_init__(self):
        """Initialize default values after object creation"""
        if self.stop_line_points is None:
            self.stop_line_points = []
        
        if self.speed_calibration_lines is None:
            self.speed_calibration_lines = []
        
        if self.no_parking_zones is None:
            self.no_parking_zones = []
        
        if self.lane_markings is None:
            self.lane_markings = []

class ConfigManager:
    """Manages configuration loading and saving"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = DetectionConfig()
    
    def load_config(self) -> DetectionConfig:
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            try:
                import json
                with open(self.config_file, 'r') as f:
                    config_data = json.load(f)
                
                # Update config with loaded data
                for key, value in config_data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)
                
                print(f"Configuration loaded from {self.config_file}")
            except Exception as e:
                print(f"Error loading configuration: {e}")
                print("Using default configuration")
        
        return self.config
    
    def save_config(self, config: DetectionConfig) -> None:
        """Save configuration to file"""
        try:
            import json
            config_dict = {
                'model_path': config.model_path,
                'confidence_threshold': config.confidence_threshold,
                'nms_threshold': config.nms_threshold,
                'speed_limit_kmh': config.speed_limit_kmh,
                'speed_calibration_distance_m': config.speed_calibration_distance_m,
                'parking_timeout_seconds': config.parking_timeout_seconds,
                'max_tracking_history': config.max_tracking_history,
                'tracking_distance_threshold': config.tracking_distance_threshold,
                'database_path': config.database_path,
                'violation_images_dir': config.violation_images_dir,
                'logs_dir': config.logs_dir,
                'api_host': config.api_host,
                'api_port': config.api_port
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(config_dict, f, indent=2)
            
            print(f"Configuration saved to {self.config_file}")
        except Exception as e:
            print(f"Error saving configuration: {e}")
    
    def setup_detection_areas(self, frame_width: int, frame_height: int) -> DetectionConfig:
        """Setup detection areas based on frame dimensions"""
        config = self.config
        
        # Set stop line (horizontal line across middle of frame)
        config.stop_line_points = [
            (0, frame_height // 2),
            (frame_width, frame_height // 2),
            (frame_width, frame_height // 2 + 20),
            (0, frame_height // 2 + 20)
        ]
        
        # Set speed calibration lines (two vertical lines)
        config.speed_calibration_lines = [
            {
                'points': [(frame_width // 3, frame_height - 100), (frame_width // 3, frame_height)],
                'position': 0
            },
            {
                'points': [(2 * frame_width // 3, frame_height - 100), (2 * frame_width // 3, frame_height)],
                'position': config.speed_calibration_distance_m
            }
        ]
        
        # Set no-parking zones (rectangular zones)
        config.no_parking_zones = [
            [(50, 50), (200, 50), (200, 150), (50, 150)],
            [(frame_width - 200, 50), (frame_width - 50, 50), 
             (frame_width - 50, 150), (frame_width - 200, 150)]
        ]
        
        # Set lane markings (center line)
        config.lane_markings = [
            {
                'type': 'center_line',
                'points': [(frame_width // 2, 0), (frame_width // 2, frame_height)],
                'prohibited': True
            }
        ]
        
        return config

# Default configuration instance
default_config = DetectionConfig()

# Configuration manager instance
config_manager = ConfigManager()

# Environment-specific configurations
DEVELOPMENT_CONFIG = DetectionConfig(
    confidence_threshold=0.3,
    speed_limit_kmh=30.0,
    api_host="127.0.0.1"
)

PRODUCTION_CONFIG = DetectionConfig(
    confidence_threshold=0.7,
    speed_limit_kmh=50.0,
    api_host="0.0.0.0"
)

def get_config(environment: str = "development") -> DetectionConfig:
    """Get configuration based on environment"""
    if environment == "production":
        return PRODUCTION_CONFIG
    elif environment == "development":
        return DEVELOPMENT_CONFIG
    else:
        return default_config
