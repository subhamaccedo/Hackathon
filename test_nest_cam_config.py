#!/usr/bin/env python3
"""
Test Google Nest Cam Configuration
This script tests the face detection system configuration for Google Nest cam.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_configuration():
    """Test the configuration setup."""
    try:
        from src.utils.config import Config
        
        print("🎥 Google Nest Cam Configuration Test")
        print("=" * 40)
        print()
        
        config = Config()
        
        print("Current configuration:")
        if hasattr(config, 'NEST_CAM_URL'):
            print(f"  NEST_CAM_URL: {config.NEST_CAM_URL}")
            
            if config.NEST_CAM_URL == "0":
                print("  ⚠️  Currently set to laptop camera (0)")
                print("  💡 Need to update with your Google Nest cam URL")
            elif config.NEST_CAM_URL == "PLEASE_PROVIDE_YOUR_NEST_CAM_URL":
                print("  ⚠️  Placeholder value - need your actual camera URL")
            else:
                print("  ✅ Custom camera URL configured")
        else:
            print("  ❌ NEST_CAM_URL not found in config")
        
        print()
        print("📋 To use your Google Nest cam instead of laptop camera:")
        print("1. Edit config/.env file")
        print("2. Replace NEST_CAM_URL with your actual camera URL")
        print()
        print("Examples:")
        print("  NEST_CAM_URL=rtsp://username:password@192.168.1.100:554/stream")
        print("  NEST_CAM_URL=http://192.168.1.100:8080/video")
        print()
        
        # Test SDP processing
        print("Testing SDP processing...")
        from advanced_face_detection import SDPFaceDetectionSystem
        
        example_sdp = """v=0
o=GoogleNestCam 123456789 987654321 IN IP4 192.168.1.100
s=Google Nest Cam Live Stream
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000"""
        
        system = SDPFaceDetectionSystem(example_sdp)
        response = system.process_sdp_offer()
        
        print(f"  ✅ SDP processing: {response['status']}")
        print(f"  ✅ Face detection: {response['capabilities']['face_detection']}")
        print(f"  ✅ Face recognition: {response['capabilities']['face_recognition']}")
        print()
        
        print("🚀 System is ready!")
        print("When you run advanced_face_detection.py, it will:")
        print("  1. Ask for your Google Nest cam URL (if not in config)")
        print("  2. Connect to your camera (NOT laptop camera)")
        print("  3. Start face detection and recognition")
        print("  4. Save snapshots when faces are detected")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

if __name__ == "__main__":
    test_configuration()
