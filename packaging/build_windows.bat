@echo off
REM Script to build standalone executable for Windows using PyInstaller
REM Run this script from the packaging directory

echo Building Camera Streamer executable for Windows...

REM Get the parent directory (project root)
cd /d "%~dp0\.."

REM Install PyInstaller if not already installed
pip install pyinstaller

REM Create the executable
pyinstaller --name="CameraStreamer" ^
    --windowed ^
    --onefile ^
    --icon=NONE ^
    --add-data="yolov8n.pt;." ^
    --hidden-import="cv2" ^
    --hidden-import="numpy" ^
    --hidden-import="ultralytics" ^
    --hidden-import="PIL" ^
    --hidden-import="tkinter" ^
    --hidden-import="email_notifier" ^
    --collect-all="ultralytics" ^
    --collect-all="cv2" ^
    camera_control_panel.py

echo.
echo Build complete! Executable should be in: dist\CameraStreamer.exe
echo You can distribute this file to other Windows machines.

pause

