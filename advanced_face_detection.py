#!/usr/bin/env python3
"""
Advanced Face Detection and Recognition System for WebRTC SDP Streams
Supports face detection, recognition, and detailed facial analysis from SDP offers.
"""
import cv2
import json
import numpy as np
from datetime import datetime
import os
import sys
import time
from typing import List, Dict, Any, Optional, Tuple
import pickle
import base64

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("⚠️  Advanced face recognition not available. Install with: pip install face-recognition")

class AdvancedFaceDetector:
    """Advanced face detection and recognition system."""
    
    def __init__(self, config: Config):
        """Initialize advanced face detector."""
        self.config = config
        self.logger = setup_logger("advanced_face_detector")
        
        # Create face database directory
        self.face_db_dir = os.path.join(self.config.CAPTURE_DIRECTORY, "face_database")
        os.makedirs(self.face_db_dir, exist_ok=True)
        
        # Initialize OpenCV face detectors
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')
        
        # Known faces database
        self.known_face_encodings = []
        self.known_face_names = []
        self.face_database_file = os.path.join(self.face_db_dir, "face_database.pkl")
        
        # Load existing face database
        self.load_face_database()
        
        # Detection settings
        self.face_detection_tolerance = 0.6
        self.face_detection_model = "hog"  # or "cnn" for better accuracy but slower
        
        self.logger.info(f"Advanced face detector initialized with {len(self.known_face_names)} known faces")
    
    def load_face_database(self):
        """Load face database from file."""
        try:
            if os.path.exists(self.face_database_file):
                with open(self.face_database_file, 'rb') as f:
                    data = pickle.load(f)
                    self.known_face_encodings = data.get('encodings', [])
                    self.known_face_names = data.get('names', [])
                self.logger.info(f"Loaded face database with {len(self.known_face_names)} faces")
            else:
                self.logger.info("No existing face database found, starting fresh")
        except Exception as e:
            self.logger.error(f"Error loading face database: {e}")
    
    def save_face_database(self):
        """Save face database to file."""
        try:
            data = {
                'encodings': self.known_face_encodings,
                'names': self.known_face_names
            }
            with open(self.face_database_file, 'wb') as f:
                pickle.dump(data, f)
            self.logger.info(f"Saved face database with {len(self.known_face_names)} faces")
        except Exception as e:
            self.logger.error(f"Error saving face database: {e}")
    
    def detect_faces_opencv(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect faces using OpenCV (fallback method)."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect frontal faces
        frontal_faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
        
        # Detect profile faces
        profile_faces = self.profile_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
        
        faces = []
        face_id = 0
        
        # Process frontal faces
        for (x, y, w, h) in frontal_faces:
            faces.append({
                'id': face_id,
                'bbox': (x, y, w, h),
                'confidence': 0.9,
                'type': 'frontal',
                'center': (x + w//2, y + h//2),
                'area': w * h,
                'name': f'Unknown_Face_{face_id}',
                'recognized': False
            })
            face_id += 1
        
        # Process profile faces (avoid duplicates)
        for (x, y, w, h) in profile_faces:
            # Check if this overlaps with any frontal face
            overlap = False
            for face in faces:
                fx, fy, fw, fh = face['bbox']
                if (abs(x - fx) < 50 and abs(y - fy) < 50):
                    overlap = True
                    break
            
            if not overlap:
                faces.append({
                    'id': face_id,
                    'bbox': (x, y, w, h),
                    'confidence': 0.8,
                    'type': 'profile',
                    'center': (x + w//2, y + h//2),
                    'area': w * h,
                    'name': f'Unknown_Profile_{face_id}',
                    'recognized': False
                })
                face_id += 1
        
        return faces
    
    def detect_and_recognize_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect and recognize faces using advanced models."""
        try:
            if not FACE_RECOGNITION_AVAILABLE:
                return self.detect_faces_opencv(frame)
            
            # Convert BGR to RGB for face_recognition library
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Find face locations and encodings
            face_locations = face_recognition.face_locations(rgb_frame, model=self.face_detection_model)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
            
            faces = []
            
            for i, (face_encoding, face_location) in enumerate(zip(face_encodings, face_locations)):
                # face_location is in (top, right, bottom, left) format
                top, right, bottom, left = face_location
                
                # Convert to (x, y, w, h) format
                x, y, w, h = left, top, right - left, bottom - top
                
                # Initialize face info
                face_info = {
                    'id': i,
                    'bbox': (x, y, w, h),
                    'confidence': 0.95,
                    'type': 'advanced',
                    'center': (x + w//2, y + h//2),
                    'area': w * h,
                    'encoding': face_encoding.tolist(),
                    'recognized': False,
                    'name': f'Unknown_{i}',
                    'match_distance': None
                }
                
                # Try to recognize the face
                if self.known_face_encodings:
                    matches = face_recognition.compare_faces(
                        self.known_face_encodings, 
                        face_encoding, 
                        tolerance=self.face_detection_tolerance
                    )
                    
                    # Calculate distances to all known faces
                    face_distances = face_recognition.face_distance(self.known_face_encodings, face_encoding)
                    
                    # Find best match
                    if matches and len(face_distances) > 0:
                        best_match_index = np.argmin(face_distances)
                        if matches[best_match_index]:
                            face_info['recognized'] = True
                            face_info['name'] = self.known_face_names[best_match_index]
                            face_info['match_distance'] = float(face_distances[best_match_index])
                
                faces.append(face_info)
            
            return faces
            
        except Exception as e:
            self.logger.error(f"Error in advanced face detection: {e}")
            # Fallback to OpenCV
            return self.detect_faces_opencv(frame)
    
    def add_face_to_database(self, frame: np.ndarray, face_info: Dict[str, Any], name: str):
        """Add a new face to the database."""
        try:
            if not FACE_RECOGNITION_AVAILABLE or 'encoding' not in face_info:
                self.logger.warning("Cannot add face to database without encoding")
                return False
            
            # Add to known faces
            self.known_face_encodings.append(np.array(face_info['encoding']))
            self.known_face_names.append(name)
            
            # Save face image
            x, y, w, h = face_info['bbox']
            face_image = frame[y:y+h, x:x+w]
            
            face_filename = f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            face_filepath = os.path.join(self.face_db_dir, face_filename)
            
            cv2.imwrite(face_filepath, face_image)
            
            # Save database
            self.save_face_database()
            
            self.logger.info(f"Added new face to database: {name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding face to database: {e}")
            return False
    
    def draw_face_annotations(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> np.ndarray:
        """Draw detailed face annotations."""
        annotated_frame = frame.copy()
        
        for face in faces:
            x, y, w, h = face['bbox']
            
            # Choose color based on recognition status
            if face.get('recognized', False):
                color = (0, 255, 0)  # Green for recognized
                label = face['name']
                if face.get('match_distance') is not None:
                    label += f" ({face['match_distance']:.2f})"
            else:
                color = (0, 0, 255)  # Red for unknown
                label = face['name']
            
            # Draw face rectangle
            cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), color, 2)
            
            # Add label background
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(annotated_frame, (x, y-30), (x + label_size[0], y), color, -1)
            
            # Add label text
            cv2.putText(annotated_frame, label, (x, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Add confidence/type info
            info = f"{face['type']} ({face['confidence']:.2f})"
            cv2.putText(annotated_frame, info, (x, y+h+20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        return annotated_frame

class SDPFaceDetectionSystem:
    """Complete SDP-based face detection system."""
    
    def __init__(self, sdp_offer: str):
        """Initialize with SDP offer."""
        self.sdp_offer = sdp_offer
        self.config = Config()
        self.config.create_directories()
        
        self.logger = setup_logger("sdp_face_system", log_dir=self.config.LOG_DIRECTORY)
        self.face_detector = AdvancedFaceDetector(self.config)
        
        # Statistics
        self.total_frames = 0
        self.faces_detected = 0
        self.snapshots_taken = 0
        self.last_snapshot_time = 0
        self.snapshot_interval = 3  # seconds between snapshots
        self.start_time = time.time()
        
        self.logger.info("SDP Face Detection System initialized")
    
    def process_sdp_offer(self) -> Dict[str, Any]:
        """Process the SDP offer and return response."""
        self.logger.info("Processing SDP offer for face detection")
        
        # Parse SDP offer (simplified)
        lines = self.sdp_offer.strip().split('\n')
        video_info = {}
        
        for line in lines:
            if line.startswith('m=video'):
                video_info['media'] = 'video'
            elif line.startswith('a=rtpmap:'):
                if 'H264' in line:
                    video_info['codec'] = 'H264'
                elif 'VP8' in line:
                    video_info['codec'] = 'VP8'
        
        # Generate response
        response = {
            "status": "success",
            "type": "answer",
            "message": "Face detection system ready to receive video stream",
            "capabilities": {
                "face_detection": True,
                "face_recognition": FACE_RECOGNITION_AVAILABLE,
                "face_database": len(self.face_detector.known_face_names),
                "snapshot_interval": f"{self.snapshot_interval} seconds",
                "supported_codecs": ["H264", "VP8", "VP9"]
            },
            "sdp_answer": self.generate_sdp_answer()
        }
        
        return response
    
    def generate_sdp_answer(self) -> str:
        """Generate SDP answer for face detection."""
        timestamp = int(time.time())
        
        sdp_answer = f"""v=0
o=FaceDetectionSystem {timestamp} {timestamp} IN IP4 127.0.0.1
s=Face Detection Session
c=IN IP4 127.0.0.1
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv
a=ice-ufrag:FDSa
a=ice-pwd:FaceDetectionSystemPassword123
a=fingerprint:sha-256 11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF
a=setup:passive
a=mid:video
a=rtcp-mux"""
        
        return sdp_answer
    
    def start_face_detection_simulation(self):
        """Start face detection using Google Nest cam from SDP offer."""
        self.logger.info("Starting face detection with Google Nest cam from SDP offer")
        
        # Parse SDP offer to get video stream information
        video_source = self.parse_video_source_from_sdp()
        
        if video_source is None:
            print("❌ Cannot proceed without a valid Google Nest cam URL")
            print("💡 Please update your config/.env file with NEST_CAM_URL=<your_camera_url>")
            return
        
        print(f"🔗 Connecting to Google Nest cam: {video_source}")
        cap = cv2.VideoCapture(video_source)
        
        # Set some properties for better connection to IP cameras
        if isinstance(video_source, str) and ('http' in video_source or 'rtsp' in video_source):
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer size for real-time streaming
            cap.set(cv2.CAP_PROP_FPS, 30)  # Set frame rate
        
        if not cap.isOpened():
            self.logger.error(f"Cannot open Google Nest cam: {video_source}")
            print(f"❌ Cannot connect to Google Nest cam: {video_source}")
            print("💡 Please check:")
            print("   - Camera URL is correct")
            print("   - Camera is online and accessible")
            print("   - Network connectivity")
            print("   - Authentication credentials (if required)")
            return
        
        print("✅ Successfully connected to Google Nest cam!")
        print("👤 Face Detection Active with Google Nest Cam!")
        print("=" * 50)
        print("📹 Processing live feed from Google Nest cam")
        print("🔍 Advanced face detection and recognition")
        print("📸 Auto-snapshots when faces detected")
        print("📋 Commands:")
        print("   'q' - Quit")
        print("   's' - Manual snapshot")
        print("   'a' - Add face to database (when face detected)")
        print("   'r' - Reset face database")
        print("   'c' - Show current statistics")
        print()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                self.logger.warning("Failed to read frame from Google Nest cam")
                print("⚠️  Lost connection to camera, retrying...")
                time.sleep(1)  # Wait before retrying
                continue
            
            self.total_frames += 1
            
            # Detect and recognize faces
            faces = self.face_detector.detect_and_recognize_faces(frame)
            
            if faces:
                self.faces_detected += 1
                current_time = time.time()
                
                # Auto-snapshot when faces detected
                if current_time - self.last_snapshot_time >= self.snapshot_interval:
                    self.take_snapshot(frame, faces, "auto")
                    self.last_snapshot_time = current_time
            
            # Draw annotations
            display_frame = self.face_detector.draw_face_annotations(frame, faces)
            
            # Add system status overlay
            status_lines = [
                f"Google Nest Cam - Frames: {self.total_frames} | Faces: {self.faces_detected} | Snapshots: {self.snapshots_taken}",
                f"Known faces: {len(self.face_detector.known_face_names)}",
                f"Current faces: {len(faces)} | Source: Google Nest Cam"
            ]
            
            # Add black background for status text
            for i, status in enumerate(status_lines):
                text_size = cv2.getTextSize(status, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                cv2.rectangle(display_frame, (5, 20 + i*30), (text_size[0] + 10, 50 + i*30), (0, 0, 0), -1)
                cv2.putText(display_frame, status, (10, 40 + i*30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Show the frame
            cv2.imshow('Google Nest Cam - Face Detection System', display_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                self.take_snapshot(frame, faces, "manual")
            elif key == ord('a') and faces:
                self.add_face_interactive(frame, faces)
            elif key == ord('r'):
                self.reset_face_database()
            elif key == ord('c'):
                self.show_statistics()
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Final statistics
        print(f"\n📊 Google Nest Cam Session Statistics:")
        print(f"   Total frames processed: {self.total_frames}")
        print(f"   Face detections: {self.faces_detected}")
        print(f"   Snapshots taken: {self.snapshots_taken}")
        print(f"   Detection rate: {(self.faces_detected/max(self.total_frames,1)*100):.1f}%")
        print(f"   Known faces in database: {len(self.face_detector.known_face_names)}")
        print(f"   Camera source: {video_source}")
    
    def parse_video_source_from_sdp(self) -> str:
        """Parse video source from SDP offer or use Google Nest API."""
        try:
            # First, check if SDP contains a direct video URL
            lines = self.sdp_offer.strip().split('\n')
            for line in lines:
                if 'rtsp://' in line or 'http://' in line:
                    # Extract URL from SDP
                    if '://' in line:
                        url_parts = line.split('://')
                        if len(url_parts) >= 2:
                            url_match = url_parts[0] + '://' + url_parts[1].split()[0]
                            self.logger.info(f"Found video URL in SDP: {url_match}")
                            return url_match
            
            # Check config for Google Nest API or direct cam URL
            if hasattr(self.config, 'NEST_CAM_URL') and self.config.NEST_CAM_URL:
                nest_url = self.config.NEST_CAM_URL
                
                # Check if it's a Google Nest API URL
                if 'smartdevicemanagement.googleapis.com' in nest_url:
                    print("📡 Detected Google Nest API configuration")
                    return self.get_nest_api_stream()
                elif nest_url != "0" and nest_url != "PLEASE_PROVIDE_YOUR_NEST_CAM_URL":
                    # Direct camera URL
                    self.logger.info(f"Using direct camera URL from config: {nest_url}")
                    return nest_url
            
            # If no URL found, ask user for Google Nest cam URL
            print("📹 No Google Nest cam URL found in SDP offer or config.")
            print("Please provide your Google Nest cam information:")
            print("Examples:")
            print("  1. Direct RTSP: rtsp://username:password@camera-ip:554/stream")
            print("  2. Direct HTTP: http://camera-ip:8080/video")
            print("  3. Google Nest API: (already configured in .env)")
            print()
            
            user_input = input("Enter your camera URL (or 'api' to use Google Nest API): ").strip()
            if user_input.lower() == 'api':
                return self.get_nest_api_stream()
            elif user_input and user_input != "0":
                self.logger.info(f"Using user-provided camera URL: {user_input}")
                self.save_nest_cam_url_to_config(user_input)
                return user_input
            else:
                print("❌ No valid camera URL provided")
                return None
                
        except Exception as e:
            self.logger.error(f"Error parsing video source: {e}")
            return None
    
    def get_nest_api_stream(self) -> Optional[str]:
        """Get video stream from Google Nest API."""
        try:
            # Import the Google Nest API handler
            import sys
            import os
            sys.path.append(os.path.dirname(__file__))
            from google_nest_api import create_nest_api_video_source
            
            if not hasattr(self.config, 'NEST_ACCESS_TOKEN'):
                print("❌ Google Nest access token not found in config")
                return None
            
            api_url = self.config.NEST_CAM_URL
            access_token = self.config.NEST_ACCESS_TOKEN
            
            print("🔄 Connecting to Google Nest API...")
            rtsp_url = create_nest_api_video_source(api_url, access_token)
            
            if rtsp_url:
                print("✅ Successfully connected to Google Nest camera")
                return rtsp_url
            else:
                print("❌ Failed to get stream from Google Nest API")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting Nest API stream: {e}")
            print(f"❌ Google Nest API error: {e}")
            return None
    
    def save_nest_cam_url_to_config(self, url: str):
        """Save the Google Nest cam URL to config file."""
        try:
            config_file = os.path.join(os.path.dirname(__file__), 'config', '.env')
            if os.path.exists(config_file):
                # Read current config
                with open(config_file, 'r') as f:
                    lines = f.readlines()
                
                # Update NEST_CAM_URL line
                updated = False
                for i, line in enumerate(lines):
                    if line.startswith('NEST_CAM_URL='):
                        lines[i] = f'NEST_CAM_URL={url}\n'
                        updated = True
                        break
                
                if updated:
                    # Write back to file
                    with open(config_file, 'w') as f:
                        f.writelines(lines)
                    self.logger.info(f"Updated config with Google Nest cam URL: {url}")
                    print(f"✅ Saved Google Nest cam URL to config: {url}")
                
        except Exception as e:
            self.logger.error(f"Error saving to config: {e}")
    
    def show_statistics(self):
        """Show current session statistics."""
        print(f"\n📊 Current Session Statistics:")
        print(f"   Runtime: {time.time() - self.start_time:.1f} seconds")
        print(f"   Total frames: {self.total_frames}")
        print(f"   Face detections: {self.faces_detected}")
        print(f"   Snapshots taken: {self.snapshots_taken}")
        print(f"   Known faces: {len(self.face_detector.known_face_names)}")
        if self.total_frames > 0:
            print(f"   Detection rate: {(self.faces_detected/self.total_frames*100):.1f}%")
        print()
    
    def take_snapshot(self, frame: np.ndarray, faces: List[Dict[str, Any]], snapshot_type: str):
        """Take and save a snapshot."""
        try:
            # Create annotated frame
            annotated_frame = self.face_detector.draw_face_annotations(frame, faces)
            annotated_frame = add_timestamp_overlay(annotated_frame)
            
            # Save snapshot
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"face_snapshot_{snapshot_type}_{timestamp}.jpg"
            filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
            
            success = cv2.imwrite(filepath, annotated_frame)
            
            if success:
                self.snapshots_taken += 1
                self.logger.info(f"Snapshot saved: {filename}")
                print(f"📸 {snapshot_type.title()} snapshot saved: {filename}")
                
                # Log face details
                for face in faces:
                    details = f"   Face: {face['name']}"
                    if face.get('recognized'):
                        details += f" (Recognized, distance: {face.get('match_distance', 'N/A')})"
                    print(details)
            
        except Exception as e:
            self.logger.error(f"Error taking snapshot: {e}")
    
    def add_face_interactive(self, frame: np.ndarray, faces: List[Dict[str, Any]]):
        """Interactively add a face to the database."""
        try:
            if not faces:
                print("❌ No faces detected to add")
                return
            
            print(f"\n👤 Add Face to Database")
            print(f"Detected {len(faces)} face(s):")
            
            for i, face in enumerate(faces):
                status = "Recognized" if face.get('recognized') else "Unknown"
                print(f"   {i+1}. {face['name']} ({status})")
            
            try:
                choice = int(input("Select face number to add (0 to cancel): "))
                if choice == 0:
                    return
                
                if 1 <= choice <= len(faces):
                    selected_face = faces[choice - 1]
                    
                    name = input("Enter name for this face: ").strip()
                    if name:
                        success = self.face_detector.add_face_to_database(frame, selected_face, name)
                        if success:
                            print(f"✅ Added {name} to face database")
                        else:
                            print(f"❌ Failed to add {name} to database")
                    else:
                        print("❌ No name provided")
                else:
                    print("❌ Invalid selection")
            
            except (ValueError, KeyboardInterrupt):
                print("❌ Cancelled")
        
        except Exception as e:
            self.logger.error(f"Error in interactive face addition: {e}")
    
    def reset_face_database(self):
        """Reset the face database."""
        try:
            confirm = input("⚠️  Reset face database? This will delete all known faces. (y/N): ")
            if confirm.lower() == 'y':
                self.face_detector.known_face_encodings = []
                self.face_detector.known_face_names = []
                self.face_detector.save_face_database()
                print("✅ Face database reset")
            else:
                print("❌ Reset cancelled")
        except Exception as e:
            self.logger.error(f"Error resetting database: {e}")

def main():
    """Main function."""
    print("👤 Google Nest Cam Face Detection System")
    print("=" * 50)
    
    # Get SDP offer
    if len(sys.argv) > 1:
        # Read from file
        try:
            with open(sys.argv[1], 'r') as f:
                sdp_offer = f.read().strip()
            print(f"📁 Reading SDP offer from: {sys.argv[1]}")
        except FileNotFoundError:
            print(f"❌ File not found: {sys.argv[1]}")
            return
    else:
        # Prompt user for SDP offer
        print("📝 Please provide your Google Nest Cam SDP offer:")
        print("You can either:")
        print("1. Paste the SDP offer directly")
        print("2. Press Enter to use example SDP")
        print("3. Save SDP to a file and run: python advanced_face_detection.py <file>")
        print()
        
        user_input = input("Paste your SDP offer (or press Enter for example): ").strip()
        
        if user_input:
            sdp_offer = user_input
            print("✅ Using your provided SDP offer")
        else:
            # Use example SDP offer that includes Google Nest cam simulation
            sdp_offer = """v=0
o=GoogleNestCam 123456789 987654321 IN IP4 192.168.1.100
s=Google Nest Cam Live Stream
c=IN IP4 192.168.1.100
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=fmtp:96 profile-level-id=42e01f
a=sendrecv
a=ice-ufrag:nestcam
a=ice-pwd:google-nest-cam-password
a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99
a=setup:actpass
a=mid:video
a=rtcp-mux"""
            print("📝 Using example Google Nest Cam SDP offer")
    
    # Create face detection system
    system = SDPFaceDetectionSystem(sdp_offer)
    
    # Process SDP offer
    response = system.process_sdp_offer()
    
    print("\n📋 SDP Processing Result:")
    print(f"   Status: {response['status']}")
    print(f"   Message: {response['message']}")
    
    if 'capabilities' in response:
        print("🔧 Capabilities:")
        for key, value in response['capabilities'].items():
            print(f"   • {key}: {value}")
    
    print("\n📤 SDP Answer generated successfully!")
    print("🎮 Starting Google Nest Cam processing...")
    print()
    
    # Start face detection with Google Nest cam
    system.start_face_detection_simulation()

if __name__ == "__main__":
    main()
