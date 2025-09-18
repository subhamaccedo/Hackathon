#!/usr/bin/env python3
"""
SDP Face Detection API Server
Simple HTTP server to accept SDP offers and return face detection results.
"""
import json
import cv2
import numpy as np
from datetime import datetime
import os
import sys
import base64
from typing import Dict, Any, List
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import socketserver

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.utils.image_utils import add_timestamp_overlay

class FaceDetectionAPI:
    """Face detection API for SDP offers."""
    
    def __init__(self):
        """Initialize API."""
        self.config = Config()
        self.config.create_directories()
        self.logger = setup_logger("face_api")
        
        # Initialize face detector
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # Simulation state
        self.is_streaming = False
        self.current_sdp = None
        self.webcam = None
        self.face_snapshots = []
        
        self.logger.info("Face Detection API initialized")
    
    def process_sdp_offer(self, sdp_offer: str) -> Dict[str, Any]:
        """Process SDP offer and start face detection."""
        try:
            self.logger.info("Processing SDP offer for face detection")
            self.current_sdp = sdp_offer
            
            # Parse SDP basics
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
                "message": "Face detection system ready",
                "capabilities": {
                    "face_detection": True,
                    "snapshot_capture": True,
                    "real_time_analysis": True,
                    "supported_formats": ["H264", "VP8", "VP9"]
                },
                "sdp_answer": self.generate_sdp_answer(),
                "stream_id": f"face_stream_{int(time.time())}"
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
o=FaceDetectionAPI {timestamp} {timestamp} IN IP4 127.0.0.1
s=Face Detection Session
c=IN IP4 127.0.0.1
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv
a=ice-ufrag:face
a=ice-pwd:face-detection-api
a=fingerprint:sha-256 11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF
a=setup:passive
a=mid:video
a=rtcp-mux"""
    
    def start_face_detection(self) -> bool:
        """Start face detection simulation."""
        try:
            if self.is_streaming:
                return True
            
            self.webcam = cv2.VideoCapture(0)
            if not self.webcam.isOpened():
                self.logger.error("Cannot open webcam")
                return False
            
            self.is_streaming = True
            
            # Start detection thread
            detection_thread = threading.Thread(target=self._detection_loop, daemon=True)
            detection_thread.start()
            
            self.logger.info("Face detection started")
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting face detection: {e}")
            return False
    
    def _detection_loop(self):
        """Main detection loop."""
        last_snapshot = 0
        frame_count = 0
        
        while self.is_streaming and self.webcam and self.webcam.isOpened():
            ret, frame = self.webcam.read()
            if not ret:
                continue
            
            frame_count += 1
            
            # Detect faces every few frames to reduce CPU load
            if frame_count % 5 == 0:
                faces = self.detect_faces(frame)
                
                if faces and time.time() - last_snapshot > 3:  # 3 seconds between snapshots
                    snapshot_info = self.take_face_snapshot(frame, faces)
                    if snapshot_info:
                        self.face_snapshots.append(snapshot_info)
                        last_snapshot = time.time()
                        
                        # Keep only last 10 snapshots
                        if len(self.face_snapshots) > 10:
                            self.face_snapshots.pop(0)
            
            time.sleep(0.1)  # Small delay to prevent CPU overload
    
    def detect_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect faces in frame."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
            
            face_list = []
            for i, (x, y, w, h) in enumerate(faces):
                face_list.append({
                    'id': i,
                    'bbox': [int(x), int(y), int(w), int(h)],
                    'confidence': 0.9,
                    'center': [int(x + w//2), int(y + h//2)],
                    'area': int(w * h)
                })
            
            return face_list
            
        except Exception as e:
            self.logger.error(f"Error detecting faces: {e}")
            return []
    
    def take_face_snapshot(self, frame: np.ndarray, faces: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Take snapshot with face annotations."""
        try:
            # Draw face boxes
            annotated_frame = frame.copy()
            for face in faces:
                x, y, w, h = face['bbox']
                cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(annotated_frame, f"Face {face['id']}", (x, y-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # Add timestamp
            annotated_frame = add_timestamp_overlay(annotated_frame)
            
            # Save image
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"api_face_snapshot_{timestamp}.jpg"
            filepath = os.path.join(self.config.CAPTURE_DIRECTORY, filename)
            
            success = cv2.imwrite(filepath, annotated_frame)
            
            if success:
                # Convert to base64 for API response
                _, buffer = cv2.imencode('.jpg', annotated_frame)
                img_base64 = base64.b64encode(buffer).decode('utf-8')
                
                snapshot_info = {
                    'timestamp': timestamp,
                    'filename': filename,
                    'faces_detected': len(faces),
                    'faces': faces,
                    'image_base64': img_base64,
                    'file_path': filepath
                }
                
                self.logger.info(f"Face snapshot taken: {filename} ({len(faces)} faces)")
                return snapshot_info
            
        except Exception as e:
            self.logger.error(f"Error taking snapshot: {e}")
        
        return None
    
    def get_latest_snapshots(self, count: int = 5) -> List[Dict[str, Any]]:
        """Get latest face snapshots."""
        return self.face_snapshots[-count:] if self.face_snapshots else []
    
    def stop_detection(self):
        """Stop face detection."""
        self.is_streaming = False
        if self.webcam:
            self.webcam.release()
        self.logger.info("Face detection stopped")

class FaceDetectionHandler(BaseHTTPRequestHandler):
    """HTTP request handler for face detection API."""
    
    def __init__(self, *args, face_api=None, **kwargs):
        self.face_api = face_api
        super().__init__(*args, **kwargs)
    
    def do_POST(self):
        """Handle POST requests."""
        try:
            if self.path == '/api/sdp/offer':
                self.handle_sdp_offer()
            elif self.path == '/api/face/start':
                self.handle_start_detection()
            elif self.path == '/api/face/stop':
                self.handle_stop_detection()
            else:
                self.send_error(404, "Endpoint not found")
                
        except Exception as e:
            self.send_error(500, f"Server error: {e}")
    
    def do_GET(self):
        """Handle GET requests."""
        try:
            if self.path == '/api/status':
                self.handle_status()
            elif self.path.startswith('/api/snapshots'):
                self.handle_get_snapshots()
            elif self.path == '/':
                self.handle_root()
            else:
                self.send_error(404, "Endpoint not found")
                
        except Exception as e:
            self.send_error(500, f"Server error: {e}")
    
    def handle_sdp_offer(self):
        """Handle SDP offer processing."""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            sdp_offer = data.get('sdp', '')
            
            if not sdp_offer:
                self.send_json_response({'status': 'error', 'message': 'No SDP offer provided'}, 400)
                return
            
            # Process SDP offer
            response = self.face_api.process_sdp_offer(sdp_offer)
            
            self.send_json_response(response)
            
        except json.JSONDecodeError:
            self.send_json_response({'status': 'error', 'message': 'Invalid JSON'}, 400)
    
    def handle_start_detection(self):
        """Handle start detection request."""
        success = self.face_api.start_face_detection()
        
        if success:
            response = {
                'status': 'success',
                'message': 'Face detection started',
                'streaming': True
            }
        else:
            response = {
                'status': 'error',
                'message': 'Failed to start face detection',
                'streaming': False
            }
        
        self.send_json_response(response)
    
    def handle_stop_detection(self):
        """Handle stop detection request."""
        self.face_api.stop_detection()
        
        response = {
            'status': 'success',
            'message': 'Face detection stopped',
            'streaming': False
        }
        
        self.send_json_response(response)
    
    def handle_status(self):
        """Handle status request."""
        response = {
            'status': 'online',
            'streaming': self.face_api.is_streaming,
            'snapshots_available': len(self.face_api.face_snapshots),
            'current_sdp': bool(self.face_api.current_sdp)
        }
        
        self.send_json_response(response)
    
    def handle_get_snapshots(self):
        """Handle get snapshots request."""
        # Parse query parameters
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        
        count = int(params.get('count', [5])[0])
        include_images = params.get('include_images', ['false'])[0].lower() == 'true'
        
        snapshots = self.face_api.get_latest_snapshots(count)
        
        if not include_images:
            # Remove base64 images to reduce response size
            for snapshot in snapshots:
                snapshot.pop('image_base64', None)
        
        response = {
            'status': 'success',
            'snapshots': snapshots,
            'total_count': len(snapshots)
        }
        
        self.send_json_response(response)
    
    def handle_root(self):
        """Handle root request with API documentation."""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Face Detection API</title>
    <style>body { font-family: Arial, sans-serif; margin: 40px; }</style>
</head>
<body>
    <h1>👤 Face Detection API</h1>
    <h2>Endpoints:</h2>
    <ul>
        <li><strong>POST /api/sdp/offer</strong> - Process SDP offer</li>
        <li><strong>POST /api/face/start</strong> - Start face detection</li>
        <li><strong>POST /api/face/stop</strong> - Stop face detection</li>
        <li><strong>GET /api/status</strong> - Get system status</li>
        <li><strong>GET /api/snapshots</strong> - Get face snapshots</li>
    </ul>
    
    <h2>Usage:</h2>
    <pre>
# Send SDP offer
curl -X POST http://localhost:8080/api/sdp/offer \\
  -H "Content-Type: application/json" \\
  -d '{"sdp": "YOUR_SDP_OFFER_HERE"}'

# Start face detection
curl -X POST http://localhost:8080/api/face/start

# Get snapshots
curl http://localhost:8080/api/snapshots?count=5&include_images=true
    </pre>
</body>
</html>"""
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def send_json_response(self, data: Dict[str, Any], status_code: int = 200):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        
        response_json = json.dumps(data, indent=2)
        self.wfile.write(response_json.encode('utf-8'))
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

def create_handler(face_api):
    """Create handler with face API instance."""
    def handler(*args, **kwargs):
        return FaceDetectionHandler(*args, face_api=face_api, **kwargs)
    return handler

def main():
    """Main function."""
    print("👤 Starting Face Detection API Server")
    print("=" * 40)
    
    # Initialize face detection API
    face_api = FaceDetectionAPI()
    
    # Create HTTP server
    port = 8080
    handler = create_handler(face_api)
    
    try:
        with HTTPServer(('', port), handler) as httpd:
            print(f"🚀 Server running on http://localhost:{port}")
            print("📋 API Documentation: http://localhost:{port}")
            print("🔍 Ready to process SDP offers and detect faces!")
            print("   Press Ctrl+C to stop")
            print()
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopping server...")
        face_api.stop_detection()
        print("✅ Server stopped")
    except Exception as e:
        print(f"❌ Server error: {e}")

if __name__ == "__main__":
    main()
