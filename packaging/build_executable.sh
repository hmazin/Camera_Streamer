#!/bin/bash
# Script to build standalone executable using PyInstaller
# Run this script from the packaging directory

echo "Building Camera Streamer executable..."

# Get the parent directory (project root)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Change to project root
cd "$PROJECT_ROOT"

# Activate conda environment if available
if [ -f ~/miniconda3/etc/profile.d/conda.sh ]; then
    source ~/miniconda3/etc/profile.d/conda.sh
    conda activate camera_streamer
fi

# Install PyInstaller if not already installed
pip install pyinstaller

# Create the executable
pyinstaller --name="CameraStreamer" \
    --windowed \
    --onefile \
    --icon=NONE \
    --add-data="yolov8n.pt:." \
    --hidden-import="cv2" \
    --hidden-import="numpy" \
    --hidden-import="ultralytics" \
    --hidden-import="PIL" \
    --hidden-import="tkinter" \
    --hidden-import="email_notifier" \
    --collect-all="ultralytics" \
    --collect-all="cv2" \
    camera_control_panel.py

echo ""
echo "Build complete! Executable should be in: dist/CameraStreamer"
echo "You can distribute this file to other machines."

