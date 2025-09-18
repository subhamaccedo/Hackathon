# Motion Detection with Google Nest Cam

> **⚠️ SECURITY NOTICE**: This repository contains template configuration files only. **Never commit real API keys, tokens, or credentials to version control**. Always use environment variables or separate configuration files that are excluded from git.

A comprehensive motion detection system that integrates with Google Nest cameras to capture images when motion is detected, with AI-powered object detection and automated notifications.

## Features

- **Google Nest Cam Integration**: Access video streams from Google Nest cameras
- **Motion Detection**: Real-time motion detection using OpenCV
- **30-Minute Timestamped Captures**: Automatic image capture every 30 minutes when motion is detected
- **AI Object Detection**: YOLO-based object detection and classification
- **Automated Notifications**: Email and desktop notifications for detected motion
- **Configurable Settings**: Easy configuration through environment variables
- **Logging & Monitoring**: Comprehensive logging system for tracking activities

## Project Structure

```
motion-detection/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Main application entry point
│   ├── motion_detector.py      # Motion detection logic
│   ├── nest_cam_handler.py     # Google Nest cam integration
│   ├── ai_detector.py          # AI object detection
│   ├── notification_system.py  # Notification handlers
│   └── utils/
│       ├── __init__.py
│       ├── config.py           # Configuration management
│       ├── logger.py           # Logging utilities
│       └── image_utils.py      # Image processing utilities
├── data/
│   ├── captures/               # Captured images storage
│   └── models/                 # AI model files
├── config/
│   └── .env.example           # Environment variables template
├── tests/
│   └── test_motion_detector.py
├── requirements.txt
├── README.md
└── run.py                     # Application launcher
```

## Setup Instructions

1. **Clone and Navigate**:
   ```bash
   cd /path/to/your/project
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**:
   - Copy `config/.env.example` to `config/.env`
   - Update with your Google Nest cam credentials and settings

4. **Run the Application**:
   ```bash
   python run.py
   ```

## Configuration

Update the `.env` file with your settings:

```env
# Google Nest Cam Settings
NEST_CAM_URL=your_nest_cam_stream_url
NEST_ACCESS_TOKEN=your_access_token

# Motion Detection Settings
MOTION_THRESHOLD=25
CAPTURE_INTERVAL_MINUTES=30
MIN_AREA=500

# AI Detection Settings
AI_CONFIDENCE_THRESHOLD=0.5
ENABLE_AI_DETECTION=true

# Notification Settings
ENABLE_EMAIL_NOTIFICATIONS=true
EMAIL_SMTP_SERVER=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_FROM=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
EMAIL_TO=recipient@gmail.com

ENABLE_DESKTOP_NOTIFICATIONS=true

# Storage Settings
CAPTURE_DIRECTORY=./data/captures
MAX_STORED_IMAGES=1000
```

## Usage

The application will:
1. Connect to your Google Nest cam stream
2. Monitor for motion continuously
3. Capture and save images when motion is detected (max once every 30 minutes)
4. Analyze captured images with AI for object detection
5. Send notifications about detected motion and objects
6. Log all activities for monitoring

## AI Integration

The system uses YOLO (You Only Look Once) for real-time object detection, which can identify:
- People
- Vehicles
- Animals
- Common objects

## Automation Features

- **Scheduled Monitoring**: Configurable time windows for active monitoring
- **Smart Notifications**: Intelligent filtering to reduce false positives
- **Automatic Cleanup**: Manages storage by removing old captures
- **Health Monitoring**: System status checks and alerts

## Development

To extend the system:
1. Add new detection algorithms in `src/motion_detector.py`
2. Implement additional AI models in `src/ai_detector.py`
3. Create custom notification channels in `src/notification_system.py`

## Troubleshooting

- Ensure your Google Nest cam is accessible and credentials are correct
- Check firewall settings for camera stream access
- Verify all dependencies are installed correctly
- Check logs in `./logs/` for detailed error information
