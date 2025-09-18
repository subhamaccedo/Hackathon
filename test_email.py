#!/usr/bin/env python3
"""
Email Test for Face Detection System
Test email notifications before running the main system.
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.notification_system import NotificationSystem

def test_email_configuration():
    """Test email configuration and send a test message."""
    
    print("📧 Testing Email Configuration")
    print("=" * 40)
    
    try:
        # Load configuration
        config = Config()
        
        print(f"📍 SMTP Server: {config.EMAIL_SMTP_SERVER}")
        print(f"🔌 SMTP Port: {config.EMAIL_SMTP_PORT}")
        print(f"📤 From Email: {config.EMAIL_FROM}")
        print(f"📥 To Email: {config.EMAIL_TO}")
        print(f"✅ Email Enabled: {config.ENABLE_EMAIL_NOTIFICATIONS}")
        print()
        
        if not config.ENABLE_EMAIL_NOTIFICATIONS:
            print("⚠️  Email notifications are disabled in config")
            return False
        
        # Test notification system
        notification_system = NotificationSystem(config)
        
        print("🔄 Sending test email...")
        
        # Use the correct notification method
        notification_system.notify_motion_detected(
            image_path=None,
            motion_details="Face Detection System Email Test",
            ai_detections=None
        )
        
        print("✅ Test email notification queued!")
        print(f"📧 Check your inbox at: {config.EMAIL_TO}")
        return True
            
    except Exception as e:
        print(f"❌ Email test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_email_configuration()
    
    if success:
        print("\n🚀 Email configuration is working!")
        print("   You can now run the face detection system with email alerts.")
    else:
        print("\n⚠️  Please check your email configuration in config/.env")
        print("   Make sure EMAIL_SMTP_SERVER, EMAIL_FROM, EMAIL_PASSWORD, and EMAIL_TO are correct.")
