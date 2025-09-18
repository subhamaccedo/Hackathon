#!/usr/bin/env python3
"""
Test WebRTC SDP Processing with Real SDP Fragment
Tests the SDP processor with the user's provided SDP fragment.
"""

import sys
import os
import json
from datetime import datetime

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.webrtc_sdp_processor import WebRTCSDPProcessor
from src.utils.config import Config

def test_user_sdp_fragment():
    """Test processing of the user's SDP fragment."""
    
    # Your provided SDP fragment - this appears to be the end of a larger SDP offer
    user_sdp_fragment = """a=rtpmap:43 flexfec-03/90000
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
    
    # Create a complete SDP offer by adding the missing header parts
    complete_sdp_offer = f"""v=0
o=- {int(datetime.now().timestamp())} 2 IN IP4 127.0.0.1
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
{user_sdp_fragment}"""
    
    print("=== Testing WebRTC SDP Processing ===")
    print()
    
    try:
        # Initialize the processor
        config = Config()
        processor = WebRTCSDPProcessor(config)
        
        print("1. Processing your SDP offer...")
        print()
        
        # Process the complete SDP offer
        result = processor.process_webrtc_offer(complete_sdp_offer)
        
        print("2. Processing Results:")
        print(f"   Success: {result['success']}")
        
        if result['success']:
            print(f"   Session ID: {result['session_id']}")
            print()
            
            print("3. Video Capabilities Detected:")
            video_caps = result['video_capabilities']
            print(f"   Codecs: {len(video_caps['codecs'])}")
            for codec in video_caps['codecs']:
                print(f"     - {codec['codec']} (PT: {codec['payload_type']})")
            print(f"   FlexFEC Support: {video_caps['has_flexfec']}")
            print(f"   Data Channel: {video_caps['has_datachannel']}")
            print(f"   RTCP Feedback: {len(video_caps['rtcp_feedback'])} types")
            print()
            
            print("4. Generated SDP Answer:")
            print("   (First 10 lines)")
            answer_lines = result['sdp_answer'].strip().split('\n')
            for i, line in enumerate(answer_lines[:10]):
                print(f"   {line}")
            if len(answer_lines) > 10:
                print(f"   ... and {len(answer_lines) - 10} more lines")
            print()
            
            print("5. ICE Candidates:")
            for candidate in result['ice_candidates']:
                print(f"   {candidate}")
            print()
            
            # Test session management
            session_info = processor.get_session_info(result['session_id'])
            if session_info:
                print("6. Session Information:")
                print(f"   Created: {session_info['created_at']}")
                print(f"   Status: {session_info['status']}")
                print(f"   Frame Count: {session_info['frame_count']}")
                print(f"   Motion Detections: {session_info['motion_detections']}")
            
        else:
            print(f"   Error: {result['error']}")
            print(f"   Message: {result['message']}")
        
        print()
        print("=== Analysis of Your SDP Fragment ===")
        
        # Analyze the specific fragment you provided
        print("Your SDP fragment contains:")
        print("1. FlexFEC Configuration:")
        print("   - Codec: flexfec-03/90000 (Payload Type 43)")
        print("   - Repair window: 10,000,000 microseconds (10 seconds)")
        print("   - Transport feedback: goog-remb, transport-cc")
        print()
        
        print("2. Data Channel Configuration:")
        print("   - Protocol: UDP/DTLS/SCTP webrtc-datachannel")
        print("   - SCTP Port: 5000")
        print("   - Max message size: 262,144 bytes")
        print("   - Mid: 2 (media stream identifier)")
        print()
        
        print("3. ICE/DTLS Security:")
        print("   - ICE username fragment: kRFd")
        print("   - ICE password: 2CRMxry4yZldBqb9dTuY2Ewy")
        print("   - DTLS fingerprint: SHA-256 with certificate hash")
        print("   - Setup: actpass (can be active or passive)")
        
        return result
        
    except Exception as e:
        print(f"Error processing SDP: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_integration_with_motion_detection():
    """Test how the WebRTC SDP processor integrates with motion detection."""
    
    print("\n=== Integration Test: WebRTC + Motion Detection ===")
    
    try:
        config = Config()
        processor = WebRTCSDPProcessor(config)
        
        # Simulate a session from the SDP processing
        sample_offer = """v=0
o=- 123456 2 IN IP4 127.0.0.1
s=-
t=0 0
m=video 9 UDP/TLS/RTP/SAVPF 96
a=rtpmap:96 VP8/90000
a=ice-ufrag:test
a=ice-pwd:testpass"""
        
        result = processor.process_webrtc_offer(sample_offer)
        
        if result['success']:
            session_id = result['session_id']
            print(f"Created test session: {session_id}")
            
            # Simulate frame processing and motion detection
            print("Simulating video frame processing...")
            for frame_num in range(1, 6):
                motion_detected = frame_num % 3 == 0  # Detect motion every 3rd frame
                processor.update_session_stats(
                    session_id, 
                    frame_count=frame_num, 
                    motion_detected=motion_detected
                )
                
                if motion_detected:
                    print(f"  Frame {frame_num}: Motion detected!")
                else:
                    print(f"  Frame {frame_num}: No motion")
            
            # Check final session stats
            final_stats = processor.get_session_info(session_id)
            print(f"\nFinal session statistics:")
            print(f"  Total frames: {final_stats['frame_count']}")
            print(f"  Motion detections: {final_stats['motion_detections']}")
            print(f"  Last update: {final_stats['last_update']}")
            
        else:
            print("Failed to create test session")
            
    except Exception as e:
        print(f"Integration test error: {e}")

if __name__ == "__main__":
    # Run the tests
    print("Starting WebRTC SDP Processing Tests...")
    print("=" * 50)
    
    # Test 1: Process your SDP fragment
    result = test_user_sdp_fragment()
    
    # Test 2: Integration test
    test_integration_with_motion_detection()
    
    print("\n" + "=" * 50)
    print("WebRTC SDP Testing Complete!")
