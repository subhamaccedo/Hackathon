#!/usr/bin/env python3
"""
Simple Face Detection API 
HTTP API to accept SDP offers and manage face detection with email notifications.
"""
import json
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from face_detection_email import FaceDetectionWithNotifications

class FaceDetectionAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for face detection API."""
    
    face_system = None
    system_thread = None
    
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
            
            # Create face detection system with SDP offer
            FaceDetectionAPIHandler.face_system = FaceDetectionWithNotifications(sdp_offer)
            
            # Process SDP offer
            response = FaceDetectionAPIHandler.face_system.process_sdp_offer()
            self.send_json_response(response)
            
        except json.JSONDecodeError:
            self.send_json_response({'status': 'error', 'message': 'Invalid JSON'}, 400)
    
    def handle_start_detection(self):
        """Handle start detection request."""
        if FaceDetectionAPIHandler.face_system is None:
            response = {'status': 'error', 'message': 'No SDP offer processed yet'}
            self.send_json_response(response, 400)
            return
        
        # Start detection in background thread
        if FaceDetectionAPIHandler.system_thread is None or not FaceDetectionAPIHandler.system_thread.is_alive():
            FaceDetectionAPIHandler.system_thread = threading.Thread(
                target=FaceDetectionAPIHandler.face_system.start_face_detection,
                daemon=True
            )
            FaceDetectionAPIHandler.system_thread.start()
            
            response = {
                'status': 'success',
                'message': 'Face detection started',
                'streaming': True
            }
        else:
            response = {
                'status': 'success', 
                'message': 'Face detection already running',
                'streaming': True
            }
        
        self.send_json_response(response)
    
    def handle_stop_detection(self):
        """Handle stop detection request."""
        if FaceDetectionAPIHandler.face_system:
            FaceDetectionAPIHandler.face_system.is_running = False
        
        response = {
            'status': 'success',
            'message': 'Face detection stopped',
            'streaming': False
        }
        
        self.send_json_response(response)
    
    def handle_status(self):
        """Handle status request."""
        if FaceDetectionAPIHandler.face_system:
            response = {
                'status': 'online',
                'face_detection_active': FaceDetectionAPIHandler.face_system.is_running,
                'total_frames': FaceDetectionAPIHandler.face_system.total_frames,
                'faces_detected': FaceDetectionAPIHandler.face_system.faces_detected,
                'snapshots_taken': FaceDetectionAPIHandler.face_system.snapshots_taken,
                'emails_sent': FaceDetectionAPIHandler.face_system.emails_sent,
                'email_notifications_enabled': FaceDetectionAPIHandler.face_system.config.ENABLE_EMAIL_NOTIFICATIONS,
                'notification_email': FaceDetectionAPIHandler.face_system.config.EMAIL_TO
            }
        else:
            response = {
                'status': 'ready',
                'face_detection_active': False,
                'message': 'Send SDP offer to /api/sdp/offer to initialize'
            }
        
        self.send_json_response(response)
    
    def handle_get_snapshots(self):
        """Handle get snapshots request."""
        try:
            # Parse query parameters
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            count = int(params.get('count', [10])[0])
            
            # Get recent snapshots
            from src.utils.config import Config
            config = Config()
            captures_dir = config.CAPTURE_DIRECTORY
            
            if os.path.exists(captures_dir):
                # Get all face snapshot files
                files = [f for f in os.listdir(captures_dir) if f.startswith('face_snapshot_')]
                files.sort(reverse=True)  # Most recent first
                
                snapshots = []
                for filename in files[:count]:
                    filepath = os.path.join(captures_dir, filename)
                    if os.path.exists(filepath):
                        stat = os.stat(filepath)
                        snapshots.append({
                            'filename': filename,
                            'timestamp': time.ctime(stat.st_mtime),
                            'size': stat.st_size,
                            'path': filepath
                        })
                
                response = {
                    'status': 'success',
                    'snapshots': snapshots,
                    'total_count': len(snapshots)
                }
            else:
                response = {
                    'status': 'success',
                    'snapshots': [],
                    'total_count': 0
                }
            
            self.send_json_response(response)
            
        except Exception as e:
            self.send_json_response({'status': 'error', 'message': str(e)}, 500)
    
    def handle_root(self):
        """Handle root request with API documentation."""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Face Detection API</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        .container { background: white; padding: 30px; border-radius: 10px; }
        h1 { color: #333; }
        .endpoint { background: #f8f9fa; padding: 15px; margin: 10px 0; border-radius: 5px; }
        .method { color: #007bff; font-weight: bold; }
        pre { background: #f1f3f4; padding: 15px; border-radius: 5px; overflow-x: auto; }
    </style>
</head>
<body>
    <div class="container">
        <h1>👤 Face Detection API with Email Notifications</h1>
        
        <h2>🚀 Quick Start:</h2>
        <ol>
            <li>Send your SDP offer to <code>/api/sdp/offer</code></li>
            <li>Start face detection with <code>/api/face/start</code></li>
            <li>Check status with <code>/api/status</code></li>
            <li>Get snapshots with <code>/api/snapshots</code></li>
        </ol>
        
        <h2>📡 API Endpoints:</h2>
        
        <div class="endpoint">
            <span class="method">POST</span> <strong>/api/sdp/offer</strong>
            <p>Process WebRTC SDP offer for face detection</p>
        </div>
        
        <div class="endpoint">
            <span class="method">POST</span> <strong>/api/face/start</strong>
            <p>Start face detection and email notifications</p>
        </div>
        
        <div class="endpoint">
            <span class="method">POST</span> <strong>/api/face/stop</strong>
            <p>Stop face detection</p>
        </div>
        
        <div class="endpoint">
            <span class="method">GET</span> <strong>/api/status</strong>
            <p>Get system status and statistics</p>
        </div>
        
        <div class="endpoint">
            <span class="method">GET</span> <strong>/api/snapshots</strong>
            <p>Get list of face detection snapshots</p>
        </div>
        
        <h2>💻 Example Usage:</h2>
        <pre>
# 1. Send SDP Offer
curl -X POST http://localhost:8080/api/sdp/offer \\
  -H "Content-Type: application/json" \\
  -d '{"sdp": "YOUR_WEBRTC_SDP_OFFER_HERE"}'

# 2. Start Face Detection
curl -X POST http://localhost:8080/api/face/start

# 3. Check Status
curl http://localhost:8080/api/status

# 4. Get Recent Snapshots
curl http://localhost:8080/api/snapshots?count=5
        </pre>
        
        <h2>📧 Email Notifications:</h2>
        <p>The system will automatically send email notifications when faces are detected. Emails include:</p>
        <ul>
            <li>Number of faces detected</li>
            <li>Timestamp of detection</li>
            <li>Attached snapshot image</li>
            <li>System statistics</li>
        </ul>
        
        <h2>⚙️ Features:</h2>
        <ul>
            <li>✅ Real-time face detection</li>
            <li>✅ WebRTC SDP offer processing</li>
            <li>✅ Automatic snapshot capture</li>
            <li>✅ Email notifications with images</li>
            <li>✅ REST API interface</li>
            <li>✅ Live statistics tracking</li>
        </ul>
    </div>
</body>
</html>"""
        
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def send_json_response(self, data: dict, status_code: int = 200):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        
        response_json = json.dumps(data, indent=2, default=str)
        self.wfile.write(response_json.encode('utf-8'))
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

def main():
    """Main function."""
    print("👤 Face Detection API Server with Email Notifications")
    print("=" * 60)
    
    port = 8080
    
    try:
        with HTTPServer(('', port), FaceDetectionAPIHandler) as httpd:
            print(f"🚀 Server running on http://localhost:{port}")
            print(f"📋 API Documentation: http://localhost:{port}")
            print("📧 Email notifications enabled")
            print("🔍 Ready to process SDP offers and detect faces!")
            print("   Press Ctrl+C to stop")
            print()
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopping server...")
        if FaceDetectionAPIHandler.face_system:
            FaceDetectionAPIHandler.face_system.is_running = False
        print("✅ Server stopped")
    except Exception as e:
        print(f"❌ Server error: {e}")

if __name__ == "__main__":
    main()
