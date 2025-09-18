"""
Motion detection system using OpenCV for background subtraction and contour analysis.
"""
import cv2
import numpy as np
from typing import List, Tuple, Optional
from datetime import datetime, timedelta
import threading
import time
from src.utils.logger import get_logger
from src.utils.config import Config
from src.utils.image_utils import save_image_with_timestamp, add_timestamp_overlay, draw_motion_boxes

class MotionDetector:
    """Motion detection using background subtraction and contour analysis."""
    
    def __init__(self, config: Config):
        """
        Initialize the motion detector.
        
        Args:
            config: Configuration object with motion detection settings
        """
        self.config = config
        self.logger = get_logger("motion_detector")
        
        # Background subtractor
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=config.MOTION_THRESHOLD
        )
        
        # Motion detection state
        self.last_capture_time: Optional[datetime] = None
        self.motion_detected = False
        self.contours_cache: List[np.ndarray] = []
        
        # Threading
        self.processing_lock = threading.Lock()
        
    def detect_motion(self, frame: np.ndarray) -> Tuple[bool, List[np.ndarray]]:
        """
        Detect motion in a frame using background subtraction.
        
        Args:
            frame: Input frame
            
        Returns:
            Tuple of (motion_detected, contours_list)
        """
        try:
            with self.processing_lock:
                # Apply background subtraction
                fg_mask = self.bg_subtractor.apply(frame)
                
                # Remove shadows and noise
                fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, 
                                         cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
                fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, 
                                         cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
                
                # Find contours
                contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                # Filter contours by area
                significant_contours = []
                total_motion_area = 0
                
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if self.config.MIN_AREA <= area <= self.config.MAX_AREA:
                        significant_contours.append(contour)
                        total_motion_area += area
                
                # Determine if motion is detected
                motion_detected = len(significant_contours) > 0 and total_motion_area > self.config.MIN_AREA
                
                if motion_detected:
                    self.motion_detected = True
                    self.contours_cache = significant_contours
                    self.logger.debug(f"Motion detected: {len(significant_contours)} objects, "
                                    f"total area: {total_motion_area}")
                else:
                    self.motion_detected = False
                    self.contours_cache = []
                
                return motion_detected, significant_contours
                
        except Exception as e:
            self.logger.error(f"Error in motion detection: {e}")
            return False, []
    
    def should_capture_image(self) -> bool:
        """
        Determine if an image should be captured based on timing and mode.
        
        Returns:
            True if image should be captured, False otherwise
        """
        if not self.motion_detected:
            return False
        
        return self.should_capture_motion()
    
    def should_capture_motion(self) -> bool:
        """
        Determine if motion should be captured based on timing and mode.
        
        Returns:
            True if motion should be captured
        """
        # Check if live stream mode (no intervals)
        if hasattr(self.config, 'LIVE_STREAM_MODE') and self.config.LIVE_STREAM_MODE:
            return True
        
        # Check if capture interval is disabled (0 minutes)
        if self.config.CAPTURE_INTERVAL_MINUTES == 0:
            return True
        
        # Standard interval-based capture
        if self.last_capture_time is None:
            return True
        
        time_since_last = datetime.now() - self.last_capture_time
        interval = timedelta(minutes=self.config.CAPTURE_INTERVAL_MINUTES)
        
        return time_since_last >= interval
    
    def capture_motion_image(self, frame: np.ndarray) -> Optional[str]:
        """
        Capture and save an image with motion detection overlay.
        
        Args:
            frame: Original frame to save
            
        Returns:
            Path to saved image if successful, None otherwise
        """
        if not self.should_capture_image():
            return None
        
        try:
            # Create a copy of the frame for processing
            annotated_frame = frame.copy()
            
            # Add timestamp overlay
            annotated_frame = add_timestamp_overlay(annotated_frame, datetime.now())
            
            # Draw motion detection boxes
            if self.contours_cache:
                annotated_frame = draw_motion_boxes(
                    annotated_frame, 
                    self.contours_cache, 
                    self.config.MIN_AREA
                )
            
            # Save the image
            image_path = save_image_with_timestamp(
                annotated_frame,
                self.config.CAPTURE_DIRECTORY,
                "motion_detected"
            )
            
            # Update last capture time
            self.last_capture_time = datetime.now()
            
            self.logger.info(f"Motion image captured: {image_path}")
            return image_path
            
        except Exception as e:
            self.logger.error(f"Error capturing motion image: {e}")
            return None
    
    def get_motion_analysis(self) -> dict:
        """
        Get detailed analysis of current motion detection state.
        
        Returns:
            Dictionary containing motion analysis data
        """
        analysis = {
            'motion_detected': self.motion_detected,
            'num_objects': len(self.contours_cache),
            'last_capture_time': self.last_capture_time.isoformat() if self.last_capture_time else None,
            'time_since_last_capture': None,
            'can_capture': self.should_capture_image(),
            'objects': []
        }
        
        # Calculate time since last capture
        if self.last_capture_time:
            time_diff = datetime.now() - self.last_capture_time
            analysis['time_since_last_capture'] = str(time_diff)
        
        # Analyze individual objects
        for i, contour in enumerate(self.contours_cache):
            area = cv2.contourArea(contour)
            x, y, w, h = cv2.boundingRect(contour)
            
            analysis['objects'].append({
                'id': i,
                'area': int(area),
                'bounding_box': {'x': int(x), 'y': int(y), 'width': int(w), 'height': int(h)},
                'centroid': {
                    'x': int(x + w/2),
                    'y': int(y + h/2)
                }
            })
        
        return analysis
    
    def reset_motion_state(self) -> None:
        """Reset the motion detection state."""
        with self.processing_lock:
            self.motion_detected = False
            self.contours_cache = []
            self.logger.debug("Motion detection state reset")
    
    def update_config(self, new_config: Config) -> None:
        """
        Update motion detection configuration.
        
        Args:
            new_config: New configuration object
        """
        self.config = new_config
        
        # Update background subtractor parameters
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=new_config.MOTION_THRESHOLD
        )
        
        self.logger.info("Motion detector configuration updated")
    
    def get_debug_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Get a debug frame showing motion detection visualization.
        
        Args:
            frame: Original frame
            
        Returns:
            Frame with motion detection overlay for debugging
        """
        try:
            # Get foreground mask
            fg_mask = self.bg_subtractor.apply(frame.copy())
            
            # Convert mask to 3-channel for overlay
            fg_mask_colored = cv2.cvtColor(fg_mask, cv2.COLOR_GRAY2BGR)
            
            # Create debug frame
            debug_frame = frame.copy()
            
            # Draw motion areas
            if self.contours_cache:
                debug_frame = draw_motion_boxes(debug_frame, self.contours_cache, self.config.MIN_AREA)
            
            # Add motion status text
            status_text = f"Motion: {'YES' if self.motion_detected else 'NO'}"
            cv2.putText(debug_frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, 
                       (0, 255, 0) if self.motion_detected else (0, 0, 255), 2)
            
            # Add capture status
            capture_status = f"Can Capture: {'YES' if self.should_capture_image() else 'NO'}"
            cv2.putText(debug_frame, capture_status, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, 
                       (255, 255, 255), 2)
            
            return debug_frame
            
        except Exception as e:
            self.logger.error(f"Error creating debug frame: {e}")
            return frame
