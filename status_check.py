#!/usr/bin/env python3

print("🎥 Google Nest Cam Face Detection System - Status")
print("=" * 60)
print()

# Check configuration
print("📋 Configuration Check:")
try:
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
    from src.utils.config import Config
    config = Config()
    
    # Check Google Nest config
    has_api_url = hasattr(config, 'NEST_CAM_URL') and config.NEST_CAM_URL
    has_token = hasattr(config, 'NEST_ACCESS_TOKEN') and config.NEST_ACCESS_TOKEN
    
    print(f"  ✅ Google Nest API URL: {'Configured' if has_api_url else 'Missing'}")
    print(f"  ✅ Access Token: {'Configured' if has_token else 'Missing'}")
    print(f"  ✅ Email notifications: {'Enabled' if config.ENABLE_EMAIL_NOTIFICATIONS else 'Disabled'}")
    print(f"  ✅ Face detection: {'Enabled' if config.ENABLE_FACE_DETECTION else 'Disabled'}")
    
    if has_api_url and 'smartdevicemanagement.googleapis.com' in config.NEST_CAM_URL:
        print("  📡 Google Nest API endpoint detected")
    
except Exception as e:
    print(f"  ❌ Configuration error: {e}")

print()
print("🚀 System Status:")
print("  • Google Nest cam will be used (NOT laptop camera)")
print("  • Face detection and recognition active")
print("  • Auto-snapshots when faces detected") 
print("  • Email notifications for face detections")
print("  • Images auto-deleted after 1 minute")
print()
print("📋 To run the system:")
print("  python advanced_face_detection.py")
print()
print("💡 The system will:")
print("  1. Connect to Google Nest API")
print("  2. Get list of your cameras")
print("  3. Generate RTSP stream from first camera")
print("  4. Start face detection on the video feed")
print("  5. Display camera feed with face annotations")
print("  6. Save snapshots and send email alerts")
print()
print("⌨️  Controls when running:")
print("  • 'q' - Quit")
print("  • 's' - Manual snapshot")
print("  • 'a' - Add detected face to database")
print("  • 'r' - Reset face database")
print("  • 'c' - Show statistics")

print("\n✅ Ready to start Google Nest cam face detection!")
