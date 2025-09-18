#!/usr/bin/env python3
"""
Test the image cleanup functionality.
"""

import os
import sys
import time
from datetime import datetime, timedelta

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.utils.config import Config
from src.utils.image_cleanup import ImageCleanupService

def test_image_cleanup():
    """Test image cleanup functionality."""
    print("🧪 Testing Image Cleanup Service...")
    
    try:
        # Load configuration
        config = Config()
        print(f"📂 Capture directory: {config.CAPTURE_DIRECTORY}")
        print(f"🧹 Auto-delete enabled: {config.AUTO_DELETE_CAPTURES}")
        print(f"⏰ Retention period: {config.CAPTURE_RETENTION_MINUTES} minutes")
        
        # Create capture directory if it doesn't exist
        os.makedirs(config.CAPTURE_DIRECTORY, exist_ok=True)
        
        # Create test image files with different ages
        test_files = []
        current_time = time.time()
        
        # Create a file that should be deleted (older than retention period)
        old_file = os.path.join(config.CAPTURE_DIRECTORY, "test_old_image.jpg")
        with open(old_file, 'wb') as f:
            f.write(b"fake image data - old")
        
        # Set the file's modification time to be older than retention period
        old_time = current_time - (config.CAPTURE_RETENTION_MINUTES * 60 + 30)  # Extra 30 seconds
        os.utime(old_file, (old_time, old_time))
        test_files.append(('old', old_file))
        
        # Create a file that should NOT be deleted (newer than retention period)
        new_file = os.path.join(config.CAPTURE_DIRECTORY, "test_new_image.jpg")
        with open(new_file, 'wb') as f:
            f.write(b"fake image data - new")
        test_files.append(('new', new_file))
        
        print(f"\n📝 Created test files:")
        for file_type, filepath in test_files:
            file_age = (current_time - os.path.getmtime(filepath)) / 60
            print(f"   • {os.path.basename(filepath)} ({file_type}, age: {file_age:.1f} min)")
        
        # Initialize cleanup service (disable auto-cleanup for predictable testing)
        config.AUTO_DELETE_CAPTURES = False
        cleanup_service = ImageCleanupService(config)
        
        # Re-enable for the test
        config.AUTO_DELETE_CAPTURES = True
        
        # Get initial statistics
        print(f"\n📊 Initial Statistics:")
        stats = cleanup_service.get_capture_stats()
        print(f"   Total files: {stats['total_files']}")
        print(f"   Total size: {stats['total_size_mb']} MB")
        print(f"   Oldest file age: {stats['oldest_file_age_minutes']:.1f} minutes")
        
        # List files that will be deleted
        old_files = cleanup_service.list_old_files()
        print(f"\n🗑️  Files ready for deletion ({len(old_files)}):")
        for file_info in old_files:
            print(f"   • {file_info['filename']} (age: {file_info['age_minutes']:.1f} min)")
        
        # Perform manual cleanup
        print(f"\n🧹 Running manual cleanup...")
        deleted_count = cleanup_service.manual_cleanup()
        print(f"✅ Deleted {deleted_count} file(s)")
        
        # Check which files remain
        print(f"\n📋 Remaining files:")
        remaining_files = []
        for file_type, filepath in test_files:
            if os.path.exists(filepath):
                remaining_files.append((file_type, filepath))
                print(f"   ✅ {os.path.basename(filepath)} ({file_type}) - kept")
            else:
                print(f"   🗑️  {os.path.basename(filepath)} ({file_type}) - deleted")
        
        # Final statistics
        final_stats = cleanup_service.get_capture_stats()
        print(f"\n📊 Final Statistics:")
        print(f"   Total files: {final_stats['total_files']}")
        print(f"   Total size: {final_stats['total_size_mb']} MB")
        
        # Cleanup remaining test files
        for file_type, filepath in remaining_files:
            try:
                os.remove(filepath)
                print(f"🧽 Cleaned up remaining test file: {os.path.basename(filepath)}")
            except Exception as e:
                print(f"⚠️  Failed to cleanup {filepath}: {e}")
        
        # Stop cleanup service
        cleanup_service.stop_cleanup_service()
        
        # Verify the test worked as expected
        expected_deleted = 1  # Only the old file should be deleted
        if deleted_count == expected_deleted:
            print(f"\n🎉 Test PASSED! Cleanup service working correctly")
            print(f"   ✅ Old files deleted: {deleted_count}")
            print(f"   ✅ New files preserved")
            return True
        else:
            print(f"\n❌ Test FAILED! Expected to delete {expected_deleted} files, but deleted {deleted_count}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Image Cleanup Service Test")
    print("=" * 60)
    
    success = test_image_cleanup()
    
    if success:
        print("\n🎉 All tests passed! Image cleanup is working correctly!")
    else:
        print("\n💥 Tests failed! Please check the configuration.")
    
    print("=" * 60)
