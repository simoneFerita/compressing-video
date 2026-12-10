# Use GPU (NVIDIA NVENC) if available
python compress_video.py "video.mp4" --gpu

# Force CPU (libx264)
python compress_video.py "video.mp4" --cpu

# Automatic detection (GPU if present, CPU otherwise)
python compress_video.py "video.mp4"

# With custom target size
python compress_video.py "video.mp4" output.mp4 --size 175 --gpu

If --gpu and --cpu are not specified, the script automatically detects whether the h264_nvenc encoder is available and uses it; otherwise, it falls back to the CPU. The two flags are mutually exclusive.




How to use verifica_dipendenze.bat:
- Double-click the file (but without arguments, the Python script will prompt for an input file)
- From the terminal: verifica_dipendenze.bat "filename.mp4" --gpu
- The batch file checks all dependencies, installs them if missing (ffmpeg via winget), then runs the Python script and waits for a keystroke before exiting.
