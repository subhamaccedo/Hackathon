#!/usr/bin/env python3
"""
Enhanced WebRTC SDP Processing with Real-time Integration
This script demonstrates how your SDP fragment integrates with the motion detection system
and shows the complete pipeline from SDP negotiation to video processing.
"""

import sys
import os
import json
import asyncio
import time
import logging
from datetime import datetime

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.webrtc_sdp_processor import WebRTCSDPProcessor
from src.utils.config import Config
from src.notification_system import NotificationSystem
from src.utils.logger import setup_logger

class WebRTCMotionDetectionIntegration:
    """Integration class for WebRTC and motion detection."""
    
    def __init__(self):
        self.config = Config()
        log_level = logging.DEBUG if self.config.DEBUG_MODE else logging.INFO
        self.logger = setup_logger('WebRTCIntegration', level=log_level)
        self.webrtc_processor = WebRTCSDPProcessor(self.config)
        self.notification_system = NotificationSystem(self.config)
        self.active_sessions = {}
        
    def process_android_sdp_offer(self, sdp_offer: str) -> dict:
        """Process SDP offer from Android device with your specific configuration."""
        
        self.logger.info("Processing Android WebRTC SDP offer...")
        
        # Process the SDP offer
        result = self.webrtc_processor.process_webrtc_offer(sdp_offer)
        
        if result['success']:
            session_id = result['session_id']
            self.active_sessions[session_id] = {
                'start_time': datetime.now(),
                'source': 'android_device',
                'video_capabilities': result['video_capabilities'],
                'motion_events': [],
                'last_frame_time': None
            }
            
            self.logger.info(f"Created WebRTC session {session_id} for Android device")
            
            # Log video capabilities
            caps = result['video_capabilities']
            self.logger.info(f"Video codecs: {[c['codec'] for c in caps['codecs']]}")
            self.logger.info(f"FlexFEC support: {caps['has_flexfec']}")
            self.logger.info(f"Data channel: {caps['has_datachannel']}")
            
        return result
    
    def simulate_webrtc_video_stream(self, session_id: str, duration_seconds: int = 30):
        """Simulate processing video frames from WebRTC stream."""
        
        if session_id not in self.active_sessions:
            self.logger.error(f"Session {session_id} not found")
            return
        
        session = self.active_sessions[session_id]
        self.logger.info(f"Starting video stream simulation for session {session_id}")
        
        # Simulate video frames at 30 FPS
        frame_interval = 1.0 / 30.0  # 33.33ms per frame
        total_frames = int(duration_seconds * 30)
        
        motion_frames = []  # Track frames with motion
        
        for frame_num in range(total_frames):
            frame_time = datetime.now()
            
            # Simulate motion detection (more realistic pattern)
            # Motion detected in bursts to simulate actual scenarios
            motion_detected = False
            if 100 <= frame_num <= 150:  # Motion burst 1 (1.67 seconds)
                motion_detected = True
            elif 300 <= frame_num <= 320:  # Motion burst 2 (0.67 seconds)
                motion_detected = True
            elif 500 <= frame_num <= 580:  # Motion burst 3 (2.67 seconds)
                motion_detected = True
            
            # Update session statistics
            self.webrtc_processor.update_session_stats(
                session_id, 
                frame_count=frame_num + 1, 
                motion_detected=motion_detected
            )
            
            session['last_frame_time'] = frame_time
            
            if motion_detected:
                motion_frames.append(frame_num)
                motion_event = {
                    'frame_number': frame_num,
                    'timestamp': frame_time,
                    'confidence': 0.85 + (frame_num % 10) * 0.01  # Simulate varying confidence
                }
                session['motion_events'].append(motion_event)
                
                # Log significant motion events
                if frame_num % 30 == 0:  # Every second during motion
                    self.logger.info(f"Motion detected at frame {frame_num} (confidence: {motion_event['confidence']:.2f})")
            
            # Simulate processing time
            if frame_num % 150 == 0:  # Progress update every 5 seconds
                elapsed = (frame_time - session['start_time']).total_seconds()
                self.logger.info(f"Processed {frame_num + 1}/{total_frames} frames ({elapsed:.1f}s elapsed)")
            
            # Don't actually sleep for real-time simulation, just log progress
            if frame_num % 300 == 0 and frame_num > 0:  # Every 10 seconds
                time.sleep(0.1)  # Small delay to make output readable
        
        # Final statistics
        final_stats = self.webrtc_processor.get_session_info(session_id)
        total_time = (datetime.now() - session['start_time']).total_seconds()
        
        self.logger.info(f"Video stream simulation complete:")
        self.logger.info(f"  Total frames: {final_stats['frame_count']}")
        self.logger.info(f"  Motion detections: {final_stats['motion_detections']}")
        self.logger.info(f"  Motion frames: {motion_frames[:10]}..." if len(motion_frames) > 10 else f"  Motion frames: {motion_frames}")
        self.logger.info(f"  Duration: {total_time:.1f} seconds")
        self.logger.info(f"  Avg FPS: {final_stats['frame_count'] / total_time:.1f}")
        
        return {
            'session_id': session_id,
            'total_frames': final_stats['frame_count'],
            'motion_detections': final_stats['motion_detections'],
            'motion_frames': motion_frames,
            'duration': total_time
        }
    
    async def send_motion_notification(self, session_id: str, motion_event: dict):
        """Send notification for motion detection via WebRTC stream."""
        
        try:
            subject = f"Motion Detected - WebRTC Stream {session_id[:8]}"
            
            html_content = f"""
            <html>
            <body>
                <h2>🎥 Motion Detection Alert - WebRTC Stream</h2>
                <p><strong>Session ID:</strong> {session_id}</p>
                <p><strong>Detection Time:</strong> {motion_event['timestamp']}</p>
                <p><strong>Frame Number:</strong> {motion_event['frame_number']}</p>
                <p><strong>Confidence:</strong> {motion_event['confidence']:.2f}</p>
                <p><strong>Source:</strong> Android Device (WebRTC)</p>
                
                <h3>Stream Information:</h3>
                <ul>
                    <li>Protocol: WebRTC (UDP/TLS/RTP/SAVPF)</li>
                    <li>Video Codecs: VP8, VP9, H.264</li>
                    <li>FlexFEC: Enabled (Error Correction)</li>
                    <li>Data Channel: Available</li>
                </ul>
                
                <p><em>This motion was detected from a live WebRTC video stream.</em></p>
            </body>
            </html>
            """
            
            # Send email notification
            if self.config.ENABLE_EMAIL_NOTIFICATIONS:
                await self.notification_system.send_email_notification(
                    subject=subject,
                    html_content=html_content,
                    image_path=None  # No image capture in this simulation
                )
                self.logger.info(f"Email notification sent for motion in session {session_id[:8]}")
            
        except Exception as e:
            self.logger.error(f"Failed to send motion notification: {e}")

