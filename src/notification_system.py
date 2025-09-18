"""
Notification system for motion detection alerts.
"""
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from typing import Optional, List
from datetime import datetime
import threading
from src.utils.logger import get_logger
from src.utils.config import Config

try:
    from plyer import notification
    DESKTOP_NOTIFICATIONS_AVAILABLE = True
except ImportError:
    DESKTOP_NOTIFICATIONS_AVAILABLE = False

class NotificationSystem:
    """Handles various types of notifications for motion detection events."""
    
    def __init__(self, config: Config):
        """
        Initialize the notification system.
        
        Args:
            config: Configuration object with notification settings
        """
        self.config = config
        self.logger = get_logger("notification_system")
        self.notification_queue = []
        self.processing_thread: Optional[threading.Thread] = None
        self.stop_processing = False
        
        # Start notification processing thread
        self.start_processing()
    
    def start_processing(self) -> None:
        """Start the notification processing thread."""
        if self.processing_thread is None or not self.processing_thread.is_alive():
            self.stop_processing = False
            self.processing_thread = threading.Thread(target=self._process_notifications, daemon=True)
            self.processing_thread.start()
            self.logger.info("Notification processing thread started")
    
    def stop_processing_notifications(self) -> None:
        """Stop the notification processing thread."""
        self.stop_processing = True
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=5)
            self.logger.info("Notification processing thread stopped")
    
    def _process_notifications(self) -> None:
        """Process notifications from the queue."""
        while not self.stop_processing:
            if self.notification_queue:
                notification_data = self.notification_queue.pop(0)
                try:
                    self._send_notification(notification_data)
                except Exception as e:
                    self.logger.error(f"Error processing notification: {e}")
            else:
                threading.Event().wait(0.5)  # Small delay when queue is empty
    
    def _send_notification(self, notification_data: dict) -> None:
        """
        Send a notification based on the notification data.
        
        Args:
            notification_data: Dictionary containing notification information
        """
        notification_type = notification_data.get('type', 'motion')
        
        if self.config.ENABLE_EMAIL_NOTIFICATIONS:
            self._send_email_notification(notification_data)
        
        if self.config.ENABLE_DESKTOP_NOTIFICATIONS:
            self._send_desktop_notification(notification_data)
    
    def notify_motion_detected(
        self, 
        image_path: Optional[str] = None, 
        motion_analysis: Optional[dict] = None,
        ai_analysis: Optional[dict] = None
    ) -> None:
        """
        Queue a motion detection notification.
        
        Args:
            image_path: Path to captured image
            motion_analysis: Motion detection analysis results
            ai_analysis: AI detection analysis results
        """
        notification_data = {
            'type': 'motion',
            'timestamp': datetime.now(),
            'image_path': image_path,
            'motion_analysis': motion_analysis,
            'ai_analysis': ai_analysis
        }
        
        self.notification_queue.append(notification_data)
        self.logger.debug("Motion detection notification queued")
    
    def notify_face_detected(
        self, 
        image_path: Optional[str] = None, 
        person_name: str = "unknown",
        recognized: bool = False,
        confidence: float = 0.0,
        message: Optional[str] = None
    ) -> None:
        """
        Queue a face detection notification.
        
        Args:
            image_path: Path to captured image
            person_name: Name of detected person or "unknown"
            recognized: Whether the person was recognized
            confidence: Recognition confidence score
            message: Custom message for the notification
        """
        notification_data = {
            'type': 'face_detection',
            'timestamp': datetime.now(),
            'image_path': image_path,
            'person_name': person_name,
            'recognized': recognized,
            'confidence': confidence,
            'message': message
        }
        
        self.notification_queue.append(notification_data)
        self.logger.debug(f"Face detection notification queued for: {person_name}")
    
    def notify_system_status(self, status: str, details: Optional[str] = None) -> None:
        """
        Queue a system status notification.
        
        Args:
            status: Status message
            details: Additional details
        """
        notification_data = {
            'type': 'system',
            'timestamp': datetime.now(),
            'status': status,
            'details': details
        }
        
        self.notification_queue.append(notification_data)
        self.logger.debug(f"System status notification queued: {status}")
    
    def _send_email_notification(self, notification_data: dict) -> None:
        """
        Send an email notification.
        
        Args:
            notification_data: Notification data dictionary
        """
        try:
            # Ensure all email config values are strings
            email_from = str(self.config.EMAIL_FROM) if self.config.EMAIL_FROM else ""
            email_to = str(self.config.EMAIL_TO) if self.config.EMAIL_TO else ""
            
            if not email_from or not email_to:
                self.logger.error(f"Email configuration incomplete: FROM='{email_from}', TO='{email_to}'")
                return
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = email_from
            msg['To'] = email_to
            msg['Subject'] = str(self._get_email_subject(notification_data))
            
            # Create email body
            body = self._create_email_body(notification_data)
            msg.attach(MIMEText(body, 'html'))
            
            # Attach image if available
            image_path = notification_data.get('image_path')
            if image_path and os.path.exists(str(image_path)):
                try:
                    with open(image_path, 'rb') as f:
                        img_data = f.read()
                        image = MIMEImage(img_data)
                        image.add_header('Content-Disposition', 'attachment', filename='detection_capture.jpg')
                        msg.attach(image)
                except Exception as img_error:
                    self.logger.warning(f"Failed to attach image {image_path}: {img_error}")
            
            # Send email
            smtp_server = str(self.config.EMAIL_SMTP_SERVER)
            smtp_port = int(self.config.EMAIL_SMTP_PORT)
            email_password = str(self.config.EMAIL_PASSWORD)
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(email_from, email_password)
                text = msg.as_string()
                server.sendmail(email_from, email_to, text)
            
            self.logger.info("Email notification sent successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to send email notification: {e}")
            import traceback
            self.logger.error(f"Email error traceback: {traceback.format_exc()}")
    
    def _send_desktop_notification(self, notification_data: dict) -> None:
        """
        Send a desktop notification.
        
        Args:
            notification_data: Notification data dictionary
        """
        if not DESKTOP_NOTIFICATIONS_AVAILABLE:
            self.logger.warning("Desktop notifications not available (plyer not installed)")
            return
        
        try:
            title, message = self._get_desktop_notification_content(notification_data)
            
            notification.notify(
                title=title,
                message=message,
                app_name="Motion Detection System",
                timeout=10
            )
            
            self.logger.info("Desktop notification sent successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to send desktop notification: {e}")
    
    def _get_email_subject(self, notification_data: dict) -> str:
        """Generate email subject based on notification data."""
        notification_type = notification_data.get('type', 'motion')
        timestamp = notification_data.get('timestamp', datetime.now())
        
        if notification_type == 'face_detection':
            person_name = notification_data.get('person_name', 'Unknown')
            recognized = notification_data.get('recognized', False)
            
            if recognized:
                return f"👤 Face Recognition Alert: {person_name} Detected - {timestamp.strftime('%H:%M:%S')}"
            else:
                return f"❓ Face Detection Alert: Unknown Person - {timestamp.strftime('%H:%M:%S')}"
        
        elif notification_type == 'motion':
            ai_analysis = notification_data.get('ai_analysis', {})
            if ai_analysis and ai_analysis.get('summary'):
                summary = ai_analysis['summary']
                people_count = summary.get('people_detected', 0)
                vehicles_count = summary.get('vehicles_detected', 0)
                
                if people_count > 0:
                    return f"🚨 Motion Alert: {people_count} Person(s) Detected - {timestamp.strftime('%H:%M:%S')}"
                elif vehicles_count > 0:
                    return f"🚗 Motion Alert: Vehicle Detected - {timestamp.strftime('%H:%M:%S')}"
                else:
                    return f"🔍 Motion Alert: Objects Detected - {timestamp.strftime('%H:%M:%S')}"
            else:
                return f"🔍 Motion Detected - {timestamp.strftime('%H:%M:%S')}"
        
        elif notification_type == 'system':
            status = notification_data.get('status', 'Status Update')
            return f"🔧 System Status: {status}"
        
        return f"Motion Detection System - {timestamp.strftime('%H:%M:%S')}"
    
    def _create_email_body(self, notification_data: dict) -> str:
        """Create HTML email body based on notification data."""
        notification_type = notification_data.get('type', 'motion')
        timestamp = notification_data.get('timestamp', datetime.now())
        
        html_body = f"""
        <html>
        <head></head>
        <body>
            <h2>Motion Detection System Alert</h2>
            <p><strong>Timestamp:</strong> {timestamp.strftime('%Y-%m-%d %H:%M:%S')}</p>
        """
        
        if notification_type == 'face_detection':
            person_name = notification_data.get('person_name', 'Unknown')
            recognized = notification_data.get('recognized', False)
            confidence = notification_data.get('confidence', 0.0)
            message = notification_data.get('message', '')
            
            html_body += "<h3>Face Detection Results</h3>"
            
            if recognized:
                html_body += f"""
                <div style="background-color: #d4edda; border: 1px solid #c3e6cb; padding: 15px; border-radius: 5px; margin: 10px 0;">
                    <h4 style="color: #155724; margin: 0 0 10px 0;">✅ RECOGNIZED PERSON</h4>
                    <ul>
                        <li><strong>Person:</strong> {person_name}</li>
                        <li><strong>Confidence:</strong> {confidence:.2f}</li>
                        <li><strong>Status:</strong> Known person detected</li>
                    </ul>
                </div>
                """
            else:
                html_body += f"""
                <div style="background-color: #f8d7da; border: 1px solid #f5c6cb; padding: 15px; border-radius: 5px; margin: 10px 0;">
                    <h4 style="color: #721c24; margin: 0 0 10px 0;">❓ UNKNOWN PERSON</h4>
                    <ul>
                        <li><strong>Status:</strong> Unknown person detected</li>
                        <li><strong>Confidence:</strong> {confidence:.2f}</li>
                        <li><strong>Action Required:</strong> Please review the attached image</li>
                    </ul>
                </div>
                """
            
            if message:
                message_formatted = message.replace('\n', '<br>')
                html_body += f"<p><strong>Additional Information:</strong><br>{message_formatted}</p>"
        
        elif notification_type == 'motion':
            motion_analysis = notification_data.get('motion_analysis', {})
            ai_analysis = notification_data.get('ai_analysis', {})
            
            html_body += "<h3>Motion Detection Results</h3>"
            
            if motion_analysis:
                html_body += f"""
                <ul>
                    <li><strong>Motion Areas:</strong> {motion_analysis.get('num_objects', 0)}</li>
                    <li><strong>Can Capture:</strong> {'Yes' if motion_analysis.get('can_capture', False) else 'No'}</li>
                </ul>
                """
            
            if ai_analysis and ai_analysis.get('ai_detections'):
                html_body += "<h3>AI Detection Results</h3>"
                detections = ai_analysis['ai_detections']
                
                if detections:
                    html_body += "<ul>"
                    for detection in detections:
                        confidence = detection.get('confidence', 0) * 100
                        html_body += f"<li><strong>{detection.get('class_name', 'Unknown')}:</strong> {confidence:.1f}% confidence</li>"
                    html_body += "</ul>"
                
                summary = ai_analysis.get('summary', {})
                if any(summary.values()):
                    html_body += "<h4>Summary</h4><ul>"
                    if summary.get('people_detected', 0) > 0:
                        html_body += f"<li>👥 People: {summary['people_detected']}</li>"
                    if summary.get('vehicles_detected', 0) > 0:
                        html_body += f"<li>🚗 Vehicles: {summary['vehicles_detected']}</li>"
                    if summary.get('animals_detected', 0) > 0:
                        html_body += f"<li>🐾 Animals: {summary['animals_detected']}</li>"
                    if summary.get('other_objects', 0) > 0:
                        html_body += f"<li>📦 Other Objects: {summary['other_objects']}</li>"
                    html_body += "</ul>"
        
        elif notification_type == 'system':
            status = notification_data.get('status', 'Status Update')
            details = notification_data.get('details', '')
            
            html_body += f"""
            <h3>System Status</h3>
            <p><strong>Status:</strong> {status}</p>
            """
            
            if details:
                html_body += f"<p><strong>Details:</strong> {details}</p>"
        
        html_body += """
            <hr>
            <p><em>This is an automated message from your Motion Detection System.</em></p>
        </body>
        </html>
        """
        
        return html_body
    
    def _get_desktop_notification_content(self, notification_data: dict) -> tuple:
        """Get desktop notification title and message."""
        notification_type = notification_data.get('type', 'motion')
        timestamp = notification_data.get('timestamp', datetime.now())
        
        if notification_type == 'face_detection':
            person_name = notification_data.get('person_name', 'Unknown')
            recognized = notification_data.get('recognized', False)
            
            if recognized:
                title = f"👤 Person Recognized!"
                message = f"{person_name} detected at {timestamp.strftime('%H:%M:%S')}"
            else:
                title = "❓ Unknown Person Detected!"
                message = f"Unknown person detected at {timestamp.strftime('%H:%M:%S')}"
        
        elif notification_type == 'motion':
            ai_analysis = notification_data.get('ai_analysis', {})
            
            title = "🔍 Motion Detected!"
            message = f"Motion detected at {timestamp.strftime('%H:%M:%S')}"
            
            if ai_analysis and ai_analysis.get('summary'):
                summary = ai_analysis['summary']
                detected_items = []
                
                if summary.get('people_detected', 0) > 0:
                    detected_items.append(f"{summary['people_detected']} person(s)")
                if summary.get('vehicles_detected', 0) > 0:
                    detected_items.append(f"{summary['vehicles_detected']} vehicle(s)")
                if summary.get('animals_detected', 0) > 0:
                    detected_items.append(f"{summary['animals_detected']} animal(s)")
                
                if detected_items:
                    message += f" - {', '.join(detected_items)}"
        
        elif notification_type == 'system':
            title = "🔧 System Status"
            status = notification_data.get('status', 'Status Update')
            message = f"{status} at {timestamp.strftime('%H:%M:%S')}"
        
        else:
            title = "Motion Detection System"
            message = f"Alert at {timestamp.strftime('%H:%M:%S')}"
        
        return title, message
    
    def test_notifications(self) -> dict:
        """
        Test all notification channels.
        
        Returns:
            Dictionary with test results
        """
        results = {
            'email': False,
            'desktop': False,
            'errors': []
        }
        
        test_notification = {
            'type': 'system',
            'timestamp': datetime.now(),
            'status': 'Test Notification',
            'details': 'This is a test notification from the Motion Detection System.'
        }
        
        # Test email notifications
        if self.config.ENABLE_EMAIL_NOTIFICATIONS:
            try:
                self._send_email_notification(test_notification)
                results['email'] = True
            except Exception as e:
                results['errors'].append(f"Email test failed: {e}")
        
        # Test desktop notifications
        if self.config.ENABLE_DESKTOP_NOTIFICATIONS:
            try:
                self._send_desktop_notification(test_notification)
                results['desktop'] = True
            except Exception as e:
                results['errors'].append(f"Desktop test failed: {e}")
        
        return results
