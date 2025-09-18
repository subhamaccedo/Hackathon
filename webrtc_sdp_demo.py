"""
WebRTC SDP Integration Demo for Motion Detection System
This shows how to integrate WebRTC SDP offers for real-time streaming.
"""
import json
import asyncio
import threading
import queue
import cv2
import numpy as np
from datetime import datetime
from typing import Optional, Dict, Any
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.motion_detector import MotionDetector
from src.ai_detector import AIDetector
from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay, draw_motion_boxes

class SDPMotionDetectionSystem:
    """Motion detection system that accepts WebRTC SDP offers."""
    
    def __init__(self):
        """Initialize the SDP-based motion detection system."""
        self.config = Config()
        self.config.create_directories()
        
        # Setup logging
        self.logger = setup_logger("sdp_motion_system", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize motion detection components
        self.motion_detector = MotionDetector(self.config)
        self.ai_detector = AIDetector(self.config) if self.config.ENABLE_AI_DETECTION else None
        
        # WebRTC simulation
        self.frame_queue = queue.Queue(maxsize=30)
        self.current_sdp_offer: Optional[str] = None
        self.is_streaming = False
        self.stream_thread: Optional[threading.Thread] = None
        
        self.logger.info("SDP Motion Detection System initialized")
    
    def process_sdp_offer(self, sdp_offer: str) -> Dict[str, Any]:
        """
        Process WebRTC SDP offer and return connection details.
        
        Args:
            sdp_offer: SDP offer string from WebRTC client
            
        Returns:
            Dictionary with SDP answer and connection info
        """
        try:
            self.logger.info("Processing WebRTC SDP offer")
            
            # Parse SDP offer (simplified parsing for demo)
            sdp_lines = sdp_offer.strip().split('\n')
            
            # Extract media information
            video_codec = None
            video_port = None
            
            for line in sdp_lines:
                if line.startswith('m=video'):
                    parts = line.split()
                    if len(parts) >= 2:
                        video_port = parts[1]
                elif line.startswith('a=rtpmap:') and 'H264' in line:
                    video_codec = 'H264'
                elif line.startswith('a=rtpmap:') and 'VP8' in line:
                    video_codec = 'VP8'
            
            # Generate SDP answer (simplified)
            sdp_answer = self._generate_sdp_answer(video_codec, video_port)
            
            # Store the offer for processing
            self.current_sdp_offer = sdp_offer
            
            # Start streaming simulation
            self._start_streaming_simulation()
            
            response = {
                'type': 'answer',
                'sdp': sdp_answer,
                'status': 'success',
                'message': 'Motion detection system ready to receive video stream',
                'capabilities': {
                    'motion_detection': True,
                    'ai_detection': self.ai_detector is not None,
                    'capture_interval_minutes': self.config.CAPTURE_INTERVAL_MINUTES,
                    'supported_codecs': ['H264', 'VP8', 'VP9']
                }
            }
            
            self.logger.info("SDP answer generated successfully")
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing SDP offer: {e}")
            return {
                'type': 'error',
                'message': str(e),
                'status': 'failed'
            }
    
    def _generate_sdp_answer(self, video_codec: Optional[str], video_port: Optional[str]) -> str:
        """Generate a simplified SDP answer."""
        timestamp = int(datetime.now().timestamp())
        
        sdp_answer = f"""v=0
o=MotionDetectionSystem {timestamp} {timestamp} IN IP4 127.0.0.1
s=Motion Detection Session
t=0 0
m=video {video_port or '9'} RTP/AVP 96
c=IN IP4 127.0.0.1
a=rtpmap:96 {video_codec or 'H264'}/90000
a=sendrecv
a=setup:active
a=ice-ufrag:motion
a=ice-pwd:detection
a=fingerprint:sha-256 motion:detection:system
"""
        return sdp_answer
    
    def _start_streaming_simulation(self):
        """Start simulated video streaming for demo purposes."""
        if not self.is_streaming:
            self.is_streaming = True
            self.stream_thread = threading.Thread(target=self._streaming_loop, daemon=True)
            self.stream_thread.start()
            self.logger.info("Started streaming simulation")
    
    def _streaming_loop(self):
        """Simulate receiving video frames via WebRTC."""
        frame_count = 0
        
        # Try to use webcam first, fall back to simulation
        cap = cv2.VideoCapture(0)
        use_webcam = cap.isOpened()
        
        if not use_webcam:
            self.logger.info("Webcam not available, using simulated video")
            cap.release()
            cap = None
        else:
            self.logger.info("Using webcam for WebRTC simulation")
        
        while self.is_streaming:
            try:
                if use_webcam and cap:
                    # Get frame from webcam
                    ret, frame = cap.read()
                    if not ret:
                        break
                else:
                    # Generate simulated frame
                    frame = self._generate_simulated_frame(frame_count)
                
                # Add WebRTC metadata overlay
                frame = self._add_webrtc_overlay(frame, frame_count)
                
                # Process frame for motion detection
                self._process_frame_for_motion(frame, frame_count)
                
                frame_count += 1
                
                # Simulate realistic frame rate
                import time
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                self.logger.error(f"Error in streaming loop: {e}")
                break
        
        if cap:
            cap.release()
        
        self.logger.info("Streaming simulation stopped")
    
    def _generate_simulated_frame(self, frame_count: int) -> np.ndarray:
        """Generate a simulated video frame."""
        # Create base frame
        frame = np.random.randint(30, 50, (480, 640, 3), dtype=np.uint8)
        
        # Add moving object to simulate motion
        if frame_count > 30:  # Start motion after 30 frames
            x = (frame_count * 2) % 600 + 20
            y = 200 + int(50 * np.sin(frame_count * 0.1))
            
            # Draw moving object (simulating a person or vehicle)
            cv2.circle(frame, (x, y), 25, (255, 255, 255), -1)
            cv2.circle(frame, (x, y), 15, (100, 100, 255), -1)
        
        # Add some background elements
        cv2.rectangle(frame, (0, 450), (640, 480), (80, 80, 80), -1)  # Floor
        cv2.rectangle(frame, (100, 100), (150, 200), (60, 60, 60), 2)  # Window
        
        return frame
    
    def _add_webrtc_overlay(self, frame: np.ndarray, frame_count: int) -> np.ndarray:
        """Add WebRTC-specific overlay to frame."""
        # Add WebRTC status
        cv2.putText(frame, "🌐 WebRTC Stream Active", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # Add frame counter
        cv2.putText(frame, f"Frame: {frame_count}", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Add timestamp
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        cv2.putText(frame, f"Time: {timestamp}", (10, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
    
    def _process_frame_for_motion(self, frame: np.ndarray, frame_count: int):
        """Process frame for motion detection."""
        try:
            # Detect motion
            motion_detected, contours = self.motion_detector.detect_motion(frame)
            
            if motion_detected:
                self.logger.debug(f"Motion detected in WebRTC frame {frame_count}")
                
                # Check if we should capture
                if self.motion_detector.should_capture_image():
                    # Add motion overlay for saved image
                    annotated_frame = frame.copy()
                    annotated_frame = draw_motion_boxes(annotated_frame, contours, self.config.MIN_AREA)
                    annotated_frame = add_timestamp_overlay(annotated_frame, datetime.now())
                    
                    # Save capture
                    image_path = self.motion_detector.capture_motion_image(annotated_frame)
                    
                    if image_path:
                        self.logger.info(f"WebRTC motion capture saved: {image_path}")
                        
                        # AI analysis if enabled
                        if self.ai_detector and self.ai_detector.is_available():
                            ai_analysis = self.ai_detector.analyze_motion_with_ai(frame, contours)
                            
                            if ai_analysis and ai_analysis.get('ai_detections'):
                                detections = ai_analysis['ai_detections']
                                summary = self.ai_detector.get_detection_summary(detections)
                                self.logger.info(f"AI detected in WebRTC stream: {summary}")
        
        except Exception as e:
            self.logger.error(f"Error processing WebRTC frame for motion: {e}")
    
    def stop_streaming(self):
        """Stop the streaming simulation."""
        self.is_streaming = False
        if self.stream_thread and self.stream_thread.is_alive():
            self.stream_thread.join(timeout=2)
        self.logger.info("WebRTC streaming stopped")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            'webrtc_active': self.is_streaming,
            'has_sdp_offer': self.current_sdp_offer is not None,
            'motion_detector_ready': True,
            'ai_detector_available': self.ai_detector is not None,
            'capture_directory': self.config.CAPTURE_DIRECTORY,
            'capture_interval_minutes': self.config.CAPTURE_INTERVAL_MINUTES,
            'last_capture_time': self.motion_detector.last_capture_time.isoformat() if self.motion_detector.last_capture_time else None
        }

def demo_webrtc_sdp_integration():
    """Demo WebRTC SDP integration with motion detection."""
    
    print("🌐 WebRTC SDP Motion Detection Demo")
    print("=" * 50)
    
    # Initialize system
    system = SDPMotionDetectionSystem()
    
    # Example SDP offer (simplified)
    example_sdp_offer = """v=0
o=WebRTCClient 123456 654321 IN IP4 192.168.1.100
s=WebRTC Session
t=0 0
m=video 9 RTP/AVP 96
c=IN IP4 192.168.1.100
a=rtpmap:96 H264/90000
a=sendrecv
a=setup:actpass
a=ice-ufrag:client123
a=ice-pwd:clientpassword123
a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99
"""
    
    print("📝 Processing example SDP offer...")
    print("SDP Offer (first few lines):")
    for line in example_sdp_offer.strip().split('\n')[:5]:
        print(f"   {line}")
    print("   ...")
    print()
    
    # Process SDP offer
    response = system.process_sdp_offer(example_sdp_offer)
    
    print("📋 SDP Processing Result:")
    print(f"   Status: {response['status']}")
    print(f"   Type: {response['type']}")
    if response['status'] == 'success':
        print(f"   Message: {response['message']}")
        print("   Capabilities:")
        caps = response['capabilities']
        print(f"     • Motion Detection: {caps['motion_detection']}")
        print(f"     • AI Detection: {caps['ai_detection']}")
        print(f"     • Capture Interval: {caps['capture_interval_minutes']} minutes")
        print(f"     • Supported Codecs: {', '.join(caps['supported_codecs'])}")
        
        print("\n📡 SDP Answer (first few lines):")
        for line in response['sdp'].strip().split('\n')[:6]:
            print(f"   {line}")
        print("   ...")
    
    print(f"\n🎥 Starting WebRTC stream simulation...")
    print("   • Motion detection active")
    print("   • Capturing images every 30 minutes when motion detected")
    print("   • Press Ctrl+C to stop")
    print()
    
    try:
        # Let it run for a while to show motion detection
        import time
        for i in range(30):
            status = system.get_system_status()
            print(f"⚡ Status: WebRTC Active={status['webrtc_active']}, "
                  f"Last Capture={status['last_capture_time'] or 'None'}")
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\n⏹️ Stopping demo...")
    finally:
        system.stop_streaming()
        print("✅ Demo completed!")
        
        # Show captured images
        import glob
        captures = glob.glob(os.path.join(system.config.CAPTURE_DIRECTORY, "*.jpg"))
        if captures:
            print(f"\n📸 Motion captures saved:")
            for capture in captures[-3:]:  # Show last 3
                print(f"   • {os.path.basename(capture)}")
        else:
            print("\n📸 No motion captures during demo")

if __name__ == "__main__":
    demo_webrtc_sdp_integration()
