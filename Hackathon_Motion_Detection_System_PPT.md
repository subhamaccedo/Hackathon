# Motion Detection System with Google Nest Cam

---

## 1. Project Overview
- Comprehensive motion detection system
- Integrates with Google Nest cameras
- Uses AI (YOLO) for object detection
- Automated notifications and logging

---

## 2. Features & Functionality
- Real-time motion detection using OpenCV
- AI-powered detection of people, vehicles, animals
- Configurable capture intervals, motion sensitivity, and storage limits
- Email and desktop notifications with captured images
- Automatic cleanup and performance monitoring

---

## 3. Tech Stack
- **Languages:**  
  - Python (primary logic, AI, automation): ~440k lines
  - HTML (UI, emails): ~20k lines
  - Shell (setup scripts): ~1.4k lines
- **Libraries:**  
  - OpenCV, YOLO, PyTorch, Flask (API), WebRTC (integration)

---

## 4. Use Case (Summary)
- **Home Security:** 24/7 monitoring via Nest cam, detects intrusions
- **Smart Alerts:** Sends instant notifications if motion or AI-detected objects are found
- **Automated Surveillance:** Captures evidence, cleans up old data, and tracks activity

---

## 5. Architecture (Summary)
- **Core Modules:**
  - `motion_detector.py`: Detects motion in video frames
  - `ai_detector.py`: Runs YOLO object detection on captured images
  - `notification_system.py`: Sends alerts via email/desktop
  - `nest_cam_handler.py`: Integrates with Google Nest camera stream
  - `main.py`: Orchestrates the workflow
- **Data Flow:**
  - Video stream → Motion Detection → (Optional) AI Detection → Notification/Logging → Storage/Cleanup

---

## 6. Documentation (Summary)
- **Quick Start:**  
  - Clone, install dependencies, configure `.env`, run `run.py`
  - Test with demo script using webcam or video file
- **API Endpoints:**  
  - `/api/face/start`, `/api/face/stop`, `/api/status`, `/api/snapshots`
- **Customization:**  
  - Configuration via `.env`  
  - Extend AI models and notification channels
- **Troubleshooting:**  
  - Debug mode, common error solutions in `DEVELOPMENT.md`

---

## 7. Contributors
- See repo [contributors](https://github.com/subhamaccedo/Hackathon/graphs/contributors)
- Open to contributions and improvements

---

## 8. How to Run / Usage
- Install Python dependencies:  
  `pip install -r requirements.txt`
- Configure Nest cam credentials in `config/.env`
- Start system:  
  `python run.py`
- Test with webcam:  
  `python demo.py --webcam`

---

## 9. Future Plans / Roadmap
- Multi-camera support
- Advanced AI models and analytics
- Cloud integration and remote access
- Improved alerting: SMS, mobile push notifications

---

*For more details, see [README.md](https://github.com/subhamaccedo/Hackathon/blob/main/README.md) and [QUICKSTART.md](https://github.com/subhamaccedo/Hackathon/blob/main/QUICKSTART.md).*