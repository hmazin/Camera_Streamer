#!/usr/bin/env python3
"""
Person Detection with YOLO
Detects persons in camera stream and draws bounding boxes around them.
"""

import cv2
import sys
import time
from ultralytics import YOLO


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
                        if backend == cv2.CAP_V4L2:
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


def load_yolo_model(model_size='nano'):
    """
    Load YOLO model for person detection.
    
    Args:
        model_size (str): Model size - 'nano' (fastest), 'small', 'medium', 'large', 'xlarge'
    
    Returns:
        YOLO: Loaded YOLO model
    """
    model_sizes = {
        'nano': 'yolov8n.pt',
        'small': 'yolov8s.pt',
        'medium': 'yolov8m.pt',
        'large': 'yolov8l.pt',
        'xlarge': 'yolov8x.pt'
    }
    
    model_name = model_sizes.get(model_size.lower(), 'yolov8n.pt')
    print(f"Loading YOLO model: {model_name}...")
    print("(First run will download the model, this may take a moment)")
    
    try:
        model = YOLO(model_name)
        print(f"Model loaded successfully!")
        return model
    except Exception as e:
        print(f"Error loading model: {e}")
        print("Falling back to nano model...")
        try:
            model = YOLO('yolov8n.pt')
            return model
        except:
            print("Failed to load YOLO model. Please check your internet connection.")
            sys.exit(1)


def draw_detections(frame, results, person_count):
    """
    Draw bounding boxes and labels on the frame for detected persons.
    
    Args:
        frame: Input frame
        results: YOLO detection results
        person_count: Number of persons detected
    
    Returns:
        frame: Frame with drawn bounding boxes
    """
    # Person class ID in COCO dataset is 0
    PERSON_CLASS_ID = 0
    
    # Draw detections
    for result in results:
        boxes = result.boxes
        for box in boxes:
            # Check if detected object is a person
            if int(box.cls) == PERSON_CLASS_ID:
                # Get box coordinates
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0].cpu().numpy())
                
                # Draw bounding box
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
                
                # Draw label with confidence
                label = f"Person {confidence:.2f}"
                label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                label_y = max(int(y1), label_size[1] + 10)
                
                # Draw label background
                cv2.rectangle(frame, (int(x1), int(y1) - label_size[1] - 10),
                            (int(x1) + label_size[0], int(y1)), (0, 255, 0), -1)
                
                # Draw label text
                cv2.putText(frame, label, (int(x1), label_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    
    return frame


def detect_persons(camera_index=0, model_size='nano', confidence_threshold=0.25):
    """
    Main function to detect persons in camera stream.
    
    Args:
        camera_index (int): Camera device index
        model_size (str): YOLO model size ('nano', 'small', 'medium', 'large', 'xlarge')
        confidence_threshold (float): Confidence threshold for detections (0.0-1.0)
    """
    # Load YOLO model
    model = load_yolo_model(model_size)
    
    # Connect to camera
    cap = connect_camera(camera_index)
    
    if cap is None:
        print("Failed to connect to any camera. Exiting...")
        sys.exit(1)
    
    # Get camera properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"\nCamera Resolution: {width}x{height}")
    print(f"Camera FPS: {fps}")
    print(f"Confidence Threshold: {confidence_threshold}")
    print("\nPerson detection started. Press 'q' to quit.")
    print("=" * 50)
    
    frame_count = 0
    consecutive_failures = 0
    max_failures = 10
    total_persons_detected = 0
    
    # Warm up: try to read a few frames to get camera ready
    print("Warming up camera...")
    for _ in range(3):
        cap.grab()
        time.sleep(0.1)
    
    try:
        while True:
            # Use grab() + retrieve() for better control
            if not cap.grab():
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    print(f"\nError: Failed to grab frame from camera after {max_failures} attempts")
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
            
            # Run YOLO detection
            results = model(frame, conf=confidence_threshold, verbose=False)
            
            # Count persons in current frame
            person_count = 0
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    if int(box.cls) == 0:  # Person class ID
                        person_count += 1
                        total_persons_detected += 1
            
            # Draw detections on frame
            frame = draw_detections(frame, results, person_count)
            
            # Add info overlay
            info_text = f"Frame: {frame_count} | Persons: {person_count}"
            cv2.putText(frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Add total persons detected counter
            total_text = f"Total Detections: {total_persons_detected}"
            cv2.putText(frame, total_text, (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Display the frame
            cv2.imshow('Person Detection', frame)
            
            # Break loop on 'q' key press
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\nDetection stopped by user.")
                break
                
    except KeyboardInterrupt:
        print("\nDetection interrupted by user.")
    finally:
        # Clean up
        cap.release()
        cv2.destroyAllWindows()
        print(f"\nTotal frames processed: {frame_count}")
        print(f"Total person detections: {total_persons_detected}")
        print("Camera connection closed.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Detect persons in camera stream using YOLO'
    )
    parser.add_argument('--camera', type=int, default=0,
                       help='Camera index (default: 0)')
    parser.add_argument('--model', type=str, default='nano',
                       choices=['nano', 'small', 'medium', 'large', 'xlarge'],
                       help='YOLO model size: nano (fastest), small, medium, large, xlarge (most accurate)')
    parser.add_argument('--confidence', type=float, default=0.25,
                       help='Confidence threshold (0.0-1.0, default: 0.25)')
    
    args = parser.parse_args()
    
    detect_persons(
        camera_index=args.camera,
        model_size=args.model,
        confidence_threshold=args.confidence
    )

