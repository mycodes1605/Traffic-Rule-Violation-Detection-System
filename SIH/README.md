# Traffic Rule Violation Detection System

A robust backend application using Python and YOLOv8 to detect traffic violations from video streams. The system can detect and report five specific types of violations with real-time processing capabilities.

## Features

### Violation Detection
- **Red-light jump**: Detects vehicles crossing stop lines on red lights
- **Helmet violation**: Identifies two-wheeler riders without helmets
- **Lane violation**: Detects vehicles crossing prohibited lane markings
- **Overspeed**: Calculates vehicle speed and detects speed limit violations
- **Illegal activities**: Detects illegal parking, mobile phone use, and triple riding

### Core Capabilities
- Real-time video processing (RTSP, webcam, video files)
- YOLOv8-based object detection and tracking
- SQLite database for violation records
- REST API for data access
- Violation visualization with bounding boxes
- Configurable detection parameters

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd SIH
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Download YOLOv8 model** (optional, will download automatically on first run)
   ```bash
   # The model will be downloaded automatically when first running the application
   ```

## Usage

### 1. Command Line Interface

#### Process a video file
```bash
python main.py --mode video --input path/to/video.mp4 --output output_video.mp4
```

#### Process webcam feed
```bash
python main.py --mode webcam --camera 0
```

#### Start API server
```bash
python main.py --mode api
```

### 2. API Server

Start the FastAPI server:
```bash
python api.py
```

The API will be available at `http://localhost:8000`

#### API Endpoints

- `GET /` - API information
- `GET /api/violations` - Get all violations
- `GET /api/violations/{id}` - Get specific violation
- `GET /api/stats` - Get violation statistics
- `POST /api/detect` - Upload and process video/image
- `POST /api/config` - Update detection configuration
- `GET /api/violations/{id}/image` - Get violation image

#### Example API Usage

**Get all violations:**
```bash
curl http://localhost:8000/api/violations
```

**Upload video for processing:**
```bash
curl -X POST "http://localhost:8000/api/detect" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@video.mp4"
```

**Get violation statistics:**
```bash
curl http://localhost:8000/api/stats
```

### 3. Configuration

The system can be configured through the `config.py` file or via API:

```python
from config import ConfigManager

config_manager = ConfigManager()
config = config_manager.load_config()

# Modify configuration
config.confidence_threshold = 0.6
config.speed_limit_kmh = 60.0

# Save configuration
config_manager.save_config(config)
```

## Project Structure

```
SIH/
├── main.py              # Main application entry point
├── api.py               # FastAPI REST API
├── detector.py          # YOLOv8 detection and tracking
├── database.py          # SQLite database operations
├── config.py            # Configuration management
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── violation_images/    # Saved violation images
├── logs/               # Application logs
└── violations.db       # SQLite database
```

## Database Schema

### Violations Table
- `id`: Primary key
- `violation_type`: Type of violation
- `timestamp`: When violation occurred
- `location`: Location information
- `image_path`: Path to violation image
- `confidence`: Detection confidence score
- `vehicle_id`: Vehicle identifier
- `additional_data`: JSON data with extra information

### Violation Types
- `red_light_jump`: Red light violations
- `helmet_violation`: Helmet violations
- `lane_violation`: Lane crossing violations
- `overspeed`: Speed limit violations
- `illegal_parking`: Illegal parking violations
- `mobile_phone_use`: Mobile phone usage while driving
- `triple_riding`: Triple riding violations

## Detection Algorithms

### 1. Red Light Jump Detection
- Detects traffic light objects using YOLOv8
- Analyzes light color state (red/green)
- Tracks vehicle centroids
- Detects vehicles crossing stop line on red

### 2. Helmet Violation Detection
- Detects motorcycles and persons
- Checks for helmet objects near person's head region
- Uses IoU (Intersection over Union) for overlap detection

### 3. Lane Violation Detection
- Defines virtual lane polygons/lines
- Tracks vehicle trajectories over multiple frames
- Detects crossing of prohibited lane markings

### 4. Overspeed Detection
- Uses geometric calibration with known distances
- Calculates time between two virtual lines
- Computes speed: distance / time
- Compares against speed limit

### 5. Illegal Activities Detection
- **Illegal Parking**: Tracks stationary vehicles in no-parking zones
- **Mobile Phone Use**: Detects mobile phone objects near drivers
- **Triple Riding**: Counts persons associated with single motorcycle

## Configuration Parameters

- `confidence_threshold`: Minimum confidence for detections (default: 0.5)
- `speed_limit_kmh`: Speed limit in km/h (default: 50)
- `parking_timeout_seconds`: Time before parking violation (default: 30)
- `max_tracking_history`: Frames to keep in tracking history (default: 30)

## Performance Optimization

- Processes every 10th frame for video files to reduce load
- Uses efficient object tracking algorithms
- Implements frame skipping for real-time processing
- Optimized database queries with indexing

## Error Handling

- Graceful handling of camera/video file errors
- Database connection error recovery
- Model loading error handling
- Invalid file format detection

## Future Enhancements

- Support for multiple camera feeds
- Real-time RTSP stream processing
- Advanced color analysis for traffic lights
- Machine learning-based speed estimation
- Web dashboard for monitoring
- Mobile app integration

## Troubleshooting

### Common Issues

1. **Camera not detected**
   - Check camera permissions
   - Try different camera index (--camera 1, 2, etc.)

2. **Model download fails**
   - Check internet connection
   - Manually download YOLOv8 model

3. **Database errors**
   - Check file permissions
   - Ensure SQLite is properly installed

4. **Performance issues**
   - Reduce confidence threshold
   - Process fewer frames per second
   - Use smaller model (yolov8n.pt)

## License

This project is licensed under the MIT License.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Support

For issues and questions, please create an issue in the repository or contact the development team.
