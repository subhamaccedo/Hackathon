"""
Demo with simulated Google Nest camera stream.
This demo shows the complete motion detection system in action.
"""
import cv2
import numpy as np
import sys
import os
import time
import threading
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.motion_detector import MotionDetector
from src.ai_detector import AIDetector
from src.notification_system import NotificationSystem
from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay, draw_motion_boxes

class SimulatedNestCam:
    """Simulates a Google Nest camera with moving objects."""
    
    def __init__(self, width=640, height=480):
        self.width = width
        self.height = height
        self.frame_count = 0
        self.objects = [
            {'x': 50, 'y': 200, 'dx': 2, 'dy': 1, 'size': 40, 'color': (0, 255, 0)},  # Green moving object
            {'x': 300, 'y': 100, 'dx': -1, 'dy': 2, 'size': 30, 'color': (255, 0, 0)}, # Blue moving object
        ]
        
    def get_frame(self):
        """Generate a simulated camera frame with moving objects."""
        # Create base frame (simulated room/outdoor scene)
        frame = np.random.randint(20, 40, (self.height, self.width, 3), dtype=np.uint8)
        
        # Add some static background elements
        cv2.rectangle(frame, (0, self.height-50), (self.width, self.height), (60, 60, 60), -1)  # Floor
        cv2.rectangle(frame, (100, 50), (200, 150), (80, 80, 80), 2)  # Window outline
        cv2.rectangle(frame, (400, 30), (500, 180), (70, 70, 70), 2)  # Door outline
        
        # Add moving objects (simulating people, pets, etc.)
        for obj in self.objects:
            # Update position
            obj['x'] += obj['dx']
            obj['y'] += obj['dy']
            
            # Bounce off walls
            if obj['x'] <= 0 or obj['x'] >= self.width - obj['size']:
                obj['dx'] *= -1
            if obj['y'] <= 0 or obj['y'] >= self.height - obj['size']:
                obj['dy'] *= -1
            
            # Keep in bounds
            obj['x'] = max(0, min(self.width - obj['size'], obj['x']))
            obj['y'] = max(0, min(self.height - obj['size'], obj['y']))
            
            # Draw object (simulating a person or moving object)
            if self.frame_count % 60 < 45:  # Object visible most of the time
                cv2.circle(frame, (int(obj['x']), int(obj['y'])), obj['size'], obj['color'], -1)
                # Add some "noise" to make it more realistic
                cv2.circle(frame, (int(obj['x']), int(obj['y'])), obj['size']//2, (255, 255, 255), 2)
        
        # Add some random noise to simulate real camera
        noise = np.random.randint(-10, 10, frame.shape, dtype=np.int16)
        frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        
        self.frame_count += 1
        return frame

def run_nest_cam_demo():
    """Run the complete motion detection demo with simulated Nest cam."""
    
    print("🎥 Starting Google Nest Cam Motion Detection Demo")
    print("=" * 50)
    
    # Setup logging
    logger = setup_logger("nest_cam_demo", log_dir="./logs")
    logger.info("Starting Nest Cam motion detection demo")
    
    # Load configuration
    config = Config()
    config.create_directories()
    
    # For demo, reduce capture interval for faster testing
    config.CAPTURE_INTERVAL_MINUTES = 1  # Capture every minute instead of 30
    
    print(f"📋 Configuration:")
    print(f"   • Motion Threshold: {config.MOTION_THRESHOLD}")
    print(f"   • Capture Interval: {config.CAPTURE_INTERVAL_MINUTES} minutes")
    print(f"   • AI Detection: {'Enabled' if config.ENABLE_AI_DETECTION else 'Disabled'}")
    print(f"   • Email Notifications: {'Enabled' if config.ENABLE_EMAIL_NOTIFICATIONS else 'Disabled'}")
    print(f"   • Desktop Notifications: {'Enabled' if config.ENABLE_DESKTOP_NOTIFICATIONS else 'Disabled'}")
    print()
    
    # Initialize components
    print("🔧 Initializing components...")
    motion_detector = MotionDetector(config)
    ai_detector = AIDetector(config) if config.ENABLE_AI_DETECTION else None
    notification_system = NotificationSystem(config) if config.ENABLE_DESKTOP_NOTIFICATIONS else None
    
    # Initialize simulated camera
    nest_cam = SimulatedNestCam()
    
    print("✅ All components initialized!")
    print()
    print("🎮 Demo Controls:")
    print("   • Press 'q' to quit")
    print("   • Press 's' to save current frame")
    print("   • Press 'c' to force capture motion image")
    print("   • Press 'r' to reset motion detection state")
    print("   • Press 'i' to show system info")
    print()
    
    frame_count = 0
    motion_count = 0
    capture_count = 0
    start_time = time.time()
    
    try:
        while True:
            # Get frame from simulated Nest cam
            frame = nest_cam.get_frame()
            frame_count += 1
            
            # Detect motion
            motion_detected, contours = motion_detector.detect_motion(frame)
            
            if motion_detected:
                motion_count += 1
                
            # Create display frame
            display_frame = frame.copy()
            
            # Add timestamp overlay
            display_frame = add_timestamp_overlay(display_frame, datetime.now(), "top_left")
            
            # Add motion detection visualization
            if motion_detected and contours:
                display_frame = draw_motion_boxes(display_frame, contours, config.MIN_AREA)
                
                # Motion status
                cv2.putText(display_frame, "🔍 MOTION DETECTED", (10, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                
                # Perform AI analysis
                if ai_detector and ai_detector.is_available():
                    ai_detections = ai_detector.detect_objects(frame)
                    if ai_detections:
                        display_frame = ai_detector.draw_ai_detections(display_frame, ai_detections)
                        
                        # Show AI detection summary
                        summary = ai_detector.get_detection_summary(ai_detections)
                        cv2.putText(display_frame, f"🤖 AI: {summary}", (10, 80), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
                
                # Check if we should capture
                if motion_detector.should_capture_image():
                    image_path = motion_detector.capture_motion_image(frame)
                    if image_path:
                        capture_count += 1
                        print(f"📸 Motion image captured: {image_path}")
                        
                        # Send notification (desktop only for demo)
                        if notification_system:
                            motion_analysis = motion_detector.get_motion_analysis()
                            ai_analysis = None
                            if ai_detector and ai_detector.is_available():
                                ai_analysis = ai_detector.analyze_motion_with_ai(frame, contours)
                            
                            notification_system.notify_motion_detected(
                                image_path=image_path,
                                motion_analysis=motion_analysis,
                                ai_analysis=ai_analysis
                            )
            else:
                cv2.putText(display_frame, "👁️ MONITORING", (10, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            
            # Add statistics
            runtime = time.time() - start_time
            fps = frame_count / runtime if runtime > 0 else 0
            
            stats_y = display_frame.shape[0] - 120
            cv2.putText(display_frame, f"📊 Frame: {frame_count}", (10, stats_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(display_frame, f"🎯 Motion Events: {motion_count}", (10, stats_y + 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(display_frame, f"📸 Captures: {capture_count}", (10, stats_y + 40), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(display_frame, f"⚡ FPS: {fps:.1f}", (10, stats_y + 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(display_frame, f"⏱️ Runtime: {int(runtime)}s", (10, stats_y + 80), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Add Nest cam simulation indicator
            cv2.putText(display_frame, "📡 Google Nest Cam (Simulated)", (10, display_frame.shape[0] - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            
            # Show frame
            cv2.imshow('Google Nest Cam - Motion Detection Demo', display_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(30) & 0xFF
            if key == ord('q'):
                print("\n👋 Demo stopped by user")
                break
            elif key == ord('s'):
                # Save current frame
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"demo_frame_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"💾 Frame saved: {filename}")
            elif key == ord('c'):
                # Force capture
                image_path = motion_detector.capture_motion_image(frame)
                if image_path:
                    capture_count += 1
                    print(f"🔧 Manual capture: {image_path}")
                else:
                    print("⏰ Cannot capture - waiting for interval")
            elif key == ord('r'):
                # Reset motion state
                motion_detector.reset_motion_state()
                print("🔄 Motion detection state reset")
            elif key == ord('i'):
                # Show system info
                print(f"\n📊 System Status:")
                print(f"   • Runtime: {int(runtime)}s")
                print(f"   • Frames processed: {frame_count}")
                print(f"   • Motion events: {motion_count}")
                print(f"   • Images captured: {capture_count}")
                print(f"   • FPS: {fps:.1f}")
                if motion_detector.last_capture_time:
                    print(f"   • Last capture: {motion_detector.last_capture_time.strftime('%H:%M:%S')}")
                print()
            
            # Small delay to control frame rate
            time.sleep(0.03)
            
    except KeyboardInterrupt:
        print("\n⌨️ Demo interrupted by keyboard")
    finally:
        cv2.destroyAllWindows()
        if notification_system:
            notification_system.stop_processing_notifications()
        
        # Final statistics
        runtime = time.time() - start_time
        print(f"\n📈 Final Statistics:")
        print(f"   • Total runtime: {int(runtime)}s")
        print(f"   • Frames processed: {frame_count}")
        print(f"   • Motion events detected: {motion_count}")
        print(f"   • Images captured: {capture_count}")
        print(f"   • Average FPS: {frame_count/runtime:.1f}")
        print(f"   • Motion detection rate: {motion_count/frame_count*100:.1f}%")
        
        print("\n✅ Demo completed successfully!")
        print(f"📁 Check '{config.CAPTURE_DIRECTORY}' for captured images")
        print(f"📝 Check '{config.LOG_DIRECTORY}' for log files")

if __name__ == "__main__":
    print("🎬 Google Nest Cam Motion Detection Demo")
    print("This demo simulates a Google Nest camera with moving objects")
    print("to demonstrate the complete motion detection system.\n")
    
    try:
        run_nest_cam_demo()
    except Exception as e:
        print(f"❌ Error running demo: {e}")
        import traceback
        traceback.print_exc()
