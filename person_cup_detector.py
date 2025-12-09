#!/usr/bin/env python3
"""
Person with Cup Detection and Recording
Detects persons holding cups and records only when a person with a cup is detected.
"""

import cv2
import os
import sys
import time
from datetime import datetime
from ultralytics import YOLO
from email_notifier import EmailNotifier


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
                try:
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                except:
                    pass
                
                try:
                    if backend == cv2.CAP_V4L2:
                        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                except:
                    pass
                
                try:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                except:
                    pass
                
                try:
                    cap.set(cv2.CAP_PROP_FPS, 30)
                except:
                    pass
                
                time.sleep(0.3)
                
                if cap.grab():
                    print(f"Successfully connected to camera {camera_index} using {backend_name} backend")
                    return cap
                else:
                    cap.release()
        except Exception as e:
            print(f"Error with {backend_name} backend: {e}")
            continue
    
    # Try alternative camera indices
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
    Load YOLO model for person and cup detection.
    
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


def calculate_iou(box1, box2):
    """
    Calculate Intersection over Union (IoU) of two bounding boxes.
    
    Args:
        box1: [x1, y1, x2, y2]
        box2: [x1, y1, x2, y2]
    
    Returns:
        float: IoU value between 0 and 1
    """
    x1_min, y1_min, x1_max, y1_max = box1
    x2_min, y2_min, x2_max, y2_max = box2
    
    # Calculate intersection
    inter_x_min = max(x1_min, x2_min)
    inter_y_min = max(y1_min, y2_min)
    inter_x_max = min(x1_max, x2_max)
    inter_y_max = min(y1_max, y2_max)
    
    if inter_x_max <= inter_x_min or inter_y_max <= inter_y_min:
        return 0.0
    
    inter_area = (inter_x_max - inter_x_min) * (inter_y_max - inter_y_min)
    
    # Calculate union
    box1_area = (x1_max - x1_min) * (y1_max - y1_min)
    box2_area = (x2_max - x2_min) * (y2_max - y2_min)
    union_area = box1_area + box2_area - inter_area
    
    if union_area == 0:
        return 0.0
    
    return inter_area / union_area


def detect_person_with_cup(results, iou_threshold=0.3):
    """
    Detect if a person is holding a cup based on spatial proximity.
    
    Args:
        results: YOLO detection results
        iou_threshold (float): Minimum IoU or proximity threshold
    
    Returns:
        tuple: (person_count, cup_count, person_with_cup_count, person_cup_pairs)
    """
    PERSON_CLASS_ID = 0
    CUP_CLASS_ID = 41  # Cup class in COCO dataset
    
    persons = []
    cups = []
    
    # Extract persons and cups from results
    for result in results:
        boxes = result.boxes
        for box in boxes:
            cls_id = int(box.cls)
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            confidence = float(box.conf[0].cpu().numpy())
            
            if cls_id == PERSON_CLASS_ID:
                persons.append({
                    'box': [x1, y1, x2, y2],
                    'confidence': confidence
                })
            elif cls_id == CUP_CLASS_ID:
                cups.append({
                    'box': [x1, y1, x2, y2],
                    'confidence': confidence
                })
    
    # Check spatial relationship between persons and cups
    person_cup_pairs = []
    person_with_cup_count = 0
    
    for person in persons:
        person_box = person['box']
        person_center_x = (person_box[0] + person_box[2]) / 2
        person_center_y = (person_box[1] + person_box[3]) / 2
        
        # Check if any cup is near the person (in upper body region)
        # Focus on upper half of person (where hands/cups would be)
        person_upper_y = person_box[1] + (person_box[3] - person_box[1]) * 0.6
        
        for cup in cups:
            cup_box = cup['box']
            cup_center_x = (cup_box[0] + cup_box[2]) / 2
            cup_center_y = (cup_box[1] + cup_box[3]) / 2
            
            # Check if cup is in upper body region of person
            if (cup_center_y < person_upper_y and 
                cup_center_x > person_box[0] - (person_box[2] - person_box[0]) * 0.5 and
                cup_center_x < person_box[2] + (person_box[2] - person_box[0]) * 0.5):
                
                # Calculate distance-based proximity
                distance = ((person_center_x - cup_center_x) ** 2 + 
                           (person_center_y - cup_center_y) ** 2) ** 0.5
                person_height = person_box[3] - person_box[1]
                normalized_distance = distance / person_height if person_height > 0 else 1.0
                
                # If cup is close enough (within reasonable distance)
                if normalized_distance < 0.6:  # Cup within 60% of person height
                    person_cup_pairs.append({
                        'person': person,
                        'cup': cup,
                        'distance': normalized_distance
                    })
                    person_with_cup_count = 1  # At least one person with cup
                    break  # One cup per person is enough
    
    return len(persons), len(cups), person_with_cup_count, person_cup_pairs


