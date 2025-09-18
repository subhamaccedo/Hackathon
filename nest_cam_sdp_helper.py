#!/usr/bin/env python3
"""
Google Nest Cam SDP Input Helper
This script helps you input your Google Nest Cam SDP offer for face detection.
"""

import os
import sys

def save_sdp_offer():
    """Interactive script to save your SDP offer."""
    print("🎥 Google Nest Cam SDP Offer Helper")
    print("=" * 40)
    print()
    print("This will help you save your Google Nest Cam SDP offer")
    print("for use with the face detection system.")
    print()
    
    print("📝 Please paste your complete SDP offer below.")
    print("When done, press Enter on an empty line to finish:")
    print()
    
    sdp_lines = []
    while True:
        try:
            line = input()
            if line.strip() == "":
                break
            sdp_lines.append(line)
        except KeyboardInterrupt:
            print("\n❌ Cancelled")
            return None
    
    if not sdp_lines:
        print("❌ No SDP offer provided")
        return None
    
    sdp_offer = '\n'.join(sdp_lines)
    
    # Save to file
    filename = f"nest_cam_sdp_{int(__import__('time').time())}.txt"
    filepath = os.path.join(os.path.dirname(__file__), filename)
    
    try:
        with open(filepath, 'w') as f:
            f.write(sdp_offer)
        
        print(f"\n✅ SDP offer saved to: {filename}")
        print(f"📁 Full path: {filepath}")
        print()
        print("🚀 Now you can run the face detection system with:")
        print(f"   python advanced_face_detection.py {filename}")
        print()
        print("Or run directly:")
        print("   python advanced_face_detection.py")
        print()
        
        return filepath
        
    except Exception as e:
        print(f"❌ Error saving SDP offer: {e}")
        return None

def show_example_usage():
    """Show example of how to use the system."""
    print("\n💡 Example Usage:")
    print("1. Run this script to save your SDP offer:")
    print("   python nest_cam_sdp_helper.py")
    print()
    print("2. Paste your Google Nest Cam SDP offer")
    print()
    print("3. Run face detection:")
    print("   python advanced_face_detection.py <saved_file>")
    print()
    print("📋 Your SDP offer should look something like:")
    print("""
v=0
o=- 123456789 2 IN IP4 127.0.0.1
s=-
t=0 0
a=ice-ufrag:kRFd
a=ice-pwd:2CRMxry4yZldBqb9dTuY2Ewy
a=ice-options:trickle renomination
a=fingerprint:sha-256 00:3B:AC:AA:57:79:E5:B0:3C:8A:4B:21:D0:AD:E5:2B:91...
a=setup:actpass
m=video 9 UDP/TLS/RTP/SAVPF 96 97 98
c=IN IP4 0.0.0.0
a=rtpmap:96 VP8/90000
a=rtpmap:97 VP9/90000
a=rtpmap:98 H264/90000
... (and more lines)
""")

def check_config_for_nest_cam():
    """Check if Nest cam URL is configured."""
    try:
        # Add src to path
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
        from src.utils.config import Config
        
        config = Config()
        
        if hasattr(config, 'NEST_CAM_URL') and config.NEST_CAM_URL and config.NEST_CAM_URL != "0":
            print(f"✅ Google Nest Cam URL found in config: {config.NEST_CAM_URL}")
            print("You can run the face detection system directly:")
            print("   python advanced_face_detection.py")
            return True
        else:
            print("⚠️  No Google Nest Cam URL found in config")
            print("Current NEST_CAM_URL:", config.NEST_CAM_URL if hasattr(config, 'NEST_CAM_URL') else "Not set")
            return False
            
    except Exception as e:
        print(f"❌ Error checking config: {e}")
        return False

if __name__ == "__main__":
    print("🎥 Google Nest Cam Setup Helper")
    print("=" * 40)
    
    # Check current config
    has_nest_url = check_config_for_nest_cam()
    print()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--help":
            show_example_usage()
        else:
            print("❌ Unknown argument. Use --help for usage information.")
    else:
        # Interactive mode
        print("Choose an option:")
        print("1. Save SDP offer from Google Nest Cam")
        print("2. Show example usage")
        print("3. Update config with Nest Cam URL")
        print("4. Exit")
        
        try:
            choice = input("\nEnter choice (1-4): ").strip()
            
            if choice == "1":
                save_sdp_offer()
            elif choice == "2":
                show_example_usage()
            elif choice == "3":
                print("\n📝 Update Google Nest Cam URL in config:")
                print("Edit config/.env and set NEST_CAM_URL to your camera URL")
                print("Examples:")
                print("  NEST_CAM_URL=rtsp://username:password@camera-ip:554/stream")
                print("  NEST_CAM_URL=http://camera-ip:8080/video")
            elif choice == "4":
                print("👋 Goodbye!")
            else:
                print("❌ Invalid choice")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
