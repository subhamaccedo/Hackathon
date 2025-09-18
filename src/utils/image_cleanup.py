"""
Image cleanup utility for automatic deletion of old capture files.
"""
import os
import time
import threading
from datetime import datetime, timedelta
from typing import List
from src.utils.logger import get_logger
from src.utils.config import Config

class ImageCleanupService:
    """Service to automatically clean up old capture images."""
    
    def __init__(self, config: Config):
        """
        Initialize the image cleanup service.
        
        Args:
            config: Configuration object with cleanup settings
        """
        self.config = config
        self.logger = get_logger("image_cleanup")
        self.cleanup_thread: threading.Thread = None
        self.stop_cleanup = False
        self.cleanup_interval = 30  # Check every 30 seconds for files to delete
        
        # Ensure capture directory exists
        os.makedirs(self.config.CAPTURE_DIRECTORY, exist_ok=True)
        
        if self.config.AUTO_DELETE_CAPTURES:
            self.start_cleanup_service()
    
    def start_cleanup_service(self) -> None:
        """Start the automatic cleanup service."""
        if self.cleanup_thread is None or not self.cleanup_thread.is_alive():
            self.stop_cleanup = False
            self.cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
            self.cleanup_thread.start()
            self.logger.info(f"Image cleanup service started - will delete files older than {self.config.CAPTURE_RETENTION_MINUTES} minutes")
    
    def stop_cleanup_service(self) -> None:
        """Stop the automatic cleanup service."""
        self.stop_cleanup = True
        if self.cleanup_thread and self.cleanup_thread.is_alive():
            self.cleanup_thread.join(timeout=5)
            self.logger.info("Image cleanup service stopped")
    
    def _cleanup_loop(self) -> None:
        """Main cleanup loop that runs in a background thread."""
        while not self.stop_cleanup:
            try:
                self.cleanup_old_images()
            except Exception as e:
                self.logger.error(f"Error during cleanup: {e}")
            
            # Wait for next cleanup interval
            for _ in range(self.cleanup_interval):
                if self.stop_cleanup:
                    break
                time.sleep(1)
    
    def cleanup_old_images(self, force_cleanup: bool = False) -> int:
        """
        Clean up images older than the retention period.
        
        Args:
            force_cleanup: If True, cleanup even if AUTO_DELETE_CAPTURES is False
        
        Returns:
            Number of files deleted
        """
        if not force_cleanup and not self.config.AUTO_DELETE_CAPTURES:
            return 0
        
        try:
            capture_dir = self.config.CAPTURE_DIRECTORY
            if not os.path.exists(capture_dir):
                return 0
            
            # Calculate cutoff time
            cutoff_time = datetime.now() - timedelta(minutes=self.config.CAPTURE_RETENTION_MINUTES)
            
            deleted_count = 0
            files_to_delete = []
            
            # Find files to delete
            for filename in os.listdir(capture_dir):
                if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    filepath = os.path.join(capture_dir, filename)
                    
                    if os.path.isfile(filepath):
                        # Get file modification time
                        file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                        
                        if file_mtime < cutoff_time:
                            files_to_delete.append((filepath, filename, file_mtime))
            
            # Delete old files
            for filepath, filename, file_mtime in files_to_delete:
                try:
                    os.remove(filepath)
                    deleted_count += 1
                    age_minutes = (datetime.now() - file_mtime).total_seconds() / 60
                    self.logger.debug(f"Deleted old image: {filename} (age: {age_minutes:.1f} minutes)")
                except Exception as e:
                    self.logger.error(f"Failed to delete {filename}: {e}")
            
            if deleted_count > 0:
                self.logger.info(f"Cleaned up {deleted_count} old image(s) from {capture_dir}")
            
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Error during image cleanup: {e}")
            return 0
    
    def manual_cleanup(self) -> int:
        """
        Manually trigger cleanup of old images.
        
        Returns:
            Number of files deleted
        """
        self.logger.info("Manual cleanup triggered")
        return self.cleanup_old_images(force_cleanup=True)
    
    def get_capture_stats(self) -> dict:
        """
        Get statistics about capture files.
        
        Returns:
            Dictionary with capture statistics
        """
        try:
            capture_dir = self.config.CAPTURE_DIRECTORY
            if not os.path.exists(capture_dir):
                return {'total_files': 0, 'total_size_mb': 0, 'oldest_file_age_minutes': 0}
            
            total_files = 0
            total_size = 0
            oldest_time = None
            
            for filename in os.listdir(capture_dir):
                if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    filepath = os.path.join(capture_dir, filename)
                    
                    if os.path.isfile(filepath):
                        total_files += 1
                        total_size += os.path.getsize(filepath)
                        
                        file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                        if oldest_time is None or file_mtime < oldest_time:
                            oldest_time = file_mtime
            
            # Calculate oldest file age in minutes
            oldest_age_minutes = 0
            if oldest_time:
                oldest_age_minutes = (datetime.now() - oldest_time).total_seconds() / 60
            
            return {
                'total_files': total_files,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'oldest_file_age_minutes': round(oldest_age_minutes, 1),
                'capture_directory': capture_dir,
                'auto_delete_enabled': self.config.AUTO_DELETE_CAPTURES,
                'retention_minutes': self.config.CAPTURE_RETENTION_MINUTES
            }
            
        except Exception as e:
            self.logger.error(f"Error getting capture stats: {e}")
            return {'error': str(e)}
    
    def list_old_files(self) -> List[dict]:
        """
        List files that would be deleted in the next cleanup.
        
        Returns:
            List of dictionaries with file information
        """
        try:
            capture_dir = self.config.CAPTURE_DIRECTORY
            if not os.path.exists(capture_dir):
                return []
            
            cutoff_time = datetime.now() - timedelta(minutes=self.config.CAPTURE_RETENTION_MINUTES)
            old_files = []
            
            for filename in os.listdir(capture_dir):
                if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    filepath = os.path.join(capture_dir, filename)
                    
                    if os.path.isfile(filepath):
                        file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                        
                        if file_mtime < cutoff_time:
                            age_minutes = (datetime.now() - file_mtime).total_seconds() / 60
                            size_kb = os.path.getsize(filepath) / 1024
                            
                            old_files.append({
                                'filename': filename,
                                'filepath': filepath,
                                'age_minutes': round(age_minutes, 1),
                                'size_kb': round(size_kb, 1),
                                'modified_time': file_mtime.strftime('%Y-%m-%d %H:%M:%S')
                            })
            
            # Sort by age (oldest first)
            old_files.sort(key=lambda x: x['age_minutes'], reverse=True)
            return old_files
            
        except Exception as e:
            self.logger.error(f"Error listing old files: {e}")
            return []
