# Packaging Camera Streamer as Standalone Executable

This guide explains how to create a standalone executable that can run on any machine without requiring Python, conda, or any dependencies.

## Prerequisites

1. Install PyInstaller:
```bash
pip install pyinstaller
```

2. Make sure all dependencies are installed in your environment:
```bash
pip install -r requirements.txt
```

## Building the Executable

### For Linux (Raspberry Pi / Ubuntu / Debian)

Run the build script from the packaging directory:
```bash
cd packaging
chmod +x build_executable.sh
./build_executable.sh
```

Or manually (from project root):
```bash
cd /path/to/Camera_Streamer
pyinstaller --name="CameraStreamer" \
    --windowed \
    --onefile \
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
```

### For Windows

Run the batch file from the packaging directory:
```cmd
cd packaging
build_windows.bat
```

Or manually (from project root):
```cmd
cd C:\path\to\Camera_Streamer
pyinstaller --name="CameraStreamer" --windowed --onefile --add-data="yolov8n.pt;." --hidden-import="cv2" --hidden-import="numpy" --hidden-import="ultralytics" --hidden-import="PIL" --hidden-import="tkinter" --hidden-import="email_notifier" --collect-all="ultralytics" --collect-all="cv2" camera_control_panel.py
```

### For macOS

From project root:
```bash
cd /path/to/Camera_Streamer
pyinstaller --name="CameraStreamer" \
    --windowed \
    --onefile \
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
```

## Output

After building, you'll find (in the project root):
- **Executable**: `dist/CameraStreamer` (Linux/macOS) or `dist/CameraStreamer.exe` (Windows)
- **Build files**: `build/` directory (can be deleted after building)
- **Spec file**: `packaging/CameraStreamer.spec` (can be used to customize the build)

## Distribution

1. **Single File**: The executable in `dist/` is a single file that contains everything
2. **Size**: The executable will be large (200-500 MB) because it includes Python, OpenCV, YOLO, and all dependencies
3. **Requirements**: The target machine only needs:
   - **Linux**: No additional requirements (executable is self-contained)
   - **Windows**: No additional requirements
   - **macOS**: May need to allow the app in Security settings

## Testing

Before distributing, test the executable on a machine without Python installed:
1. Copy the executable to a test machine
2. Run it directly (no installation needed)
3. Test all features (camera connection, recording, etc.)

## Creating an Installer (Optional)

### For Windows (using Inno Setup or NSIS)

You can create a proper installer using tools like:
- **Inno Setup** (free, easy to use)
- **NSIS** (Nullsoft Scriptable Install System)
- **WiX Toolset** (Microsoft's installer tool)

### For Linux (using AppImage or .deb package)

- **AppImage**: Create a portable application that works on most Linux distributions
- **.deb package**: For Debian/Ubuntu systems
- **.rpm package**: For Red Hat/Fedora systems

## Troubleshooting

### Missing Dependencies

If the executable fails to run, you may need to add more hidden imports:
```bash
pyinstaller ... --hidden-import="missing_module_name"
```

### OpenCV Issues

If OpenCV doesn't work, try:
```bash
--collect-all="cv2" --collect-all="numpy"
```

### YOLO Model Not Found

Make sure `yolov8n.pt` is included with `--add-data`. The model will be downloaded on first run if not found.

### Large File Size

The executable is large because it includes:
- Python interpreter (~30-50 MB)
- OpenCV (~100-200 MB)
- YOLO/Ultralytics (~50-100 MB)
- NumPy and other dependencies (~50-100 MB)

This is normal for PyInstaller executables with ML libraries.

## Advanced: Custom Spec File

For more control, you can use the provided spec file in the packaging directory:

```bash
cd /path/to/Camera_Streamer
pyinstaller packaging/CameraStreamer.spec
```

Or create your own:
```bash
cd /path/to/Camera_Streamer
pyinstaller --name="CameraStreamer" camera_control_panel.py
# This creates CameraStreamer.spec
# Edit the spec file, then:
pyinstaller CameraStreamer.spec
```

## Notes

- The executable will be platform-specific (Linux executable won't run on Windows, etc.)
- You'll need to build separate executables for each target platform
- The first run may be slower as it extracts files to a temporary directory
- Antivirus software may flag PyInstaller executables (false positive) - this is normal

