# Use GPU (NVIDIA NVENC) if available
python compress_video.py "video.mp4" --gpu

# Force CPU (libx264)
python compress_video.py "video.mp4" --cpu

# Automatic detection (GPU if present, CPU otherwise)
python compress_video.py "video.mp4"

# With custom target size
python compress_video.py "video.mp4" output.mp4 --size 175 --gpu
