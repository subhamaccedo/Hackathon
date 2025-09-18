#!/usr/bin/env python3
"""
Simple Face Recognition System using OpenCV Template Matching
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
from src.utils.image_cleanup import ImageCleanupService
from src.notification_system import NotificationSystem

class SimpleFaceDatabase:
    """Simple face database using OpenCV template matching."""
    
    def __init__(self, config: Config):
        """Initialize face database."""
        self.config = config
        self.logger = setup_logger("simple_face_database")
        
        # Database paths
        self.known_faces_dir = os.path.join(os.path.dirname(__file__), "data", "known_faces")
        self.database_file = os.path.join(self.known_faces_dir, "face_templates.pkl")
        
        # Create directories
        os.makedirs(self.known_faces_dir, exist_ok=True)
        
        # Face data
        self.known_templates = []
        self.known_names = []
        self.known_image_paths = []
        
        # Load database
        self.load_known_faces()
        
        self.logger.info(f"Simple face database initialized with {len(self.known_names)} people")
    
    def load_known_faces(self):
        """Load known faces from images in the folder."""
        try:
            self.logger.info("Loading known faces from folder...")
            
            # Clear existing data
            self.known_templates = []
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
                    
                    # Load and process face template
                    template = self.create_face_template(image_path, person_name)
                    
                    if template is not None:
                        self.known_templates.append(template)
                        self.known_names.append(person_name)
                        self.known_image_paths.append(image_path)
                        self.logger.info(f"Loaded face template for: {person_name}")
            
            # Save templates to cache file
            self.save_templates_cache()
            
            self.logger.info(f"Successfully loaded {len(self.known_names)} known faces")
            
        except Exception as e:
            self.logger.error(f"Error loading known faces: {e}")
    
    def create_face_template(self, image_path: str, person_name: str) -> Optional[np.ndarray]:
        """Create face template from image file."""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                self.logger.warning(f"Could not load image: {image_path}")
                return None
            
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Initialize face detector
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Detect faces
            faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(50, 50))
            
            if len(faces) == 0:
                self.logger.warning(f"No face found in image: {person_name}")
                return None
            
            if len(faces) > 1:
                self.logger.warning(f"Multiple faces found in {person_name}, using largest one")
            
            # Use the largest face
            largest_face = max(faces, key=lambda face: face[2] * face[3])
            x, y, w, h = largest_face
            
            # Extract face region
            face_roi = gray[y:y+h, x:x+w]
            
            # Resize to standard size for template matching
            template_size = (100, 100)
            face_template = cv2.resize(face_roi, template_size)
            
            # Apply histogram equalization for better matching
            face_template = cv2.equalizeHist(face_template)
            
            return face_template
                
        except Exception as e:
            self.logger.error(f"Error creating face template for {person_name}: {e}")
            return None
    
    def save_templates_cache(self):
        """Save templates to cache file for faster loading."""
        try:
            cache_data = {
                'templates': self.known_templates,
                'names': self.known_names,
                'image_paths': self.known_image_paths,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(self.database_file, 'wb') as f:
                pickle.dump(cache_data, f)
            
            self.logger.info("Face templates cache saved")
            
        except Exception as e:
            self.logger.error(f"Error saving templates cache: {e}")
    
    def identify_face(self, face_image: np.ndarray, threshold: float = 0.8) -> Tuple[str, float]:
        """
        Identify a face by template matching.
        
        Args:
            face_image: Face image to identify
            threshold: Matching threshold (higher = more strict)
            
        Returns:
            Tuple of (name, confidence)
        """
        try:
            if not self.known_templates:
                return "unknown", 0.0
            
            # Resize face to template size
            template_size = (100, 100)
            face_resized = cv2.resize(face_image, template_size)
            face_resized = cv2.equalizeHist(face_resized)
            
            best_match_score = 0.0
            best_match_name = "unknown"
            
            # Compare with all known templates
            for template, name in zip(self.known_templates, self.known_names):
                # Template matching
                result = cv2.matchTemplate(face_resized, template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, _ = cv2.minMaxLoc(result)
                
                if max_val > best_match_score:
                    best_match_score = max_val
                    best_match_name = name
            
            # Check if match is above threshold
            if best_match_score >= threshold:
                return best_match_name, best_match_score
            else:
                return "unknown", best_match_score
                
        except Exception as e:
            self.logger.error(f"Error identifying face: {e}")
            return "unknown", 0.0
    
    def get_known_people_list(self) -> List[str]:
        """Get list of known people names."""
        return list(set(self.known_names))  # Remove duplicates
    
    def reload_faces(self):
        """Reload faces from folder."""
        self.logger.info("Reloading known faces...")
        self.load_known_faces()

class SimpleFaceRecognitionSystem:
    """Simple face recognition system with email notifications."""
    
    def __init__(self):
        """Initialize face recognition system."""
        self.config = Config()
        self.config.create_directories()
        
        # Setup logging
        self.logger = setup_logger("simple_face_recognition", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize components
        self.face_database = SimpleFaceDatabase(self.config)
        self.notification_system = NotificationSystem(self.config)
        self.cleanup_service = ImageCleanupService(self.config)
        
        # OpenCV face detector
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # Recognition settings
        self.recognition_threshold = 0.75  # Template matching threshold
        self.snapshot_interval = 3  # seconds between snapshots
        
        # Statistics
        self.total_detections = 0
        self.known_detections = 0
        self.unknown_detections = 0
        self.last_notification_time = {}
        self.notification_cooldown = 30  # seconds between notifications for same person
        
        self.logger.info("Simple Face Recognition System initialized")
    
    def detect_and_identify_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect and identify faces in frame."""
        try:
            results = []
            
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(50, 50))
            
            for i, (x, y, w, h) in enumerate(faces):
                # Extract face region
                face_roi = gray[y:y+h, x:x+w]
                
                # Identify face
                name, confidence = self.face_database.identify_face(face_roi, self.recognition_threshold)
                
                result = {
                    'id': i,
                    'bbox': (x, y, w, h),
                    'name': name,
                    'confidence': confidence,
                    'recognized': name != "unknown",
                    'face_roi': face_roi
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
                        message = f"""Face Recognition Alert

Person Identified: {person_name}
Confidence: {face['confidence']:.2f}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: RECOGNIZED

This person was identified from your known faces database.

Image saved: {filename}
"""
                    else:
                        subject = "Unknown Person Detected"
                        message = f"""Face Recognition Alert

Person: UNKNOWN
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: NOT RECOGNIZED

This person was not found in your known faces database.

Image saved: {filename}
"""
                    
                    # Send email notification
                    try:
                        self.notification_system.notify_face_detected(
                            image_path=filepath,
                            person_name=person_name,
                            recognized=face['recognized'],
                            confidence=face['confidence'],
                            message=message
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
        
        print("🎥 Simple Face Recognition System")
        print("=" * 40)
        print(f"📋 Known people: {len(self.face_database.get_known_people_list())}")
        for name in self.face_database.get_known_people_list():
            print(f"   • {name}")
        print()
        print("📧 Email notifications enabled")
        print(f"📧 Email: {self.config.EMAIL_TO}")
        print("🔍 Face recognition active")
        if self.config.AUTO_DELETE_CAPTURES:
            print(f"🧹 Auto-cleanup enabled (delete after {self.config.CAPTURE_RETENTION_MINUTES} min)")
        else:
            print("🧹 Auto-cleanup disabled")
        print("📋 Commands:")
        print("   'q' - Quit")
        print("   'r' - Reload known faces")
        print("   's' - Show statistics")
        print("   't' - Test email notification")
        print("   'c' - Show cleanup statistics")
        print("   'd' - Manual cleanup of old images")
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
                elif key == ord('t'):
                    self.test_email_notification()
                elif key == ord('c'):
                    self.show_cleanup_statistics()
                elif key == ord('d'):
                    self.manual_cleanup()
        
        except KeyboardInterrupt:
            print("\n⏹️  Stopping face recognition...")
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.cleanup_service.stop_cleanup_service()
            self.notification_system.stop_processing_notifications()
            self.print_statistics()
    
    def test_email_notification(self):
        """Test email notification."""
        try:
            print("📧 Testing email notification...")
            test_message = f"""Test Email from Face Recognition System

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: TEST MESSAGE

This is a test email to verify the notification system is working.
"""
            
            self.notification_system.notify_system_status(
                "Test notification from Face Recognition System",
                test_message
            )
            
            print("✅ Test email sent successfully!")
            
        except Exception as e:
            print(f"❌ Failed to send test email: {e}")
    
    def print_statistics(self):
        """Print detection statistics."""
        print(f"\n📊 Face Recognition Statistics:")
        print(f"   Total detections: {self.total_detections}")
        print(f"   Known people: {self.known_detections}")
        print(f"   Unknown people: {self.unknown_detections}")
        print(f"   Recognition rate: {(self.known_detections / max(self.total_detections, 1) * 100):.1f}%")
        print(f"   Known faces in database: {len(self.face_database.known_names)}")
        
        # Add cleanup stats
        try:
            stats = self.cleanup_service.get_capture_stats()
            print(f"\n🧹 Storage Statistics:")
            print(f"   Captured images: {stats.get('total_files', 0)}")
            print(f"   Storage used: {stats.get('total_size_mb', 0)} MB")
            print(f"   Auto-cleanup: {'✅ Enabled' if stats.get('auto_delete_enabled', False) else '❌ Disabled'}")
            if stats.get('auto_delete_enabled', False):
                print(f"   Retention: {stats.get('retention_minutes', 0)} minutes")
        except Exception as e:
            print(f"   ⚠️  Cleanup stats error: {e}")
    
    def show_cleanup_statistics(self):
        """Show cleanup service statistics."""
        try:
            stats = self.cleanup_service.get_capture_stats()
            
            print(f"\n🧹 Image Cleanup Statistics:")
            print(f"   Capture directory: {stats.get('capture_directory', 'N/A')}")
            print(f"   Total images: {stats.get('total_files', 0)}")
            print(f"   Total size: {stats.get('total_size_mb', 0)} MB")
            print(f"   Oldest image: {stats.get('oldest_file_age_minutes', 0):.1f} minutes old")
            print(f"   Auto-delete enabled: {'✅ Yes' if stats.get('auto_delete_enabled', False) else '❌ No'}")
            print(f"   Retention period: {stats.get('retention_minutes', 0)} minutes")
            
            # Show files that would be deleted
            old_files = self.cleanup_service.list_old_files()
            if old_files:
                print(f"\n🗑️  Files ready for deletion ({len(old_files)}):")
                for file_info in old_files[:5]:  # Show only first 5
                    print(f"   • {file_info['filename']} (age: {file_info['age_minutes']:.1f} min)")
                if len(old_files) > 5:
                    print(f"   ... and {len(old_files) - 5} more files")
            else:
                print(f"\n✅ No old files to delete")
                
        except Exception as e:
            print(f"\n❌ Error getting cleanup statistics: {e}")
    
    def manual_cleanup(self):
        """Manually trigger cleanup of old images."""
        try:
            print(f"\n🧹 Running manual cleanup...")
            deleted_count = self.cleanup_service.manual_cleanup()
            
            if deleted_count > 0:
                print(f"✅ Deleted {deleted_count} old image(s)")
            else:
                print(f"ℹ️  No old images to delete")
                
        except Exception as e:
            print(f"❌ Error during manual cleanup: {e}")

def main():
    """Main function."""
    print("👤 Simple Face Recognition System with Email Notifications")
    print("=" * 60)
    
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
        print("   2. Name files as: person_name.jpg (e.g., john_doe.jpg)")
        print("   3. Press 'r' in the app to reload")
        print("   4. Use clear, front-facing photos for best results")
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
    system = SimpleFaceRecognitionSystem()
    system.run_live_recognition(source)

if __name__ == "__main__":
    main()
