"""
Image processing utilities for the motion detection system.
"""
import cv2
import numpy as np
from datetime import datetime
from typing import Tuple, Optional
import os
from PIL import Image

def save_image_with_timestamp(
    image: np.ndarray,
    directory: str,
    prefix: str = "motion_capture",
    format: str = "jpg"
) -> str:
    """
    Save an image with a timestamp in the filename.
    
    Args:
        image: OpenCV image array
        directory: Directory to save the image
        prefix: Filename prefix
        format: Image format (jpg, png, etc.)
    
    Returns:
        Full path to the saved image
    """
    # Create directory if it doesn't exist
    os.makedirs(directory, exist_ok=True)
    
    # Generate timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
    filename = f"{prefix}_{timestamp}.{format}"
    filepath = os.path.join(directory, filename)
    
    # Save image
    cv2.imwrite(filepath, image)
    return filepath

def resize_image(
    image: np.ndarray,
    max_width: int = 800,
    max_height: int = 600
) -> np.ndarray:
    """
    Resize image while maintaining aspect ratio.
    
    Args:
        image: Input image
        max_width: Maximum width
        max_height: Maximum height
    
    Returns:
        Resized image
    """
    height, width = image.shape[:2]
    
    # Calculate scaling factor
    scale_w = max_width / width
    scale_h = max_height / height
    scale = min(scale_w, scale_h, 1.0)  # Don't upscale
    
    if scale < 1.0:
        new_width = int(width * scale)
        new_height = int(height * scale)
        image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
    
    return image

def add_timestamp_overlay(
    image: np.ndarray,
    timestamp: Optional[datetime] = None,
    position: str = "bottom_right"
) -> np.ndarray:
    """
    Add timestamp overlay to an image.
    
    Args:
        image: Input image
        timestamp: Timestamp to overlay (uses current time if None)
        position: Position for timestamp ("top_left", "top_right", "bottom_left", "bottom_right")
    
    Returns:
        Image with timestamp overlay
    """
    if timestamp is None:
        timestamp = datetime.now()
    
    # Format timestamp
    timestamp_str = timestamp.strftime("%Y-%m-%d %H:%M:%S")
    
    # Get image dimensions
    height, width = image.shape[:2]
    
    # Font settings
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    font_thickness = 2
    font_color = (255, 255, 255)  # White
    background_color = (0, 0, 0)  # Black
    
    # Get text size
    (text_width, text_height), baseline = cv2.getTextSize(timestamp_str, font, font_scale, font_thickness)
    
    # Calculate position
    padding = 10
    if position == "top_left":
        x, y = padding, text_height + padding
    elif position == "top_right":
        x, y = width - text_width - padding, text_height + padding
    elif position == "bottom_left":
        x, y = padding, height - padding
    elif position == "bottom_right":
        x, y = width - text_width - padding, height - padding
    else:
        x, y = width - text_width - padding, height - padding  # Default to bottom_right
    
    # Draw background rectangle
    cv2.rectangle(image, (x - 5, y - text_height - 5), (x + text_width + 5, y + baseline + 5), background_color, -1)
    
    # Draw text
    cv2.putText(image, timestamp_str, (x, y), font, font_scale, font_color, font_thickness)
    
    return image

def draw_motion_boxes(
    image: np.ndarray,
    contours: list,
    min_area: int = 500
) -> np.ndarray:
    """
    Draw bounding boxes around motion areas.
    
    Args:
        image: Input image
        contours: List of contours detected
        min_area: Minimum contour area to draw
    
    Returns:
        Image with motion boxes drawn
    """
    for contour in contours:
        area = cv2.contourArea(contour)
        if area > min_area:
            x, y, w, h = cv2.boundingRect(contour)
            cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Add area text
            area_text = f"Area: {int(area)}"
            cv2.putText(image, area_text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    
    return image

def cleanup_old_images(directory: str, max_files: int = 1000) -> int:
    """
    Clean up old images to maintain storage limits.
    
    Args:
        directory: Directory containing images
        max_files: Maximum number of files to keep
    
    Returns:
        Number of files deleted
    """
    if not os.path.exists(directory):
        return 0
    
    # Get all image files with their modification times
    image_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff')
    files = []
    
    for filename in os.listdir(directory):
        if filename.lower().endswith(image_extensions):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                mtime = os.path.getmtime(filepath)
                files.append((filepath, mtime))
    
    # Sort by modification time (oldest first)
    files.sort(key=lambda x: x[1])
    
    # Delete oldest files if we exceed the limit
    deleted_count = 0
    while len(files) > max_files:
        filepath_to_delete = files.pop(0)[0]
        try:
            os.remove(filepath_to_delete)
            deleted_count += 1
        except OSError:
            pass  # File might have been deleted by another process
    
    return deleted_count
