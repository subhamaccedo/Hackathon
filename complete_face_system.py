#!/usr/bin/env python3
"""
Complete Face Detection System with Database Comparison and Email Notifications
Processes WebRTC SDP offers, detects faces, compares with database, and sends email alerts.
"""
import cv2
import json
import numpy as np
from datetime import datetime
import os
import sys
import time
import base64
import pickle
from typing import Dict, Any, List, Optional, Tuple
import threading
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from email.mime.base import MimeBase
from email import encoders
from http.server import HTTPServer, BaseHTTPRequestHandler
import queue

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
    print("✅ Advanced face recognition available")
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("⚠️  Using basic face detection (install face_recognition for advanced features)")

class FaceDatabase:
    """Face database management with comparison capabilities."""
    
    def __init__(self, database_path: str):
        """Initialize face database."""
        self.database_path = database_path
        self.encodings_file = os.path.join(database_path, "face_encodings.pkl")
        self.metadata_file = os.path.join(database_path, "face_metadata.json")
        
        # Create database directory
        os.makedirs(database_path, exist_ok=True)
        
        # Face data
        self.known_encodings = []
        self.known_names = []
        self.face_metadata = {}
        
        # Load existing database
        self.load_database()
        
        self.logger = setup_logger("face_database")
        self.logger.info(f"Face database initialized with {len(self.known_names)} known faces")
    
    def load_database(self):
        """Load face database from files."""
        try:
            # Load encodings
            if os.path.exists(self.encodings_file):
                with open(self.encodings_file, 'rb') as f:
                    data = pickle.load(f)
                    self.known_encodings = data.get('encodings', [])
                    self.known_names = data.get('names', [])
            
            # Load metadata
            if os.path.exists(self.metadata_file):
                with open(self.metadata_file, 'r') as f:
                    self.face_metadata = json.load(f)
            
        except Exception as e:
            print(f"Error loading database: {e}")
    
    def save_database(self):
        """Save face database to files."""
        try:
            # Save encodings
            with open(self.encodings_file, 'wb') as f:
                pickle.dump({
                    'encodings': self.known_encodings,
                    'names': self.known_names
                }, f)
            
            # Save metadata
            with open(self.metadata_file, 'w') as f:
                json.dump(self.face_metadata, f, indent=2)
            
        except Exception as e:
            print(f"Error saving database: {e}")
    
    def add_face(self, encoding: np.ndarray, name: str, image_path: str, metadata: Dict = None):
        """Add a new face to the database."""
        try:
            self.known_encodings.append(encoding)
            self.known_names.append(name)
            
            # Add metadata
            face_id = len(self.known_names) - 1
            self.face_metadata[name] = {
                'id': face_id,
                'name': name,
                'image_path': image_path,
                'added_date': datetime.now().isoformat(),
                'metadata': metadata or {}
            }
            
            self.save_database()
            self.logger.info(f"Added face to database: {name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding face: {e}")
            return False
    
    def compare_face(self, encoding: np.ndarray, tolerance: float = 0.6) -> Dict[str, Any]:
        """Compare a face encoding with the database."""
        try:
            if not self.known_encodings:
                return {
                    'match_found': False,
                    'confidence': 0.0,
                    'name': 'Unknown',
                    'distance': None
                }
            
            # Calculate distances
            distances = face_recognition.face_distance(self.known_encodings, encoding)
            
            # Find best match
            min_distance_idx = np.argmin(distances)
            min_distance = distances[min_distance_idx]
            
            if min_distance <= tolerance:
                name = self.known_names[min_distance_idx]
                confidence = (1 - min_distance) * 100  # Convert to percentage
                
                return {
                    'match_found': True,
                    'confidence': confidence,
                    'name': name,
                    'distance': min_distance,
                    'metadata': self.face_metadata.get(name, {})
                }
            else:
                return {
                    'match_found': False,
                    'confidence': 0.0,
                    'name': 'Unknown',
                    'distance': min_distance
                }
                
        except Exception as e:
            self.logger.error(f"Error comparing face: {e}")
            return {
                'match_found': False,
                'confidence': 0.0,
                'name': 'Error',
                'distance': None
            }

