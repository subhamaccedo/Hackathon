"""
Demo script to test the motion detection system with a webcam or test video.
This is useful for development and testing without a real Google Nest cam.
"""
import cv2
import sys
import os
import time
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.motion_detector import MotionDetector
from src.ai_detector import AIDetector
from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay, draw_motion_boxes

def demo_motion_detection(video_source=0):
    """
    Demo motion detection with webcam or video file.
    
    Args:
        video_source: Video source (0 for webcam, or path to video file)
    """
    # Setup logging
    logger = setup_logger("demo", log_dir="./logs")
    logger.info("Starting motion detection demo")
    
    # Load configuration
    config = Config()
    config.CAPTURE_DIRECTORY = "./demo_captures"
    config.create_directories()
    
    # Initialize components
    motion_detector = MotionDetector(config)
    ai_detector = AIDetector(config) if config.ENABLE_AI_DETECTION else None
    
    # Initialize video capture
    cap = cv2.VideoCapture(video_source)
    if not cap.isOpened():
        logger.error(f"Failed to open video source: {video_source}")
        return
    
    logger.info(f"Video source opened: {video_source}")
    logger.info("Press 'q' to quit, 's' to save current frame, 'c' to capture motion image")
    
    frame_count = 0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning("Failed to read frame")
                break
            
            frame_count += 1
            
            # Detect motion
            motion_detected, contours = motion_detector.detect_motion(frame)
            
            # Create display frame
            display_frame = frame.copy()
            
            # Add timestamp
            display_frame = add_timestamp_overlay(display_frame)
            
            # Draw motion areas
            if motion_detected and contours:
                display_frame = draw_motion_boxes(display_frame, contours, config.MIN_AREA)
                
                # Add motion status
                cv2.putText(display_frame, "MOTION DETECTED", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # Perform AI detection if enabled
                if ai_detector and ai_detector.is_available():
                    ai_detections = ai_detector.detect_objects(frame)
                    if ai_detections:
                        display_frame = ai_detector.draw_ai_detections(display_frame, ai_detections)
                        
                        # Show detection summary
                        summary = ai_detector.get_detection_summary(ai_detections)
                        cv2.putText(display_frame, summary, (10, 70), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            else:
                cv2.putText(display_frame, "NO MOTION", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # Add frame counter
            cv2.putText(display_frame, f"Frame: {frame_count}", (10, display_frame.shape[0] - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Show frame
            cv2.imshow('Motion Detection Demo', display_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # Save current frame
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"demo_frame_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                logger.info(f"Frame saved: {filename}")
            elif key == ord('c') and motion_detected:
                # Capture motion image
                image_path = motion_detector.capture_motion_image(frame)
                if image_path:
                    logger.info(f"Motion image captured: {image_path}")
            
            # Small delay
            time.sleep(0.03)
            
    except KeyboardInterrupt:
        logger.info("Demo interrupted by user")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        logger.info("Demo finished")

def main():
    """Main demo function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Motion Detection Demo")
    parser.add_argument('--source', '-s', default=0, 
                       help='Video source (0 for webcam, path for video file)')
    parser.add_argument('--webcam', '-w', action='store_true',
                       help='Use webcam (equivalent to --source 0)')
    
    args = parser.parse_args()
    
    if args.webcam:
        video_source = 0
    else:
        try:
            # Try to convert to int (for webcam index)
            video_source = int(args.source)
        except ValueError:
            # Use as file path
            video_source = args.source
    
    print(f"🎥 Starting motion detection demo with source: {video_source}")
    print("💡 Controls:")
    print("   - Press 'q' to quit")
    print("   - Press 's' to save current frame")
    print("   - Press 'c' to capture motion image (when motion detected)")
    print("")
    
    demo_motion_detection(video_source)

if __name__ == "__main__":
    main()
