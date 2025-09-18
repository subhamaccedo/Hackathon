#!/usr/bin/env python3
"""
Live Stream Motion Detection System
Supports continuous motion detection from live stream URLs without time intervals.
"""
import cv2
import time
import sys
import os
from datetime import datetime
from typing import Optional
import threading
import queue

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.motion_detector import MotionDetector
from src.ai_detector import AIDetector
from src.notification_system import NotificationSystem
from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay, draw_motion_boxes

class LiveStreamMotionDetector:
    """Motion detection system optimized for continuous live streams."""
    
    def __init__(self, stream_url: str):
        """Initialize the live stream motion detector."""
        self.stream_url = stream_url
        
        # Initialize configuration
        self.config = Config()
        self.config.create_directories()
        
        # Override config for live stream mode
        self.config.CAPTURE_INTERVAL_MINUTES = 0  # No interval for live streams
        self.config.LIVE_STREAM_MODE = True
        
        # Setup logging
        self.logger = setup_logger("live_stream_motion", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize components
        self.motion_detector = MotionDetector(self.config)
        self.ai_detector = AIDetector(self.config) if self.config.ENABLE_AI_DETECTION else None
        self.notification_system = NotificationSystem(self.config)
        
        # Stream management
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.frame_queue = queue.Queue(maxsize=10)
        
        # Statistics
        self.total_frames = 0
        self.motion_detections = 0
        self.last_motion_time = None
        
        self.logger.info(f"Live Stream Motion Detector initialized for: {stream_url}")
    
    def connect_to_stream(self) -> bool:
        """Connect to the live stream."""
        try:
            self.logger.info(f"Connecting to live stream: {self.stream_url}")
            
            # Handle different URL types
            if self.stream_url.isdigit():
                # Webcam
                stream_source = int(self.stream_url)
            else:
                # Network stream
                stream_source = self.stream_url
            
            self.cap = cv2.VideoCapture(stream_source)
            
            # Set buffer size to reduce latency for live streams
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            if not self.cap.isOpened():
                self.logger.error("Failed to open stream")
                return False
            
            # Test frame read
            ret, frame = self.cap.read()
            if not ret:
                self.logger.error("Failed to read from stream")
                return False
            
            # Get stream properties
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            self.logger.info(f"Stream connected: {width}x{height} @ {fps} FPS")
            return True
            
        except Exception as e:
            self.logger.error(f"Error connecting to stream: {e}")
            return False
    
    def process_frame(self, frame) -> bool:
        """Process a single frame for motion detection."""
        try:
            self.total_frames += 1
            
            # Apply motion detection
            motion_detected, motion_data = self.motion_detector.detect_motion(frame)
            
            if motion_detected:
                self.motion_detections += 1
                self.last_motion_time = datetime.now()
                
                # Add motion visualization
                if motion_data and 'contours' in motion_data:
                    frame_with_boxes = draw_motion_boxes(frame, motion_data['contours'])
                else:
                    frame_with_boxes = frame.copy()
                
                # Add timestamp
                frame_with_timestamp = add_timestamp_overlay(frame_with_boxes)
                
                # Save capture immediately (no 30-minute wait)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                filename = f"live_motion_{timestamp}.jpg"
                filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
                
                success = cv2.imwrite(filepath, frame_with_timestamp)
                
                if success:
                    self.logger.info(f"Motion detected! Saved: {filename}")
                    
                    # Run AI detection if enabled
                    if self.ai_detector:
                        try:
                            detections = self.ai_detector.detect_objects(frame_with_timestamp)
                            if detections:
                                self.logger.info(f"AI detected {len(detections)} objects")
                                
                                # Send notification with AI results
                                objects = [d['class'] for d in detections if d['confidence'] > self.config.AI_CONFIDENCE_THRESHOLD]
                                if objects:
                                    message = f"Live motion detected with objects: {', '.join(set(objects))}"
                                    self.notification_system.send_notification(message, filepath)
                            else:
                                self.notification_system.send_notification("Live motion detected", filepath)
                        except Exception as e:
                            self.logger.error(f"AI detection error: {e}")
                    else:
                        # Send simple motion notification
                        self.notification_system.send_notification("Live motion detected", filepath)
                    
                    return True
                else:
                    self.logger.error(f"Failed to save motion capture: {filepath}")
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error processing frame: {e}")
            return False
    
    def run_live_detection(self):
        """Main loop for live stream motion detection."""
        if not self.connect_to_stream():
            self.logger.error("Failed to connect to stream")
            return
        
        self.is_running = True
        start_time = time.time()
        
        self.logger.info("🎥 Starting live motion detection...")
        self.logger.info("   • Continuous monitoring (no 30-minute intervals)")
        self.logger.info("   • Immediate capture on motion detection")
        self.logger.info("   • Press Ctrl+C to stop")
        
        try:
            while self.is_running:
                ret, frame = self.cap.read()
                
                if not ret:
                    self.logger.warning("Failed to read frame, attempting to reconnect...")
                    time.sleep(1)
                    if not self.connect_to_stream():
                        self.logger.error("Failed to reconnect to stream")
                        break
                    continue
                
                # Process frame for motion
                motion_captured = self.process_frame(frame)
                
                # Show statistics every 100 frames
                if self.total_frames % 100 == 0:
                    elapsed = time.time() - start_time
                    fps = self.total_frames / elapsed if elapsed > 0 else 0
                    last_motion = self.last_motion_time.strftime("%H:%M:%S") if self.last_motion_time else "None"
                    
                    print(f"📊 Stats: Frames={self.total_frames}, Motion={self.motion_detections}, "
                          f"FPS={fps:.1f}, Last Motion={last_motion}")
                
                # Small delay to prevent CPU overload
                time.sleep(0.01)
                
        except KeyboardInterrupt:
            self.logger.info("Stopping live detection...")
        except Exception as e:
            self.logger.error(f"Error in main loop: {e}")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        self.is_running = False
        if self.cap:
            self.cap.release()
        
        elapsed = time.time() - (time.time() - (self.total_frames / 30 if self.total_frames > 0 else 0))
        
        self.logger.info("🏁 Live detection stopped")
        self.logger.info(f"   • Total frames processed: {self.total_frames}")
        self.logger.info(f"   • Motion detections: {self.motion_detections}")
        self.logger.info(f"   • Detection rate: {(self.motion_detections/max(self.total_frames,1)*100):.1f}%")

def main():
    """Main function to run live stream motion detection."""
    
    print("🎥 Live Stream Motion Detection System")
    print("=" * 50)
    
    # Get stream URL from command line or prompt
    if len(sys.argv) > 1:
        stream_url = sys.argv[1]
    else:
        print("Enter your live stream URL:")
        print("Examples:")
        print("  • Webcam: 0")
        print("  • HTTP: http://192.168.1.100:8080/video")
        print("  • RTSP: rtsp://user:pass@192.168.1.100:554/stream")
        print("  • HLS: http://server.com/stream.m3u8")
        print()
        stream_url = input("Stream URL: ").strip()
    
    if not stream_url:
        print("❌ No stream URL provided")
        return
    
    # Create and run detector
    detector = LiveStreamMotionDetector(stream_url)
    detector.run_live_detection()

if __name__ == "__main__":
    main()
