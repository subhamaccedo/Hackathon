# Motion Detection System - Development Notes

## Google Nest Camera Integration

To integrate with your Google Nest camera, you'll need to:

### 1. Get Your Camera Stream URL

**Option A: Direct RTSP/HTTP Stream**
- Some Nest cameras provide direct stream URLs
- Format: `rtsp://username:password@camera_ip:port/stream`
- Or HTTP: `http://camera_ip:port/video`

**Option B: Google Nest API** (Recommended)
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the Smart Device Management API
3. Create credentials and get your access token
4. Use the API to get stream URLs

### 2. Configuration Steps

1. **Copy and edit the environment file:**
   ```bash
   cp config/.env.example config/.env
   ```

2. **Update your `.env` file with:**
   ```env
   # For direct stream URL
   NEST_CAM_URL=your_actual_stream_url_here
   
   # For API access
   NEST_ACCESS_TOKEN=your_google_api_token_here
   
   # Email notifications (optional)
   EMAIL_FROM=your_email@gmail.com
   EMAIL_PASSWORD=your_app_password
   EMAIL_TO=recipient@gmail.com
   ```

### 3. Testing Without Real Camera

For development and testing, you can use:

```bash
# Use your computer's webcam
python demo.py --webcam

# Use a video file
python demo.py --source path/to/video.mp4

# Use an IP camera (if available)
python demo.py --source "http://ip:port/video"
```

## Key Features Implemented

### 🎯 Motion Detection
- Advanced background subtraction using OpenCV
- Configurable sensitivity and area thresholds
- 30-minute capture interval to prevent spam

### 🤖 AI Integration
- YOLO object detection for identifying people, vehicles, animals
- Confidence-based filtering
- Real-time analysis and classification

### 📧 Automated Notifications
- Email alerts with image attachments
- Desktop notifications
- Rich HTML email templates with detection summaries

### 📊 Smart Analysis
- Correlation between motion areas and AI detections
- Performance monitoring and FPS tracking
- Comprehensive logging system

### 🔧 Configuration Management
- Environment-based configuration
- Automatic directory creation
- Validation and error handling

## Advanced Usage

### Custom AI Models
Replace the default YOLO model by placing your `.pt` file in `data/models/` and updating the config.

### Multiple Cameras
Extend the `NestCamHandler` class to support multiple camera streams.

### Custom Notifications
Add new notification channels by extending the `NotificationSystem` class.

### Scheduling
Use the built-in scheduling capabilities to run detection only during specific hours.

## Performance Optimization

### For Better Performance:
- Reduce `FRAME_SKIP` value for more responsive detection
- Increase `MOTION_THRESHOLD` to reduce false positives
- Disable AI detection if not needed
- Use smaller image resolution for processing

### For Lower Resource Usage:
- Increase `FRAME_SKIP` value
- Disable desktop notifications
- Reduce `MAX_STORED_IMAGES` to save disk space
- Use CPU-only mode for AI inference

## Troubleshooting

### Common Issues:

1. **Camera Connection Failed**
   - Check your camera URL and credentials
   - Verify network connectivity
   - Try the demo with webcam first

2. **AI Detection Not Working**
   - Ensure YOLO models are downloaded
   - Check available disk space in `data/models/`
   - Verify PyTorch installation

3. **Email Notifications Failed**
   - Use app-specific passwords for Gmail
   - Check SMTP settings
   - Test with the notification test function

4. **High CPU Usage**
   - Increase frame skip interval
   - Reduce image processing resolution
   - Disable AI detection temporarily

### Debug Mode
Enable debug mode in `.env`:
```env
DEBUG_MODE=true
```

This provides detailed logging and performance metrics.
