"""
Main application for the motion detection system.
"""
import cv2
import time
import signal
import sys
import logging
from datetime import datetime, timedelta
from typing import Optional
import threading
from src.utils.config import Config
from src.utils.logger import setup_logger, get_logger
from src.utils.image_utils import cleanup_old_images, resize_image
from src.nest_cam_handler import NestCamHandler
from src.motion_detector import MotionDetector
from src.ai_detector import AIDetector
from src.notification_system import NotificationSystem

class MotionDetectionSystem:
    """Main motion detection system coordinating all components."""
    
    def __init__(self):
        """Initialize the motion detection system."""
        # Load configuration
        self.config = Config()
        
        # Setup logging
        self.logger = setup_logger(
            name="motion_detection_system",
            level=logging.DEBUG if self.config.DEBUG_MODE else logging.INFO,
            log_dir=self.config.LOG_DIRECTORY
        )
        
        self.logger.info("Initializing Motion Detection System")
        
        # Validate configuration
        try:
            self.config.validate_config()
            self.config.create_directories()
        except ValueError as e:
            self.logger.error(f"Configuration error: {e}")
            sys.exit(1)
        
        # Initialize components
        self.camera_handler: Optional[NestCamHandler] = None
        self.motion_detector: Optional[MotionDetector] = None
        self.ai_detector: Optional[AIDetector] = None
        self.notification_system: Optional[NotificationSystem] = None
        
        # System state
        self.running = False
        self.frame_count = 0
        self.last_cleanup_time = datetime.now()
        self.cleanup_interval = timedelta(hours=1)  # Cleanup every hour
        
        # Performance monitoring
        self.processing_times = []
        self.fps_counter = 0
        self.fps_start_time = time.time()
        
        # Initialize components
        self._initialize_components()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _initialize_components(self) -> None:
        """Initialize all system components."""
        try:
            # Initialize camera handler
            self.logger.info("Initializing camera handler...")
            self.camera_handler = NestCamHandler(
                self.config.NEST_CAM_URL,
                self.config.NEST_ACCESS_TOKEN
            )
            
            # Initialize motion detector
            self.logger.info("Initializing motion detector...")
            self.motion_detector = MotionDetector(self.config)
            
            # Initialize AI detector
            if self.config.ENABLE_AI_DETECTION:
                self.logger.info("Initializing AI detector...")
                self.ai_detector = AIDetector(self.config)
            else:
                self.logger.info("AI detection disabled in configuration")
            
            # Initialize notification system
            self.logger.info("Initializing notification system...")
            self.notification_system = NotificationSystem(self.config)
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize components: {e}")
            raise
    
    def start(self) -> None:
        """Start the motion detection system."""
        self.logger.info("Starting Motion Detection System")
        
        # Connect to camera
        if not self.camera_handler.connect():
            self.logger.error("Failed to connect to camera. Exiting.")
            return
        
        # Test notifications
        if self.notification_system:
            self.notification_system.notify_system_status(
                "Motion Detection System Started",
                f"Connected to camera: {self.config.NEST_CAM_URL}"
            )
        
        self.running = True
        self.logger.info("Motion detection system is running. Press Ctrl+C to stop.")
        
        try:
            self._main_loop()
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt")
        except Exception as e:
            self.logger.error(f"Unexpected error in main loop: {e}")
        finally:
            self.stop()
    
    def _main_loop(self) -> None:
        """Main processing loop."""
        while self.running:
            loop_start_time = time.time()
            
            try:
                # Get frame from camera
                frame = self.camera_handler.get_frame()
                if frame is None:
                    self.logger.warning("Failed to get frame from camera")
                    time.sleep(1)
                    continue
                
                # Skip frames based on configuration
                self.frame_count += 1
                if self.frame_count % (self.config.FRAME_SKIP + 1) != 0:
                    continue
                
                # Resize frame for processing efficiency
                processed_frame = resize_image(frame, max_width=800, max_height=600)
                
                # Detect motion
                motion_detected, contours = self.motion_detector.detect_motion(processed_frame)
                
                if motion_detected:
                    self.logger.debug(f"Motion detected with {len(contours)} areas")
                    
                    # Get motion analysis
                    motion_analysis = self.motion_detector.get_motion_analysis()
                    
                    # Perform AI analysis if enabled
                    ai_analysis = None
                    if self.ai_detector and self.ai_detector.is_available():
                        ai_analysis = self.ai_detector.analyze_motion_with_ai(processed_frame, contours)
                    
                    # Capture image if needed (respects 30-minute interval)
                    if self.motion_detector.should_capture_image():
                        image_path = self.motion_detector.capture_motion_image(frame)  # Use original frame for saving
                        
                        if image_path:
                            self.logger.info(f"Motion image captured: {image_path}")
                            
                            # Send notifications
                            if self.notification_system:
                                self.notification_system.notify_motion_detected(
                                    image_path=image_path,
                                    motion_analysis=motion_analysis,
                                    ai_analysis=ai_analysis
                                )
                
                # Periodic cleanup
                self._periodic_cleanup()
                
                # Update performance metrics
                self._update_performance_metrics(loop_start_time)
                
                # Small delay to prevent excessive CPU usage
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}")
                time.sleep(1)
    
    def _periodic_cleanup(self) -> None:
        """Perform periodic cleanup tasks."""
        current_time = datetime.now()
        
        if current_time - self.last_cleanup_time >= self.cleanup_interval:
            self.logger.info("Performing periodic cleanup...")
            
            # Cleanup old images
            deleted_count = cleanup_old_images(
                self.config.CAPTURE_DIRECTORY,
                self.config.MAX_STORED_IMAGES
            )
            
            if deleted_count > 0:
                self.logger.info(f"Cleaned up {deleted_count} old images")
            
            self.last_cleanup_time = current_time
    
    def _update_performance_metrics(self, loop_start_time: float) -> None:
        """Update performance monitoring metrics."""
        processing_time = time.time() - loop_start_time
        self.processing_times.append(processing_time)
        
        # Keep only recent processing times
        if len(self.processing_times) > 100:
            self.processing_times = self.processing_times[-100:]
        
        # Calculate FPS every 30 frames
        self.fps_counter += 1
        if self.fps_counter >= 30:
            current_time = time.time()
            fps = 30 / (current_time - self.fps_start_time)
            avg_processing_time = sum(self.processing_times) / len(self.processing_times)
            
            self.logger.debug(f"Performance: {fps:.1f} FPS, "
                            f"Avg processing time: {avg_processing_time*1000:.1f}ms")
            
            self.fps_counter = 0
            self.fps_start_time = current_time
    
    def stop(self) -> None:
        """Stop the motion detection system."""
        self.logger.info("Stopping Motion Detection System")
        self.running = False
        
        # Disconnect camera
        if self.camera_handler:
            self.camera_handler.disconnect()
        
        # Stop notification system
        if self.notification_system:
            self.notification_system.stop_processing_notifications()
        
        # Send shutdown notification
        if self.notification_system:
            self.notification_system.notify_system_status(
                "Motion Detection System Stopped",
                f"System stopped at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
        
        self.logger.info("Motion Detection System stopped")
    
    def _signal_handler(self, signum, frame) -> None:
        """Handle system signals for graceful shutdown."""
        self.logger.info(f"Received signal {signum}, initiating shutdown...")
        self.running = False
    
    def get_system_status(self) -> dict:
        """
        Get current system status.
        
        Returns:
            Dictionary containing system status information
        """
        status = {
            'running': self.running,
            'timestamp': datetime.now().isoformat(),
            'camera_connected': self.camera_handler.is_connected if self.camera_handler else False,
            'ai_available': self.ai_detector.is_available() if self.ai_detector else False,
            'frame_count': self.frame_count,
            'config': {
                'capture_interval_minutes': self.config.CAPTURE_INTERVAL_MINUTES,
                'motion_threshold': self.config.MOTION_THRESHOLD,
                'ai_enabled': self.config.ENABLE_AI_DETECTION,
                'notifications_enabled': {
                    'email': self.config.ENABLE_EMAIL_NOTIFICATIONS,
                    'desktop': self.config.ENABLE_DESKTOP_NOTIFICATIONS
                }
            }
        }
        
        if self.camera_handler:
            status['camera_info'] = self.camera_handler.get_camera_info()
        
        if self.motion_detector and self.motion_detector.last_capture_time:
            status['last_capture_time'] = self.motion_detector.last_capture_time.isoformat()
        
        if self.processing_times:
            status['performance'] = {
                'avg_processing_time_ms': sum(self.processing_times) / len(self.processing_times) * 1000,
                'max_processing_time_ms': max(self.processing_times) * 1000,
                'min_processing_time_ms': min(self.processing_times) * 1000
            }
        
        return status

def main():
    """Main entry point for the motion detection system."""
    import logging
    
    try:
        system = MotionDetectionSystem()
        system.start()
    except Exception as e:
        logger = get_logger("main")
        logger.error(f"Failed to start motion detection system: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
