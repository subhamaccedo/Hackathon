#!/usr/bin/env python3
"""
Send SDP Offer directly to the Motion Detection System
Use this script to send your WebRTC SDP offer to the system.
"""
import requests
import json
import sys

def send_sdp_offer(sdp_offer_text):
    """Send SDP offer to the motion detection system."""
    
    print("📡 Sending SDP Offer to Motion Detection System")
    print("=" * 50)
    
    # API endpoint
    url = "http://localhost:8765/api/sdp/offer"
    
    # Prepare the request
    payload = {
        "sdp": sdp_offer_text,
        "type": "offer"
    }
    
    try:
        print(f"🔄 Sending to: {url}")
        print(f"📝 SDP Size: {len(sdp_offer_text)} bytes")
        print()
        
        # Send the request
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            
            print("✅ SUCCESS! SDP Offer processed")
            print(f"   Status: {result.get('status', 'unknown')}")
            print(f"   Message: {result.get('message', 'No message')}")
            print()
            
            if 'sdp_answer' in result:
                print("📤 SDP Answer (use this in your WebRTC client):")
                print("-" * 40)
                print(result['sdp_answer'])
                print("-" * 40)
                print()
            
            if 'capabilities' in result:
                print("🔧 System Capabilities:")
                for key, value in result['capabilities'].items():
                    print(f"   • {key}: {value}")
                print()
            
            return result
            
        else:
            print(f"❌ ERROR: HTTP {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ ERROR: Cannot connect to motion detection system")
        print("   Make sure the WebRTC server is running:")
        print("   python webrtc_sdp_demo.py")
        return None
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return None

def main():
    """Main function to handle SDP offer input."""
    
    print("🚀 SDP Offer Sender")
    print("Enter your WebRTC SDP offer below.")
    print("(Type 'DONE' on a new line when finished)")
    print("=" * 50)
    
    # Collect SDP offer from user input
    sdp_lines = []
    print("📝 Paste your SDP offer:")
    
    try:
        while True:
            line = input()
            if line.strip().upper() == 'DONE':
                break
            sdp_lines.append(line)
    except KeyboardInterrupt:
        print("\n❌ Cancelled by user")
        return
    
    if not sdp_lines:
        print("❌ No SDP offer provided")
        return
    
    sdp_offer = '\n'.join(sdp_lines)
    
    # Send the SDP offer
    result = send_sdp_offer(sdp_offer)
    
    if result:
        print("🎯 Next Steps:")
        print("   1. Copy the SDP answer above")
        print("   2. Use it in your WebRTC client as setRemoteDescription()")
        print("   3. Complete ICE negotiation")
        print("   4. Start streaming video")
        print("   5. Motion detection will activate automatically!")

if __name__ == "__main__":
    # Check if SDP offer provided as argument
    if len(sys.argv) > 1:
        # Read from file
        try:
            with open(sys.argv[1], 'r') as f:
                sdp_offer = f.read().strip()
            print(f"📁 Reading SDP offer from: {sys.argv[1]}")
            send_sdp_offer(sdp_offer)
        except FileNotFoundError:
            print(f"❌ File not found: {sys.argv[1]}")
    else:
        # Interactive mode
        main()
