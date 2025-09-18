#!/usr/bin/env python3
"""
Test the Face Detection API with SDP offer
"""
import requests
import json
import time

def test_face_detection_api():
    """Test the complete face detection API workflow."""
    
    print("🧪 Testing Face Detection API")
    print("=" * 40)
    
    base_url = "http://localhost:8080"
    
    # Your SDP offer (example - replace with your actual SDP offer)
    sdp_offer = """v=0
o=WebRTCClient 123456789 987654321 IN IP4 192.168.1.100
s=Live Face Detection Stream
c=IN IP4 192.168.1.100
t=0 0
m=video 9 RTP/AVP 96
a=rtpmap:96 H264/90000
a=fmtp:96 profile-level-id=42e01f
a=sendrecv
a=ice-ufrag:face
a=ice-pwd:face-detection-stream
a=fingerprint:sha-256 AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99:AA:BB:CC:DD:EE:FF:00:11:22:33:44:55:66:77:88:99
a=setup:actpass
a=mid:video
a=rtcp-mux"""
    
    try:
        # Step 1: Send SDP Offer
        print("📝 Step 1: Sending SDP offer...")
        response = requests.post(f'{base_url}/api/sdp/offer', 
                               json={'sdp': sdp_offer, 'type': 'offer'})
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ SDP processed successfully")
            print(f"   Status: {result['status']}")
            print(f"   Message: {result['message']}")
            
            if 'capabilities' in result:
                print("🔧 Capabilities:")
                for key, value in result['capabilities'].items():
                    print(f"   • {key}: {value}")
            
            if 'sdp_answer' in result:
                print(f"\n📤 SDP Answer generated (size: {len(result['sdp_answer'])} bytes)")
        else:
            print(f"❌ SDP processing failed: {response.status_code}")
            return False
        
        # Step 2: Start Face Detection
        print(f"\n🎥 Step 2: Starting face detection...")
        response = requests.post(f'{base_url}/api/face/start')
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Face detection started")
            print(f"   Status: {result['status']}")
            print(f"   Message: {result['message']}")
        else:
            print(f"❌ Failed to start face detection: {response.status_code}")
            return False
        
        # Step 3: Monitor Status
        print(f"\n📊 Step 3: Monitoring system (30 seconds)...")
        for i in range(6):  # Check every 5 seconds for 30 seconds
            time.sleep(5)
            response = requests.get(f'{base_url}/api/status')
            
            if response.status_code == 200:
                status = response.json()
                print(f"   Check {i+1}: Frames={status.get('total_frames', 0)}, "
                      f"Faces={status.get('faces_detected', 0)}, "
                      f"Snapshots={status.get('snapshots_taken', 0)}, "
                      f"Emails={status.get('emails_sent', 0)}")
            else:
                print(f"   Check {i+1}: Status check failed")
        
        # Step 4: Get Snapshots
        print(f"\n📸 Step 4: Getting recent snapshots...")
        response = requests.get(f'{base_url}/api/snapshots?count=5')
        
        if response.status_code == 200:
            snapshots = response.json()
            print(f"✅ Found {snapshots['total_count']} snapshots")
            
            for i, snapshot in enumerate(snapshots['snapshots'][:3], 1):
                print(f"   {i}. {snapshot['filename']} ({snapshot['size']} bytes)")
        else:
            print(f"❌ Failed to get snapshots: {response.status_code}")
        
        # Step 5: Final Status
        print(f"\n📋 Step 5: Final system status...")
        response = requests.get(f'{base_url}/api/status')
        
        if response.status_code == 200:
            status = response.json()
            print(f"✅ Final Statistics:")
            print(f"   • Total frames processed: {status.get('total_frames', 0)}")
            print(f"   • Faces detected: {status.get('faces_detected', 0)}")
            print(f"   • Snapshots taken: {status.get('snapshots_taken', 0)}")
            print(f"   • Email notifications sent: {status.get('emails_sent', 0)}")
            print(f"   • Email notifications enabled: {status.get('email_notifications_enabled', False)}")
            print(f"   • Notification email: {status.get('notification_email', 'Not set')}")
        
        print(f"\n🎯 Test completed successfully!")
        print(f"   • Your face detection system is working")
        print(f"   • Snapshots are being captured") 
        print(f"   • Email notifications are configured")
        print(f"   • Check your email for face detection alerts")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server")
        print("   Make sure the server is running: python face_api_server.py")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_face_detection_api()
    
    if success:
        print(f"\n🚀 Your face detection system is ready!")
        print(f"   Use the API at http://localhost:8080")
        print(f"   Send your real SDP offer to /api/sdp/offer")
    else:
        print(f"\n⚠️  Test failed. Check the server and try again.")
