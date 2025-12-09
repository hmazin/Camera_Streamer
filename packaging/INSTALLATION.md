# Installation Guide - Installing Camera Streamer on Another Machine

This guide explains how to build the executable on your development machine and install it on another machine.

## Step 1: Build the Executable

On your development machine (where you have Python/Conda):

### For Linux (Raspberry Pi / Ubuntu / Debian)

```bash
cd /home/hooman/Camera_Streamer/packaging
./build_executable.sh
```

### For Windows

```cmd
cd C:\path\to\Camera_Streamer\packaging
build_windows.bat
```

The executable will be created in `../dist/` directory:
- **Linux**: `dist/CameraStreamer`
- **Windows**: `dist/CameraStreamer.exe`

## Step 2: Transfer the Executable

Copy the executable file to the target machine using one of these methods:

### Option A: USB Drive
1. Copy the executable file to a USB drive
2. Plug the USB drive into the target machine
3. Copy the file to the target machine

### Option B: Network Transfer
1. Use `scp` (Linux to Linux):
   ```bash
   scp dist/CameraStreamer user@target-machine:/home/user/
   ```

2. Use `rsync`:
   ```bash
   rsync -avz dist/CameraStreamer user@target-machine:/home/user/
   ```

3. Use network share (Windows):
   - Share a folder on the target machine
   - Copy the .exe file over the network

### Option C: Cloud Storage
1. Upload to Google Drive, Dropbox, etc.
2. Download on the target machine

## Step 3: Install/Run on Target Machine

### For Linux

**Option 1: Run Directly (No Installation)**
```bash
# Make it executable
chmod +x CameraStreamer

# Run it
./CameraStreamer
```

**Option 2: Create Desktop Shortcut**
```bash
# Create a desktop entry
cat > ~/Desktop/CameraStreamer.desktop << EOF
[Desktop Entry]
Name=Camera Streamer
Exec=/home/user/CameraStreamer
Icon=applications-multimedia
Type=Application
Categories=Multimedia;Video;
EOF

chmod +x ~/Desktop/CameraStreamer.desktop
```

**Option 3: Install to System (Optional)**
```bash
# Copy to /usr/local/bin (requires sudo)
sudo cp CameraStreamer /usr/local/bin/
sudo chmod +x /usr/local/bin/CameraStreamer

# Now you can run it from anywhere
CameraStreamer
```

### For Windows

**Option 1: Run Directly (No Installation)**
- Double-click `CameraStreamer.exe`
- Or run from command prompt:
  ```cmd
  CameraStreamer.exe
  ```

**Option 2: Create Desktop Shortcut**
1. Right-click on `CameraStreamer.exe`
2. Select "Create shortcut"
3. Move the shortcut to Desktop
4. (Optional) Right-click shortcut → Properties → Change Icon

**Option 3: Install to Program Files (Optional)**
1. Create folder: `C:\Program Files\CameraStreamer\`
2. Copy `CameraStreamer.exe` to that folder
3. Create desktop shortcut pointing to the exe
4. (Optional) Add to Start Menu

## Step 4: First Run

On first run, the executable may:
- Extract files to a temporary directory (this is normal)
- Take a moment to start (first run is slower)
- Download the YOLO model if `yolov8n.pt` wasn't included

## Requirements on Target Machine

### Linux
- **No Python required** - Everything is bundled
- **No Conda required** - Everything is bundled
- **Camera access**: May need to add user to `video` group:
  ```bash
  sudo usermod -a -G video $USER
  # Then log out and log back in
  ```

### Windows
- **No Python required** - Everything is bundled
- **No Conda required** - Everything is bundled
- **Camera drivers**: Should be automatically installed by Windows
- **Antivirus**: May flag the executable (false positive) - you may need to add an exception

## Troubleshooting

### Linux: "Permission denied"
```bash
chmod +x CameraStreamer
```

### Linux: "Cannot open camera"
```bash
# Check camera permissions
ls -l /dev/video*

# Add user to video group
sudo usermod -a -G video $USER
# Log out and log back in
```

### Windows: "Windows protected your PC"
1. Click "More info"
2. Click "Run anyway"
3. Or add exception in Windows Defender

### Windows: "The application failed to start"
- Make sure you have Visual C++ Redistributable installed
- Download from Microsoft's website if needed

### Application won't start
- Check if the executable file is complete (file size should be 200-500 MB)
- Try running from command line to see error messages
- Make sure the target machine has the same architecture (32-bit vs 64-bit)

## File Size

The executable will be large (200-500 MB) because it includes:
- Python interpreter
- OpenCV library
- YOLO/Ultralytics
- All dependencies

This is normal and expected.

## Distribution Tips

1. **Test First**: Always test the executable on a machine without Python before distributing
2. **Include Instructions**: Provide this installation guide to users
3. **Version Info**: Consider including a version number in the filename (e.g., `CameraStreamer_v1.0.exe`)
4. **Checksums**: Provide MD5/SHA256 checksums so users can verify file integrity

## Creating an Installer (Advanced)

For a more professional installation experience, you can create an installer:

### Windows: Using Inno Setup
1. Download Inno Setup (free)
2. Create installer script that:
   - Copies exe to Program Files
   - Creates desktop shortcut
   - Creates Start Menu entry
   - Adds uninstaller

### Linux: Using AppImage
1. Create AppImage for portable distribution
2. Works on most Linux distributions
3. No installation needed - just run the .AppImage file

## Summary

**Simple Installation (Recommended):**
1. Build executable on development machine
2. Copy executable to target machine
3. Make executable (Linux): `chmod +x CameraStreamer`
4. Run: `./CameraStreamer` (Linux) or double-click (Windows)

**No Python, Conda, or dependencies needed on target machine!**

