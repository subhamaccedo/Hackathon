#!/usr/bin/env python3
"""
WebRTC SDP Handler for Motion Detection System
Processes real WebRTC SDP offers and integrates with camera streams.
"""

import json
import asyncio
import logging
import re
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
import cv2
import numpy as np
from datetime import datetime

@dataclass
class SDPMediaLine:
    """Represents a media line in SDP."""
    media_type: str  # video, audio, application
    port: int
    protocol: str
    payload_types: List[str]
    connection: str
    attributes: Dict[str, str]

@dataclass
class WebRTCSDPOffer:
    """Complete WebRTC SDP offer structure."""
    version: str
    origin: str
    session_name: str
    timing: str
    ice_ufrag: str
    ice_pwd: str
    ice_options: List[str]
    fingerprint: str
    setup: str
    media_lines: List[SDPMediaLine]
    rtpmap: Dict[str, str]
    rtcp_fb: List[str]
    fmtp: Dict[str, str]

class WebRTCSDPProcessor:
    """Processes WebRTC SDP offers for motion detection integration."""
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
    def parse_sdp_offer(self, sdp_text: str) -> WebRTCSDPOffer:
        """
        Parse complete WebRTC SDP offer from your Android app.
        
        Args:
            sdp_text: Complete SDP offer text
            
        Returns:
            Parsed WebRTCSDPOffer object
        """
        lines = sdp_text.strip().split('\n')
        
        # Initialize parsing variables
        version = ""
        origin = ""
        session_name = ""
        timing = ""
        ice_ufrag = ""
        ice_pwd = ""
        ice_options = []
        fingerprint = ""
        setup = ""
        media_lines = []
        rtpmap = {}
        rtcp_fb = []
        fmtp = {}
        
        current_media = None
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('v='):
                version = line[2:]
            elif line.startswith('o='):
                origin = line[2:]
            elif line.startswith('s='):
                session_name = line[2:]
            elif line.startswith('t='):
                timing = line[2:]
            elif line.startswith('a=ice-ufrag:'):
                ice_ufrag = line[12:]
            elif line.startswith('a=ice-pwd:'):
                ice_pwd = line[10:]
            elif line.startswith('a=ice-options:'):
                ice_options = line[14:].split()
            elif line.startswith('a=fingerprint:'):
                fingerprint = line[14:]
            elif line.startswith('a=setup:'):
                setup = line[8:]
            elif line.startswith('m='):
                # Parse media line: m=video 9 UDP/TLS/RTP/SAVPF 96 97 98
                parts = line[2:].split()
                if len(parts) >= 4:
                    media_type = parts[0]
                    port = int(parts[1])
                    protocol = parts[2]
                    payload_types = parts[3:] if len(parts) > 3 else []
                    
                    current_media = SDPMediaLine(
                        media_type=media_type,
                        port=port,
                        protocol=protocol,
                        payload_types=payload_types,
                        connection="",
                        attributes={}
                    )
                    media_lines.append(current_media)
            elif line.startswith('c='):
                if current_media:
                    current_media.connection = line[2:]
            elif line.startswith('a=rtpmap:'):
                # Parse: a=rtpmap:96 VP8/90000
                match = re.match(r'a=rtpmap:(\d+)\s+(.+)', line)
                if match:
                    payload_type = match.group(1)
                    codec_info = match.group(2)
                    rtpmap[payload_type] = codec_info
            elif line.startswith('a=rtcp-fb:'):
                rtcp_fb.append(line[10:])
            elif line.startswith('a=fmtp:'):
                # Parse: a=fmtp:96 max-fr=30;max-fs=8040
                match = re.match(r'a=fmtp:(\d+)\s+(.+)', line)
                if match:
                    payload_type = match.group(1)
                    params = match.group(2)
                    fmtp[payload_type] = params
            elif line.startswith('a=') and current_media:
                # Store other attributes in current media
                attr_parts = line[2:].split(':', 1)
                if len(attr_parts) == 2:
                    current_media.attributes[attr_parts[0]] = attr_parts[1]
                else:
                    current_media.attributes[attr_parts[0]] = ""
        
        return WebRTCSDPOffer(
            version=version,
            origin=origin,
            session_name=session_name,
            timing=timing,
            ice_ufrag=ice_ufrag,
            ice_pwd=ice_pwd,
            ice_options=ice_options,
            fingerprint=fingerprint,
            setup=setup,
            media_lines=media_lines,
            rtpmap=rtpmap,
            rtcp_fb=rtcp_fb,
            fmtp=fmtp
        )
    
    def generate_sdp_answer(self, offer: WebRTCSDPOffer) -> str:
        """
        Generate SDP answer for motion detection system.
        
        Args:
            offer: Parsed SDP offer
            
        Returns:
            SDP answer string
        """
        # Extract video capabilities from offer
        video_media = None
        for media in offer.media_lines:
            if media.media_type == "video":
                video_media = media
                break
        
        if not video_media:
            raise ValueError("No video media found in SDP offer")
        
        # Get supported codecs from offer
        supported_codecs = []
        for pt in video_media.payload_types:
            if pt in offer.rtpmap:
                codec_info = offer.rtpmap[pt]
                if any(codec in codec_info.upper() for codec in ['VP8', 'VP9', 'H264']):
                    supported_codecs.append((pt, codec_info))
        
        if not supported_codecs:
            # Fallback to H.264
            supported_codecs = [('96', 'H264/90000')]
        
        # Generate answer
        session_id = int(datetime.now().timestamp())
        
        sdp_answer = f"""v=0
o=MotionDetectionSystem {session_id} {session_id} IN IP4 {self.config.WEBRTC_SIGNALING_HOST}
s=Motion Detection System
b=AS:384
t=0 0
a=ice-ufrag:motiondetect{session_id % 10000}
a=ice-pwd:motiondetectpass{session_id % 10000}
a=ice-options:trickle
a=fingerprint:sha-256 {self._generate_fingerprint()}
a=setup:active
a=group:BUNDLE 0"""

        # Add video media line
        primary_codec = supported_codecs[0]
        sdp_answer += f"""
m=video 9 UDP/TLS/RTP/SAVPF {primary_codec[0]}
c=IN IP4 {self.config.WEBRTC_SIGNALING_HOST}
a=rtcp:9 IN IP4 {self.config.WEBRTC_SIGNALING_HOST}
a=ice-ufrag:motiondetect{session_id % 10000}
a=ice-pwd:motiondetectpass{session_id % 10000}
a=ice-options:trickle
a=fingerprint:sha-256 {self._generate_fingerprint()}
a=setup:active
a=mid:0
a=sendonly
a=rtcp-mux
a=rtcp-rsize
a=rtpmap:{primary_codec[0]} {primary_codec[1]}"""

        # Add codec-specific parameters
        if 'H264' in primary_codec[1]:
            sdp_answer += f"""
a=fmtp:{primary_codec[0]} level-asymmetry-allowed=1;packetization-mode=1;profile-level-id=42001f"""
        elif 'VP8' in primary_codec[1]:
            sdp_answer += f"""
a=fmtp:{primary_codec[0]} max-fr=30;max-fs=8040"""
        
        # Add RTCP feedback
        sdp_answer += f"""
a=rtcp-fb:{primary_codec[0]} goog-remb
a=rtcp-fb:{primary_codec[0]} transport-cc
a=rtcp-fb:{primary_codec[0]} ccm fir
a=rtcp-fb:{primary_codec[0]} nack
a=rtcp-fb:{primary_codec[0]} nack pli"""

        return sdp_answer
    
    def _generate_fingerprint(self) -> str:
        """Generate SHA-256 fingerprint for DTLS."""
        import hashlib
        import secrets
        
        # Generate a random fingerprint for demo purposes
        random_bytes = secrets.token_bytes(32)
        fingerprint = hashlib.sha256(random_bytes).hexdigest()
        
        # Format as colon-separated pairs
        formatted = ':'.join(fingerprint[i:i+2].upper() for i in range(0, len(fingerprint), 2))
        return formatted
    
    def create_stream_session(self, offer: WebRTCSDPOffer, answer: str) -> str:
        """
        Create a new streaming session from SDP negotiation.
        
        Args:
            offer: Parsed SDP offer
            answer: Generated SDP answer
            
        Returns:
            Session ID string
        """
        import uuid
        session_id = str(uuid.uuid4())
        
        # Extract video parameters
        video_info = self._extract_video_info(offer)
        
        session_data = {
            'session_id': session_id,
            'created_at': datetime.now(),
            'offer': offer,
            'answer': answer,
            'video_info': video_info,
            'status': 'negotiated',
            'frame_count': 0,
            'motion_detections': 0
        }
        
        self.active_sessions[session_id] = session_data
        
        self.logger.info(f"Created WebRTC session: {session_id}")
        self.logger.info(f"Video info: {video_info}")
        
        return session_id
    
    def _extract_video_info(self, offer: WebRTCSDPOffer) -> Dict[str, Any]:
        """Extract video information from SDP offer."""
        video_info = {
            'codecs': [],
            'has_flexfec': False,
            'has_datachannel': False,
            'rtcp_feedback': []
        }
        
        # Check for video codecs
        for pt, codec in offer.rtpmap.items():
            if any(vc in codec.upper() for vc in ['VP8', 'VP9', 'H264', 'AV1']):
                video_info['codecs'].append({
                    'payload_type': pt,
                    'codec': codec,
                    'fmtp': offer.fmtp.get(pt, '')
                })
        
        # Check for FlexFEC (Forward Error Correction)
        for pt, codec in offer.rtpmap.items():
            if 'flexfec' in codec.lower():
                video_info['has_flexfec'] = True
                break
        
        # Check for data channel
        for media in offer.media_lines:
            if media.media_type == 'application' and 'webrtc-datachannel' in media.protocol:
                video_info['has_datachannel'] = True
                break
        
        # Collect RTCP feedback
        video_info['rtcp_feedback'] = offer.rtcp_fb
        
        return video_info
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific session."""
        return self.active_sessions.get(session_id)
    
    def update_session_stats(self, session_id: str, frame_count: int = None, motion_detected: bool = False):
        """Update session statistics."""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            if frame_count is not None:
                session['frame_count'] = frame_count
            if motion_detected:
                session['motion_detections'] += 1
            session['last_update'] = datetime.now()
    
    def process_webrtc_offer(self, sdp_offer_text: str) -> Dict[str, Any]:
        """
        Complete WebRTC offer processing pipeline.
        
        Args:
            sdp_offer_text: Raw SDP offer text
            
        Returns:
            Dictionary with SDP answer and session info
        """
        try:
            # Parse the offer
            offer = self.parse_sdp_offer(sdp_offer_text)
            
            # Generate answer
            answer = self.generate_sdp_answer(offer)
            
            # Create session
            session_id = self.create_stream_session(offer, answer)
            
            # Prepare response
            response = {
                'success': True,
                'session_id': session_id,
                'sdp_answer': answer,
                'video_capabilities': self._extract_video_info(offer),
                'ice_candidates': self._generate_ice_candidates(),
                'message': 'SDP offer processed successfully'
            }
            
            return response
            
        except Exception as e:
            self.logger.error(f"WebRTC offer processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to process SDP offer'
            }
    
    def _generate_ice_candidates(self) -> List[str]:
        """Generate ICE candidates for the connection."""
        candidates = [
            f"candidate:1 1 UDP 2113667326 {self.config.WEBRTC_SIGNALING_HOST} {self.config.WEBRTC_SIGNALING_PORT} typ host generation 0",
            f"candidate:2 1 TCP 2113667325 {self.config.WEBRTC_SIGNALING_HOST} {self.config.WEBRTC_SIGNALING_PORT} typ host tcptype active generation 0"
        ]
        return candidates


# Example usage function
def test_webrtc_sdp_processing():
    """Test the WebRTC SDP processor with your real offer."""
    
    # Your actual SDP offer (partial - add the complete offer here)
    sample_sdp_offer = """v=0
o=- 123456789 2 IN IP4 127.0.0.1
s=-
t=0 0
a=ice-ufrag:kRFd
a=ice-pwd:2CRMxry4yZldBqb9dTuY2Ewy
a=ice-options:trickle renomination
a=fingerprint:sha-256 00:3B:AC:AA:57:79:E5:B0:3C:8A:4B:21:D0:AD:E5:2B:91:98:60:3C:1D:B2:BF:5A:FD:67:23:E3:6F:5E:CC
a=setup:actpass
m=video 9 UDP/TLS/RTP/SAVPF 96 97 98
c=IN IP4 0.0.0.0
a=rtpmap:96 VP8/90000
a=rtpmap:97 VP9/90000
a=rtpmap:98 H264/90000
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
    
    from src.utils.config import Config
    
    config = Config()
    processor = WebRTCSDPProcessor(config)
    
    # Process the offer
    result = processor.process_webrtc_offer(sample_sdp_offer)
    
    print("=== WebRTC SDP Processing Result ===")
    print(json.dumps(result, indent=2, default=str))
    
    return result


if __name__ == "__main__":
    test_webrtc_sdp_processing()
