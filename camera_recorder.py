#!/usr/bin/env python3
"""
Stage 2: Camera Recording System
Captures video from camera and saves segments every minute.
"""

import cv2
import os
import sys
import time
from datetime import datetime


class CameraRecorder:
    """Records camera video and saves segments at regular intervals."""
    
    def __init__(self, camera_index=0, segment_duration=60, output_dir="recordings"):
        """
        Initialize the camera recorder.
        
        Args:
            camera_index (int): Index of the camera device
            segment_duration (int): Duration of each video segment in seconds (default: 60)
            output_dir (str): Directory to save video segments
        """
        self.camera_index = camera_index
        self.segment_duration = segment_duration
        self.output_dir = output_dir
        self.cap = None
        self.is_recording = False
        self.current_writer = None
        self.frame_count = 0
        self.segment_count = 0
        
        # Create output directory if it doesn't exist
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"Output directory: {os.path.abspath(self.output_dir)}")
    
    def connect_camera(self):
        """Connect to the camera device."""
        print(f"Attempting to connect to camera {self.camera_index}...")
        
        # Try different backends and configurations
        backends_to_try = [
            (cv2.CAP_V4L2, "V4L2"),
            (cv2.CAP_ANY, "ANY"),
        ]
        
        for backend, backend_name in backends_to_try:
            print(f"Trying {backend_name} backend...")
            try:
                self.cap = cv2.VideoCapture(self.camera_index, backend)
                
                if self.cap.isOpened():
                    # Try to configure camera - but don't fail if these don't work
                    try:
                        # Set buffer size to 1 to reduce latency
                        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    except:
                        pass
                    
                    try:
                        # For V4L2, try to set format to MJPG (Motion-JPEG) which is often more reliable
                        if backend == cv2.CAP_V4L2:
                            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                    except:
                        pass
                    
                    try:
                        # Set resolution
                        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    except:
                        pass
                    
                    try:
                        # Set FPS
                        self.cap.set(cv2.CAP_PROP_FPS, 30)
                    except:
                        pass
                    
                    # Give camera a moment to initialize
                    time.sleep(0.3)
                    
                    # Use grab() instead of read() for faster verification
                    if self.cap.grab():
                        print(f"Successfully connected to camera {self.camera_index} using {backend_name} backend")
                        return True
                    else:
                        self.cap.release()
            except Exception as e:
                print(f"Error with {backend_name} backend: {e}")
                continue
        
        # If all backends failed, try alternative camera indices
        print(f"Error: Could not open camera {self.camera_index}")
        print("Trying alternative camera indices...")
        
        for idx in [1, 2]:
            for backend, backend_name in backends_to_try:
                try:
                    self.cap = cv2.VideoCapture(idx, backend)
                    if self.cap.isOpened():
                        try:
                            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                            if backend == cv2.CAP_V4L2:
                                self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                            self.cap.set(cv2.CAP_PROP_FPS, 30)
                        except:
                            pass
                        
                        time.sleep(0.3)
                        if self.cap.grab():
                            print(f"Successfully connected to camera {idx} using {backend_name} backend")
                            self.camera_index = idx
                            return True
                        else:
                            self.cap.release()
                except:
                    continue
        
        return False
    
    def get_camera_properties(self):
        """Get and return camera properties."""
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        
        # If FPS is 0 or invalid, set a default
        if fps <= 0:
            fps = 30.0
            print(f"Warning: Invalid FPS detected. Using default: {fps}")
        
        print(f"Camera Resolution: {width}x{height}")
        print(f"Camera FPS: {fps}")
        return width, height, fps
    
    def create_new_segment(self, width, height, fps):
        """Create a new video file for the current segment."""
        # Close previous segment if exists
        if self.current_writer is not None:
            self.current_writer.release()
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"segment_{timestamp}.mp4"
        filepath = os.path.join(self.output_dir, filename)
        
        # Define codec and create VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.current_writer = cv2.VideoWriter(
            filepath, fourcc, fps, (width, height)
        )
        
        if not self.current_writer.isOpened():
            print(f"Error: Could not open video writer for {filepath}")
            return False
        
        self.segment_count += 1
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Started recording segment {self.segment_count}: {filename}")
        return True
    
    def record(self, display_preview=True):
        """
        Start recording video segments.
        
        Args:
            display_preview (bool): Whether to display camera preview window
        """
        if not self.connect_camera():
            print("Failed to connect to camera. Exiting...")
            sys.exit(1)
        
        width, height, fps = self.get_camera_properties()
        
        # Create first segment
        if not self.create_new_segment(width, height, fps):
            print("Failed to create video writer. Exiting...")
            sys.exit(1)
        
        self.is_recording = True
        segment_start_time = time.time()
        total_frames = 0
        consecutive_failures = 0
        max_failures = 10
        
        print("\n" + "=" * 50)
        print("Recording started. Press 'q' to stop.")
        print(f"Segments will be saved every {self.segment_duration} seconds.")
        print("=" * 50)
        
        # Warm up: try to read a few frames to get camera ready
        print("Warming up camera...")
        for _ in range(3):
            self.cap.grab()  # Just grab, don't decode
            time.sleep(0.1)
        
        try:
            while self.is_recording:
                # Use grab() + retrieve() for better control
                if not self.cap.grab():
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        print(f"\nError: Failed to grab frame from camera after {max_failures} attempts")
                        print("This might indicate a camera hardware issue or permission problem.")
                        break
                    time.sleep(0.05)
                    continue
                
                # Retrieve the grabbed frame
                ret, frame = self.cap.retrieve()
                
                if not ret or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        print(f"\nError: Failed to retrieve frame from camera after {max_failures} attempts")
                        break
                    time.sleep(0.05)
                    continue
                
                # Reset failure counter on successful read
                consecutive_failures = 0
                
                # Write frame to current segment
                self.current_writer.write(frame)
                self.frame_count += 1
                total_frames += 1
                
                # Check if it's time to create a new segment
                elapsed_time = time.time() - segment_start_time
                if elapsed_time >= self.segment_duration:
                    # Finalize current segment
                    self.current_writer.release()
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] Saved segment {self.segment_count} "
                          f"({self.frame_count} frames, {elapsed_time:.1f}s)")
                    
                    # Reset for new segment
                    segment_start_time = time.time()
                    self.frame_count = 0
                    
                    # Create new segment
                    if not self.create_new_segment(width, height, fps):
                        print("Failed to create new segment. Stopping recording...")
                        break
                
                # Display preview if requested
                if display_preview:
                    # Add info overlay
                    elapsed = time.time() - segment_start_time
                    remaining = max(0, self.segment_duration - elapsed)
                    info_text = f"Segment {self.segment_count} | Time: {elapsed:.1f}s | Next: {remaining:.1f}s"
                    cv2.putText(frame, info_text, (10, 30),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, f"Total Frames: {total_frames}", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    cv2.imshow('Camera Recording', frame)
                    
                    # Check for 'q' key to quit
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        print("\nRecording stopped by user.")
                        self.is_recording = False
                        break
                
        except KeyboardInterrupt:
            print("\nRecording interrupted by user.")
            self.is_recording = False
        finally:
            self.stop_recording()
            print(f"\nTotal frames recorded: {total_frames}")
            print(f"Total segments saved: {self.segment_count}")
    
    def stop_recording(self):
        """Stop recording and clean up resources."""
        self.is_recording = False
        
        if self.current_writer is not None:
            self.current_writer.release()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Finalized last segment")
        
        if self.cap is not None:
            self.cap.release()
        
        cv2.destroyAllWindows()
        print("Camera connection closed.")


def main():
    """Main function to run the camera recorder."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Record camera video and save segments at regular intervals'
    )
    parser.add_argument('--camera', type=int, default=0,
                       help='Camera index (default: 0)')
    parser.add_argument('--duration', type=int, default=60,
                       help='Segment duration in seconds (default: 60)')
    parser.add_argument('--output', type=str, default='recordings',
                       help='Output directory for video segments (default: recordings)')
    parser.add_argument('--no-preview', action='store_true',
                       help='Disable preview window (useful for headless operation)')
    
    args = parser.parse_args()
    
    recorder = CameraRecorder(
        camera_index=args.camera,
        segment_duration=args.duration,
        output_dir=args.output
    )
    
    recorder.record(display_preview=not args.no_preview)


if __name__ == "__main__":
    main()