class EmailNotifier:
    """Email notification system for face detection alerts."""
    
    def __init__(self, config: Config):
        """Initialize email notifier."""
        self.config = config
        self.logger = setup_logger("email_notifier")
        
        self.smtp_server = config.EMAIL_SMTP_SERVER
        self.smtp_port = config.EMAIL_SMTP_PORT
        self.email_from = config.EMAIL_FROM
        self.email_password = config.EMAIL_PASSWORD
        self.email_to = config.EMAIL_TO
        
        self.logger.info(f"Email notifier initialized - will send to {self.email_to}")
    
    def send_face_detection_alert(self, detection_data: Dict[str, Any], image_path: str = None):
        """Send face detection alert email."""
        try:
            # Create message
            msg = MimeMultipart()
            msg['From'] = self.email_from
            msg['To'] = self.email_to
            msg['Subject'] = "🚨 Face Detection Alert"
            
            # Email body
            faces_count = detection_data.get('faces_detected', 0)
            timestamp = detection_data.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            
            body = f"""
Face Detection Alert

📅 Timestamp: {timestamp}
👤 Faces Detected: {faces_count}

Face Details:
"""
            
            # Add face details
            for i, face in enumerate(detection_data.get('faces', []), 1):
                match_info = face.get('comparison', {})
                if match_info.get('match_found'):
                    body += f"""
Face {i}:
  • Name: {match_info.get('name', 'Unknown')}
  • Confidence: {match_info.get('confidence', 0):.1f}%
  • Status: ✅ RECOGNIZED
  • Distance: {match_info.get('distance', 'N/A')}
"""
                else:
                    body += f"""
Face {i}:
  • Name: Unknown Person
  • Status: ❌ NOT RECOGNIZED
  • Requires Review: Yes
"""
            
            body += f"""

System Information:
• Detection Method: Advanced Face Recognition
• Database Size: {detection_data.get('database_size', 0)} known faces
• Image Saved: {image_path or 'Not specified'}

This is an automated alert from your Face Detection System.
"""
            
            msg.attach(MimeText(body, 'plain'))
            
            # Attach image if provided
            if image_path and os.path.exists(image_path):
                try:
                    with open(image_path, "rb") as attachment:
                        part = MimeBase('application', 'octet-stream')
                        part.set_payload(attachment.read())
                    
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {os.path.basename(image_path)}'
                    )
                    msg.attach(part)
                except Exception as e:
                    self.logger.error(f"Error attaching image: {e}")
            
            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_from, self.email_password)
            text = msg.as_string()
            server.sendmail(self.email_from, self.email_to, text)
            server.quit()
            
            self.logger.info(f"Face detection alert sent to {self.email_to}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending email: {e}")
            return False

