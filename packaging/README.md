# Packaging Tools

This folder contains all the tools and documentation needed to build standalone executables of Camera Streamer.

## Files

- **`build_executable.sh`** - Linux build script (run from this directory)
- **`build_windows.bat`** - Windows build script (run from this directory)
- **`CameraStreamer.spec`** - PyInstaller specification file for advanced customization
- **`PACKAGING.md`** - Complete packaging documentation and build instructions
- **`INSTALLATION.md`** - Guide for installing on another machine

## Quick Start

### Build the Executable

**Linux:**
```bash
cd packaging
./build_executable.sh
```

**Windows:**
```cmd
cd packaging
build_windows.bat
```

The executable will be created in `../dist/` (one level up from the project root).

### Install on Another Machine

1. **Build** the executable (see above)
2. **Copy** the executable file to the target machine
3. **Run** it directly - no Python or dependencies needed!

For detailed instructions:
- **Building**: See [PACKAGING.md](PACKAGING.md)
- **Installing**: See [INSTALLATION.md](INSTALLATION.md)

