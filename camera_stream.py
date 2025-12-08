#!/usr/bin/env python3
"""
Stage 1: Basic Camera Streaming
Connects to a camera and displays the video stream in real-time.
"""

import cv2
import sys
import time


def connect_camera(camera_index=0):
    """
    Connect to a camera device.
    
    Args:
        camera_index (int): Index of the camera device (default: 0)
    
    Returns:
        cv2.VideoCapture: Camera capture object or None if connection fails
    """
    print(f"Attempting to connect to camera {camera_index}...")
    
    # Try different backends and configurations
    backends_to_try = [
        (cv2.CAP_V4L2, "V4L2"),
        (cv2.CAP_ANY, "ANY"),
    ]
    
    for backend, backend_name in backends_to_try:
        print(f"Trying {backend_name} backend...")
        try:
            cap = cv2.VideoCapture(camera_index, backend)
            
            if cap.isOpened():
                # Try to configure camera - but don't fail if these don't work
                try:
                    # Set buffer size to 1 to reduce latency
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                except:
                    pass
                
                try:
                    # For V4L2, try to set format to MJPG (Motion-JPEG) which is often more reliable
                    if backend == cv2.CAP_V4L2:
                        # Try setting format code for MJPG
                        # Note: This might not work on all systems, so we catch exceptions
                        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                except:
                    pass
                
                try:
                    # Set resolution
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                except:
                    pass
                
                try:
                    # Set FPS
                    cap.set(cv2.CAP_PROP_FPS, 30)
                except:
                    pass
                
                # Give camera a moment to initialize
                time.sleep(0.3)
                
                # Use grab() instead of read() for faster verification
                # grab() doesn't decode the frame, so it's faster
                if cap.grab():
                    print(f"Successfully connected to camera {camera_index} using {backend_name} backend")
                    return cap
                else:
                    cap.release()
        except Exception as e:
            print(f"Error with {backend_name} backend: {e}")
            continue
    
    # If all backends failed, try alternative camera indices
    print(f"Error: Could not open camera {camera_index}")
    print("Trying alternative camera indices...")
    
    for idx in [1, 2]:
        for backend, backend_name in backends_to_try:
            try:
                cap = cv2.VideoCapture(idx, backend)
                if cap.isOpened():
                    try:
                        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                        cap.set(cv2.CAP_PROP_FPS, 30)
                    except:
                        pass
                    
                    time.sleep(0.3)
                    if cap.grab():
                        print(f"Successfully connected to camera {idx} using {backend_name} backend")
                        return cap
                    else:
                        cap.release()
            except:
                continue
    
    return None


def get_camera_properties(cap):
    """Display camera properties."""
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"Camera Resolution: {width}x{height}")
    print(f"Camera FPS: {fps}")
    return width, height, fps


def stream_camera(camera_index=0):
    """
    Stream video from camera and display it.
    
    Args:
        camera_index (int): Index of the camera device
    """
    cap = connect_camera(camera_index)
    
    if cap is None:
        print("Failed to connect to any camera. Exiting...")
        sys.exit(1)
    
    # Get camera properties
    width, height, fps = get_camera_properties(cap)
    
    print("\nStreaming started. Press 'q' to quit.")
    print("=" * 50)
    
    frame_count = 0
    consecutive_failures = 0
    max_failures = 10
    
    # Warm up: try to read a few frames to get camera ready
    print("Warming up camera...")
    for _ in range(3):
        cap.grab()  # Just grab, don't decode
        time.sleep(0.1)
    
    try:
        while True:
            # Use grab() + retrieve() for better control
            if not cap.grab():
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    print(f"\nError: Failed to grab frame from camera after {max_failures} attempts")
                    print("This might indicate a camera hardware issue or permission problem.")
                    break
                time.sleep(0.05)
                continue
            
            # Retrieve the grabbed frame
            ret, frame = cap.retrieve()
            
            if not ret or frame is None:
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    print(f"\nError: Failed to retrieve frame from camera after {max_failures} attempts")
                    break
                time.sleep(0.05)
                continue
            
            # Reset failure counter on successful read
            consecutive_failures = 0
            
            frame_count += 1
            
            # Add frame counter to the frame
            cv2.putText(frame, f"Frame: {frame_count}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Display the frame
            cv2.imshow('Camera Stream', frame)
            
            # Break loop on 'q' key press
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\nStreaming stopped by user.")
                break
                
    except KeyboardInterrupt:
        print("\nStreaming interrupted by user.")
    finally:
        # Clean up
        cap.release()
        cv2.destroyAllWindows()
        print(f"Total frames streamed: {frame_count}")
        print("Camera connection closed.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Stream video from camera')
    parser.add_argument('--camera', type=int, default=0,
                       help='Camera index (default: 0)')
    parser.add_argument('--simple', action='store_true',
                       help='Use simple connection mode (no advanced configuration)')
    
    args = parser.parse_args()
    
    if args.simple:
        # Simple mode: just open and go
        print("Using simple connection mode...")
        cap = cv2.VideoCapture(args.camera)
        if not cap.isOpened():
            print(f"Failed to open camera {args.camera}")
            sys.exit(1)
        
        print("Camera opened. Starting stream...")
        print("Press 'q' to quit.")
        
        frame_count = 0
        try:
            while True:
                ret, frame = cap.read()
                if ret:
                    frame_count += 1
                    cv2.putText(frame, f"Frame: {frame_count}", (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.imshow('Camera Stream', frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
                else:
                    print("Failed to read frame")
                    time.sleep(0.1)
        finally:
            cap.release()
            cv2.destroyAllWindows()
    else:
        stream_camera(args.camera)

