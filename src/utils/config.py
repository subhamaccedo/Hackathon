"""
Configuration management for the motion detection system.
"""
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', '.env')
if not os.path.exists(env_path):
    # Fallback to relative path from current working directory
    env_path = os.path.join(os.getcwd(), 'config', '.env')
load_dotenv(env_path)

class Config:
    """Configuration class for motion detection system."""
    
    # Google Nest Cam Settings
    NEST_CAM_URL: str = os.getenv('NEST_CAM_URL', '')
    NEST_ACCESS_TOKEN: str = os.getenv('NEST_ACCESS_TOKEN', '')
    
    # Motion Detection Settings
    MOTION_THRESHOLD: int = int(os.getenv('MOTION_THRESHOLD', '25'))
    CAPTURE_INTERVAL_MINUTES: int = int(os.getenv('CAPTURE_INTERVAL_MINUTES', '30'))
    MIN_AREA: int = int(os.getenv('MIN_AREA', '500'))
    MAX_AREA: int = int(os.getenv('MAX_AREA', '50000'))
    
    # AI Detection Settings
    AI_CONFIDENCE_THRESHOLD: float = float(os.getenv('AI_CONFIDENCE_THRESHOLD', '0.5'))
    ENABLE_AI_DETECTION: bool = os.getenv('ENABLE_AI_DETECTION', 'true').lower() == 'true'
    AI_MODEL_PATH: str = os.getenv('AI_MODEL_PATH', './data/models/yolov8n.pt')
    
    # Notification Settings
    ENABLE_EMAIL_NOTIFICATIONS: bool = os.getenv('ENABLE_EMAIL_NOTIFICATIONS', 'true').lower() == 'true'
    EMAIL_SMTP_SERVER: str = os.getenv('EMAIL_SMTP_SERVER', 'smtp.gmail.com')
    EMAIL_SMTP_PORT: int = int(os.getenv('EMAIL_SMTP_PORT', '587'))
    EMAIL_FROM: str = os.getenv('EMAIL_FROM', '')
    EMAIL_PASSWORD: str = os.getenv('EMAIL_PASSWORD', '')
    EMAIL_TO: str = os.getenv('EMAIL_TO', '')
    
    ENABLE_DESKTOP_NOTIFICATIONS: bool = os.getenv('ENABLE_DESKTOP_NOTIFICATIONS', 'true').lower() == 'true'
    
    # Storage Settings
    CAPTURE_DIRECTORY: str = os.getenv('CAPTURE_DIRECTORY', './data/captures')
    MAX_STORED_IMAGES: int = int(os.getenv('MAX_STORED_IMAGES', '1000'))
    LOG_DIRECTORY: str = os.getenv('LOG_DIRECTORY', './logs')
    AUTO_DELETE_CAPTURES: bool = os.getenv('AUTO_DELETE_CAPTURES', 'true').lower() == 'true'
    CAPTURE_RETENTION_MINUTES: int = int(os.getenv('CAPTURE_RETENTION_MINUTES', '1'))
    
    # System Settings
    DEBUG_MODE: bool = os.getenv('DEBUG_MODE', 'false').lower() == 'true'
    FRAME_SKIP: int = int(os.getenv('FRAME_SKIP', '2'))
    PROCESSING_THREADS: int = int(os.getenv('PROCESSING_THREADS', '2'))
    
    # WebRTC Settings
    WEBRTC_SIGNALING_HOST: str = os.getenv('WEBRTC_SIGNALING_HOST', 'localhost')
    WEBRTC_SIGNALING_PORT: int = int(os.getenv('WEBRTC_SIGNALING_PORT', '8080'))
    ENABLE_WEBRTC: bool = os.getenv('ENABLE_WEBRTC', 'true').lower() == 'true'
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that required configuration values are present."""
        required_fields = [
            'NEST_CAM_URL',
            'CAPTURE_DIRECTORY'
        ]
        
        missing_fields = []
        for field in required_fields:
            if not getattr(cls, field):
                missing_fields.append(field)
        
        if missing_fields:
            raise ValueError(f"Missing required configuration fields: {', '.join(missing_fields)}")
        
        return True
    
    @classmethod
    def create_directories(cls) -> None:
        """Create necessary directories if they don't exist."""
        directories = [
            cls.CAPTURE_DIRECTORY,
            cls.LOG_DIRECTORY,
            os.path.dirname(cls.AI_MODEL_PATH)
        ]
        
        for directory in directories:
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
