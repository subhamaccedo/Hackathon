#!/usr/bin/env python3
"""
Face Detection System with Email Notifications
Uses WebRTC SDP offers, detects faces, and sends email alerts.
"""
import cv2
import json
import numpy as np
from datetime import datetime
import os
import sys
import time
from typing import Dict, Any, List, Optional
import threading
import queue

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay
from src.notification_system import NotificationSystem

class FaceDetectionWithNotifications:
    """Face detection system with email notifications."""
    
    def __init__(self, sdp_offer: str = None):
        """Initialize face detection system."""
        self.sdp_offer = sdp_offer
        self.config = Config()
        self.config.create_directories()
        
        # Setup logging
        self.logger = setup_logger("face_detection_notifications", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize components
        self.notification_system = NotificationSystem(self.config)
        
        # Face detection
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # System state
        self.is_running = False
        self.webcam = None
        self.last_notification = 0
        self.notification_cooldown = 30  # seconds between email notifications
        
        # Statistics
        self.total_frames = 0
        self.faces_detected = 0
        self.snapshots_taken = 0
        self.emails_sent = 0
        
        self.logger.info("Face Detection with Notifications initialized")
    
    def process_sdp_offer(self) -> Dict[str, Any]:
        """Process SDP offer and return response."""
        try:
            self.logger.info("Processing SDP offer for face detection")
            
            # Generate SDP answer
            timestamp = int(time.time())
            sdp_answer = f"""v=0
o=FaceDetectionSystem {timestamp} {timestamp} IN IP4 127.0.0.1
s=Face Detection with Email Alerts
c=IN IP4 127.0.0.1
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv
a=ice-ufrag:face
a=ice-pwd:face-detection-email
a=fingerprint:sha-256 11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF
a=setup:passive
a=mid:video
a=rtcp-mux"""
            
            response = {
                "status": "success",
                "type": "answer",
                "message": "Face detection system ready with email notifications",
                "capabilities": {
                    "face_detection": True,
                    "email_notifications": self.config.ENABLE_EMAIL_NOTIFICATIONS,
                    "notification_email": self.config.EMAIL_TO,
                    "snapshot_capture": True,
                    "real_time_detection": True
                },
                "sdp_answer": sdp_answer
            }
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing SDP offer: {e}")
            return {
                "status": "error",
                "message": f"Failed to process SDP: {e}"
            }
    
    def start_face_detection(self):
        """Start face detection with webcam."""
        try:
            print("👤 Starting Face Detection with Email Notifications")
            print("=" * 55)
            
            if self.sdp_offer:
                # Process SDP offer
                response = self.process_sdp_offer()
                print("📋 SDP Processing:")
                print(f"   Status: {response['status']}")
                print(f"   Message: {response['message']}")
                
                if 'capabilities' in response:
                    print("🔧 Capabilities:")
                    for key, value in response['capabilities'].items():
                        print(f"   • {key}: {value}")
                print()
            
            # Open webcam
            self.webcam = cv2.VideoCapture(0)
            if not self.webcam.isOpened():
                print("❌ Cannot open webcam")
                return False
            
            self.is_running = True
            
            print("🎥 Face Detection Active!")
            print(f"📧 Email notifications: {self.config.ENABLE_EMAIL_NOTIFICATIONS}")
            print(f"📧 Notification email: {self.config.EMAIL_TO}")
            print("📸 Auto-snapshots when faces detected")
            print("📋 Commands:")
            print("   'q' - Quit")
            print("   's' - Manual snapshot")
            print("   'e' - Send test email")
            print()
            
            # Start detection loop
            self._detection_loop()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting face detection: {e}")
            print(f"❌ Error starting detection: {e}")
            return False
    
    def _detection_loop(self):
        """Main detection loop."""
        last_snapshot = 0
        
        while self.is_running:
            ret, frame = self.webcam.read()
            if not ret:
                continue
            
            self.total_frames += 1
            
            # Detect faces every few frames
            if self.total_frames % 5 == 0:
                faces = self.detect_faces(frame)
                current_time = time.time()
                
                if faces:
                    self.faces_detected += 1
                    
                    # Take snapshot every 5 seconds when faces detected
                    if current_time - last_snapshot >= 5:
                        snapshot_path = self.take_face_snapshot(frame, faces)
                        if snapshot_path:
                            last_snapshot = current_time
                            
                            # Send email notification (with cooldown)
                            if (current_time - self.last_notification) >= self.notification_cooldown:
                                self.send_face_detection_notification(faces, snapshot_path)
                                self.last_notification = current_time
                
                # Display live detection
                display_frame = self.draw_face_boxes(frame, faces)
                
                # Add statistics
                stats = [
                    f"Frames: {self.total_frames} | Faces: {self.faces_detected} | Snapshots: {self.snapshots_taken}",
                    f"Emails: {self.emails_sent} | Current: {len(faces)} faces"
                ]
                
                for i, stat in enumerate(stats):
                    cv2.putText(display_frame, stat, (10, 30 + i*25), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                cv2.imshow('Face Detection with Email Notifications', display_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                faces = self.detect_faces(frame)
                snapshot_path = self.take_face_snapshot(frame, faces, force=True)
                if snapshot_path:
                    print(f"📸 Manual snapshot saved: {os.path.basename(snapshot_path)}")
            elif key == ord('e'):
                self.send_test_email()
            
            time.sleep(0.1)
        
        # Cleanup
        self.is_running = False
        self.webcam.release()
        cv2.destroyAllWindows()
        
        # Final statistics
        print(f"\n📊 Session Statistics:")
        print(f"   Total frames: {self.total_frames}")
        print(f"   Face detections: {self.faces_detected}")
        print(f"   Snapshots taken: {self.snapshots_taken}")
        print(f"   Email notifications sent: {self.emails_sent}")
        print(f"   Detection rate: {(self.faces_detected/max(self.total_frames,1)*100):.1f}%")
    
    def detect_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect faces in frame."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            detected_faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
            
            faces = []
            for i, (x, y, w, h) in enumerate(detected_faces):
                faces.append({
                    'id': i,
                    'bbox': [x, y, w, h],
                    'confidence': 0.9,
                    'center': [x + w//2, y + h//2],
                    'area': w * h
                })
            
            return faces
            
        except Exception as e:
            self.logger.error(f"Error detecting faces: {e}")
            return []
    
    def draw_face_boxes(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> np.ndarray:
        """Draw face detection boxes."""
        display_frame = frame.copy()
        
        for face in faces:
            x, y, w, h = face['bbox']
            
            # Draw face rectangle
            cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
            # Add face label
            label = f"Face {face['id']}"
            cv2.putText(display_frame, label, (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        return display_frame
    
    def take_face_snapshot(self, frame: np.ndarray, faces: List[Dict[str, Any]], force: bool = False) -> Optional[str]:
        """Take and save face snapshot."""
        try:
            # Create annotated frame
            annotated_frame = self.draw_face_boxes(frame, faces)
            annotated_frame = add_timestamp_overlay(annotated_frame)
            
            # Save image
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            prefix = "manual" if force else "auto"
            filename = f"face_snapshot_{prefix}_{timestamp}.jpg"
            filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
            
            success = cv2.imwrite(filepath, annotated_frame)
            
            if success:
                self.snapshots_taken += 1
                self.logger.info(f"Face snapshot saved: {filename} ({len(faces)} faces)")
                print(f"📸 Snapshot saved: {filename} ({len(faces)} faces)")
                return filepath
            
        except Exception as e:
            self.logger.error(f"Error taking snapshot: {e}")
        
        return None
    
    def send_face_detection_notification(self, faces: List[Dict[str, Any]], image_path: str):
        """Send face detection email notification."""
        try:
            if not self.config.ENABLE_EMAIL_NOTIFICATIONS:
                return
            
            # Create detection details
            face_details = f"Detected {len(faces)} face(s) at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            # Send notification using the existing system
            motion_analysis = {
                'details': f"Face Detection Alert: {face_details}",
                'faces_detected': len(faces),
                'timestamp': datetime.now().isoformat()
            }
            
            ai_analysis = {
                'detections': [f"Face {i+1}: Area {face['area']}" for i, face in enumerate(faces)],
                'confidence': 0.9,
                'type': 'face_detection'
            }
            
            self.notification_system.notify_motion_detected(
                image_path=image_path,
                motion_analysis=motion_analysis,
                ai_analysis=ai_analysis
            )
            
            self.emails_sent += 1
            print(f"📧 Email notification sent ({len(faces)} faces detected)")
            
        except Exception as e:
            self.logger.error(f"Error sending notification: {e}")
            print(f"❌ Failed to send email: {e}")
    
    def send_test_email(self):
        """Send test email notification."""
        try:
            print("📧 Sending test email...")
            
            self.notification_system.notify_system_status(
                "Face Detection System Test",
                "This is a test email from your Face Detection System. System is working correctly!"
            )
            
            print("✅ Test email sent!")
            
        except Exception as e:
            print(f"❌ Test email failed: {e}")

def main():
    """Main function."""
    
    # Example SDP offer
    sample_sdp = """v=0
o=WebRTCClient 123456789 987654321 IN IP4 192.168.1.100
s=Live Face Detection Stream
c=IN IP4 192.168.1.100
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv"""
    
    try:
        # Create and start system
        system = FaceDetectionWithNotifications(sample_sdp)
        system.start_face_detection()
        
    except KeyboardInterrupt:
        print("\n⏹️  System stopped by user")
    except Exception as e:
        print(f"❌ System error: {e}")

if __name__ == "__main__":
    main()
