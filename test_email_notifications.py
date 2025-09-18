#!/usr/bin/env python3
"""
Test email notifications for the face recognition system.
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.utils.config import Config
from src.notification_system import NotificationSystem

def test_email_notifications():
    """Test the email notification system."""
    print("🧪 Testing Email Notification System...")
    
    try:
        # Load configuration
        config = Config()
        print(f"📧 Email settings loaded: {config.EMAIL_FROM} -> {config.EMAIL_TO}")
        print(f"📧 SMTP: {config.EMAIL_SMTP_SERVER}:{config.EMAIL_SMTP_PORT}")
        print(f"📧 Notifications enabled: {config.ENABLE_EMAIL_NOTIFICATIONS}")
        
        if not config.ENABLE_EMAIL_NOTIFICATIONS:
            print("❌ Email notifications are disabled in config")
            return False
        
        # Initialize notification system
        notification_system = NotificationSystem(config)
        
        print("\n📤 Testing face recognition notification...")
        
        # Test face recognition notification
        notification_system.notify_face_detected(
            image_path=None,  # No image for test
            person_name="Test User",
            recognized=True,
            confidence=0.85,
            message="This is a test notification to verify email functionality."
        )
        
        print("✅ Face recognition notification queued")
        
        # Test unknown person notification
        notification_system.notify_face_detected(
            image_path=None,
            person_name="unknown",
            recognized=False,
            confidence=0.42,
            message="This is a test for unknown person detection."
        )
        
        print("✅ Unknown person notification queued")
        
        # Test system notification
        notification_system.notify_system_status(
            status="Email Test Complete",
            details="Testing email notifications for face recognition system."
        )
        
        print("✅ System notification queued")
        
        # Wait a moment for processing
        import time
        print("\n⏳ Waiting for email processing...")
        time.sleep(3)
        
        # Test direct notification
        print("\n🧪 Testing direct notification system...")
        results = notification_system.test_notifications()
        
        print(f"\n📊 Test Results:")
        print(f"  Email: {'✅ Success' if results['email'] else '❌ Failed'}")
        print(f"  Desktop: {'✅ Success' if results['desktop'] else '❌ Failed'}")
        
        if results['errors']:
            print(f"  Errors:")
            for error in results['errors']:
                print(f"    - {error}")
        
        # Stop processing
        notification_system.stop_processing_notifications()
        
        return len(results['errors']) == 0
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Email Notification Test")
    print("=" * 60)
    
    success = test_email_notifications()
    
    if success:
        print("\n🎉 Email notification test completed successfully!")
    else:
        print("\n💥 Email notification test failed!")
    
    print("=" * 60)