def draw_detections(frame, results, person_cup_pairs):
    """
    Draw bounding boxes for persons, cups, and highlight person-cup pairs.
    
    Args:
        frame: Input frame
        results: YOLO detection results
        person_cup_pairs: List of person-cup pairs detected
    
    Returns:
        frame: Frame with drawn bounding boxes
    """
    PERSON_CLASS_ID = 0
    CUP_CLASS_ID = 41
    
    # Draw all detections
    for result in results:
        boxes = result.boxes
        for box in boxes:
            cls_id = int(box.cls)
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            confidence = float(box.conf[0].cpu().numpy())
            
            if cls_id == PERSON_CLASS_ID:
                # Draw person box in blue
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 2)
                label = f"Person {confidence:.2f}"
                label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                label_y = max(int(y1), label_size[1] + 10)
                cv2.rectangle(frame, (int(x1), int(y1) - label_size[1] - 10),
                            (int(x1) + label_size[0], int(y1)), (255, 0, 0), -1)
                cv2.putText(frame, label, (int(x1), label_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            elif cls_id == CUP_CLASS_ID:
                # Draw cup box in yellow
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 255), 2)
                label = f"Cup {confidence:.2f}"
                label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                label_y = max(int(y1), label_size[1] + 10)
                cv2.rectangle(frame, (int(x1), int(y1) - label_size[1] - 10),
                            (int(x1) + label_size[0], int(y1)), (0, 255, 255), -1)
                cv2.putText(frame, label, (int(x1), label_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    
    # Highlight person-cup pairs with green box
    for pair in person_cup_pairs:
        person_box = pair['person']['box']
        cup_box = pair['cup']['box']
        
        # Draw green box around person (indicating cup detected)
        cv2.rectangle(frame, (int(person_box[0]), int(person_box[1])),
                     (int(person_box[2]), int(person_box[3])), (0, 255, 0), 3)
        
        # Draw line connecting person and cup
        person_center = (int((person_box[0] + person_box[2]) / 2), int((person_box[1] + person_box[3]) / 2))
        cup_center = (int((cup_box[0] + cup_box[2]) / 2), int((cup_box[1] + cup_box[3]) / 2))
        cv2.line(frame, person_center, cup_center, (0, 255, 0), 2)
        
        # Add "PERSON WITH CUP" label
        label = "PERSON WITH CUP!"
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
        label_x = int(person_box[0])
        label_y = int(person_box[1]) - 10
        if label_y < 30:
            label_y = int(person_box[3]) + 30
        
        cv2.rectangle(frame, (label_x - 5, label_y - label_size[1] - 5),
                     (label_x + label_size[0] + 5, label_y + 5), (0, 255, 0), -1)
        cv2.putText(frame, label, (label_x, label_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    return frame


class PersonCupRecorder:
    """Records video only when persons with cups are detected."""
    
    def __init__(self, camera_index=0, model_size='nano', confidence_threshold=0.25,
                 output_dir="person_cup_recordings", min_recording_frames=30,
                 email_notifier=None):
        """
        Initialize the person-cup recorder.
        
        Args:
            camera_index (int): Camera device index
            model_size (str): YOLO model size
            confidence_threshold (float): Detection confidence threshold
            output_dir (str): Directory to save recordings
            min_recording_frames (int): Minimum frames to record before stopping
        """
        self.camera_index = camera_index
        self.model_size = model_size
        self.confidence_threshold = confidence_threshold
        self.output_dir = output_dir
        self.min_recording_frames = min_recording_frames
        
        self.cap = None
        self.model = None
        self.current_writer = None
        self.is_recording = False
        self.is_monitoring = False
        self.frame_count = 0
        self.recording_frame_count = 0
        self.recording_count = 0
        self.person_with_cup_frames = 0
        self.no_person_with_cup_frames = 0
        self.email_notifier = email_notifier
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"Output directory: {os.path.abspath(self.output_dir)}")
        
        # Create log file
        self.log_file = os.path.join(self.output_dir, "recording_log.txt")
        with open(self.log_file, 'a') as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"Recording session started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*60}\n")
        print(f"Log file: {self.log_file}")
    
    def start_recording(self, width, height, fps):
        """Start recording a new video segment."""
        if self.current_writer is not None:
            self.current_writer.release()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"person_cup_{timestamp}.mp4"
        filepath = os.path.join(self.output_dir, filename)
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.current_writer = cv2.VideoWriter(
            filepath, fourcc, fps, (width, height)
        )
        
        if not self.current_writer.isOpened():
            print(f"Error: Could not open video writer for {filepath}")
            return False
        
        self.recording_count += 1
        self.recording_frame_count = 0
        self.is_recording = True
        self.recording_start_time = datetime.now()
        
        # Log recording start
        start_timestamp = self.recording_start_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        log_entry = f"[{start_timestamp}] RECORDING STARTED: {filename}\n"
        print(f"\n[{self.recording_start_time.strftime('%H:%M:%S')}] RECORDING STARTED: {filename}")
        
        with open(self.log_file, 'a') as f:
            f.write(log_entry)
        
        # Send email notification if enabled
        if self.email_notifier:
            self.email_notifier.notify_person_with_cup()
            self.email_notifier.notify_recording_started("Person with Cup", filename)
        
        return True
    
    def stop_recording(self):
        """Stop recording current video segment."""
        if self.current_writer is not None:
            self.current_writer.release()
            self.current_writer = None
        
        if self.is_recording:
            stop_time = datetime.now()
            duration = (stop_time - self.recording_start_time).total_seconds()
            stop_timestamp = stop_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
            
            log_entry = (f"[{stop_timestamp}] RECORDING STOPPED: "
                        f"{self.recording_frame_count} frames, {duration:.1f}s\n")
            
            print(f"[{stop_time.strftime('%H:%M:%S')}] RECORDING STOPPED: "
                  f"{self.recording_frame_count} frames, {duration:.1f}s")
            
            with open(self.log_file, 'a') as f:
                f.write(log_entry)
            
            # Send email notification if enabled
            if self.email_notifier:
                filename = f"person_cup_{self.recording_start_time.strftime('%Y%m%d_%H%M%S')}.mp4"
                self.email_notifier.notify_recording_stopped(
                    "Person with Cup", filename, duration, self.recording_frame_count
                )
        
        self.is_recording = False
        self.recording_frame_count = 0
    
    def monitor_and_record(self, display_preview=True):
        """Main monitoring and recording loop."""
        # Load YOLO model
        self.model = load_yolo_model(self.model_size)
        
        # Connect to camera
        self.cap = connect_camera(self.camera_index)
        
        if self.cap is None:
            print("Failed to connect to any camera. Exiting...")
            sys.exit(1)
        
        # Get camera properties
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        
        if fps <= 0:
            fps = 30.0
        
        print(f"\nCamera Resolution: {width}x{height}")
        print(f"Camera FPS: {fps}")
        print(f"Confidence Threshold: {self.confidence_threshold}")
        print("\n" + "=" * 60)
        print("Monitoring for persons with cups...")
        print("Recording will begin when person with cup is detected.")
        print("Press 'q' to quit.")
        print("=" * 60)
        
        self.is_monitoring = True
        consecutive_failures = 0
        max_failures = 10
        
        # Warm up camera
        print("Warming up camera...")
        for _ in range(3):
            self.cap.grab()
            time.sleep(0.1)
        
        try:
            while self.is_monitoring:
                if not self.cap.grab():
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        print(f"\nError: Failed to grab frame after {max_failures} attempts")
                        break
                    time.sleep(0.05)
                    continue
                
                ret, frame = self.cap.retrieve()
                
                if not ret or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        print(f"\nError: Failed to retrieve frame after {max_failures} attempts")
                        break
                    time.sleep(0.05)
                    continue
                
                consecutive_failures = 0
                self.frame_count += 1
                
                # Run YOLO detection
                results = self.model(frame, conf=self.confidence_threshold, verbose=False)
                
                # Check for person with cup
                person_count, cup_count, person_with_cup_count, person_cup_pairs = \
                    detect_person_with_cup(results)
                
                # Draw detections
                frame = draw_detections(frame, results, person_cup_pairs)
                
                # Get current timestamp
                current_time = datetime.now()
                timestamp_str = current_time.strftime("%Y-%m-%d %H:%M:%S")
                
                # Create a copy of frame for recording (with timestamp)
                frame_for_recording = frame.copy()
                
                # Add timestamp overlay to recorded frame (top-right corner)
                timestamp_size, _ = cv2.getTextSize(timestamp_str, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
                timestamp_x = width - timestamp_size[0] - 10
                timestamp_y = 30
                
                cv2.rectangle(frame_for_recording, 
                             (timestamp_x - 5, timestamp_y - timestamp_size[1] - 5),
                             (timestamp_x + timestamp_size[0] + 5, timestamp_y + 5),
                             (0, 0, 0), -1)
                
                cv2.putText(frame_for_recording, timestamp_str,
                           (timestamp_x, timestamp_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
                # Add elapsed time if recording
                if self.is_recording:
                    elapsed = (current_time - self.recording_start_time).total_seconds()
                    elapsed_str = f"Duration: {elapsed:.1f}s"
                    elapsed_size, _ = cv2.getTextSize(elapsed_str, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                    elapsed_x = width - elapsed_size[0] - 10
                    elapsed_y = timestamp_y + 30
                    
                    cv2.rectangle(frame_for_recording,
                                 (elapsed_x - 5, elapsed_y - elapsed_size[1] - 5),
                                 (elapsed_x + elapsed_size[0] + 5, elapsed_y + 5),
                                 (0, 0, 0), -1)
                    
                    cv2.putText(frame_for_recording, elapsed_str,
                               (elapsed_x, elapsed_y),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                
                # Recording logic
                has_person_with_cup = person_with_cup_count > 0
                
                if has_person_with_cup:
                    self.person_with_cup_frames += 1
                    self.no_person_with_cup_frames = 0
                    
                    # Start recording if not already recording
                    if not self.is_recording:
                        if self.start_recording(width, height, fps):
                            pass
                    
                    # Continue recording
                    if self.is_recording and self.current_writer is not None:
                        self.current_writer.write(frame_for_recording)
                        self.recording_frame_count += 1
                
                else:
                    self.no_person_with_cup_frames += 1
                    self.person_with_cup_frames = 0
                    
                    # Stop recording if no person with cup for enough frames
                    if self.is_recording:
                        if self.no_person_with_cup_frames >= self.min_recording_frames:
                            self.stop_recording()
                        else:
                            # Still recording (within grace period)
                            if self.current_writer is not None:
                                self.current_writer.write(frame_for_recording)
                                self.recording_frame_count += 1
                
                # Add current time on the left side (top)
                cv2.putText(frame, timestamp_str,
                           (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Add detection info
                if person_with_cup_count > 0:
                    detection_text = f"{person_with_cup_count} person(s) with cup detected"
                else:
                    detection_text = f"Persons: {person_count} | Cups: {cup_count} | No person with cup"
                
                cv2.putText(frame, detection_text, (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Add status and recording info
                if self.is_recording:
                    status_color = (0, 255, 0)  # Green
                    status_text = "RECORDING"
                    cv2.putText(frame, status_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)
                    
                    elapsed_seconds = (current_time - self.recording_start_time).total_seconds()
                    elapsed_frames = self.recording_frame_count
                    
                    elapsed_text = f"Time: {elapsed_seconds:.1f}s | Frames: {elapsed_frames}"
                    cv2.putText(frame, elapsed_text, (10, 120),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    status_color = (0, 0, 255)  # Red
                    status_text = "MONITORING"
                    cv2.putText(frame, status_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)
                
                # Display frame
                if display_preview:
                    cv2.imshow('Person with Cup Detection', frame)
                    
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        print("\nMonitoring stopped by user.")
                        self.is_monitoring = False
                        break
        
        except KeyboardInterrupt:
            print("\nMonitoring interrupted by user.")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        self.is_monitoring = False
        self.stop_recording()
        
        if self.cap is not None:
            self.cap.release()
        
        cv2.destroyAllWindows()
        
        # Log session end
        with open(self.log_file, 'a') as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"Recording session ended: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total frames monitored: {self.frame_count}\n")
            f.write(f"Total recordings saved: {self.recording_count}\n")
            f.write(f"{'='*60}\n\n")
        
        print(f"\n" + "=" * 60)
        print(f"Total frames monitored: {self.frame_count}")
        print(f"Total recordings saved: {self.recording_count}")
        print(f"Log file: {self.log_file}")
        print("=" * 60)
        print("Monitoring stopped.")


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Monitor camera and record only when persons with cups are detected'
    )
    parser.add_argument('--camera', type=int, default=0,
                       help='Camera index (default: 0)')
    parser.add_argument('--model', type=str, default='nano',
                       choices=['nano', 'small', 'medium', 'large', 'xlarge'],
                       help='YOLO model size (default: nano)')
    parser.add_argument('--confidence', type=float, default=0.25,
                       help='Confidence threshold 0.0-1.0 (default: 0.25)')
    parser.add_argument('--output', type=str, default='person_cup_recordings',
                       help='Output directory (default: person_cup_recordings)')
    parser.add_argument('--min-frames', type=int, default=30,
                       help='Minimum frames to record before stopping (default: 30)')
    parser.add_argument('--no-preview', action='store_true',
                       help='Disable preview window')
    
    # Email arguments
    parser.add_argument('--email-enabled', type=str, default='false',
                       help='Enable email notifications (true/false)')
    parser.add_argument('--smtp-server', type=str, default='',
                       help='SMTP server address')
    parser.add_argument('--smtp-port', type=int, default=587,
                       help='SMTP server port')
    parser.add_argument('--sender-email', type=str, default='',
                       help='Sender email address')
    parser.add_argument('--sender-password', type=str, default='',
                       help='Sender email password')
    parser.add_argument('--admin-email', type=str, default='',
                       help='Admin email address to receive notifications')
    
    args = parser.parse_args()
    
    # Setup email notifier
    email_notifier = None
    if args.email_enabled.lower() == 'true':
        email_notifier = EmailNotifier(
            smtp_server=args.smtp_server,
            smtp_port=args.smtp_port,
            sender_email=args.sender_email,
            sender_password=args.sender_password,
            admin_email=args.admin_email,
            enable_notifications=True
        )
        if email_notifier.enabled:
            print("Email notifications enabled")
        else:
            print("Warning: Email notifications requested but configuration incomplete")
            email_notifier = None
    
    recorder = PersonCupRecorder(
        camera_index=args.camera,
        model_size=args.model,
        confidence_threshold=args.confidence,
        output_dir=args.output,
        min_recording_frames=args.min_frames,
        email_notifier=email_notifier
    )
    
    recorder.monitor_and_record(display_preview=not args.no_preview)


if __name__ == "__main__":
    main()

