#!/usr/bin/env python3
"""
Google Nest API Integration for Face Detection
Handles Google Nest camera API calls and video stream extraction.
"""

import requests
import json
import cv2
import numpy as np
from typing import Optional, Dict, Any
import logging
import time

class GoogleNestAPIHandler:
    """Handler for Google Nest Smart Device Management API."""
    
    def __init__(self, api_url: str, access_token: str):
        """Initialize with API URL and access token."""
        self.api_url = api_url.rstrip('/')
        self.access_token = access_token.replace('Bearer ', '').strip()
        self.logger = logging.getLogger(__name__)
        
        # Set up headers for API requests
        self.headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        self.devices = []
        self.selected_device = None
        
    def get_devices(self) -> list:
        """Get list of Google Nest devices."""
        try:
            response = requests.get(self.api_url, headers=self.headers)
            response.raise_for_status()
            
            data = response.json()
            self.devices = data.get('devices', [])
            
            self.logger.info(f"Found {len(self.devices)} Google Nest devices")
            return self.devices
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error getting devices: {e}")
            return []
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            return []
    
    def list_cameras(self) -> list:
        """Get list of camera devices."""
        if not self.devices:
            self.get_devices()
        
        cameras = []
        for device in self.devices:
            device_type = device.get('type', '')
            if 'camera' in device_type.lower() or 'CAMERA' in device_type:
                cameras.append({
                    'name': device.get('name', 'Unknown Camera'),
                    'device_id': device.get('name', '').split('/')[-1],
                    'type': device.get('type', ''),
                    'traits': device.get('traits', {}),
                    'full_device': device
                })
        
        return cameras
    
    def select_camera(self, camera_index: int = 0) -> Optional[Dict[str, Any]]:
        """Select a camera device."""
        cameras = self.list_cameras()
        if not cameras:
            self.logger.error("No cameras found")
            return None
        
        if 0 <= camera_index < len(cameras):
            self.selected_device = cameras[camera_index]
            self.logger.info(f"Selected camera: {self.selected_device['name']}")
            return self.selected_device
        
        return None
    
    def get_rtsp_stream_url(self, camera_device: Dict[str, Any] = None) -> Optional[str]:
        """Get RTSP stream URL for camera."""
        try:
            device = camera_device or self.selected_device
            if not device:
                self.logger.error("No camera device selected")
                return None
            
            device_name = device['full_device'].get('name', '')
            
            # Execute command to generate RTSP stream
            command_url = f"{self.api_url.replace('/devices', '')}/devices/{device_name}:executeCommand"
            
            command_data = {
                "command": "sdm.devices.commands.CameraLiveStream.GenerateRtspStream",
                "params": {}
            }
            
            response = requests.post(command_url, headers=self.headers, json=command_data)
            response.raise_for_status()
            
            result = response.json()
            stream_urls = result.get('results', {}).get('streamUrls', {})
            rtsp_url = stream_urls.get('rtspUrl')
            
            if rtsp_url:
                self.logger.info(f"Generated RTSP stream URL: {rtsp_url[:50]}...")
                return rtsp_url
            else:
                self.logger.error("No RTSP URL in response")
                return None
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error generating RTSP stream: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error generating stream: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test connection to Google Nest API."""
        try:
            devices = self.get_devices()
            if devices:
                cameras = self.list_cameras()
                print(f"✅ Connected to Google Nest API")
                print(f"📱 Found {len(devices)} devices total")
                print(f"📹 Found {len(cameras)} cameras")
                
                for i, camera in enumerate(cameras):
                    print(f"   {i+1}. {camera['name']} ({camera['type']})")
                
                return True
            else:
                print("❌ No devices found or connection failed")
                return False
                
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            return False

def create_nest_api_video_source(api_url: str, access_token: str) -> Optional[str]:
    """Create video source from Google Nest API."""
    try:
        print("🔗 Connecting to Google Nest API...")
        nest_handler = GoogleNestAPIHandler(api_url, access_token)
        
        # Test connection
        if not nest_handler.test_connection():
            return None
        
        # Get cameras
        cameras = nest_handler.list_cameras()
        if not cameras:
            print("❌ No cameras found")
            return None
        
        # Select camera (use first camera by default)
        selected_camera = nest_handler.select_camera(0)
        if not selected_camera:
            print("❌ Could not select camera")
            return None
        
        print(f"📹 Selected camera: {selected_camera['name']}")
        
        # Get RTSP stream
        print("🎥 Generating RTSP stream...")
        rtsp_url = nest_handler.get_rtsp_stream_url(selected_camera)
        
        if rtsp_url:
            print(f"✅ RTSP stream ready: {rtsp_url[:50]}...")
            return rtsp_url
        else:
            print("❌ Could not generate RTSP stream")
            return None
            
    except Exception as e:
        print(f"❌ Error creating video source: {e}")
        return None

if __name__ == "__main__":
    # Test the Google Nest API handler
    import os
    import sys
    
    # Add src to path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
    
    try:
        from src.utils.config import Config
        config = Config()
        
        if hasattr(config, 'NEST_CAM_URL') and hasattr(config, 'NEST_ACCESS_TOKEN'):
            api_url = config.NEST_CAM_URL
            access_token = config.NEST_ACCESS_TOKEN
            
            print("🎥 Testing Google Nest API Integration")
            print("=" * 40)
            
            rtsp_url = create_nest_api_video_source(api_url, access_token)
            if rtsp_url:
                print(f"\n✅ Success! RTSP URL: {rtsp_url}")
                print("🔄 Ready for face detection!")
            else:
                print("\n❌ Failed to get video stream")
        else:
            print("❌ Google Nest API configuration not found")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
