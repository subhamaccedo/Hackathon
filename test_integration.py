#!/usr/bin/env python3
"""
Quick test of face recognition with cleanup functionality.
"""

import os
import sys
import time
from datetime import datetime

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.utils.config import Config
from src.utils.image_cleanup import ImageCleanupService
from simple_face_recognition import SimpleFaceRecognitionSystem

def test_face_recognition_with_cleanup():
    """Test face recognition system with cleanup functionality."""
    print("🧪 Testing Face Recognition with Image Cleanup...")
    
    try:
        # Initialize system
        system = SimpleFaceRecognitionSystem()
        
        # Show initial info
        print(f"\n📊 System Information:")
        print(f"   Known faces: {len(system.face_database.get_known_people_list())}")
        print(f"   Auto-cleanup enabled: {system.config.AUTO_DELETE_CAPTURES}")
        print(f"   Retention period: {system.config.CAPTURE_RETENTION_MINUTES} minutes")
        print(f"   Capture directory: {system.config.CAPTURE_DIRECTORY}")
        
        # Show cleanup statistics
        print(f"\n🧹 Cleanup Statistics:")
        system.show_cleanup_statistics()
        
        # Test manual cleanup
        print(f"\n🧪 Testing manual cleanup...")
        system.manual_cleanup()
        
        # Show final statistics
        print(f"\n📊 Final Statistics:")
        system.print_statistics()
        
        # Stop services
        system.cleanup_service.stop_cleanup_service()
        system.notification_system.stop_processing_notifications()
        
        print(f"\n✅ Test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Face Recognition + Cleanup Integration Test")
    print("=" * 60)
    
    success = test_face_recognition_with_cleanup()
    
    if success:
        print("\n🎉 Integration test passed!")
    else:
        print("\n💥 Integration test failed!")
    
    print("=" * 60)
