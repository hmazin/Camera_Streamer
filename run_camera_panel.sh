#!/bin/bash
# Launcher script for Camera Control Panel
# Automatically activates conda environment and runs the GUI
# Can be run from anywhere

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Initialize conda (if not already initialized)
if [ -f ~/miniconda3/etc/profile.d/conda.sh ]; then
    source ~/miniconda3/etc/profile.d/conda.sh
elif [ -f ~/anaconda3/etc/profile.d/conda.sh ]; then
    source ~/anaconda3/etc/profile.d/conda.sh
fi

# Activate the camera_streamer environment
conda activate camera_streamer

# Change to the script directory
cd "$SCRIPT_DIR"

# Run the camera control panel
python camera_control_panel.py
