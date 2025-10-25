#!/bin/bash

echo "=========================================="
echo "Surgical Robotics Challenge - Docker"
echo "=========================================="
echo ""

# Enable X11 forwarding for GUI
xhost +local:docker

# Run Docker container with GPU and GUI support
docker run -it --rm \
  --name surgical_robotics \
  --env="DISPLAY" \
  --env="QT_X11_NO_MITSHM=1" \
  --env="NVIDIA_VISIBLE_DEVICES=all" \
  --env="NVIDIA_DRIVER_CAPABILITIES=all" \
  --volume="/tmp/.X11-unix:/tmp/.X11-unix:rw" \
  --gpus all \
  --privileged \
  --ipc=host \
  surgical_robotics_challenge:noetic \
  /root/start_surgical_robotics.sh

# Cleanup X11 permissions
xhost -local:docker
