#!/usr/bin/env python3
"""
Face Recognition System with Known Faces Database
Identifies people from a folder of known faces and sends email notifications.
"""
import cv2
import os
import json
import numpy as np
from datetime import datetime
import pickle
from typing import List, Dict, Any, Optional, Tuple
import sys
import time
import threading

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay
from src.notification_system import NotificationSystem

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("⚠️  Installing face_recognition library...")

class KnownFaceDatabase:
    """Database for managing known faces from folder."""
    
    def __init__(self, config: Config):
        """Initialize known faces database."""
        self.config = config
        self.logger = setup_logger("face_database")
        
        # Database paths
        self.known_faces_dir = os.path.join(self.config.BASE_DIR, "data", "known_faces")
        self.database_file = os.path.join(self.known_faces_dir, "face_encodings.pkl")
        
        # Create directories
        os.makedirs(self.known_faces_dir, exist_ok=True)
        
        # Face data
        self.known_encodings = []
        self.known_names = []
        self.known_image_paths = []
        
        # Load database
        self.load_known_faces()
        
        self.logger.info(f"Known faces database initialized with {len(self.known_names)} people")
    
    def load_known_faces(self):
        """Load known faces from images in the folder."""
        try:
            self.logger.info("Loading known faces from folder...")
            
            if not FACE_RECOGNITION_AVAILABLE:
                self.logger.warning("Face recognition not available - using basic detection only")
                return
            
            # Clear existing data
            self.known_encodings = []
            self.known_names = []
            self.known_image_paths = []
            
            # Supported image formats
            image_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff')
            
            # Process all images in known_faces directory
            for filename in os.listdir(self.known_faces_dir):
                if filename.lower().endswith(image_extensions):
                    image_path = os.path.join(self.known_faces_dir, filename)
                    
                    # Extract person name from filename (remove extension)
                    person_name = os.path.splitext(filename)[0]
                    
                    # Load and encode face
                    encoding = self.encode_face_from_image(image_path, person_name)
                    
                    if encoding is not None:
                        self.known_encodings.append(encoding)
                        self.known_names.append(person_name)
                        self.known_image_paths.append(image_path)
                        self.logger.info(f"Loaded face for: {person_name}")
            
            # Save encodings to cache file
            self.save_encodings_cache()
            
            self.logger.info(f"Successfully loaded {len(self.known_names)} known faces")
            
        except Exception as e:
            self.logger.error(f"Error loading known faces: {e}")
    
    def encode_face_from_image(self, image_path: str, person_name: str) -> Optional[np.ndarray]:
        """Encode face from image file."""
        try:
            # Load image
            image = face_recognition.load_image_file(image_path)
            
            # Find face locations
            face_locations = face_recognition.face_locations(image)
            
            if not face_locations:
                self.logger.warning(f"No face found in image: {person_name}")
                return None
            
            if len(face_locations) > 1:
                self.logger.warning(f"Multiple faces found in {person_name}, using first one")
            
            # Get face encoding
            face_encodings = face_recognition.face_encodings(image, face_locations)
            
            if face_encodings:
                return face_encodings[0]
            else:
                self.logger.warning(f"Could not encode face for: {person_name}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error encoding face for {person_name}: {e}")
            return None
    
    def save_encodings_cache(self):
        """Save encodings to cache file for faster loading."""
        try:
            cache_data = {
                'encodings': self.known_encodings,
                'names': self.known_names,
                'image_paths': self.known_image_paths,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(self.database_file, 'wb') as f:
                pickle.dump(cache_data, f)
            
            self.logger.info("Face encodings cache saved")
            
        except Exception as e:
            self.logger.error(f"Error saving encodings cache: {e}")
    
    def identify_face(self, face_encoding: np.ndarray, tolerance: float = 0.6) -> Tuple[str, float]:
        """
        Identify a face by comparing with known faces.
        
        Returns:
            Tuple of (name, confidence_distance)
        """
        try:
            if not self.known_encodings:
                return "unknown", 1.0
            
            # Compare with all known faces
            distances = face_recognition.face_distance(self.known_encodings, face_encoding)
            
            # Find best match
            min_distance_index = np.argmin(distances)
            min_distance = distances[min_distance_index]
            
            # Check if match is within tolerance
            if min_distance <= tolerance:
                name = self.known_names[min_distance_index]
                return name, min_distance
            else:
                return "unknown", min_distance
                
        except Exception as e:
            self.logger.error(f"Error identifying face: {e}")
            return "unknown", 1.0
    
    def get_known_people_list(self) -> List[str]:
        """Get list of known people names."""
        return list(set(self.known_names))  # Remove duplicates
    
    def reload_faces(self):
        """Reload faces from folder (useful when new images are added)."""
        self.logger.info("Reloading known faces...")
        self.load_known_faces()

class FaceRecognitionSystem:
    """Complete face recognition system with email notifications."""
    
    def __init__(self):
        """Initialize face recognition system."""
        self.config = Config()
        self.config.create_directories()
        
        # Setup logging
        self.logger = setup_logger("face_recognition_system", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize components
        self.face_database = KnownFaceDatabase(self.config)
        self.notification_system = NotificationSystem(self.config)
        
        # OpenCV face detector (fallback)
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # Recognition settings
        self.recognition_tolerance = getattr(self.config, 'FACE_RECOGNITION_TOLERANCE', 0.6)
        self.snapshot_interval = getattr(self.config, 'FACE_SNAPSHOT_INTERVAL', 3)
        
        # Statistics
        self.total_detections = 0
        self.known_detections = 0
        self.unknown_detections = 0
        self.last_notification_time = {}
        self.notification_cooldown = 30  # seconds between notifications for same person
        
        self.logger.info("Face Recognition System initialized")
    
    def detect_and_identify_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect and identify faces in frame."""
        try:
            results = []
            
            if FACE_RECOGNITION_AVAILABLE and self.face_database.known_encodings:
                # Use face_recognition library
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_frame)
                face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
                
                for i, (face_encoding, face_location) in enumerate(zip(face_encodings, face_locations)):
                    top, right, bottom, left = face_location
                    
                    # Identify face
                    name, distance = self.face_database.identify_face(face_encoding, self.recognition_tolerance)
                    
                    result = {
                        'id': i,
                        'bbox': (left, top, right - left, bottom - top),
                        'name': name,
                        'confidence': 1.0 - distance,
                        'distance': distance,
                        'recognized': name != "unknown",
                        'encoding': face_encoding
                    }
                    
                    results.append(result)
            
            else:
                # Fallback to OpenCV detection
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
                
                for i, (x, y, w, h) in enumerate(faces):
                    result = {
                        'id': i,
                        'bbox': (x, y, w, h),
                        'name': "unknown",
                        'confidence': 0.9,
                        'distance': 1.0,
                        'recognized': False,
                        'encoding': None
                    }
                    
                    results.append(result)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error in face detection and identification: {e}")
            return []
    
    def draw_face_annotations(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> np.ndarray:
        """Draw face annotations with names."""
        annotated_frame = frame.copy()
        
        for face in faces:
            x, y, w, h = face['bbox']
            name = face['name']
            confidence = face['confidence']
            
            # Choose color based on recognition
            if face['recognized']:
                color = (0, 255, 0)  # Green for known
                label = f"{name} ({confidence:.2f})"
            else:
                color = (0, 0, 255)  # Red for unknown
                label = "UNKNOWN"
            
            # Draw rectangle
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, 2)
            
            # Draw label background
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
            cv2.rectangle(annotated_frame, (x, y - 35), (x + label_size[0], y), color, -1)
            
            # Draw label text
            cv2.putText(annotated_frame, label, (x, y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return annotated_frame
    
    def should_send_notification(self, person_name: str) -> bool:
        """Check if notification should be sent for this person."""
        current_time = time.time()
        last_time = self.last_notification_time.get(person_name, 0)
        
        if current_time - last_time >= self.notification_cooldown:
            self.last_notification_time[person_name] = current_time
            return True
        
        return False
    
    def process_face_detection(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> Optional[str]:
        """Process face detection and send notifications."""
        try:
            if not faces:
                return None
            
            # Take snapshot
            annotated_frame = self.draw_face_annotations(frame, faces)
            annotated_frame = add_timestamp_overlay(annotated_frame)
            
            # Save snapshot
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"face_recognition_{timestamp}.jpg"
            filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
            
            cv2.imwrite(filepath, annotated_frame)
            
            # Process each detected face
            for face in faces:
                self.total_detections += 1
                person_name = face['name']
                
                if face['recognized']:
                    self.known_detections += 1
                    status = "KNOWN PERSON DETECTED"
                else:
                    self.unknown_detections += 1
                    status = "UNKNOWN PERSON DETECTED"
                
                # Send notification if cooldown period has passed
                if self.should_send_notification(person_name):
                    # Prepare notification message
                    if face['recognized']:
                        subject = f"Known Person Detected: {person_name}"
                        message = f"""
Face Recognition Alert

Person Identified: {person_name}
Confidence: {face['confidence']:.2f}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: RECOGNIZED

This person was identified from your known faces database.

Image saved: {filename}
                        """
                    else:
                        subject = "Unknown Person Detected"
                        message = f"""
Face Recognition Alert

Person: UNKNOWN
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: NOT RECOGNIZED

This person was not found in your known faces database.

Image saved: {filename}
                        """
                    
                    # Send email notification
                    try:
                        self.notification_system.send_notification(
                            message=message,
                            image_path=filepath,
                            subject=subject
                        )
                        
                        self.logger.info(f"Email notification sent for: {person_name}")
                        print(f"📧 Email sent: {status} - {person_name}")
                        
                    except Exception as e:
                        self.logger.error(f"Failed to send notification: {e}")
                        print(f"❌ Failed to send email: {e}")
                
                # Log detection
                print(f"👤 {status}: {person_name}")
                if face['recognized']:
                    print(f"   Confidence: {face['confidence']:.2f}")
                    print(f"   Distance: {face['distance']:.3f}")
            
            return filepath
            
        except Exception as e:
            self.logger.error(f"Error processing face detection: {e}")
            return None
    
    def run_live_recognition(self, source=0):
        """Run live face recognition."""
        self.logger.info(f"Starting live face recognition from source: {source}")
        
        # Open video source
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            self.logger.error(f"Cannot open video source: {source}")
            return
        
        print("🎥 Live Face Recognition System")
        print("=" * 40)
        print(f"📋 Known people: {len(self.face_database.get_known_people_list())}")
        for name in self.face_database.get_known_people_list():
            print(f"   • {name}")
        print()
        print("📧 Email notifications enabled")
        print("🔍 Face recognition active")
        print("📋 Commands:")
        print("   'q' - Quit")
        print("   'r' - Reload known faces")
        print("   's' - Show statistics")
        print()
        
        frame_count = 0
        last_detection_time = 0
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("❌ Failed to read frame")
                    break
                
                frame_count += 1
                current_time = time.time()
                
                # Process every few frames and limit detection frequency
                if frame_count % 5 == 0 and (current_time - last_detection_time) >= self.snapshot_interval:
                    # Detect and identify faces
                    faces = self.detect_and_identify_faces(frame)
                    
                    if faces:
                        # Process detection and send notifications
                        self.process_face_detection(frame, faces)
                        last_detection_time = current_time
                
                # Always show live view with annotations
                faces_for_display = self.detect_and_identify_faces(frame)
                display_frame = self.draw_face_annotations(frame, faces_for_display)
                
                # Add status info
                status_text = f"Frames: {frame_count} | Known: {self.known_detections} | Unknown: {self.unknown_detections}"
                cv2.putText(display_frame, status_text, (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                cv2.imshow('Face Recognition System', display_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('r'):
                    print("🔄 Reloading known faces...")
                    self.face_database.reload_faces()
                    print(f"✅ Reloaded. Known people: {len(self.face_database.get_known_people_list())}")
                elif key == ord('s'):
                    self.print_statistics()
        
        except KeyboardInterrupt:
            print("\n⏹️  Stopping face recognition...")
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.print_statistics()
    
    def print_statistics(self):
        """Print detection statistics."""
        print(f"\n📊 Face Recognition Statistics:")
        print(f"   Total detections: {self.total_detections}")
        print(f"   Known people: {self.known_detections}")
        print(f"   Unknown people: {self.unknown_detections}")
        print(f"   Recognition rate: {(self.known_detections / max(self.total_detections, 1) * 100):.1f}%")
        print(f"   Known faces in database: {len(self.face_database.known_names)}")

def main():
    """Main function."""
    print("👤 Face Recognition System with Email Notifications")
    print("=" * 55)
    
    # Check if known faces folder has images
    known_faces_dir = "/Users/accedolab1/Desktop/Hackathon/data/known_faces"
    
    if not os.path.exists(known_faces_dir):
        print(f"📁 Creating known faces directory: {known_faces_dir}")
        os.makedirs(known_faces_dir, exist_ok=True)
    
    # List existing images
    existing_images = [f for f in os.listdir(known_faces_dir) 
                      if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    
    if existing_images:
        print(f"📸 Found {len(existing_images)} images in known faces folder:")
        for img in existing_images:
            print(f"   • {img}")
    else:
        print(f"⚠️  No images found in: {known_faces_dir}")
        print("📋 To add known people:")
        print("   1. Add their photos to the known_faces folder")
        print("   2. Name files as: person_name.jpg")
        print("   3. Press 'r' in the app to reload")
        print()
    
    # Get video source
    if len(sys.argv) > 1:
        source = sys.argv[1]
        if source.isdigit():
            source = int(source)
    else:
        source = 0  # Default webcam
    
    print(f"📹 Using video source: {source}")
    print()
    
    # Create and run system
    system = FaceRecognitionSystem()
    system.run_live_recognition(source)

if __name__ == "__main__":
    main()
