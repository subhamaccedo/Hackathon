#!/usr/bin/env python3
"""
Quick Live Stream Test
Test your live stream URL with motion detection (no 30-minute intervals).
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def main():
    """Test live stream with continuous motion detection."""
    
    print("🎥 Live Stream Motion Detection")
    print("=" * 40)
    print("• No 30-minute intervals")
    print("• Immediate motion capture")
    print("• Continuous monitoring")
    print()
    
    # Get stream URL
    if len(sys.argv) > 1:
        stream_url = sys.argv[1]
        print(f"📡 Using stream URL: {stream_url}")
    else:
        print("Enter your live stream URL:")
        print("Examples:")
        print("  0                                    (webcam)")
        print("  http://192.168.1.100:8080/video     (IP camera)")
        print("  rtsp://user:pass@ip:554/stream       (RTSP)")
        print("  http://server.com/stream.m3u8        (HLS)")
        print("  https://youtube.com/watch?v=ID       (YouTube)")
        print()
        stream_url = input("Stream URL: ").strip()
    
    if not stream_url:
        print("❌ No stream URL provided")
        return
    
    # Import and run the live stream detector
    try:
        from live_stream_demo import LiveStreamMotionDetector
        
        print(f"🚀 Starting live motion detection for: {stream_url}")
        print("   Press Ctrl+C to stop")
        print()
        
        detector = LiveStreamMotionDetector(stream_url)
        detector.run_live_detection()
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   Make sure all dependencies are installed")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
