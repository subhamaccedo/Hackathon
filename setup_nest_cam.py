#!/usr/bin/env python3
"""
Quick Google Nest Cam Setup for Face Detection
This script helps you quickly configure your Google Nest cam for face detection.
"""

import os
import sys

def update_nest_cam_config():
    """Update the Google Nest cam URL in config."""
    print("🎥 Google Nest Cam Configuration")
    print("=" * 40)
    print()
    
    print("Please provide your Google Nest cam URL:")
    print("Examples:")
    print("  • RTSP: rtsp://username:password@192.168.1.100:554/stream")
    print("  • HTTP: http://192.168.1.100:8080/video") 
    print("  • Google Nest API: https://smartdevicemanagement.googleapis.com/...")
    print("  • Local stream: http://nest-cam-ip:port/stream")
    print()
    
    nest_url = input("Enter your Google Nest cam URL: ").strip()
    
    if not nest_url:
        print("❌ No URL provided")
        return False
    
    # Validate URL format
    if not (nest_url.startswith('http://') or nest_url.startswith('https://') or nest_url.startswith('rtsp://')):
        print("⚠️  URL should start with http://, https://, or rtsp://")
        confirm = input("Continue anyway? (y/N): ")
        if confirm.lower() != 'y':
            return False
    
    # Update config file
    config_file = os.path.join(os.path.dirname(__file__), 'config', '.env')
    
    try:
        if os.path.exists(config_file):
            # Read current config
            with open(config_file, 'r') as f:
                lines = f.readlines()
            
            # Update NEST_CAM_URL line
            updated = False
            for i, line in enumerate(lines):
                if line.startswith('NEST_CAM_URL='):
                    lines[i] = f'NEST_CAM_URL={nest_url}\n'
                    updated = True
                    break
            
            # Write back to file
            with open(config_file, 'w') as f:
                f.writelines(lines)
            
            print(f"✅ Updated config with Google Nest cam URL")
            print(f"📁 Config file: {config_file}")
            print(f"🔗 Camera URL: {nest_url}")
            return True
        else:
            print(f"❌ Config file not found: {config_file}")
            return False
            
    except Exception as e:
        print(f"❌ Error updating config: {e}")
        return False

def main():
    """Main function."""
    print("🚀 Google Nest Cam Face Detection Setup")
    print("=" * 50)
    print()
    
    # Update Nest cam configuration
    if update_nest_cam_config():
        print()
        print("🎉 Configuration updated successfully!")
        print()
        print("📋 Next steps:")
        print("1. Make sure your Google Nest cam is online")
        print("2. Test the connection by running:")
        print("   python advanced_face_detection.py")
        print()
        print("💡 The system will now use your Google Nest cam instead of laptop camera")
        
        # Ask if user wants to run immediately
        run_now = input("Run face detection now? (y/N): ")
        if run_now.lower() == 'y':
            print("\n🔄 Starting face detection system...")
            os.system(f"{sys.executable} advanced_face_detection.py")
    else:
        print("❌ Configuration update failed")

if __name__ == "__main__":
    main()
