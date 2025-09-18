"""
Google Nest Camera handler for video stream access and management.
"""
import cv2
import requests
import numpy as np
from typing import Optional, Generator
import time
import threading
from src.utils.logger import get_logger
from src.utils.config import Config

class NestCamHandler:
    """Handler for Google Nest camera video streams."""
    
    def __init__(self, cam_url: str, access_token: Optional[str] = None):
        """
        Initialize the Nest camera handler.
        
        Args:
            cam_url: Camera stream URL
            access_token: Access token for authentication
        """
        self.cam_url = cam_url
        self.access_token = access_token
        self.logger = get_logger("nest_cam_handler")
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self.reconnect_delay = 5  # seconds
        
    def connect(self) -> bool:
        """
        Connect to the camera stream.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.logger.info(f"Connecting to camera stream: {self.cam_url}")
            
            # For Google Nest cameras, you might need to use the proper API endpoint
            # This is a simplified example - actual implementation depends on your specific setup
            
            # If using direct RTSP/HTTP stream
            if self.cam_url.startswith(('rtsp://', 'http://', 'https://')):
                self.cap = cv2.VideoCapture(self.cam_url)
            else:
                # If using Google Nest API, you'd typically get the stream URL first
                stream_url = self._get_stream_url()
                if stream_url:
                    self.cap = cv2.VideoCapture(stream_url)
                else:
                    self.logger.error("Failed to get stream URL from Google Nest API")
                    return False
            
            if self.cap and self.cap.isOpened():
                # Set buffer size to reduce latency
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                
                # Test frame capture
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    self.is_connected = True
                    self.reconnect_attempts = 0
                    self.logger.info("Successfully connected to camera stream")
                    return True
                else:
                    self.logger.error("Failed to read frame from camera stream")
                    return False
            else:
                self.logger.error("Failed to open camera stream")
                return False
                
        except Exception as e:
            self.logger.error(f"Error connecting to camera: {e}")
            return False
    
    def _get_stream_url(self) -> Optional[str]:
        """
        Get the actual stream URL from Google Nest API.
        This is a placeholder - implement based on your specific API setup.
        
        Returns:
            Stream URL if successful, None otherwise
        """
        try:
            # This is where you'd implement the actual Google Nest API call
            # to get the stream URL using your access token
            
            # Example API call structure (adjust based on actual API):
            if self.access_token:
                headers = {
                    'Authorization': f'Bearer {self.access_token}',
                    'Content-Type': 'application/json'
                }
                
                # This is a placeholder URL - replace with actual Google Nest API endpoint
                api_url = f"https://smartdevicemanagement.googleapis.com/v1/enterprises/YOUR_PROJECT_ID/devices"
                
                response = requests.get(api_url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    # Extract stream URL from response
                    # This structure depends on the actual API response format
                    return data.get('streamUrl', self.cam_url)
            
            # Fallback to direct URL
            return self.cam_url
            
        except Exception as e:
            self.logger.error(f"Error getting stream URL: {e}")
            return self.cam_url
    
    def disconnect(self) -> None:
        """Disconnect from the camera stream."""
        if self.cap:
            self.cap.release()
            self.cap = None
        self.is_connected = False
        self.logger.info("Disconnected from camera stream")
    
    def reconnect(self) -> bool:
        """
        Attempt to reconnect to the camera stream.
        
        Returns:
            True if reconnection successful, False otherwise
        """
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            self.logger.error(f"Max reconnection attempts ({self.max_reconnect_attempts}) reached")
            return False
        
        self.reconnect_attempts += 1
        self.logger.info(f"Attempting to reconnect (attempt {self.reconnect_attempts}/{self.max_reconnect_attempts})")
        
        self.disconnect()
        time.sleep(self.reconnect_delay)
        
        return self.connect()
    
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Get a single frame from the camera stream.
        
        Returns:
            Frame as numpy array if successful, None otherwise
        """
        if not self.is_connected or not self.cap:
            if not self.reconnect():
                return None
        
        try:
            ret, frame = self.cap.read()
            if ret and frame is not None:
                return frame
            else:
                self.logger.warning("Failed to read frame, attempting reconnection")
                if self.reconnect():
                    ret, frame = self.cap.read()
                    return frame if ret else None
                return None
                
        except Exception as e:
            self.logger.error(f"Error reading frame: {e}")
            return None
    
    def get_frame_generator(self) -> Generator[np.ndarray, None, None]:
        """
        Get a generator that yields frames from the camera stream.
        
        Yields:
            Frames as numpy arrays
        """
        while True:
            frame = self.get_frame()
            if frame is not None:
                yield frame
            else:
                # Small delay to prevent tight loop when camera is unavailable
                time.sleep(0.1)
    
    def get_camera_info(self) -> dict:
        """
        Get camera information and stream properties.
        
        Returns:
            Dictionary containing camera information
        """
        info = {
            'connected': self.is_connected,
            'url': self.cam_url,
            'reconnect_attempts': self.reconnect_attempts
        }
        
        if self.cap and self.is_connected:
            try:
                info.update({
                    'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                    'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                    'fps': self.cap.get(cv2.CAP_PROP_FPS),
                    'codec': int(self.cap.get(cv2.CAP_PROP_FOURCC))
                })
            except Exception as e:
                self.logger.warning(f"Could not get camera properties: {e}")
        
        return info
    
    def is_healthy(self) -> bool:
        """
        Check if the camera connection is healthy.
        
        Returns:
            True if camera is connected and working, False otherwise
        """
        if not self.is_connected:
            return False
        
        # Try to get a frame to verify connection health
        frame = self.get_frame()
        return frame is not None
