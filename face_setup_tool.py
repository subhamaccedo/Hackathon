#!/usr/bin/env python3
"""
Face Recognition Setup and Test Tool
Helps you add known faces and test the face recognition system.
"""
import cv2
import os
import sys
from datetime import datetime

def capture_known_face():
    """Capture a photo for the known faces database."""
    
    print("📸 Capture Known Face Tool")
    print("=" * 30)
    
    # Get person name
    person_name = input("Enter person's name (e.g., john_doe): ").strip()
    if not person_name:
        print("❌ No name provided")
        return
    
    # Sanitize filename
    person_name = "".join(c for c in person_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
    person_name = person_name.replace(' ', '_')
    
    # Known faces directory
    known_faces_dir = "/Users/accedolab1/Desktop/Hackathon/data/known_faces"
    os.makedirs(known_faces_dir, exist_ok=True)
    
    # Output filename
    filename = f"{person_name}.jpg"
    filepath = os.path.join(known_faces_dir, filename)
    
    # Check if file already exists
    if os.path.exists(filepath):
        overwrite = input(f"⚠️  {filename} already exists. Overwrite? (y/N): ")
        if overwrite.lower() != 'y':
            print("❌ Cancelled")
            return
    
    # Open camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open camera")
        return
    
    print(f"📷 Camera opened. Position {person_name} in frame.")
    print("📋 Instructions:")
    print("   • Look directly at camera")
    print("   • Good lighting")
    print("   • Press SPACE to capture")
    print("   • Press ESC to cancel")
    
    # Face detector for guidance
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Detect faces for guidance
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(100, 100))
        
        # Draw face rectangles
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(frame, f"Face detected", (x, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Add instructions
        cv2.putText(frame, f"Capturing: {person_name}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(frame, "SPACE=Capture, ESC=Cancel", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        if len(faces) == 0:
            cv2.putText(frame, "No face detected", (10, 90), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        elif len(faces) > 1:
            cv2.putText(frame, "Multiple faces - use one person", (10, 90), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)
        else:
            cv2.putText(frame, "Good! Press SPACE to capture", (10, 90), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        cv2.imshow('Capture Known Face', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == 32:  # SPACE
            if len(faces) == 1:
                # Save the image
                success = cv2.imwrite(filepath, frame)
                if success:
                    print(f"✅ Captured and saved: {filename}")
                    print(f"📁 Saved to: {filepath}")
                else:
                    print(f"❌ Failed to save image")
                break
            else:
                print("⚠️  Please ensure exactly one face is visible")
        elif key == 27:  # ESC
            print("❌ Cancelled")
            break
    
    cap.release()
    cv2.destroyAllWindows()

def list_known_faces():
    """List all known faces in the database."""
    
    known_faces_dir = "/Users/accedolab1/Desktop/Hackathon/data/known_faces"
    
    if not os.path.exists(known_faces_dir):
        print("📁 No known faces directory found")
        return
    
    # Find image files
    image_files = [f for f in os.listdir(known_faces_dir) 
                  if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    
    print("📋 Known Faces Database")
    print("=" * 25)
    
    if image_files:
        print(f"Found {len(image_files)} known people:")
        for i, filename in enumerate(image_files, 1):
            name = os.path.splitext(filename)[0].replace('_', ' ')
            filepath = os.path.join(known_faces_dir, filename)
            file_size = os.path.getsize(filepath)
            print(f"   {i}. {name} ({filename}, {file_size} bytes)")
    else:
        print("No known faces found")
        print(f"📁 Directory: {known_faces_dir}")

def test_face_recognition():
    """Test the face recognition system."""
    
    print("🧪 Testing Face Recognition System")
    print("=" * 35)
    
    # Import and run the face recognition system
    try:
        sys.path.insert(0, '/Users/accedolab1/Desktop/Hackathon')
        from simple_face_recognition import SimpleFaceRecognitionSystem
        
        print("✅ Face recognition system loaded")
        
        # Create system instance
        system = SimpleFaceRecognitionSystem()
        
        print(f"📋 Known people: {len(system.face_database.get_known_people_list())}")
        for name in system.face_database.get_known_people_list():
            print(f"   • {name}")
        
        print("\n🎥 Starting live test...")
        print("📧 Email notifications will be sent to your configured email")
        
        # Run the system
        system.run_live_recognition()
        
    except Exception as e:
        print(f"❌ Error testing system: {e}")

def main():
    """Main menu."""
    
    print("👤 Face Recognition Setup Tool")
    print("=" * 35)
    print("1. Capture known face")
    print("2. List known faces") 
    print("3. Test face recognition")
    print("4. Run face recognition system")
    print("5. Exit")
    print()
    
    while True:
        try:
            choice = input("Select option (1-5): ").strip()
            
            if choice == '1':
                capture_known_face()
            elif choice == '2':
                list_known_faces()
            elif choice == '3':
                test_face_recognition()
            elif choice == '4':
                print("🚀 Starting face recognition system...")
                os.system("cd /Users/accedolab1/Desktop/Hackathon && /Users/accedolab1/Desktop/Hackathon/.venv/bin/python simple_face_recognition.py")
            elif choice == '5':
                print("👋 Goodbye!")
                break
            else:
                print("❌ Invalid choice. Please select 1-5.")
            
            print()
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
