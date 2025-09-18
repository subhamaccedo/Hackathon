#!/usr/bin/env python3
"""
WebRTC SDP Face Detection System
Extracts video frames from WebRTC SDP offer and performs face detection with snapshots.
"""
import cv2
import json
import asyncio
import numpy as np
from datetime import datetime
import os
import sys
import base64
from typing import List, Dict, Any, Optional, Tuple
import threading
import queue
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay, save_image_with_timestamp

try:
    import aiortc
    from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
    from aiortc.contrib.media import MediaPlayer
    WEBRTC_AVAILABLE = True
except ImportError:
    WEBRTC_AVAILABLE = False
    print("⚠️  WebRTC libraries not available. Install with: pip install aiortc")

class FaceDetector:
    """Face detection using OpenCV Haar Cascades."""
    
    def __init__(self):
        """Initialize face detector."""
        self.logger = setup_logger("face_detector")
        
        # Load face detection models
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        self.smile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_smile.xml')
        
        # Detection parameters
        self.scale_factor = 1.1
        self.min_neighbors = 5
        self.min_size = (30, 30)
        
        self.logger.info("Face detector initialized")
    
    def detect_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect faces in a frame.
        
        Args:
            frame: Input frame
            
        Returns:
            List of face detection results
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=self.scale_factor,
                minNeighbors=self.min_neighbors,
                minSize=self.min_size
            )
            
            face_results = []
            
            for i, (x, y, w, h) in enumerate(faces):
                face_info = {
                    'id': i,
                    'bbox': (x, y, w, h),
                    'confidence': 0.9,  # Haar cascades don't provide confidence
                    'center': (x + w//2, y + h//2),
                    'area': w * h
                }
                
                # Extract face region for additional detection
                face_roi_gray = gray[y:y+h, x:x+w]
                face_roi_color = frame[y:y+h, x:x+w]
                
                # Detect eyes in face region
                eyes = self.eye_cascade.detectMultiScale(face_roi_gray)
                face_info['eyes'] = len(eyes)
                
                # Detect smile in face region
                smiles = self.smile_cascade.detectMultiScale(face_roi_gray, 1.8, 20)
                face_info['smiling'] = len(smiles) > 0
                
                face_results.append(face_info)
            
            return face_results
            
        except Exception as e:
            self.logger.error(f"Error in face detection: {e}")
            return []
    
    def draw_face_boxes(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> np.ndarray:
        """
        Draw bounding boxes around detected faces.
        
        Args:
            frame: Input frame
            faces: List of face detection results
            
        Returns:
            Frame with face boxes drawn
        """
        annotated_frame = frame.copy()
        
        for face in faces:
            x, y, w, h = face['bbox']
            
            # Draw face rectangle
            color = (0, 255, 0) if face['smiling'] else (255, 0, 0)
            cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), color, 2)
            
            # Add face info text
            label = f"Face {face['id']}"
            if face['smiling']:
                label += " (Smiling)"
            if face['eyes'] > 0:
                label += f" Eyes:{face['eyes']}"
            
            cv2.putText(annotated_frame, label, (x, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        return annotated_frame

class WebRTCFaceDetectionSystem:
    """WebRTC-based face detection system."""
    
    def __init__(self):
        """Initialize the WebRTC face detection system."""
        self.config = Config()
        self.config.create_directories()
        
        # Setup logging
        self.logger = setup_logger("webrtc_face_detection", log_dir=self.config.LOG_DIRECTORY)
        
        # Initialize face detection
        self.face_detector = FaceDetector()
        
        # WebRTC components
        self.pc: Optional[RTCPeerConnection] = None
        self.frame_queue = queue.Queue(maxsize=30)
        self.is_streaming = False
        
        # Detection state
        self.total_frames = 0
        self.faces_detected = 0
        self.last_snapshot_time = None
        self.snapshot_interval = 5  # seconds between snapshots when faces detected
        
        self.logger.info("WebRTC Face Detection System initialized")
    
    async def process_sdp_offer(self, sdp_offer: str) -> Dict[str, Any]:
        """
        Process WebRTC SDP offer and set up connection.
        
        Args:
            sdp_offer: SDP offer string
            
        Returns:
            Response with SDP answer
        """
        try:
            self.logger.info("Processing WebRTC SDP offer for face detection")
            
            if not WEBRTC_AVAILABLE:
                return {
                    "status": "error",
                    "message": "WebRTC libraries not available"
                }
            
            # Create peer connection
            self.pc = RTCPeerConnection()
            
            # Set up data channel for receiving frames
            @self.pc.on("track")
            async def on_track(track):
                self.logger.info(f"Received track: {track.kind}")
                if track.kind == "video":
                    self.is_streaming = True
                    # Start frame processing
                    asyncio.create_task(self.process_video_track(track))
            
            # Create answer
            offer = RTCSessionDescription(sdp=sdp_offer, type="offer")
            await self.pc.setRemoteDescription(offer)
            
            answer = await self.pc.createAnswer()
            await self.pc.setLocalDescription(answer)
            
            # Generate SDP answer
            sdp_answer = self.pc.localDescription.sdp
            
            self.logger.info("SDP answer generated for face detection")
            
            return {
                "status": "success",
                "type": "answer",
                "message": "Face detection system ready to receive video stream",
                "capabilities": {
                    "face_detection": True,
                    "snapshot_capture": True,
                    "snapshot_interval": f"{self.snapshot_interval} seconds",
                    "supported_codecs": ["H264", "VP8", "VP9"]
                },
                "sdp_answer": sdp_answer
            }
            
        except Exception as e:
            self.logger.error(f"Error processing SDP offer: {e}")
            return {
                "status": "error",
                "message": f"Failed to process SDP offer: {e}"
            }
    
    async def process_video_track(self, track):
        """Process incoming video track for face detection."""
        self.logger.info("Starting video track processing for face detection")
        
        try:
            while True:
                frame = await track.recv()
                
                # Convert to OpenCV format
                img = frame.to_ndarray(format="bgr24")
                
                # Process frame
                await self.process_frame_for_faces(img)
                
        except Exception as e:
            self.logger.error(f"Error processing video track: {e}")
    
    async def process_frame_for_faces(self, frame: np.ndarray):
        """Process frame for face detection and snapshot capture."""
        try:
            self.total_frames += 1
            
            # Detect faces
            faces = self.face_detector.detect_faces(frame)
            
            if faces:
                self.faces_detected += 1
                current_time = time.time()
                
                # Check if we should take a snapshot
                should_snapshot = (
                    self.last_snapshot_time is None or 
                    (current_time - self.last_snapshot_time) >= self.snapshot_interval
                )
                
                if should_snapshot:
                    self.last_snapshot_time = current_time
                    
                    # Create annotated frame with face boxes
                    annotated_frame = self.face_detector.draw_face_boxes(frame, faces)
                    annotated_frame = add_timestamp_overlay(annotated_frame)
                    
                    # Save snapshot
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                    filename = f"face_detection_{timestamp}.jpg"
                    filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
                    
                    success = cv2.imwrite(filepath, annotated_frame)
                    
                    if success:
                        self.logger.info(f"Face snapshot saved: {filename}")
                        self.logger.info(f"Detected {len(faces)} face(s)")
                        
                        # Log face details
                        for i, face in enumerate(faces):
                            details = f"Face {i+1}: "
                            details += f"Size={face['bbox'][2]}x{face['bbox'][3]}, "
                            details += f"Eyes={face['eyes']}, "
                            details += f"Smiling={face['smiling']}"
                            self.logger.info(details)
            
            # Log statistics every 100 frames
            if self.total_frames % 100 == 0:
                detection_rate = (self.faces_detected / self.total_frames) * 100
                self.logger.info(f"Stats: Frames={self.total_frames}, "
                               f"Face detections={self.faces_detected}, "
                               f"Detection rate={detection_rate:.1f}%")
                
        except Exception as e:
            self.logger.error(f"Error processing frame for faces: {e}")

def simulate_webrtc_face_detection(sdp_offer: str):
    """Simulate WebRTC face detection with webcam."""
    
    print("🎥 Simulating WebRTC Face Detection")
    print("=" * 50)
    
    # Initialize components
    config = Config()
    config.create_directories()
    face_detector = FaceDetector()
    
    # Use webcam for simulation
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Cannot open webcam for simulation")
        return
    
    print("📹 Using webcam to simulate WebRTC stream")
    print("🔍 Face detection active")
    print("📸 Snapshots saved when faces detected")
    print("Press 'q' to quit, 's' to force snapshot")
    
    frames_processed = 0
    faces_detected = 0
    last_snapshot = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frames_processed += 1
        
        # Detect faces
        faces = face_detector.detect_faces(frame)
        
        if faces:
            faces_detected += 1
            current_time = time.time()
            
            # Take snapshot every 5 seconds when faces detected
            if current_time - last_snapshot >= 5:
                last_snapshot = current_time
                
                # Create annotated frame
                annotated_frame = face_detector.draw_face_boxes(frame, faces)
                annotated_frame = add_timestamp_overlay(annotated_frame)
                
                # Save snapshot
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                filename = f"webrtc_face_sim_{timestamp}.jpg"
                filepath = os.path.join(config.CAPTURE_DIRECTORY, filename)
                
                cv2.imwrite(filepath, annotated_frame)
                print(f"📸 Face snapshot saved: {filename} ({len(faces)} faces)")
        
        # Draw live detection
        display_frame = face_detector.draw_face_boxes(frame, faces)
        
        # Add status text
        status = f"Frames: {frames_processed} | Faces: {faces_detected}"
        cv2.putText(display_frame, status, (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        cv2.imshow('WebRTC Face Detection Simulation', display_frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # Force snapshot
            annotated_frame = face_detector.draw_face_boxes(frame, faces)
            annotated_frame = add_timestamp_overlay(annotated_frame)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"manual_snapshot_{timestamp}.jpg"
            filepath = os.path.join(config.CAPTURE_DIRECTORY, filename)
            cv2.imwrite(filepath, annotated_frame)
            print(f"📸 Manual snapshot saved: {filename}")
    
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\n📊 Final Stats:")
    print(f"   Total frames: {frames_processed}")
    print(f"   Face detections: {faces_detected}")
    print(f"   Detection rate: {(faces_detected/max(frames_processed,1)*100):.1f}%")

async def main():
    """Main function for WebRTC face detection."""
    
    print("👤 WebRTC SDP Face Detection System")
    print("=" * 50)
    
    # Example SDP offer
    sample_sdp_offer = """v=0
o=WebRTCClient 123456789 987654321 IN IP4 192.168.1.100
s=Live Face Detection Stream
c=IN IP4 192.168.1.100
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=fmtp:96 profile-level-id=42e01f
a=sendrecv
a=ice-ufrag:face
a=ice-pwd:face-detection-stream
a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99
a=setup:actpass
a=mid:video
a=rtcp-mux"""
    
    if len(sys.argv) > 1 and sys.argv[1] == "--real-webrtc":
        # Real WebRTC processing
        system = WebRTCFaceDetectionSystem()
        result = await system.process_sdp_offer(sample_sdp_offer)
        
        print("📋 SDP Processing Result:")
        print(f"   Status: {result['status']}")
        print(f"   Message: {result['message']}")
        
        if 'sdp_answer' in result:
            print("\n📤 SDP Answer:")
            print(result['sdp_answer'])
        
    else:
        # Simulation mode
        print("🎮 Running in simulation mode (use --real-webrtc for actual WebRTC)")
        simulate_webrtc_face_detection(sample_sdp_offer)

if __name__ == "__main__":
    if "--real-webrtc" in sys.argv:
        asyncio.run(main())
    else:
        asyncio.run(main())
