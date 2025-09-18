"""
WebRTC SDP handler for real-time video streaming with motion detection.
Supports WebRTC offer/answer exchange for modern browser-based streaming.
"""
import json
import asyncio
import websockets
import cv2
import numpy as np
from typing import Optional, Dict, Any
import base64
from datetime import datetime
import threading
import queue
from src.utils.logger import get_logger
from src.utils.config import Config

try:
    import aiortc
    from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
    from aiortc.contrib.media import MediaPlayer
    WEBRTC_AVAILABLE = True
except ImportError:
    WEBRTC_AVAILABLE = False

class WebRTCFrameTrack(VideoStreamTrack):
    """Custom video track to capture frames from WebRTC stream."""
    
    def __init__(self):
        super().__init__()
        self.frame_queue = queue.Queue(maxsize=10)
        self.logger = get_logger("webrtc_track")
    
    async def recv(self):
        """Receive frame from WebRTC stream."""
        try:
            frame = await super().recv()
            # Convert frame to OpenCV format
            img = frame.to_ndarray(format="bgr24")
            
            # Add frame to queue for motion detection
            if not self.frame_queue.full():
                self.frame_queue.put(img)
            
            return frame
        except Exception as e:
            self.logger.error(f"Error receiving WebRTC frame: {e}")
            raise

