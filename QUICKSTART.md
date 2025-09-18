# 🎯 Motion Detection System - Quick Start Guide

## 🚀 What You've Built

A comprehensive **Motion Detection System** with Google Nest cam integration that:

- **Captures images when motion is detected** (respecting 30-minute intervals)
- **Uses AI to identify objects** (people, vehicles, animals, etc.)
- **Sends automated notifications** via email and desktop alerts
- **Provides rich analysis** of detected motion and objects
- **Includes comprehensive logging** for monitoring and debugging

## 🔧 Setup Instructions

### 1. **Configure Your Camera**
Edit `config/.env` with your Google Nest cam details:

```env
# Replace with your actual camera stream URL
NEST_CAM_URL=your_nest_cam_stream_url_here

# If using Google Nest API
NEST_ACCESS_TOKEN=your_access_token_here

# Email notifications (optional but recommended)
EMAIL_FROM=your_email@gmail.com
EMAIL_PASSWORD=your_app_password  
EMAIL_TO=recipient@gmail.com
```

### 2. **Test Without Real Camera First**
Try the demo with your webcam:

```bash
# Test with webcam
python demo.py --webcam

# Or run the setup script
./setup.sh
```

### 3. **Run the Full System**
```bash
# Start motion detection
python run.py

# Or use VS Code task: "Run Motion Detection System"
```

## 🎥 Demo Features

The demo script (`demo.py`) lets you test everything with a webcam:

- **Real-time motion detection** with visual feedback
- **AI object detection** overlay
- **Manual capture controls** (press 'c' to capture, 's' to save frame)
- **Live performance metrics**

## 📋 Key Features

### Motion Detection
- ✅ **Advanced background subtraction** using OpenCV
- ✅ **Configurable sensitivity** and area thresholds  
- ✅ **30-minute capture intervals** to prevent spam
- ✅ **Smart contour analysis** to filter noise

### AI Integration
- ✅ **YOLO object detection** for 80+ object classes
- ✅ **People, vehicle, and animal detection**
- ✅ **Confidence-based filtering**
- ✅ **Real-time analysis and classification**

### Automation & Notifications
- ✅ **Email alerts** with captured images
- ✅ **Desktop notifications** with detection summaries
- ✅ **Rich HTML email templates**
- ✅ **Automatic image cleanup** to manage storage

### Monitoring & Logging
- ✅ **Comprehensive logging** system
- ✅ **Performance monitoring** and FPS tracking
- ✅ **System health checks**
- ✅ **Debug mode** for troubleshooting

## 🎯 Usage Examples

### Basic Motion Detection
```bash
# Start with default settings
python run.py
```

### Testing and Development
```bash
# Test with webcam
python demo.py --webcam

# Test with video file
python demo.py --source /path/to/video.mp4

# Test with IP camera
python demo.py --source "http://camera_ip:port/stream"
```

### Configuration Tweaking
Edit `config/.env` to adjust:
- Motion sensitivity (`MOTION_THRESHOLD`)
- Capture interval (`CAPTURE_INTERVAL_MINUTES`)
- AI confidence threshold (`AI_CONFIDENCE_THRESHOLD`)
- Storage limits (`MAX_STORED_IMAGES`)

## 📁 Project Structure

```
motion-detection/
├── 🎬 run.py                     # Main application launcher
├── 🎮 demo.py                    # Demo with webcam/video
├── 🔧 setup.sh                   # Setup script
├── 📚 requirements.txt           # Dependencies
├── 📋 README.md                  # Full documentation
├── 🔍 DEVELOPMENT.md             # Development notes
│
├── src/                          # Core source code
│   ├── 🎯 main.py                # Main application logic
│   ├── 📹 nest_cam_handler.py    # Camera integration
│   ├── 🔍 motion_detector.py     # Motion detection
│   ├── 🤖 ai_detector.py         # AI object detection
│   ├── 📧 notification_system.py # Notifications
│   └── utils/                    # Utilities
│       ├── ⚙️ config.py          # Configuration management
│       ├── 📝 logger.py          # Logging utilities
│       └── 🖼️ image_utils.py     # Image processing
│
├── config/
│   ├── 📄 .env.example           # Configuration template
│   └── 📄 .env                   # Your actual config
│
├── data/
│   ├── captures/                 # Captured images
│   └── models/                   # AI models
│
└── tests/                        # Unit tests
    └── test_motion_detector.py
```

## 🎛️ Advanced Configuration

### For High-Security Areas
```env
MOTION_THRESHOLD=15              # More sensitive
CAPTURE_INTERVAL_MINUTES=5       # More frequent captures
AI_CONFIDENCE_THRESHOLD=0.3      # Detect more objects
```

### For Casual Monitoring
```env
MOTION_THRESHOLD=40              # Less sensitive
CAPTURE_INTERVAL_MINUTES=60      # Less frequent
AI_CONFIDENCE_THRESHOLD=0.7      # Only high-confidence detections
```

### Performance Optimization
```env
FRAME_SKIP=3                     # Process every 4th frame
PROCESSING_THREADS=4             # Use more CPU cores
DEBUG_MODE=false                 # Disable debug logging
```

## 🆘 Troubleshooting

### Camera Issues
- ❗ **Can't connect to camera**: Check URL and network connection
- ❗ **Poor video quality**: Verify camera stream resolution
- ❗ **Frequent disconnections**: Check network stability

### Performance Issues  
- 🐌 **High CPU usage**: Increase `FRAME_SKIP`, disable AI detection
- 🐌 **Low FPS**: Reduce image resolution, optimize motion threshold
- 🐌 **Memory issues**: Reduce `MAX_STORED_IMAGES`, enable cleanup

### Notification Issues
- 📧 **Email not working**: Use app-specific passwords for Gmail
- 🔔 **No desktop notifications**: Install plyer package
- 📱 **Missing alerts**: Check spam folder, verify email settings

## 🎉 You're Ready!

Your motion detection system is fully set up and ready to use! 

- Start with the **demo** to test everything works
- Configure your **real camera** in the `.env` file  
- Run the **full system** for automated monitoring
- Check the **logs** for detailed activity information

**Happy monitoring!** 🎥✨