def main():
    """Main function to demonstrate WebRTC SDP processing with your fragment."""
    
    print("=== WebRTC Motion Detection Integration Demo ===")
    print()
    
    # Your actual SDP fragment with complete offer
    android_sdp_offer = """v=0
o=- 1758192547123 2 IN IP4 127.0.0.1
s=-
t=0 0
a=ice-ufrag:kRFd
a=ice-pwd:2CRMxry4yZldBqb9dTuY2Ewy
a=ice-options:trickle renomination
a=fingerprint:sha-256 00:3B:AC:AA:57:79:E5:B0:3C:8A:4B:21:D0:AD:E5:2B:91:98:60:3C:1D:B2:BF:5A:FD:67:23:E3:6F:5E:CC
a=setup:actpass
a=group:BUNDLE 0 1 2
m=video 9 UDP/TLS/RTP/SAVPF 96 97 98 43
c=IN IP4 0.0.0.0
a=rtcp:9 IN IP4 0.0.0.0
a=ice-ufrag:kRFd
a=ice-pwd:2CRMxry4yZldBqb9dTuY2Ewy
a=ice-options:trickle renomination
a=fingerprint:sha-256 00:3B:AC:AA:57:79:E5:B0:3C:8A:4B:21:D0:AD:E5:2B:91:98:60:3C:1D:B2:BF:5A:FD:67:23:E3:6F:5E:CC
a=setup:actpass
a=mid:0
a=extmap:1 urn:ietf:params:rtp-hdrext:ssrc-audio-level
a=sendrecv
a=rtcp-mux
a=rtcp-rsize
a=rtpmap:96 VP8/90000
a=rtcp-fb:96 goog-remb
a=rtcp-fb:96 transport-cc
a=rtcp-fb:96 ccm fir
a=rtcp-fb:96 nack
a=rtcp-fb:96 nack pli
a=rtpmap:97 VP9/90000
a=rtcp-fb:97 goog-remb
a=rtcp-fb:97 transport-cc
a=rtcp-fb:97 ccm fir
a=rtcp-fb:97 nack
a=rtcp-fb:97 nack pli
a=rtpmap:98 H264/90000
a=rtcp-fb:98 goog-remb
a=rtcp-fb:98 transport-cc
a=rtcp-fb:98 ccm fir
a=rtcp-fb:98 nack
a=rtcp-fb:98 nack pli
a=fmtp:98 level-asymmetry-allowed=1;packetization-mode=1;profile-level-id=42001f
a=rtpmap:43 flexfec-03/90000
a=rtcp-fb:43 goog-remb
a=rtcp-fb:43 transport-cc
a=fmtp:43 repair-window=10000000
m=application 9 UDP/DTLS/SCTP webrtc-datachannel
c=IN IP4 0.0.0.0
a=ice-ufrag:kRFd
a=ice-pwd:2CRMxry4yZldBqb9dTuY2Ewy
a=ice-options:trickle renomination
a=fingerprint:sha-256 00:3B:AC:AA:57:79:E5:B0:3C:8A:4B:21:D0:AD:E5:2B:91:98:60:3C:1D:B2:BF:5A:FD:67:23:E3:6F:5E:CC
a=setup:actpass
a=mid:2
a=sctp-port:5000
a=max-message-size:262144"""
    
    try:
        # Initialize the integration system
        integration = WebRTCMotionDetectionIntegration()
        
        print("1. Processing Android SDP Offer...")
        
        # Process the SDP offer
        result = integration.process_android_sdp_offer(android_sdp_offer)
        
        if not result['success']:
            print(f"❌ Failed to process SDP offer: {result['error']}")
            return
        
        session_id = result['session_id']
        print(f"✅ Successfully created WebRTC session: {session_id}")
        print()
        
        print("2. Video Stream Capabilities:")
        caps = result['video_capabilities']
        print(f"   📹 Video Codecs: {len(caps['codecs'])}")
        for codec in caps['codecs']:
            print(f"      - {codec['codec']} (Payload Type: {codec['payload_type']})")
        print(f"   🔧 FlexFEC (Error Correction): {'✅ Enabled' if caps['has_flexfec'] else '❌ Disabled'}")
        print(f"   📡 Data Channel: {'✅ Available' if caps['has_datachannel'] else '❌ Not Available'}")
        print(f"   📊 RTCP Feedback Types: {len(caps['rtcp_feedback'])}")
        print()
        
        print("3. Generated SDP Answer Preview:")
        answer_lines = result['sdp_answer'].strip().split('\n')
        for line in answer_lines[:8]:
            print(f"   {line}")
        print(f"   ... (and {len(answer_lines) - 8} more lines)")
        print()
        
        print("4. Starting Video Stream Simulation...")
        print("   (Simulating 30 seconds of video at 30 FPS)")
        print()
        
        # Simulate video processing
        stream_result = integration.simulate_webrtc_video_stream(session_id, duration_seconds=10)
        
        print()
        print("5. Stream Processing Results:")
        print(f"   📊 Total Frames Processed: {stream_result['total_frames']}")
        print(f"   🎯 Motion Detections: {stream_result['motion_detections']}")
        print(f"   ⏱️  Processing Duration: {stream_result['duration']:.1f} seconds")
        print(f"   📈 Average FPS: {stream_result['total_frames'] / stream_result['duration']:.1f}")
        print()
        
        print("6. Motion Detection Summary:")
        if stream_result['motion_detections'] > 0:
            motion_frames = stream_result['motion_frames']
            print(f"   🚨 Motion detected in {len(motion_frames)} frames")
            print(f"   📍 First motion at frame: {motion_frames[0] if motion_frames else 'N/A'}")
            print(f"   📍 Last motion at frame: {motion_frames[-1] if motion_frames else 'N/A'}")
            
            # Group consecutive motion frames to show bursts
            bursts = []
            if motion_frames:
                current_burst = [motion_frames[0]]
                for frame in motion_frames[1:]:
                    if frame - current_burst[-1] <= 5:  # Within 5 frames = same burst
                        current_burst.append(frame)
                    else:
                        bursts.append(current_burst)
                        current_burst = [frame]
                bursts.append(current_burst)
            
            print(f"   📦 Motion bursts detected: {len(bursts)}")
            for i, burst in enumerate(bursts[:3]):  # Show first 3 bursts
                start_time = burst[0] / 30.0  # Convert frame to seconds
                end_time = burst[-1] / 30.0
                print(f"      Burst {i+1}: {start_time:.1f}s - {end_time:.1f}s ({len(burst)} frames)")
            
        else:
            print("   ℹ️  No motion detected during simulation")
        print()
        
        print("7. Technical Details:")
        print("   🔐 ICE Credentials:")
        ice_ufrag = android_sdp_offer.split('a=ice-ufrag:')[1].split('\n')[0]
        ice_pwd = android_sdp_offer.split('a=ice-pwd:')[1].split('\n')[0]
        print(f"      Username: {ice_ufrag}")
        print(f"      Password: {ice_pwd}")
        print("   📊 Your SDP Fragment Analysis:")
        print("      - FlexFEC repair window: 10,000,000 μs (10 seconds)")
        print("      - Data channel max message: 262,144 bytes")
        print("      - SCTP port: 5000")
        print("      - WebRTC-DataChannel protocol enabled")
        print()
        
        print("✅ WebRTC Motion Detection Integration Complete!")
        print()
        print("💡 Next Steps:")
        print("   1. Connect your Android app to this endpoint")
        print("   2. Send the SDP answer back to your WebRTC client")
        print("   3. Begin real video streaming and motion detection")
        print("   4. Monitor motion alerts via email notifications")
        
    except Exception as e:
        print(f"❌ Error during integration test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