class WebRTCCamHandler:
    """Handler for WebRTC-based camera streams using SDP offers."""
    
    def __init__(self, config: Config):
        """
        Initialize WebRTC camera handler.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = get_logger("webrtc_cam_handler")
        self.pc: Optional[RTCPeerConnection] = None
        self.video_track: Optional[WebRTCFrameTrack] = None
        self.is_connected = False
        self.current_frame: Optional[np.ndarray] = None
        self.frame_thread: Optional[threading.Thread] = None
        self.stop_flag = threading.Event()
        
        if not WEBRTC_AVAILABLE:
            self.logger.error("aiortc not available. Install with: pip install aiortc")
            raise ImportError("aiortc required for WebRTC support")
    
    async def handle_sdp_offer(self, sdp_offer: str) -> str:
        """
        Handle WebRTC SDP offer and return SDP answer.
        
        Args:
            sdp_offer: SDP offer string from client
            
        Returns:
            SDP answer string
        """
        try:
            self.logger.info("Processing WebRTC SDP offer")
            
            # Create peer connection
            self.pc = RTCPeerConnection()
            
            # Set up video track handler
            @self.pc.on("track")
            def on_track(track):
                self.logger.info(f"Track received: {track.kind}")
                if track.kind == "video":
                    self.video_track = WebRTCFrameTrack()
                    # Start frame processing thread
                    self._start_frame_processing()
            
            # Set remote description (SDP offer)
            await self.pc.setRemoteDescription(RTCSessionDescription(sdp_offer, type="offer"))
            
            # Create answer
            answer = await self.pc.createAnswer()
            await self.pc.setLocalDescription(answer)
            
            self.is_connected = True
            self.logger.info("WebRTC connection established")
            
            return self.pc.localDescription.sdp
            
        except Exception as e:
            self.logger.error(f"Error handling SDP offer: {e}")
            raise
    
    def _start_frame_processing(self):
        """Start background thread to process frames."""
        if self.frame_thread is None or not self.frame_thread.is_alive():
            self.stop_flag.clear()
            self.frame_thread = threading.Thread(target=self._process_frames, daemon=True)
            self.frame_thread.start()
    
    def _process_frames(self):
        """Process frames from WebRTC stream."""
        while not self.stop_flag.is_set() and self.video_track:
            try:
                # Get frame from queue with timeout
                if not self.video_track.frame_queue.empty():
                    frame = self.video_track.frame_queue.get(timeout=1.0)
                    self.current_frame = frame
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Error processing frame: {e}")
    
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Get current frame from WebRTC stream.
        
        Returns:
            Current frame as numpy array, None if not available
        """
        return self.current_frame
    
    def disconnect(self):
        """Disconnect WebRTC connection."""
        self.stop_flag.set()
        
        if self.pc:
            asyncio.create_task(self.pc.close())
            self.pc = None
        
        self.is_connected = False
        self.video_track = None
        self.current_frame = None
        
        self.logger.info("WebRTC connection closed")
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get WebRTC connection information."""
        info = {
            'connected': self.is_connected,
            'has_video_track': self.video_track is not None,
            'has_current_frame': self.current_frame is not None
        }
        
        if self.pc:
            info['ice_connection_state'] = self.pc.iceConnectionState
            info['connection_state'] = self.pc.connectionState
        
        return info

class WebRTCSignalingServer:
    """WebSocket signaling server for WebRTC SDP exchange."""
    
    def __init__(self, host: str = "localhost", port: int = 8765, cam_handler: WebRTCCamHandler = None):
        """
        Initialize signaling server.
        
        Args:
            host: Server host
            port: Server port  
            cam_handler: WebRTC camera handler
        """
        self.host = host
        self.port = port
        self.cam_handler = cam_handler
        self.logger = get_logger("webrtc_signaling")
        self.server = None
    
    async def handle_client(self, websocket, path):
        """Handle WebSocket client connections."""
        self.logger.info(f"Client connected: {websocket.remote_address}")
        
        try:
            async for message in websocket:
                data = json.loads(message)
                
                if data.get('type') == 'offer':
                    # Handle SDP offer
                    sdp_offer = data.get('sdp')
                    if sdp_offer and self.cam_handler:
                        try:
                            sdp_answer = await self.cam_handler.handle_sdp_offer(sdp_offer)
                            
                            # Send SDP answer back
                            response = {
                                'type': 'answer',
                                'sdp': sdp_answer
                            }
                            await websocket.send(json.dumps(response))
                            
                        except Exception as e:
                            error_response = {
                                'type': 'error',
                                'message': str(e)
                            }
                            await websocket.send(json.dumps(error_response))
                
                elif data.get('type') == 'ice-candidate':
                    # Handle ICE candidate (for future implementation)
                    self.logger.info("ICE candidate received")
                    
        except websockets.exceptions.ConnectionClosed:
            self.logger.info("Client disconnected")
        except Exception as e:
            self.logger.error(f"Error handling client: {e}")
    
    async def start_server(self):
        """Start the WebSocket signaling server."""
        self.logger.info(f"Starting WebRTC signaling server on {self.host}:{self.port}")
        
        self.server = await websockets.serve(
            self.handle_client,
            self.host,
            self.port
        )
        
        self.logger.info("WebRTC signaling server started")
        return self.server
    
    def stop_server(self):
        """Stop the signaling server."""
        if self.server:
            self.server.close()
            self.logger.info("WebRTC signaling server stopped")

class WebRTCMotionDetectionSystem:
    """Complete motion detection system with WebRTC support."""
    
    def __init__(self, config: Config):
        """Initialize WebRTC motion detection system."""
        self.config = config
        self.logger = get_logger("webrtc_motion_system")
        
        # Initialize components
        self.cam_handler = WebRTCCamHandler(config)
        self.signaling_server = WebRTCSignalingServer(
            host="localhost", 
            port=8765, 
            cam_handler=self.cam_handler
        )
        
        # Motion detection components (reuse existing)
        from src.motion_detector import MotionDetector
        from src.ai_detector import AIDetector
        from src.notification_system import NotificationSystem
        
        self.motion_detector = MotionDetector(config)
        self.ai_detector = AIDetector(config) if config.ENABLE_AI_DETECTION else None
        self.notification_system = NotificationSystem(config)
    
    async def start_system(self):
        """Start the complete WebRTC motion detection system."""
        self.logger.info("Starting WebRTC Motion Detection System")
        
        # Start signaling server
        await self.signaling_server.start_server()
        
        # Start motion detection loop
        await self._motion_detection_loop()
    
    async def _motion_detection_loop(self):
        """Main motion detection processing loop."""
        self.logger.info("Starting motion detection loop")
        
        frame_count = 0
        
        while True:
            try:
                # Get frame from WebRTC stream
                frame = self.cam_handler.get_frame()
                
                if frame is not None:
                    frame_count += 1
                    
                    # Detect motion
                    motion_detected, contours = self.motion_detector.detect_motion(frame)
                    
                    if motion_detected:
                        self.logger.debug(f"Motion detected in frame {frame_count}")
                        
                        # Capture image if interval allows
                        if self.motion_detector.should_capture_image():
                            image_path = self.motion_detector.capture_motion_image(frame)
                            
                            if image_path:
                                self.logger.info(f"Motion image captured: {image_path}")
                                
                                # AI analysis
                                ai_analysis = None
                                if self.ai_detector and self.ai_detector.is_available():
                                    ai_analysis = self.ai_detector.analyze_motion_with_ai(frame, contours)
                                
                                # Send notifications
                                motion_analysis = self.motion_detector.get_motion_analysis()
                                self.notification_system.notify_motion_detected(
                                    image_path=image_path,
                                    motion_analysis=motion_analysis,
                                    ai_analysis=ai_analysis
                                )
                
                # Small delay to prevent excessive CPU usage
                await asyncio.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error in motion detection loop: {e}")
                await asyncio.sleep(1)
    
    def stop_system(self):
        """Stop the WebRTC motion detection system."""
        self.logger.info("Stopping WebRTC Motion Detection System")
        
        self.cam_handler.disconnect()
        self.signaling_server.stop_server()
        
        if self.notification_system:
            self.notification_system.stop_processing_notifications()

# Utility functions for WebRTC integration

def create_webrtc_html_client() -> str:
    """Create HTML client for WebRTC testing."""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>WebRTC Motion Detection Client</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        video { width: 640px; height: 480px; border: 1px solid #ccc; }
        button { padding: 10px 20px; margin: 5px; font-size: 16px; }
        .status { margin: 10px 0; padding: 10px; background: #f0f0f0; }
    </style>
</head>
<body>
    <h1>🎥 WebRTC Motion Detection System</h1>
    
    <div class="status" id="status">Ready to connect...</div>
    
    <video id="localVideo" autoplay muted></video>
    
    <div>
        <button onclick="startCamera()">Start Camera</button>
        <button onclick="connectToServer()">Connect to Motion Detection</button>
        <button onclick="stopConnection()">Stop</button>
    </div>
    
    <div id="logs"></div>

    <script>
        let localVideo = document.getElementById('localVideo');
        let localStream = null;
        let peerConnection = null;
        let websocket = null;
        
        const servers = {
            iceServers: [
                { urls: 'stun:stun.l.google.com:19302' }
            ]
        };
        
        function log(message) {
            console.log(message);
            document.getElementById('logs').innerHTML += '<div>' + new Date().toLocaleTimeString() + ': ' + message + '</div>';
        }
        
        function updateStatus(message) {
            document.getElementById('status').textContent = message;
            log(message);
        }
        
        async function startCamera() {
            try {
                localStream = await navigator.mediaDevices.getUserMedia({
                    video: { width: 640, height: 480 },
                    audio: false
                });
                localVideo.srcObject = localStream;
                updateStatus('Camera started successfully');
            } catch (error) {
                updateStatus('Error accessing camera: ' + error.message);
            }
        }
        
        async function connectToServer() {
            if (!localStream) {
                updateStatus('Please start camera first');
                return;
            }
            
            try {
                // Connect to signaling server
                websocket = new WebSocket('ws://localhost:8765');
                
                websocket.onopen = () => {
                    updateStatus('Connected to signaling server');
                    createPeerConnection();
                };
                
                websocket.onmessage = async (event) => {
                    const data = JSON.parse(event.data);
                    
                    if (data.type === 'answer') {
                        await peerConnection.setRemoteDescription(new RTCSessionDescription({
                            type: 'answer',
                            sdp: data.sdp
                        }));
                        updateStatus('WebRTC connection established!');
                    } else if (data.type === 'error') {
                        updateStatus('Server error: ' + data.message);
                    }
                };
                
                websocket.onerror = (error) => {
                    updateStatus('WebSocket error: ' + error);
                };
                
            } catch (error) {
                updateStatus('Connection error: ' + error.message);
            }
        }
        
        async function createPeerConnection() {
            peerConnection = new RTCPeerConnection(servers);
            
            // Add local stream
            localStream.getTracks().forEach(track => {
                peerConnection.addTrack(track, localStream);
            });
            
            // Create offer
            const offer = await peerConnection.createOffer();
            await peerConnection.setLocalDescription(offer);
            
            // Send offer to server
            websocket.send(JSON.stringify({
                type: 'offer',
                sdp: offer.sdp
            }));
            
            updateStatus('SDP offer sent to motion detection system');
        }
        
        function stopConnection() {
            if (peerConnection) {
                peerConnection.close();
                peerConnection = null;
            }
            
            if (websocket) {
                websocket.close();
                websocket = null;
            }
            
            if (localStream) {
                localStream.getTracks().forEach(track => track.stop());
                localStream = null;
                localVideo.srcObject = null;
            }
            
            updateStatus('Disconnected');
        }
    </script>
</body>
</html>
    """

async def run_webrtc_demo():
    """Run WebRTC motion detection demo."""
    from src.utils.config import Config
    
    config = Config()
    config.create_directories()
    
    # Create WebRTC system
    webrtc_system = WebRTCMotionDetectionSystem(config)
    
    print("🎥 Starting WebRTC Motion Detection System")
    print("=" * 50)
    print("1. Save the HTML client to a file and open in browser")
    print("2. Click 'Start Camera' to access your webcam")
    print("3. Click 'Connect to Motion Detection' to start streaming")
    print("4. Motion will be detected and images captured every 30 minutes")
    print()
    print("WebRTC Signaling Server: ws://localhost:8765")
    print("Press Ctrl+C to stop")
    
    try:
        await webrtc_system.start_system()
    except KeyboardInterrupt:
        print("\nStopping WebRTC system...")
        webrtc_system.stop_system()

if __name__ == "__main__":
    if WEBRTC_AVAILABLE:
        asyncio.run(run_webrtc_demo())
    else:
        print("❌ aiortc not available. Install with: pip install aiortc")
        print("📝 This enables WebRTC SDP support for real-time streaming")
