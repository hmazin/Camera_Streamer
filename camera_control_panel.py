#!/usr/bin/env python3
"""
Camera Control Panel - GUI Settings and Control Interface
Provides a graphical interface to configure and run all camera features.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import subprocess
import sys
import os
import cv2
import numpy as np
from PIL import Image, ImageTk
from email_notifier import load_email_config, save_email_config

# Import camera functions
from camera_stream import connect_camera, get_camera_properties
from person_detector import load_yolo_model, draw_detections
from ultralytics import YOLO

# Import recording classes and functions
from person_recorder import PersonRecorder, detect_persons_in_frame, draw_detections as draw_person_detections
from person_cup_detector import PersonCupRecorder, detect_person_with_cup, draw_detections as draw_cup_detections
from email_notifier import EmailNotifier


class CameraControlPanel:
    """Main GUI application for camera control."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Camera Control Panel")
        self.root.geometry("1500x850")
        
        # Camera and thread management
        self.camera_process = None
        self.camera_thread = None
        self.camera_cap = None
        self.camera_model = None
        self.is_running = False
        self.stop_camera_flag = False
        
        # Recording objects
        self.person_recorder = None
        self.person_cup_recorder = None
        
        # Video display
        self.video_label = None
        self.current_frame = None
        
        # Create GUI
        self.create_widgets()
        
        # Set default values
        self.set_defaults()
    
    def create_widgets(self):
        """Create all GUI widgets."""
        # Main container with two columns
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel for controls
        left_panel = ttk.Frame(main_container, width=600)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        # Right panel for video preview
        right_panel = ttk.LabelFrame(main_container, text="Camera Preview", padding="5")
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Video display label
        self.video_label = tk.Label(right_panel, text="Camera preview will appear here", 
                                    bg="black", fg="white", font=("Arial", 12))
        self.video_label.pack(fill=tk.BOTH, expand=True)
        
        # Set minimum size for video panel
        right_panel.update_idletasks()
        self.video_label.config(width=640, height=480)
        
        # Main frame with padding for controls
        main_frame = ttk.Frame(left_panel, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Camera Control Panel", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Mode Selection
        mode_frame = ttk.LabelFrame(main_frame, text="Select Mode", padding="10")
        mode_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.mode_var = tk.StringVar(value="stream")
        modes = [
            ("Basic Streaming (View Only)", "stream"),
            ("Person Detection (View Only)", "detect"),
            ("Person Recording", "record_person"),
            ("Person with Cup Recording", "record_cup")
        ]
        
        for i, (text, value) in enumerate(modes):
            ttk.Radiobutton(mode_frame, text=text, variable=self.mode_var,
                           value=value).grid(row=i, column=0, sticky=tk.W, pady=2)
        
        # Camera Settings
        camera_frame = ttk.LabelFrame(main_frame, text="Camera Settings", padding="10")
        camera_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(camera_frame, text="Camera Index:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.camera_var = tk.StringVar(value="0")
        camera_spin = ttk.Spinbox(camera_frame, from_=0, to=10, width=10,
                                  textvariable=self.camera_var)
        camera_spin.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        # YOLO Settings (for detection modes)
        yolo_frame = ttk.LabelFrame(main_frame, text="YOLO Detection Settings", padding="10")
        yolo_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(yolo_frame, text="Model Size:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.model_var = tk.StringVar(value="nano")
        model_combo = ttk.Combobox(yolo_frame, textvariable=self.model_var,
                                  values=["nano", "small", "medium", "large", "xlarge"],
                                  state="readonly", width=15)
        model_combo.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(yolo_frame, text="Confidence Threshold:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.confidence_var = tk.StringVar(value="0.25")
        confidence_spin = ttk.Spinbox(yolo_frame, from_=0.1, to=1.0, increment=0.05,
                                     width=10, textvariable=self.confidence_var)
        confidence_spin.grid(row=1, column=1, sticky=tk.W, padx=5)
        
        # Recording Settings
        record_frame = ttk.LabelFrame(main_frame, text="Recording Settings", padding="10")
        record_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(record_frame, text="Output Directory:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.output_var = tk.StringVar(value="recordings")
        output_entry = ttk.Entry(record_frame, textvariable=self.output_var, width=50)
        output_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        ttk.Button(record_frame, text="Browse", 
                  command=self.browse_output_dir).grid(row=0, column=2, padx=5)
        
        ttk.Label(record_frame, text="Segment Duration (seconds):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.duration_var = tk.StringVar(value="60")
        duration_spin = ttk.Spinbox(record_frame, from_=10, to=3600, increment=10,
                                    width=10, textvariable=self.duration_var)
        duration_spin.grid(row=1, column=1, sticky=tk.W, padx=5)
        ttk.Label(record_frame, text="(for Person Recording mode)").grid(row=1, column=2, sticky=tk.W)
        
        ttk.Label(record_frame, text="Min Frames (grace period):").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.min_frames_var = tk.StringVar(value="30")
        min_frames_spin = ttk.Spinbox(record_frame, from_=10, to=300, increment=10,
                                     width=10, textvariable=self.min_frames_var)
        min_frames_spin.grid(row=2, column=1, sticky=tk.W, padx=5)
        ttk.Label(record_frame, text="(for person detection modes)").grid(row=2, column=2, sticky=tk.W)
        
        # Email Notification Settings
        email_frame = ttk.LabelFrame(main_frame, text="Email Notifications", padding="10")
        email_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.email_enable_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(email_frame, text="Enable Email Notifications",
                       variable=self.email_enable_var,
                       command=self.toggle_email_fields).grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=2)
        
        ttk.Label(email_frame, text="SMTP Server:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.smtp_server_var = tk.StringVar(value="smtp.gmail.com")
        ttk.Entry(email_frame, textvariable=self.smtp_server_var, width=30).grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5)
        
        ttk.Label(email_frame, text="SMTP Port:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.smtp_port_var = tk.StringVar(value="587")
        ttk.Entry(email_frame, textvariable=self.smtp_port_var, width=10).grid(row=2, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(email_frame, text="Sender Email:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.sender_email_var = tk.StringVar(value="")
        ttk.Entry(email_frame, textvariable=self.sender_email_var, width=30).grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5)
        
        ttk.Label(email_frame, text="Sender Password:").grid(row=4, column=0, sticky=tk.W, pady=2)
        self.sender_password_var = tk.StringVar(value="")
        password_entry = ttk.Entry(email_frame, textvariable=self.sender_password_var, 
                                   width=30, show="*")
        password_entry.grid(row=4, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5)
        
        ttk.Label(email_frame, text="Admin Email:").grid(row=5, column=0, sticky=tk.W, pady=2)
        self.admin_email_var = tk.StringVar(value="")
        ttk.Entry(email_frame, textvariable=self.admin_email_var, width=30).grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5)
        
        ttk.Button(email_frame, text="Save Email Config", 
                  command=self.save_email_settings).grid(row=6, column=0, columnspan=3, pady=5)
        
        email_frame.columnconfigure(1, weight=1)
        
        # Display Options
        display_frame = ttk.LabelFrame(main_frame, text="Display Options", padding="10")
        display_frame.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.no_preview_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(display_frame, text="Hide Preview Window",
                       variable=self.no_preview_var).grid(row=0, column=0, sticky=tk.W)
        
        # Control Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=7, column=0, columnspan=2, pady=20)
        
        self.start_button = ttk.Button(button_frame, text="Start Camera", 
                                       command=self.start_camera, width=20)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Stop Camera",
                                      command=self.stop_camera, width=20, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Status
        status_frame = ttk.LabelFrame(main_frame, text="Status", padding="10")
        status_frame.grid(row=8, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(status_frame, textvariable=self.status_var,
                               font=("Arial", 10))
        status_label.pack()
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        record_frame.columnconfigure(1, weight=1)
        
        # Load email settings
        self.load_email_settings()
        self.toggle_email_fields()
    
    def set_defaults(self):
        """Set default output directories based on mode."""
        mode = self.mode_var.get()
        defaults = {
            "stream": "recordings",
            "detect": "recordings",
            "record_person": "person_recordings",
            "record_cup": "person_cup_recordings"
        }
        if mode in defaults:
            self.output_var.set(defaults[mode])
    
    def browse_output_dir(self):
        """Browse for output directory."""
        directory = filedialog.askdirectory(initialdir=os.getcwd())
        if directory:
            self.output_var.set(directory)
    
    def update_video_frame(self, frame):
        """Update the video display with a new frame."""
        if frame is None:
            return
        
        # Get display area size
        self.video_label.update_idletasks()
        display_width = max(self.video_label.winfo_width(), 640)
        display_height = max(self.video_label.winfo_height(), 480)
        
        # Calculate aspect ratio
        frame_height, frame_width = frame.shape[:2]
        frame_aspect = frame_width / frame_height
        display_aspect = display_width / display_height
        
        # Resize maintaining aspect ratio
        if display_aspect > frame_aspect:
            # Display is wider - fit to height
            new_height = display_height
            new_width = int(new_height * frame_aspect)
        else:
            # Display is taller - fit to width
            new_width = display_width
            new_height = int(new_width / frame_aspect)
        
        frame_resized = cv2.resize(frame, (new_width, new_height))
        
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
        
        # Convert to PIL Image
        img = Image.fromarray(frame_rgb)
        img_tk = ImageTk.PhotoImage(image=img)
        
        # Update label
        self.video_label.configure(image=img_tk, text="")
        self.video_label.image = img_tk  # Keep a reference
    
    def run_camera_stream(self):
        """Run basic camera streaming."""
        frame_count = 0
        consecutive_failures = 0
        max_failures = 10
        
        # Warm up camera
        for _ in range(3):
            if self.camera_cap:
                self.camera_cap.grab()
            if self.stop_camera_flag:
                return
        
        while not self.stop_camera_flag:
            if not self.camera_cap:
                break
            
            if not self.camera_cap.grab():
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    self.root.after(0, lambda: self.status_var.set("Error: Failed to grab frame"))
                    break
                continue
            
            ret, frame = self.camera_cap.retrieve()
            if not ret or frame is None:
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    break
                continue
            
            consecutive_failures = 0
            frame_count += 1
            
            # Add frame counter
            cv2.putText(frame, f"Frame: {frame_count}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Update GUI
            self.root.after(0, lambda f=frame: self.update_video_frame(f))
            
            # Small delay to prevent overwhelming the GUI
            import time
            time.sleep(0.03)  # ~30 FPS
    
    def run_person_detection(self):
        """Run person detection."""
        frame_count = 0
        consecutive_failures = 0
        max_failures = 10
        total_persons_detected = 0
        
        # Warm up camera
        for _ in range(3):
            if self.camera_cap:
                self.camera_cap.grab()
            if self.stop_camera_flag:
                return
        
        while not self.stop_camera_flag:
            if not self.camera_cap or not self.camera_model:
                break
            
            if not self.camera_cap.grab():
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    break
                continue
            
            ret, frame = self.camera_cap.retrieve()
            if not ret or frame is None:
                consecutive_failures += 1
                if consecutive_failures >= max_failures:
                    break
                continue
            
            consecutive_failures = 0
            frame_count += 1
            
            # Run YOLO detection
            confidence = float(self.confidence_var.get())
            results = self.camera_model(frame, conf=confidence, verbose=False)
            
            # Count persons
            person_count = 0
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    if int(box.cls) == 0:  # Person class ID
                        person_count += 1
                        total_persons_detected += 1
            
            # Draw detections
            frame = draw_detections(frame, results, person_count)
            
            # Add info overlay
            info_text = f"Frame: {frame_count} | Persons: {person_count}"
            cv2.putText(frame, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            total_text = f"Total Detections: {total_persons_detected}"
            cv2.putText(frame, total_text, (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Update GUI
            self.root.after(0, lambda f=frame: self.update_video_frame(f))
            
            import time
            time.sleep(0.03)
    
    def run_camera_thread(self):
        """Run camera in a separate thread."""
        mode = self.mode_var.get()
        
        try:
            # For recording modes, they handle their own camera connection
            if mode in ["record_person", "record_cup"]:
                if mode == "record_person":
                    self.run_person_recording()
                elif mode == "record_cup":
                    self.run_person_cup_recording()
                return
            
            # For view-only modes, connect camera here
            camera_idx = int(self.camera_var.get())
            self.camera_cap = connect_camera(camera_idx)
            
            if self.camera_cap is None:
                self.root.after(0, lambda: self.status_var.set("Error: Failed to connect to camera"))
                self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
                self.is_running = False
                return
            
            # Load model for detection modes
            if mode in ["detect"]:
                model_size = self.model_var.get()
                self.camera_model = load_yolo_model(model_size)
            
            # Run appropriate mode
            if mode == "stream":
                self.run_camera_stream()
            elif mode == "detect":
                self.run_person_detection()
            
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Error: {str(e)}"))
        finally:
            # Cleanup (only for view-only modes, recording modes handle their own cleanup)
            mode = self.mode_var.get()
            if mode not in ["record_person", "record_cup"]:
                if self.camera_cap:
                    self.camera_cap.release()
                    self.camera_cap = None
                self.camera_model = None
            self.is_running = False
            self.stop_camera_flag = False
            self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.status_var.set("Stopped"))
            self.root.after(0, lambda: self.video_label.configure(image="", text="Camera preview will appear here"))
    
    def run_person_recording(self):
        """Run person recording with GUI preview."""
        from datetime import datetime
        import time
        
        # Setup email notifier
        email_notifier = None
        if self.email_enable_var.get():
            email_notifier = EmailNotifier(
                smtp_server=self.smtp_server_var.get(),
                smtp_port=int(self.smtp_port_var.get()),
                sender_email=self.sender_email_var.get(),
                sender_password=self.sender_password_var.get(),
                admin_email=self.admin_email_var.get(),
                enable_notifications=True
            )
            if not email_notifier.enabled:
                email_notifier = None
        
        # Create recorder (doesn't connect to camera yet)
        self.person_recorder = PersonRecorder(
            camera_index=int(self.camera_var.get()),
            model_size=self.model_var.get(),
            confidence_threshold=float(self.confidence_var.get()),
            output_dir=self.output_var.get(),
            min_recording_frames=int(self.min_frames_var.get()),
            email_notifier=email_notifier
        )
        
        # Load model (only once)
        if self.person_recorder.model is None:
            self.person_recorder.model = load_yolo_model(self.model_var.get())
        
        # Connect camera (only if not already connected)
        if self.person_recorder.cap is None:
            self.person_recorder.cap = connect_camera(int(self.camera_var.get()))
        
        if self.person_recorder.cap is None:
            self.root.after(0, lambda: self.status_var.set("Error: Failed to connect to camera"))
            return
        
        # Get camera properties
        width = int(self.person_recorder.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.person_recorder.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.person_recorder.cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30.0
        
        self.person_recorder.is_monitoring = True
        consecutive_failures = 0
        max_failures = 10
        
        # Warm up camera
        for _ in range(3):
            if self.person_recorder.cap:
                self.person_recorder.cap.grab()
            if self.stop_camera_flag:
                return
            time.sleep(0.1)
        
        try:
            while self.person_recorder.is_monitoring and not self.stop_camera_flag:
                if not self.person_recorder.cap.grab():
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    time.sleep(0.05)
                    continue
                
                ret, frame = self.person_recorder.cap.retrieve()
                if not ret or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    time.sleep(0.05)
                    continue
                
                consecutive_failures = 0
                self.person_recorder.frame_count += 1
                
                # Run YOLO detection
                results = self.person_recorder.model(frame, conf=self.person_recorder.confidence_threshold, verbose=False)
                
                # Check for persons
                person_count, has_person = detect_persons_in_frame(results)
                
                # Draw detections
                frame = draw_person_detections(frame, results)
                
                # Get timestamp
                current_time = datetime.now()
                timestamp_str = current_time.strftime("%Y-%m-%d %H:%M:%S")
                
                # Recording logic
                if has_person:
                    self.person_recorder.person_detected_frames += 1
                    self.person_recorder.no_person_frames = 0
                    
                    if not self.person_recorder.is_recording:
                        if self.person_recorder.start_recording(width, height, fps):
                            pass
                    
                    if self.person_recorder.is_recording and self.person_recorder.current_writer is not None:
                        frame_for_recording = frame.copy()
                        # Add timestamp to recording frame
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
                        if self.person_recorder.is_recording:
                            elapsed = (current_time - self.person_recorder.recording_start_time).total_seconds()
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
                        self.person_recorder.current_writer.write(frame_for_recording)
                        self.person_recorder.recording_frame_count += 1
                else:
                    self.person_recorder.no_person_frames += 1
                    self.person_recorder.person_detected_frames = 0
                    
                    if self.person_recorder.is_recording:
                        if self.person_recorder.no_person_frames >= self.person_recorder.min_recording_frames:
                            self.person_recorder.stop_recording()
                        else:
                            if self.person_recorder.current_writer is not None:
                                frame_for_recording = frame.copy()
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
                                self.person_recorder.current_writer.write(frame_for_recording)
                                self.person_recorder.recording_frame_count += 1
                
                # Add overlays to display frame
                cv2.putText(frame, timestamp_str, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if person_count == 0:
                    person_text = "No person detected"
                elif person_count == 1:
                    person_text = "1 person detected"
                else:
                    person_text = f"{person_count} persons detected"
                
                cv2.putText(frame, person_text, (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if self.person_recorder.is_recording:
                    status_text = "RECORDING"
                    cv2.putText(frame, status_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    elapsed_seconds = (current_time - self.person_recorder.recording_start_time).total_seconds()
                    elapsed_text = f"Time: {elapsed_seconds:.1f}s | Frames: {self.person_recorder.recording_frame_count}"
                    cv2.putText(frame, elapsed_text, (10, 120),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    status_text = "MONITORING"
                    cv2.putText(frame, status_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                
                # Update GUI
                self.root.after(0, lambda f=frame: self.update_video_frame(f))
                
                time.sleep(0.03)
                
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Error: {str(e)}"))
        finally:
            if self.person_recorder:
                self.person_recorder.cleanup()
                self.person_recorder = None
    
    def run_person_cup_recording(self):
        """Run person with cup recording with GUI preview."""
        from datetime import datetime
        import time
        
        # Setup email notifier
        email_notifier = None
        if self.email_enable_var.get():
            email_notifier = EmailNotifier(
                smtp_server=self.smtp_server_var.get(),
                smtp_port=int(self.smtp_port_var.get()),
                sender_email=self.sender_email_var.get(),
                sender_password=self.sender_password_var.get(),
                admin_email=self.admin_email_var.get(),
                enable_notifications=True
            )
            if not email_notifier.enabled:
                email_notifier = None
        
        # Create recorder (doesn't connect to camera yet)
        self.person_cup_recorder = PersonCupRecorder(
            camera_index=int(self.camera_var.get()),
            model_size=self.model_var.get(),
            confidence_threshold=float(self.confidence_var.get()),
            output_dir=self.output_var.get(),
            min_recording_frames=int(self.min_frames_var.get()),
            email_notifier=email_notifier
        )
        
        # Load model (only once)
        if self.person_cup_recorder.model is None:
            self.person_cup_recorder.model = load_yolo_model(self.model_var.get())
        
        # Connect camera (only if not already connected)
        if self.person_cup_recorder.cap is None:
            self.person_cup_recorder.cap = connect_camera(int(self.camera_var.get()))
        
        if self.person_cup_recorder.cap is None:
            self.root.after(0, lambda: self.status_var.set("Error: Failed to connect to camera"))
            return
        
        # Get camera properties
        width = int(self.person_cup_recorder.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.person_cup_recorder.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.person_cup_recorder.cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30.0
        
        self.person_cup_recorder.is_monitoring = True
        consecutive_failures = 0
        max_failures = 10
        
        # Warm up camera
        for _ in range(3):
            if self.person_cup_recorder.cap:
                self.person_cup_recorder.cap.grab()
            if self.stop_camera_flag:
                return
            time.sleep(0.1)
        
        try:
            while self.person_cup_recorder.is_monitoring and not self.stop_camera_flag:
                if not self.person_cup_recorder.cap.grab():
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    time.sleep(0.05)
                    continue
                
                ret, frame = self.person_cup_recorder.cap.retrieve()
                if not ret or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= max_failures:
                        break
                    time.sleep(0.05)
                    continue
                
                consecutive_failures = 0
                self.person_cup_recorder.frame_count += 1
                
                # Run YOLO detection
                results = self.person_cup_recorder.model(frame, conf=self.person_cup_recorder.confidence_threshold, verbose=False)
                
                # Check for person with cup
                person_count, cup_count, person_with_cup_count, person_cup_pairs = \
                    detect_person_with_cup(results)
                
                # Draw detections
                frame = draw_cup_detections(frame, results, person_cup_pairs)
                
                # Get timestamp
                current_time = datetime.now()
                timestamp_str = current_time.strftime("%Y-%m-%d %H:%M:%S")
                
                # Recording logic
                has_person_with_cup = person_with_cup_count > 0
                
                if has_person_with_cup:
                    self.person_cup_recorder.person_with_cup_frames += 1
                    self.person_cup_recorder.no_person_with_cup_frames = 0
                    
                    if not self.person_cup_recorder.is_recording:
                        if self.person_cup_recorder.start_recording(width, height, fps):
                            pass
                    
                    if self.person_cup_recorder.is_recording and self.person_cup_recorder.current_writer is not None:
                        frame_for_recording = frame.copy()
                        # Add timestamp to recording frame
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
                        if self.person_cup_recorder.is_recording:
                            elapsed = (current_time - self.person_cup_recorder.recording_start_time).total_seconds()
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
                        self.person_cup_recorder.current_writer.write(frame_for_recording)
                        self.person_cup_recorder.recording_frame_count += 1
                else:
                    self.person_cup_recorder.no_person_with_cup_frames += 1
                    self.person_cup_recorder.person_with_cup_frames = 0
                    
                    if self.person_cup_recorder.is_recording:
                        if self.person_cup_recorder.no_person_with_cup_frames >= self.person_cup_recorder.min_recording_frames:
                            self.person_cup_recorder.stop_recording()
                        else:
                            if self.person_cup_recorder.current_writer is not None:
                                frame_for_recording = frame.copy()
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
                                self.person_cup_recorder.current_writer.write(frame_for_recording)
                                self.person_cup_recorder.recording_frame_count += 1
                
                # Add overlays to display frame
                cv2.putText(frame, timestamp_str, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if person_with_cup_count > 0:
                    detection_text = f"{person_with_cup_count} person(s) with cup detected"
                else:
                    detection_text = f"Persons: {person_count} | Cups: {cup_count} | No person with cup"
                
                cv2.putText(frame, detection_text, (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if self.person_cup_recorder.is_recording:
                    status_text = "RECORDING"
                    cv2.putText(frame, status_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    elapsed_seconds = (current_time - self.person_cup_recorder.recording_start_time).total_seconds()
                    elapsed_text = f"Time: {elapsed_seconds:.1f}s | Frames: {self.person_cup_recorder.recording_frame_count}"
                    cv2.putText(frame, elapsed_text, (10, 120),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    status_text = "MONITORING"
                    cv2.putText(frame, status_text, (10, 90),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                
                # Update GUI
                self.root.after(0, lambda f=frame: self.update_video_frame(f))
                
                time.sleep(0.03)
                
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Error: {str(e)}"))
        finally:
            if self.person_cup_recorder:
                self.person_cup_recorder.cleanup()
                self.person_cup_recorder = None
    
    def build_command(self):
        """Build the command to run based on current settings."""
        mode = self.mode_var.get()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        commands = {
            "record_person": ["python", os.path.join(base_dir, "person_recorder.py")],
            "record_cup": ["python", os.path.join(base_dir, "person_cup_detector.py")]
        }
        
        if mode not in commands:
            return None
        
        cmd = commands[mode]
        
        # Add common arguments
        cmd.extend(["--camera", self.camera_var.get()])
        cmd.extend(["--model", self.model_var.get()])
        cmd.extend(["--confidence", self.confidence_var.get()])
        cmd.extend(["--output", self.output_var.get()])
        cmd.extend(["--min-frames", self.min_frames_var.get()])
        
        # Add email settings if enabled
        if self.email_enable_var.get():
            cmd.extend(["--email-enabled", "true"])
            cmd.extend(["--smtp-server", self.smtp_server_var.get()])
            cmd.extend(["--smtp-port", self.smtp_port_var.get()])
            cmd.extend(["--sender-email", self.sender_email_var.get()])
            cmd.extend(["--sender-password", self.sender_password_var.get()])
            cmd.extend(["--admin-email", self.admin_email_var.get()])
        
        # Add no-preview option for recording modes
        if self.no_preview_var.get():
            cmd.append("--no-preview")
        
        return cmd
    
    def start_camera(self):
        """Start the camera with selected settings."""
        if self.is_running:
            messagebox.showwarning("Already Running", "Camera is already running!")
            return
        
        mode = self.mode_var.get()
        
        try:
            # Validate settings
            camera_idx = int(self.camera_var.get())
            
            if mode in ["detect", "record_person", "record_cup"]:
                confidence = float(self.confidence_var.get())
                if not 0.1 <= confidence <= 1.0:
                    messagebox.showerror("Error", "Confidence must be between 0.1 and 1.0!")
                    return
            
            # Create output directory if it doesn't exist
            output_dir = self.output_var.get()
            if output_dir and mode in ["record_person", "record_cup"]:
                os.makedirs(output_dir, exist_ok=True)
            
            # Start camera
            self.status_var.set(f"Starting {mode}...")
            self.is_running = True
            self.stop_camera_flag = False
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            
            # Run all modes in thread with integrated preview
            self.camera_thread = threading.Thread(target=self.run_camera_thread, daemon=True)
            self.camera_thread.start()
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid setting value: {e}")
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def stop_camera(self):
        """Stop the running camera."""
        if not self.is_running:
            return
        
        self.stop_camera_flag = True
        self.is_running = False
        
        # Stop subprocess if running (for backward compatibility)
        if self.camera_process and self.camera_process.poll() is None:
            try:
                self.camera_process.terminate()
                try:
                    self.camera_process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.camera_process.kill()
                    self.camera_process.wait()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to stop camera: {e}")
        
        # Stop recorders
        if self.person_recorder:
            self.person_recorder.is_monitoring = False
            if self.person_recorder.cap:
                self.person_recorder.cap.release()
            self.person_recorder.stop_recording()
            self.person_recorder = None
        
        if self.person_cup_recorder:
            self.person_cup_recorder.is_monitoring = False
            if self.person_cup_recorder.cap:
                self.person_cup_recorder.cap.release()
            self.person_cup_recorder.stop_recording()
            self.person_cup_recorder = None
        
        # Release camera
        if self.camera_cap:
            self.camera_cap.release()
            self.camera_cap = None
        
        self.camera_model = None
        self.status_var.set("Stopped")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.video_label.configure(image="", text="Camera preview will appear here")
    
    def on_mode_change(self, *args):
        """Handle mode change."""
        self.set_defaults()
    
    def load_email_settings(self):
        """Load email settings from config file."""
        config = load_email_config()
        self.email_enable_var.set(config.get('enable_notifications', False))
        self.smtp_server_var.set(config.get('smtp_server', 'smtp.gmail.com'))
        self.smtp_port_var.set(str(config.get('smtp_port', 587)))
        self.sender_email_var.set(config.get('sender_email', ''))
        self.sender_password_var.set(config.get('sender_password', ''))
        self.admin_email_var.set(config.get('admin_email', ''))
    
    def save_email_settings(self):
        """Save email settings to config file."""
        try:
            config = {
                'smtp_server': self.smtp_server_var.get(),
                'smtp_port': int(self.smtp_port_var.get()),
                'sender_email': self.sender_email_var.get(),
                'sender_password': self.sender_password_var.get(),
                'admin_email': self.admin_email_var.get(),
                'enable_notifications': self.email_enable_var.get()
            }
            
            if save_email_config(config):
                messagebox.showinfo("Success", "Email settings saved successfully!")
            else:
                messagebox.showerror("Error", "Failed to save email settings.")
        except ValueError:
            messagebox.showerror("Error", "Invalid SMTP port number!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
    
    def toggle_email_fields(self):
        """Enable/disable email fields based on checkbox."""
        state = 'normal' if self.email_enable_var.get() else 'disabled'
        for widget in [self.smtp_server_var, self.smtp_port_var, 
                       self.sender_email_var, self.sender_password_var, 
                       self.admin_email_var]:
            # Find the entry widget and change its state
            pass  # State is controlled by the variables, entries will follow


def main():
    """Main function."""
    root = tk.Tk()
    app = CameraControlPanel(root)
    
    # Update defaults when mode changes
    app.mode_var.trace('w', app.on_mode_change)
    
    root.mainloop()


if __name__ == "__main__":
    main()
