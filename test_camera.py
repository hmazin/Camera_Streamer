#!/usr/bin/env python3
"""
Simple camera test script to diagnose camera connection issues.
"""

import cv2
import sys
import time

def test_camera_simple(camera_index=0):
    """Test camera with minimal configuration."""
    print(f"Testing camera {camera_index} with minimal configuration...")
    
    # Try default backend first (simplest)
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"Failed to open camera {camera_index} with default backend")
        return False
    
    print("Camera opened successfully!")
    print(f"Width: {cap.get(cv2.CAP_PROP_FRAME_WIDTH)}")
    print(f"Height: {cap.get(cv2.CAP_PROP_FRAME_HEIGHT)}")
    print(f"FPS: {cap.get(cv2.CAP_PROP_FPS)}")
    
    # Try to read a frame with timeout
    print("\nAttempting to read frame (this may take a moment)...")
    start_time = time.time()
    
    # Try multiple times
    for i in range(5):
        print(f"Attempt {i+1}/5...", end=" ", flush=True)
        ret, frame = cap.read()
        elapsed = time.time() - start_time
        
        if ret and frame is not None:
            print(f"SUCCESS! Frame read in {elapsed:.2f}s")
            print(f"Frame shape: {frame.shape}")
            cap.release()
            return True
        else:
            print(f"Failed (elapsed: {elapsed:.2f}s)")
            time.sleep(0.5)
    
    print("\nFailed to read frame after 5 attempts")
    cap.release()
    return False

def test_camera_v4l2(camera_index=0):
    """Test camera with V4L2 backend."""
    print(f"\nTesting camera {camera_index} with V4L2 backend...")
    
    try:
        cap = cv2.VideoCapture(camera_index, cv2.CAP_V4L2)
    except Exception as e:
        print(f"Error creating V4L2 capture: {e}")
        return False
    
    if not cap.isOpened():
        print("Failed to open camera with V4L2 backend")
        return False
    
    print("Camera opened with V4L2!")
    
    # Try setting buffer size
    try:
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        print("Set buffer size to 1")
    except:
        print("Could not set buffer size")
    
    # Try reading
    print("Attempting to read frame...")
    for i in range(5):
        print(f"Attempt {i+1}/5...", end=" ", flush=True)
        ret, frame = cap.read()
        if ret and frame is not None:
            print("SUCCESS!")
            cap.release()
            return True
        else:
            print("Failed")
            time.sleep(0.5)
    
    cap.release()
    return False

if __name__ == "__main__":
    camera_idx = 0
    if len(sys.argv) > 1:
        camera_idx = int(sys.argv[1])
    
    print("=" * 60)
    print("Camera Diagnostic Test")
    print("=" * 60)
    
    # Test with default backend
    success1 = test_camera_simple(camera_idx)
    
    # Test with V4L2
    success2 = test_camera_v4l2(camera_idx)
    
    print("\n" + "=" * 60)
    print("Results:")
    print(f"  Default backend: {'✓ SUCCESS' if success1 else '✗ FAILED'}")
    print(f"  V4L2 backend:    {'✓ SUCCESS' if success2 else '✗ FAILED'}")
    print("=" * 60)
    
    if not success1 and not success2:
        print("\nTroubleshooting suggestions:")
        print("1. Check camera permissions: ls -l /dev/video*")
        print("2. Check if camera is in use: lsof /dev/video0")
        print("3. Try a different camera index: python test_camera.py 1")
        print("4. Check camera capabilities: v4l2-ctl --device=/dev/video0 --list-formats")

