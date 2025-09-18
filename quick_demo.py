"""
Quick demo using webcam as Google Nest cam with real motion detection.
"""
import cv2
import sys
import os
from datetime import datetime
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.motion_detector import MotionDetector
from src.ai_detector import AIDetector
from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay, draw_motion_boxes

def quick_demo():
    """Quick demo using webcam as Nest cam."""
    
    print("🎥 Quick Google Nest Cam Demo (Using Webcam)")
    print("=" * 50)
    
    # Setup
    config = Config()
    config.CAPTURE_INTERVAL_MINUTES = 0.5  # 30 seconds for demo
    config.create_directories()
    
    motion_detector = MotionDetector(config)
    ai_detector = AIDetector(config) if config.ENABLE_AI_DETECTION else None
    
    # Try to open webcam (simulating Nest cam)
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam. Using simulated camera...")
        return run_simulated_demo()
    
    print("✅ Webcam opened (simulating Google Nest cam)")
    print("🎮 Press 'q' to quit, 'c' to capture")
    
    frame_count = 0
    captures = 0
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame_count += 1
            
            # Motion detection
            motion_detected, contours = motion_detector.detect_motion(frame)
            
            # Create display
            display = frame.copy()
            display = add_timestamp_overlay(display, datetime.now(), "top_left")
            
            if motion_detected:
                display = draw_motion_boxes(display, contours, config.MIN_AREA)
                cv2.putText(display, "🔍 MOTION DETECTED", (10, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                # AI detection
                if ai_detector and ai_detector.is_available():
                    detections = ai_detector.detect_objects(frame)
                    if detections:
                        display = ai_detector.draw_ai_detections(display, detections)
                        summary = ai_detector.get_detection_summary(detections)
                        cv2.putText(display, f"AI: {summary}", (10, 90), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                # Auto capture if interval passed
                if motion_detector.should_capture_image():
                    path = motion_detector.capture_motion_image(frame)
                    if path:
                        captures += 1
                        print(f"📸 Auto-captured: {path}")
            else:
                cv2.putText(display, "👁️ MONITORING", (10, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # Add stats
            cv2.putText(display, f"Google Nest Cam (Demo) | Frames: {frame_count} | Captures: {captures}", 
                       (10, display.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            cv2.imshow('Google Nest Cam Motion Detection', display)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('c'):
                path = motion_detector.capture_motion_image(frame)
                if path:
                    captures += 1
                    print(f"📸 Manual capture: {path}")
            
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print(f"\n✅ Demo completed! Processed {frame_count} frames, {captures} captures")

def run_simulated_demo():
    """Run simulated demo if webcam not available."""
    import numpy as np
    
    print("🎭 Running simulated Google Nest cam demo...")
    
    config = Config()
    config.create_directories()
    motion_detector = MotionDetector(config)
    
    for i in range(100):
        # Create frame with moving object
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        if i > 20:  # Start motion after frame 20
            x = (i * 3) % 500 + 50
            cv2.circle(frame, (x, 200), 30, (255, 255, 255), -1)
        
        motion_detected, contours = motion_detector.detect_motion(frame)
        
        if motion_detected:
            print(f"Frame {i}: Motion detected! Areas: {len(contours)}")
            if motion_detector.should_capture_image():
                path = motion_detector.capture_motion_image(frame)
                if path:
                    print(f"📸 Captured: {path}")
        
        time.sleep(0.1)
    
    print("✅ Simulated demo completed!")

if __name__ == "__main__":
    quick_demo()
