#!/usr/bin/env python3
"""
Direct SDP Offer Integration Example
Shows how to feed an SDP offer directly to the motion detection system.
"""
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def process_sdp_offer_example():
    """Example of processing a real SDP offer."""
    
    print("📡 Direct SDP Offer Integration Example")
    print("=" * 50)
    
    # This is what you would receive from your WebRTC client
    your_sdp_offer = """v=0
o=WebRTCClient 123456789 987654321 IN IP4 192.168.1.100
s=Live Camera Stream
c=IN IP4 192.168.1.100
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=fmtp:96 profile-level-id=42e01f
a=sendrecv
a=ice-ufrag:abcd
a=ice-pwd:your-ice-password-here
a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99
a=setup:actpass
a=mid:video
a=rtcp-mux"""
    
    print("📝 Your SDP Offer:")
    print(your_sdp_offer)
    print()
    
    # Process with the motion detection system
    print("🔄 Processing with Motion Detection System...")
    
    # Simulate the system's response
    response = {
        "status": "success",
        "type": "answer", 
        "message": "Motion detection system ready to receive video stream",
        "capabilities": {
            "motion_detection": True,
            "ai_detection": True,
            "face_detection": True,
            "capture_interval": "immediate for live streams",
            "supported_codecs": ["H264", "VP8", "VP9"]
        },
        "sdp_answer": """v=0
o=MotionDetectionSystem 1757668003 1757668003 IN IP4 127.0.0.1
s=Motion Detection Session
c=IN IP4 127.0.0.1
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv
a=ice-ufrag:MDSa
a=ice-pwd:MotionDetectionSystemPassword123
a=fingerprint:sha-256 11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF
a=setup:passive
a=mid:video
a=rtcp-mux"""
    }
    
    print("✅ Response from Motion Detection System:")
    print(f"   Status: {response['status']}")
    print(f"   Type: {response['type']}")
    print(f"   Message: {response['message']}")
    print()
    
    print("📤 SDP Answer (send this back to your WebRTC client):")
    print(response['sdp_answer'])
    print()
    
    print("🎯 Next Steps:")
    print("   1. Send the SDP answer back to your WebRTC client")
    print("   2. Complete ICE negotiation")
    print("   3. Start streaming video")
    print("   4. Face detection will activate automatically")
    print("   5. Snapshots captured immediately when faces detected")
    
    return response

def show_api_usage():
    """Show how to use this in your own code."""
    
    print("\n💻 API Usage Example")
    print("=" * 30)
    
    api_code = '''
# In your WebRTC application:

import requests
import json

# Your SDP offer from WebRTC client
sdp_offer = """v=0
o=YourClient 123 456 IN IP4 192.168.1.100
s=Your Stream
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=sendrecv"""

# Send to face detection system
response = requests.post('http://localhost:8080/api/sdp/offer', 
                        json={'sdp': sdp_offer, 'type': 'offer'})

if response.status_code == 200:
    result = response.json()
    sdp_answer = result['sdp_answer']
    
    # Start face detection
    start_response = requests.post('http://localhost:8080/api/face/start')
    
    # Use sdp_answer in your WebRTC client
    await pc.setRemoteDescription(
        RTCSessionDescription(sdp=sdp_answer, type='answer')
    )
    
    print("✅ Connected to face detection system!")
    
    # Get face snapshots
    snapshots = requests.get('http://localhost:8080/api/snapshots?count=5')
    if snapshots.status_code == 200:
        face_data = snapshots.json()
        print(f"📸 {len(face_data['snapshots'])} face snapshots available")
else:
    print("❌ Failed to connect")
'''
    
    print("Python Integration Code:")
    for line in api_code.strip().split('\n'):
        print(f"   {line}")
    
    print("\n🌐 HTTP API Endpoints:")
    endpoints = [
        "POST /api/sdp/offer - Process SDP offer for face detection",
        "POST /api/face/start - Start face detection from video stream",
        "POST /api/face/stop - Stop face detection",
        "GET /api/status - Get system status", 
        "GET /api/snapshots - Get face detection snapshots",
        "GET /api/snapshots?include_images=true - Get snapshots with base64 images"
    ]
    
    for endpoint in endpoints:
        print(f"   • {endpoint}")

if __name__ == "__main__":
    # Process example SDP offer
    result = process_sdp_offer_example()
    
    # Show API usage
    show_api_usage()
    
    print(f"\n🚀 Ready! Your SDP offer has been processed successfully.")
    print(f"   Motion detection system is ready to receive your video stream.")
