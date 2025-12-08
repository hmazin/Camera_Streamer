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


class CameraControlPanel:
    """Main GUI application for camera control."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Camera Control Panel")
        self.root.geometry("600x700")
        
        # Process handle for running camera scripts
        self.camera_process = None
        self.is_running = False
        
        # Create GUI
        self.create_widgets()
        
        # Set default values
        self.set_defaults()
    
    def create_widgets(self):
        """Create all GUI widgets."""
        # Main frame with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="Camera Control Panel", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Mode Selection
        mode_frame = ttk.LabelFrame(main_frame, text="Select Mode", padding="10")
        mode_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.mode_var = tk.StringVar(value="stream")
        modes = [
            ("Basic Streaming", "stream"),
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
        output_entry = ttk.Entry(record_frame, textvariable=self.output_var, width=40)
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
        
        # Display Options
        display_frame = ttk.LabelFrame(main_frame, text="Display Options", padding="10")
        display_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.no_preview_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(display_frame, text="Hide Preview Window",
                       variable=self.no_preview_var).grid(row=0, column=0, sticky=tk.W)
        
        # Control Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=20)
        
        self.start_button = ttk.Button(button_frame, text="Start Camera", 
                                       command=self.start_camera, width=20)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Stop Camera",
                                      command=self.stop_camera, width=20, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Status
        status_frame = ttk.LabelFrame(main_frame, text="Status", padding="10")
        status_frame.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(status_frame, textvariable=self.status_var,
                               font=("Arial", 10))
        status_label.pack()
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        record_frame.columnconfigure(1, weight=1)
    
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
    
    def build_command(self):
        """Build the command to run based on current settings."""
        mode = self.mode_var.get()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        commands = {
            "stream": ["python", os.path.join(base_dir, "camera_stream.py")],
            "detect": ["python", os.path.join(base_dir, "person_detector.py")],
            "record_person": ["python", os.path.join(base_dir, "person_recorder.py")],
            "record_cup": ["python", os.path.join(base_dir, "person_cup_detector.py")]
        }
        
        if mode not in commands:
            return None
        
        cmd = commands[mode]
        
        # Add common arguments
        cmd.extend(["--camera", self.camera_var.get()])
        
        # Add mode-specific arguments
        if mode in ["detect", "record_person", "record_cup"]:
            cmd.extend(["--model", self.model_var.get()])
            cmd.extend(["--confidence", self.confidence_var.get()])
            cmd.extend(["--output", self.output_var.get()])
            cmd.extend(["--min-frames", self.min_frames_var.get()])
        
        if mode == "record_person":
            # Person recorder doesn't use duration, but we'll keep it for future
            pass
        
        if mode == "stream":
            # Basic stream doesn't need output
            pass
        
        if self.no_preview_var.get():
            if mode in ["detect", "record_person", "record_cup"]:
                cmd.append("--no-preview")
        
        return cmd
    
    def start_camera(self):
        """Start the camera with selected settings."""
        if self.is_running:
            messagebox.showwarning("Already Running", "Camera is already running!")
            return
        
        cmd = self.build_command()
        if not cmd:
            messagebox.showerror("Error", "Invalid mode selected!")
            return
        
        try:
            # Validate settings
            camera_idx = int(self.camera_var.get())
            confidence = float(self.confidence_var.get())
            
            if not 0.1 <= confidence <= 1.0:
                messagebox.showerror("Error", "Confidence must be between 0.1 and 1.0!")
                return
            
            # Create output directory if it doesn't exist
            output_dir = self.output_var.get()
            mode = self.mode_var.get()
            if output_dir and mode in ["record_person", "record_cup"]:
                os.makedirs(output_dir, exist_ok=True)
            
            # Start process in a separate thread
            self.status_var.set(f"Starting {self.mode_var.get()}...")
            self.is_running = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            
            # Run in thread to avoid blocking GUI
            thread = threading.Thread(target=self.run_camera_process, args=(cmd,), daemon=True)
            thread.start()
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid setting value: {e}")
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def run_camera_process(self, cmd):
        """Run the camera process."""
        try:
            mode_name = {
                "stream": "Basic Streaming",
                "detect": "Person Detection",
                "record_person": "Person Recording",
                "record_cup": "Person with Cup Recording"
            }.get(self.mode_var.get(), "Camera")
            
            self.status_var.set(f"Running: {mode_name}")
            
            # Run the process
            self.camera_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for process to complete
            self.camera_process.wait()
            
            # Process finished
            if self.is_running:  # Only update if not manually stopped
                self.status_var.set("Process finished")
                self.is_running = False
                self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
                
        except Exception as e:
            self.status_var.set(f"Error: {str(e)}")
            self.is_running = False
            self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.stop_button.config(state=tk.DISABLED))
            messagebox.showerror("Error", f"Failed to start camera: {e}")
    
    def stop_camera(self):
        """Stop the running camera process."""
        if self.camera_process and self.camera_process.poll() is None:
            try:
                self.camera_process.terminate()
                # Wait a bit, then kill if still running
                try:
                    self.camera_process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.camera_process.kill()
                    self.camera_process.wait()
                
                self.status_var.set("Stopped")
                self.is_running = False
                self.start_button.config(state=tk.NORMAL)
                self.stop_button.config(state=tk.DISABLED)
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to stop camera: {e}")
        else:
            self.status_var.set("Not running")
            self.is_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
    
    def on_mode_change(self, *args):
        """Handle mode change."""
        self.set_defaults()


def main():
    """Main function."""
    root = tk.Tk()
    app = CameraControlPanel(root)
    
    # Update defaults when mode changes
    app.mode_var.trace('w', app.on_mode_change)
    
    root.mainloop()


if __name__ == "__main__":
    main()

