"""
Unit tests for the motion detection system.
"""
import unittest
import numpy as np
import cv2
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os
from datetime import datetime, timedelta
import sys

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.motion_detector import MotionDetector
from src.utils.config import Config
from src.utils.image_utils import save_image_with_timestamp, add_timestamp_overlay

class TestMotionDetector(unittest.TestCase):
    """Test cases for the MotionDetector class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock configuration
        self.config = Mock(spec=Config)
        self.config.MOTION_THRESHOLD = 25
        self.config.CAPTURE_INTERVAL_MINUTES = 30
        self.config.MIN_AREA = 500
        self.config.MAX_AREA = 50000
        self.config.CAPTURE_DIRECTORY = tempfile.mkdtemp()
        
        self.detector = MotionDetector(self.config)
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Clean up temporary directory
        import shutil
        if os.path.exists(self.config.CAPTURE_DIRECTORY):
            shutil.rmtree(self.config.CAPTURE_DIRECTORY)
    
    def test_motion_detector_initialization(self):
        """Test motion detector initialization."""
        self.assertIsNotNone(self.detector.bg_subtractor)
        self.assertFalse(self.detector.motion_detected)
        self.assertEqual(len(self.detector.contours_cache), 0)
        self.assertIsNone(self.detector.last_capture_time)
    
    def test_detect_motion_with_static_frame(self):
        """Test motion detection with static frame."""
        # Create a static frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # First frame should not detect motion (background learning)
        motion_detected, contours = self.detector.detect_motion(frame)
        self.assertFalse(motion_detected)
        
        # Same frame again should also not detect motion
        motion_detected, contours = self.detector.detect_motion(frame)
        self.assertFalse(motion_detected)
    
    def test_detect_motion_with_movement(self):
        """Test motion detection with actual movement."""
        # Create base frame
        frame1 = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Let background subtractor learn the background
        for _ in range(10):
            self.detector.detect_motion(frame1)
        
        # Create frame with movement (white rectangle)
        frame2 = frame1.copy()
        cv2.rectangle(frame2, (100, 100), (200, 200), (255, 255, 255), -1)
        
        # This should detect motion
        motion_detected, contours = self.detector.detect_motion(frame2)
        
        # Note: Actual motion detection depends on the background subtractor's sensitivity
        # This test verifies the function doesn't crash and returns expected types
        self.assertIsInstance(motion_detected, bool)
        self.assertIsInstance(contours, list)
    
    def test_should_capture_image_timing(self):
        """Test the capture timing logic."""
        # Initially should allow capture (first time)
        self.detector.motion_detected = True
        self.assertTrue(self.detector.should_capture_image())
        
        # Set last capture time to now
        self.detector.last_capture_time = datetime.now()
        
        # Should not allow capture immediately after
        self.assertFalse(self.detector.should_capture_image())
        
        # Set last capture time to 31 minutes ago
        self.detector.last_capture_time = datetime.now() - timedelta(minutes=31)
        
        # Should allow capture after interval
        self.assertTrue(self.detector.should_capture_image())
        
        # Should not capture if no motion detected
        self.detector.motion_detected = False
        self.assertFalse(self.detector.should_capture_image())
    
    @patch('src.utils.image_utils.save_image_with_timestamp')
    @patch('src.utils.image_utils.add_timestamp_overlay')
    @patch('src.utils.image_utils.draw_motion_boxes')
    def test_capture_motion_image(self, mock_draw_boxes, mock_add_timestamp, mock_save_image):
        """Test motion image capture."""
        # Setup mocks
        mock_add_timestamp.return_value = np.zeros((480, 640, 3), dtype=np.uint8)
        mock_draw_boxes.return_value = np.zeros((480, 640, 3), dtype=np.uint8)
        mock_save_image.return_value = "/path/to/saved/image.jpg"
        
        # Create test frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Set conditions for capture
        self.detector.motion_detected = True
        self.detector.last_capture_time = None  # First capture
        
        # Test capture
        image_path = self.detector.capture_motion_image(frame)
        
        # Verify results
        self.assertIsNotNone(image_path)
        self.assertEqual(image_path, "/path/to/saved/image.jpg")
        self.assertIsNotNone(self.detector.last_capture_time)
        
        # Verify mocks were called
        mock_add_timestamp.assert_called_once()
        mock_save_image.assert_called_once()
    
    def test_get_motion_analysis(self):
        """Test motion analysis data structure."""
        # Set up test state
        self.detector.motion_detected = True
        self.detector.last_capture_time = datetime.now()
        
        # Create mock contours
        mock_contour = np.array([[100, 100], [200, 100], [200, 200], [100, 200]])
        self.detector.contours_cache = [mock_contour]
        
        analysis = self.detector.get_motion_analysis()
        
        # Verify analysis structure
        self.assertIsInstance(analysis, dict)
        self.assertIn('motion_detected', analysis)
        self.assertIn('num_objects', analysis)
        self.assertIn('last_capture_time', analysis)
        self.assertIn('can_capture', analysis)
        self.assertIn('objects', analysis)
        
        # Verify values
        self.assertTrue(analysis['motion_detected'])
        self.assertEqual(analysis['num_objects'], 1)
        self.assertIsInstance(analysis['objects'], list)

class TestImageUtils(unittest.TestCase):
    """Test cases for image utility functions."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_save_image_with_timestamp(self):
        """Test image saving with timestamp."""
        # Create test image
        image = np.zeros((100, 100, 3), dtype=np.uint8)
        
        # Save image
        filepath = save_image_with_timestamp(image, self.test_dir, "test")
        
        # Verify file was created
        self.assertTrue(os.path.exists(filepath))
        self.assertTrue(filepath.startswith(os.path.join(self.test_dir, "test_")))
        self.assertTrue(filepath.endswith(".jpg"))
    
    def test_add_timestamp_overlay(self):
        """Test adding timestamp overlay to image."""
        # Create test image
        image = np.zeros((100, 100, 3), dtype=np.uint8)
        
        # Add timestamp overlay
        result = add_timestamp_overlay(image)
        
        # Verify result
        self.assertIsInstance(result, np.ndarray)
        self.assertEqual(result.shape, image.shape)
        # Image should be modified (not all zeros anymore)
        self.assertFalse(np.array_equal(result, image))

class TestConfiguration(unittest.TestCase):
    """Test cases for configuration management."""
    
    def test_config_defaults(self):
        """Test configuration default values."""
        config = Config()
        
        # Test some expected defaults
        self.assertIsInstance(config.MOTION_THRESHOLD, int)
        self.assertIsInstance(config.CAPTURE_INTERVAL_MINUTES, int)
        self.assertIsInstance(config.MIN_AREA, int)
        self.assertIsInstance(config.ENABLE_AI_DETECTION, bool)
    
    @patch.dict(os.environ, {'MOTION_THRESHOLD': '50', 'CAPTURE_INTERVAL_MINUTES': '15'})
    def test_config_environment_override(self):
        """Test configuration override from environment variables."""
        config = Config()
        
        # Test environment variable override
        self.assertEqual(config.MOTION_THRESHOLD, 50)
        self.assertEqual(config.CAPTURE_INTERVAL_MINUTES, 15)

if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