class CompleteFaceDetectionSystem:
    """Complete face detection system with database comparison and notifications."""
    
    def __init__(self):
        """Initialize the complete face detection system."""
        self.config = Config()
        self.config.create_directories()
        
        # Setup logging
        self.logger = setup_logger("complete_face_system", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize components
        face_db_path = os.path.join(self.config.CAPTURE_DIRECTORY, "face_database")
        self.face_database = FaceDatabase(face_db_path)
        self.email_notifier = EmailNotifier(self.config) if self.config.ENABLE_EMAIL_NOTIFICATIONS else None
        
        # Face detection
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # System state
        self.is_running = False
        self.webcam = None
        self.detection_queue = queue.Queue()
        self.last_notification = 0
        self.notification_cooldown = 30  # seconds between notifications
        
        self.logger.info("Complete Face Detection System initialized")
    
    def process_sdp_offer(self, sdp_offer: str) -> Dict[str, Any]:
        """Process SDP offer and return response."""
        try:
            self.logger.info("Processing SDP offer for complete face detection")
            
            # Basic SDP validation
            lines = sdp_offer.strip().split('\n')
            has_video = any('m=video' in line for line in lines)
            
            if not has_video:
                return {
                    "status": "error",
                    "message": "No video stream found in SDP offer"
                }
            
            # Generate response
            response = {
                "status": "success",
                "type": "answer",
                "message": "Complete face detection system ready",
                "capabilities": {
                    "face_detection": True,
                    "face_recognition": FACE_RECOGNITION_AVAILABLE,
                    "database_comparison": True,
                    "email_notifications": self.config.ENABLE_EMAIL_NOTIFICATIONS,
                    "database_size": len(self.face_database.known_names),
                    "notification_email": self.config.EMAIL_TO if self.config.ENABLE_EMAIL_NOTIFICATIONS else None
                },
                "sdp_answer": self.generate_sdp_answer()
            }
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing SDP offer: {e}")
            return {
                "status": "error",
                "message": f"Failed to process SDP: {e}"
            }
    
    def generate_sdp_answer(self) -> str:
        """Generate SDP answer."""
        timestamp = int(time.time())
        
        return f"""v=0
o=CompleteFaceSystem {timestamp} {timestamp} IN IP4 127.0.0.1
s=Complete Face Detection Session
c=IN IP4 127.0.0.1
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv
a=ice-ufrag:face
a=ice-pwd:complete-face-detection
a=fingerprint:sha-256 11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF
a=setup:passive
a=mid:video
a=rtcp-mux"""
    
    def start_detection(self) -> bool:
        """Start face detection with webcam."""
        try:
            if self.is_running:
                return True
            
            # Open webcam
            self.webcam = cv2.VideoCapture(0)
            if not self.webcam.isOpened():
                self.logger.error("Cannot open webcam")
                return False
            
            self.is_running = True
            
            # Start detection thread
            detection_thread = threading.Thread(target=self._detection_loop, daemon=True)
            detection_thread.start()
            
            # Start notification processor
            notification_thread = threading.Thread(target=self._notification_processor, daemon=True)
            notification_thread.start()
            
            self.logger.info("Complete face detection started")
            print("🎥 Face Detection with Database Comparison Active!")
            print("=" * 50)
            print(f"📧 Email notifications: {self.config.ENABLE_EMAIL_NOTIFICATIONS}")
            print(f"📊 Database size: {len(self.face_database.known_names)} known faces")
            print(f"📧 Notification email: {self.config.EMAIL_TO}")
            print("Press Ctrl+C to stop")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting detection: {e}")
            return False
    
    def _detection_loop(self):
        """Main detection loop."""
        frame_count = 0
        last_snapshot = 0
        
        print("\n🔍 Detection loop started...")
        
        while self.is_running and self.webcam and self.webcam.isOpened():
            ret, frame = self.webcam.read()
            if not ret:
                continue
            
            frame_count += 1
            
            # Process every 5th frame to reduce CPU load
            if frame_count % 5 == 0:
                current_time = time.time()
                
                # Detect faces
                faces = self.detect_and_compare_faces(frame)
                
                if faces and (current_time - last_snapshot) > 3:  # 3 seconds between snapshots
                    # Take snapshot and queue for notification
                    snapshot_data = self.take_face_snapshot(frame, faces)
                    if snapshot_data:
                        self.detection_queue.put(snapshot_data)
                        last_snapshot = current_time
                        
                        print(f"📸 Snapshot taken: {len(faces)} faces detected")
                        for face in faces:
                            comparison = face.get('comparison', {})
                            if comparison.get('match_found'):
                                print(f"  ✅ {comparison.get('name')} ({comparison.get('confidence', 0):.1f}%)")
                            else:
                                print(f"  ❓ Unknown person")
            
            time.sleep(0.1)
    
    def detect_and_compare_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect faces and compare with database."""
        try:
            faces = []
            
            if FACE_RECOGNITION_AVAILABLE:
                # Advanced face detection and recognition
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_frame)
                face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
                
                for i, (face_encoding, face_location) in enumerate(zip(face_encodings, face_locations)):
                    top, right, bottom, left = face_location
                    x, y, w, h = left, top, right - left, bottom - top
                    
                    # Compare with database
                    comparison_result = self.face_database.compare_face(face_encoding)
                    
                    face_info = {
                        'id': i,
                        'bbox': [x, y, w, h],
                        'encoding': face_encoding,
                        'comparison': comparison_result
                    }
                    
                    faces.append(face_info)
            
            else:
                # Basic face detection
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                detected_faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
                
                for i, (x, y, w, h) in enumerate(detected_faces):
                    face_info = {
                        'id': i,
                        'bbox': [x, y, w, h],
                        'comparison': {
                            'match_found': False,
                            'name': 'Unknown (Basic Detection)',
                            'confidence': 0.0
                        }
                    }
                    faces.append(face_info)
            
            return faces
            
        except Exception as e:
            self.logger.error(f"Error in face detection: {e}")
            return []
    
    def take_face_snapshot(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Take snapshot with face annotations."""
        try:
            # Draw face boxes and labels
            annotated_frame = frame.copy()
            
            for face in faces:
                x, y, w, h = face['bbox']
                comparison = face.get('comparison', {})
                
                # Choose color based on recognition
                if comparison.get('match_found'):
                    color = (0, 255, 0)  # Green for recognized
                    label = f"{comparison.get('name', 'Unknown')} ({comparison.get('confidence', 0):.1f}%)"
                else:
                    color = (0, 0, 255)  # Red for unknown
                    label = "Unknown Person"
                
                # Draw rectangle and label
                cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), color, 2)
                cv2.putText(annotated_frame, label, (x, y-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Add timestamp
            annotated_frame = add_timestamp_overlay(annotated_frame)
            
            # Save image
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"face_detection_{timestamp}.jpg"
            filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
            
            success = cv2.imwrite(filepath, annotated_frame)
            
            if success:
                snapshot_data = {
                    'timestamp': timestamp,
                    'filename': filename,
                    'filepath': filepath,
                    'faces_detected': len(faces),
                    'faces': faces,
                    'database_size': len(self.face_database.known_names)
                }
                
                self.logger.info(f"Face snapshot saved: {filename}")
                return snapshot_data
            
        except Exception as e:
            self.logger.error(f"Error taking snapshot: {e}")
        
        return None
    
    def _notification_processor(self):
        """Process notifications in background."""
        while self.is_running:
            try:
                # Wait for detection data
                if not self.detection_queue.empty():
                    detection_data = self.detection_queue.get()
                    current_time = time.time()
                    
                    # Check cooldown period
                    if current_time - self.last_notification > self.notification_cooldown:
                        # Send email notification
                        if self.email_notifier:
                            success = self.email_notifier.send_face_detection_alert(
                                detection_data, 
                                detection_data.get('filepath')
                            )
                            if success:
                                self.last_notification = current_time
                                print(f"📧 Email notification sent to {self.config.EMAIL_TO}")
                            else:
                                print("❌ Failed to send email notification")
                
                time.sleep(1)
                
            except Exception as e:
                self.logger.error(f"Error in notification processor: {e}")
                time.sleep(5)
    
    def stop_detection(self):
        """Stop face detection."""
        self.is_running = False
        if self.webcam:
            self.webcam.release()
        cv2.destroyAllWindows()
        self.logger.info("Face detection stopped")

def main():
    """Main function."""
    print("👤 Complete Face Detection System with Database Comparison")
    print("=" * 60)
    
    # Example SDP offer
    sample_sdp = """v=0
o=WebRTCClient 123456789 987654321 IN IP4 192.168.1.100
s=Live Face Detection with Database
c=IN IP4 192.168.1.100
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv"""
    
    try:
        # Create system
        system = CompleteFaceDetectionSystem()
        
        # Process SDP offer
        print("📝 Processing SDP offer...")
        response = system.process_sdp_offer(sample_sdp)
        
        print("📋 SDP Processing Result:")
        print(f"   Status: {response['status']}")
        print(f"   Message: {response['message']}")
        
        if 'capabilities' in response:
            caps = response['capabilities']
            print("🔧 System Capabilities:")
            for key, value in caps.items():
                print(f"   • {key}: {value}")
        
        print("\n🚀 Starting face detection...")
        
        # Start detection
        if system.start_detection():
            # Keep running until interrupted
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n⏹️  Stopping system...")
                system.stop_detection()
                print("✅ System stopped")
        else:
            print("❌ Failed to start detection")
    
    except Exception as e:
        print(f"❌ System error: {e}")

if __name__ == "__main__":
    main()
