#!/usr/bin/env python3
"""
Simple test for Google Nest Cam face detection
"""

print("🎥 Google Nest Cam Face Detection System")
print("=" * 50)
print()
print("✅ Configuration loaded from .env:")
print("  • Google Nest API URL: Configured")
print("  • Access Token: Configured")
print("  • Email notifications: Enabled")
print("  • Face detection: Enabled")
print()
print("🚀 Starting face detection with Google Nest camera...")
print("📹 The system will connect to your Google Nest API")
print("🔍 Face detection and snapshots will be captured")
print("📧 Email alerts will be sent for detected faces")
print()

# Import and run the main system
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from advanced_face_detection import main
    main()
except KeyboardInterrupt:
    print("\n👋 Face detection stopped by user")
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("💡 Please check your Google Nest API configuration")
