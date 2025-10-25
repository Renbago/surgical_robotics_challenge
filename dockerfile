# Surgical Robotics Challenge Docker Image
FROM ros:noetic-ros-base

# Disable interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive

# Install ROS and required packages
RUN apt-get update && apt-get install -y \
    ros-noetic-tf \
    ros-noetic-cv-bridge \
    ros-noetic-image-transport \
    ros-noetic-rviz \
    ros-noetic-rqt \
    ros-noetic-rqt-common-plugins \
    bash-completion \
    && rm -rf /var/lib/apt/lists/*

# Install AMBF dependencies and utilities
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    git \
    python3-pykdl \
    python3-pip \
    libeigen3-dev \
    libglew-dev \
    libglfw3-dev \
    libglu1-mesa \
    libglu1-mesa-dev \
    libusb-1.0-0-dev \
    mesa-utils \
    freeglut3-dev \
    libasound2-dev \
    libx11-dev \
    libxcursor-dev \
    libxrandr-dev \
    libxinerama-dev \
    libxi-dev \
    tmux \
    && rm -rf /var/lib/apt/lists/*

# Install Python scientific packages
RUN pip3 install --no-cache-dir \
    scipy \
    numpy \
    matplotlib \
    pynput \
    PyKDL

# Clone and build AMBF (includes both simulator and Python client)
RUN cd && git clone https://github.com/WPI-AIM/ambf.git && \
    cd ~/ambf && git checkout ambf-2.0 && \
    . /opt/ros/noetic/setup.sh && \
    mkdir build && cd build && \
    cmake -DOPENGL_glu_LIBRARY=/usr/lib/x86_64-linux-gnu/libGLU.so .. && \
    make

# Clone Surgical Robotics Challenge
RUN cd && git clone -b devel https://github.com/Renbago/surgical_robotics_challenge && \
    cd surgical_robotics_challenge/scripts/ && \
    pip install -e .

# Setup environment with bash completion
RUN echo '# Enable bash completion\n\
if [ -f /etc/bash_completion ]; then\n\
    . /etc/bash_completion\n\
fi\n\
\n\
# Source ROS\n\
source /opt/ros/noetic/setup.bash\n\
source ~/ambf/build/devel/setup.bash\n\
\n\
# Add AMBF to PATH\n\
export PATH=$PATH:~/ambf/bin/lin-x86_64\n\
' >> ~/.bashrc

# Configure tmux with full mouse support
RUN echo '# Full mouse support\n\
set -g mouse on\n\
set -g history-limit 50000\n\
\n\
# Right click context menu (paste buffer, split, etc)\n\
bind-key -T root MouseDown3Pane select-pane -t = \\; display-menu -T "#[align=centre]Pane Menu" -x M -y M \\\n\
    "Split Horizontal" h "split-window -h" \\\n\
    "Split Vertical" v "split-window -v" \\\n\
    "Close Pane" x "kill-pane" \\\n\
    "Toggle Zoom" z "resize-pane -Z" \\\n\
    "" \\\n\
    "New Window" w "new-window" \\\n\
    "Kill Window" k "kill-window"\n\
\n\
# Double click on pane border to zoom\n\
bind-key -n DoubleClick1Status resize-pane -Z\n\
\n\
# Mouse wheel to scroll\n\
bind-key -T copy-mode-vi WheelUpPane send-keys -X scroll-up\n\
bind-key -T copy-mode-vi WheelDownPane send-keys -X scroll-down\n\
\n\
# Better colors\n\
set -g default-terminal "screen-256color"\n\
\n\
# Pane borders\n\
set -g pane-border-style fg=colour240\n\
set -g pane-active-border-style fg=colour51\n\
\n\
# Status bar\n\
set -g status-style bg=colour235,fg=colour255\n\
set -g status-left "[#S] "\n\
set -g status-right "%H:%M %d-%b-%y"\n\
' > ~/.tmux.conf

# Create startup script
RUN echo '#!/bin/bash\n\
echo "========================================"\n\
echo "Surgical Robotics Challenge - AMBF"\n\
echo "========================================"\n\
echo ""\n\
echo "Starting tmux with split panes:"\n\
echo "  Top Left:     roscore"\n\
echo "  Top Right:    AMBF Simulator"\n\
echo "  Bottom:       Python scripts"\n\
echo ""\n\
echo "Mouse Controls (No Keyboard Needed):"\n\
echo "  Left Click          - Switch pane"\n\
echo "  Right Click         - Menu (Split/Close/Zoom)"\n\
echo "  Scroll Wheel        - Scroll history"\n\
echo "  Drag Border         - Resize panes"\n\
echo "  Double Click Border - Toggle zoom"\n\
echo ""\n\
echo "Optional Keyboard: Ctrl+B then D to detach"\n\
echo "========================================"\n\
sleep 3\n\
\n\
source /etc/bash_completion 2>/dev/null || true\n\
source /opt/ros/noetic/setup.bash\n\
source ~/ambf/build/devel/setup.bash\n\
export PATH=$PATH:~/ambf/bin/lin-x86_64\n\
\n\
tmux new-session -d -s surgical_robotics\n\
tmux send-keys -t surgical_robotics "source ~/.bashrc && roscore" C-m\n\
tmux split-window -h -t surgical_robotics\n\
tmux split-window -v -t surgical_robotics:0.0\n\
tmux send-keys -t surgical_robotics "source ~/.bashrc && cd ~/surgical_robotics_challenge/scripts/surgical_robotics_challenge && bash" C-m\n\
tmux select-pane -t surgical_robotics:0.1\n\
tmux attach-session -t surgical_robotics\n\
' > /root/start_surgical_robotics.sh && \
    chmod +x /root/start_surgical_robotics.sh

WORKDIR /root/surgical_robotics_challenge

CMD ["/bin/bash"]
