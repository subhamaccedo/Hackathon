"""
AI-powered object detection using YOLO for enhanced motion analysis.
"""
import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
import os
from datetime import datetime
from src.utils.logger import get_logger
from src.utils.config import Config

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

class AIDetector:
    """AI object detection using YOLO models."""
    
    def __init__(self, config: Config):
        """
        Initialize the AI detector.
        
        Args:
            config: Configuration object with AI settings
        """
        self.config = config
        self.logger = get_logger("ai_detector")
        self.model: Optional[YOLO] = None
        self.is_initialized = False
        
        # COCO class names for YOLO
        self.class_names = [
            'person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck',
            'boat', 'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench',
            'bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra',
            'giraffe', 'backpack', 'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee',
            'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 'baseball glove',
            'skateboard', 'surfboard', 'tennis racket', 'bottle', 'wine glass', 'cup',
            'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple', 'sandwich', 'orange',
            'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake', 'chair', 'couch',
            'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse',
            'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink',
            'refrigerator', 'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier',
            'toothbrush'
        ]
        
        if config.ENABLE_AI_DETECTION:
            self.initialize_model()
    
    def initialize_model(self) -> bool:
        """
        Initialize the YOLO model.
        
        Returns:
            True if initialization successful, False otherwise
        """
        if not YOLO_AVAILABLE:
            self.logger.warning("YOLO (ultralytics) not available. AI detection disabled.")
            return False
        
        try:
            model_path = self.config.AI_MODEL_PATH
            
            # Download model if it doesn't exist
            if not os.path.exists(model_path):
                self.logger.info(f"Model not found at {model_path}, downloading...")
                os.makedirs(os.path.dirname(model_path), exist_ok=True)
                
                # Use a pre-trained model (will be downloaded automatically)
                self.model = YOLO('yolov8n.pt')  # nano model for faster inference
                # Save the model to the specified path
                self.model.save(model_path)
            else:
                self.logger.info(f"Loading model from {model_path}")
                self.model = YOLO(model_path)
            
            self.is_initialized = True
            self.logger.info("AI detector initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize AI model: {e}")
            self.is_initialized = False
            return False
    
    def detect_objects(self, frame: np.ndarray) -> List[Dict]:
        """
        Detect objects in a frame using YOLO.
        
        Args:
            frame: Input frame
            
        Returns:
            List of detected objects with their properties
        """
        if not self.is_initialized or not self.model:
            return []
        
        try:
            # Run inference
            results = self.model(frame, conf=self.config.AI_CONFIDENCE_THRESHOLD, verbose=False)
            
            detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Extract box coordinates
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = box.conf[0].cpu().numpy()
                        class_id = int(box.cls[0].cpu().numpy())
                        
                        # Get class name
                        class_name = self.class_names[class_id] if class_id < len(self.class_names) else "unknown"
                        
                        detection = {
                            'class_id': class_id,
                            'class_name': class_name,
                            'confidence': float(confidence),
                            'bbox': {
                                'x1': int(x1),
                                'y1': int(y1),
                                'x2': int(x2),
                                'y2': int(y2),
                                'width': int(x2 - x1),
                                'height': int(y2 - y1)
                            },
                            'centroid': {
                                'x': int((x1 + x2) / 2),
                                'y': int((y1 + y2) / 2)
                            },
                            'area': int((x2 - x1) * (y2 - y1))
                        }
                        
                        detections.append(detection)
            
            if detections:
                self.logger.debug(f"AI detected {len(detections)} objects")
            
            return detections
            
        except Exception as e:
            self.logger.error(f"Error in AI object detection: {e}")
            return []
    
    def analyze_motion_with_ai(self, frame: np.ndarray, motion_contours: List[np.ndarray]) -> Dict:
        """
        Combine motion detection with AI object detection for enhanced analysis.
        
        Args:
            frame: Input frame
            motion_contours: Contours from motion detection
            
        Returns:
            Combined analysis results
        """
        analysis = {
            'timestamp': datetime.now().isoformat(),
            'motion_areas': len(motion_contours),
            'ai_detections': [],
            'motion_with_objects': [],
            'summary': {
                'people_detected': 0,
                'vehicles_detected': 0,
                'animals_detected': 0,
                'other_objects': 0
            }
        }
        
        # Get AI detections
        ai_detections = self.detect_objects(frame)
        analysis['ai_detections'] = ai_detections
        
        # Categorize detections
        people_classes = ['person']
        vehicle_classes = ['bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat']
        animal_classes = ['bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe']
        
        for detection in ai_detections:
            class_name = detection['class_name']
            if class_name in people_classes:
                analysis['summary']['people_detected'] += 1
            elif class_name in vehicle_classes:
                analysis['summary']['vehicles_detected'] += 1
            elif class_name in animal_classes:
                analysis['summary']['animals_detected'] += 1
            else:
                analysis['summary']['other_objects'] += 1
        
        # Find correlations between motion areas and AI detections
        for contour in motion_contours:
            motion_bbox = cv2.boundingRect(contour)
            motion_center = (motion_bbox[0] + motion_bbox[2]//2, motion_bbox[1] + motion_bbox[3]//2)
            
            # Find AI detections that overlap with this motion area
            overlapping_objects = []
            for detection in ai_detections:
                ai_bbox = detection['bbox']
                ai_center = (detection['centroid']['x'], detection['centroid']['y'])
                
                # Check if AI detection overlaps with motion area
                if self._boxes_overlap(motion_bbox, 
                                     (ai_bbox['x1'], ai_bbox['y1'], ai_bbox['width'], ai_bbox['height'])):
                    overlapping_objects.append(detection)
            
            if overlapping_objects:
                analysis['motion_with_objects'].append({
                    'motion_area': {
                        'bbox': motion_bbox,
                        'center': motion_center,
                        'area': cv2.contourArea(contour)
                    },
                    'detected_objects': overlapping_objects
                })
        
        return analysis
    
    def _boxes_overlap(self, box1: Tuple[int, int, int, int], box2: Tuple[int, int, int, int]) -> bool:
        """
        Check if two bounding boxes overlap.
        
        Args:
            box1: First bounding box (x, y, width, height)
            box2: Second bounding box (x, y, width, height)
            
        Returns:
            True if boxes overlap, False otherwise
        """
        x1, y1, w1, h1 = box1
        x2, y2, w2, h2 = box2
        
        return not (x1 + w1 < x2 or x2 + w2 < x1 or y1 + h1 < y2 or y2 + h2 < y1)
    
    def draw_ai_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        Draw AI detection results on a frame.
        
        Args:
            frame: Input frame
            detections: List of AI detections
            
        Returns:
            Frame with AI detections drawn
        """
        annotated_frame = frame.copy()
        
        for detection in detections:
            bbox = detection['bbox']
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            # Draw bounding box
            cv2.rectangle(annotated_frame, 
                         (bbox['x1'], bbox['y1']), 
                         (bbox['x2'], bbox['y2']), 
                         (255, 0, 0), 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            
            # Draw label background
            cv2.rectangle(annotated_frame,
                         (bbox['x1'], bbox['y1'] - label_size[1] - 10),
                         (bbox['x1'] + label_size[0], bbox['y1']),
                         (255, 0, 0), -1)
            
            # Draw label text
            cv2.putText(annotated_frame, label,
                       (bbox['x1'], bbox['y1'] - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        return annotated_frame
    
    def get_detection_summary(self, detections: List[Dict]) -> str:
        """
        Get a human-readable summary of AI detections.
        
        Args:
            detections: List of AI detections
            
        Returns:
            Summary string
        """
        if not detections:
            return "No objects detected"
        
        # Count objects by class
        class_counts = {}
        for detection in detections:
            class_name = detection['class_name']
            class_counts[class_name] = class_counts.get(class_name, 0) + 1
        
        # Create summary
        summary_parts = []
        for class_name, count in class_counts.items():
            if count == 1:
                summary_parts.append(f"1 {class_name}")
            else:
                summary_parts.append(f"{count} {class_name}s")
        
        return f"Detected: {', '.join(summary_parts)}"
    
    def is_available(self) -> bool:
        """Check if AI detection is available and initialized."""
        return self.is_initialized and YOLO_AVAILABLE
